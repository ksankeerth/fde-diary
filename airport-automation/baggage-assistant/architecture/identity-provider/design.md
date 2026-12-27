# Identity provider: architecture

ThunderID 2.0.0-m3 is the only token issuer (ADR 0006). Status: draft, 2026-12-27.

Sources of truth: [scopes.yaml](../../contracts/identity/scopes.yaml), [delegated-token.md](../../contracts/tokens/delegated-token.md), [scan-assertion.schema.json](../../contracts/tokens/scan-assertion.schema.json). Rules: [guardrails/components/identity-provider.md](../../guardrails/components/identity-provider.md), R7, ADR 0004. Evidence: runtime tests on ThunderID 2.0.0-m3 (T1–T9) and its source at tag `v2.0.0-m3`. If this file and a contract differ, the contract wins.

## 1. Role
The identity provider (IdP) issues tokens and holds the access configuration.

**Do:**
- Issue every token in the system: agent tokens, delegated tokens (token exchange of a kiosk scan), kiosk-backend's service token, the belt admin's token.
- Hold exactly what `scopes.yaml` says, nothing more.

**Don't:**
- Check the scan contract. ThunderID ignores `typ`, future `iat`, long `exp` and tag format, so kiosk-backend and the belt agent check them.
- Track scan replay.
- Act as a policy point for tools. The gateway and the systems do that.

Configuration changes only through code. It is generated from `scopes.yaml` and applied by a setup job. Nobody edits it in the console.

## 2. Components
ThunderID, its database, the config generator and a setup job make up the IdP.

![What the IdP holds](fig-holds.svg)

| Component | Job |
|---|---|
| ThunderID | Image pinned by digest (`thunderid-gateway:2.0.0-m3@sha256:530a…`). Token, JWKS (`/oauth2/jwks`), authorize, import/export endpoints. |
| `deployment.yaml` | Server settings (§5). Checked in; secrets by `file://`. |
| Database | Demo: SQLite. It resets on every `compose up`, so the setup job runs after each. Production: Postgres for all four databases (docs: SQLite "not suitable for production"). |
| `idp-config/` | `belts.yaml` is hand-written: belt numbers, base URLs, optional `disabled: true` per belt. The generator turns it into `resources.yaml`, which is never hand-edited. |
| Setup job | Applies `resources.yaml` with `POST /import`, then checks with `POST /export` (§6). Authenticates with the management API key. |

**Issuer:** `https://idp.meridian.local` (`server.public_url`; demo `https://localhost:8090`). Kiosk scans carry it as `aud`, and every verifier pins it as `iss`.

## 3. What is configured
Everything is generated from `scopes.yaml` and `belts.yaml`. `NN` stands for each belt.

| Kind | Items |
|---|---|
| Organization unit | `meridian-baggage` (one; everything below lives in it) |
| Resource servers | `airport-ops`, `airline-dcs`, `bag-tracking`, `mishandled-bags`, `kiosk-backend`, `belt-agent-NN` (one per belt). Identifier = the `rs` URL; delimiter `:`. Each scope `x:y` = resource `x`, action `y`. Staff scopes exist, but no client can get them. |
| Agents (type `default`) | `baggage-agent-belt-NN`: `private_key_jwt` (ES256, inline JWKS), grants `client_credentials` and token exchange, token settings in §4. |
| Applications | `kiosk-backend`: `private_key_jwt`, `client_credentials` only. `kiosk-app`: public client, `tokenEndpointAuthMethod: none`, `pkceRequired: true`, `authorization_code`, redirect `com.meridian.kiosk:/oauth2redirect` (exact match). |
| Roles | `baggage-agent`: public scopes on `airport-ops`; assigned to every agent. `kiosk-backend`: `agent:converse` on every `belt-agent-NN`; assigned to the app. `kiosk-admin`: `kiosk:enroll`; assigned to group `belt-admins`. `baggage-staff`: staff scopes; group `baggage-staff`, empty in the demo. |
| Connections (OIDC, trusted issuers) | `kiosk-belt-NN`: `issuer: kiosk-belt-NN`, `jwksEndpoint: https://kiosk-backend…/v1/kiosks/kiosk-belt-NN/jwks.json`, `tokenExchangeEnabled: true`, mapping `kiosk equals kiosk-belt-NN` → `booking-bags:read`, `bag-events:read`, `bag-reports:read`. Each kiosk has its own JWKS, so a belt-6 key can't sign as belt 7. Redirect-flow fields are required by the API and set to unused values. |
| Groups, users | `belt-admins`, `baggage-staff`. Demo: one test admin in `belt-admins`, password from the environment. |
| Not configured | Dynamic client registration, `client_secret` auth, any role holding passenger scopes. Passenger scopes come only from the mapping; the agent's role doesn't cap them (2026-12-20). |

Each token gets its scopes from a different place:

| Token | Scopes |
|---|---|
| Agent | Its role (`client_credentials` drops anything else, test 1) |
| Delegated | requested ∩ resource server ∩ the connection's mapping |
| kiosk-backend | Its role |
| Admin | requested ∩ `kiosk-backend` resource server ∩ roles via the group |

The admin login flow needs an `AuthorizationExecutor` node (from the source).

## 4. Tokens
The IdP issues four kinds of token.

| Token | Client | Grant | Lifetime | Setting |
|---|---|---|---|---|
| Agent | `baggage-agent-belt-NN` | `client_credentials`, one `resource` | 900 s (IdP default 3600) | `token.accessToken.clientConfig.validityPeriod` |
| Delegated | `baggage-agent-belt-NN` | token exchange | 300 s | `userConfig: { attributes: [tag, method], validityPeriod: 300 }` |
| Service | `kiosk-backend` | `client_credentials`, `resource` = one belt | 900 s | `clientConfig.validityPeriod` |
| Admin | `kiosk-app` | code + PKCE, `resource` = kiosk-backend | 900 s, no refresh token | L-16 |

- All tokens are signed RS256 with one key, `default-key` (`jwt.preferred_key_id`; tested). Verifiers allowlist `RS256` only.
- An update replaces `token` as a whole, so the generator always writes `clientConfig` and `userConfig` together.
- Client assertions: `aud` = issuer, lifetime ≤ 300 s, `jti` single use (tested: T5). The `jti` store is `runtime_transient`, so several nodes must share it (Postgres or Redis).

## 5. Server settings (`deployment.yaml`)
These settings depart from defaults or matter to other components.

| Setting | Value | Why |
|---|---|---|
| `server.security.jwks_cache_ttl` | `60` | Equals the kiosk JWKS `max-age` (invariant 9) |
| `server.allow_private_addresses` | `true` | Kiosk JWKS is on kiosk-backend, a private address in every deployment |
| `server.security.management_api_key_hash` | from secret | Setup job only; covers `/import`, `/export`, `/variables`, `/secrets` |
| `jwt.preferred_key_id` | `default-key` | §4 |
| `tls.min_version` | `1.3` | |
| `log.level` | `info` (`debug` only in tests) | |
| Declarative resources | off (`mutable` store) | §6 |

**Network** (production proxy rules):
- `/oauth2/introspect` is blocked: no component uses it.
- `/import`, `/export`, console and admin APIs are reachable from the setup job and the admin network only.
- Outbound: kiosk-backend's JWKS port only.

## 6. Configuration as code
The pipeline generates, validates, applies and reads back the configuration.

![Config pipeline](fig-pipeline.svg)

1. **Generate:** `scopes.yaml` + `belts.yaml` → `resources.yaml` (multi-doc, `resource_type` per item).
   - The same input also produces the gateway allowlists, so the two can't diverge.
   - A belt with `disabled: true` keeps its agent in `resources.yaml` but is left out of the allowlists.
2. **CI** checks:
   - `scopes.yaml` invariants 1–10 on the output;
   - schema of every item;
   - `POST /import` with `dryRun: true` against a throwaway ThunderID.
3. **Apply:**
   - `POST /import` (`upsert: true`), plus `deletions` for items no longer generated (a removed belt or client).
   - Then run the admin suspend flow (T7) for every `disabled` belt's agent. Re-applying never unsuspends it (tested: T14).
4. **Check:**
   - `POST /export` of the same kinds, normalised, must equal `resources.yaml`. ThunderID accepts unknown keys and drops them, so only a read-back proves a setting took. Any difference fails the job.
   - Then smoke tests T1, T5 and T6 run against the live instance.
5. **Drift:** the export check also runs daily, so a console edit shows up as a diff.

The IdP does not use file-declared resources:
- Source reading suggests a file-declared client loses its `private_key_jwt` key, because certificates are only written through the API.
- Changes need a restart.
- Import goes through the API paths (L-14).

## 7. Lifecycles
This section covers changes to belts, kiosks, agents and keys.

### Belt added or removed
Edit `belts.yaml` and apply. The generator adds or removes:
- the `belt-agent-NN` resource server, the agent, the connection and role assignments;
- the gateway allowlist entries.

### Kiosk enrol, rotate, revoke
The IdP does not change. Each belt has one stable connection (the kiosk ID comes from the belt), and keys live in kiosk-backend's JWKS.
- A new key verifies within `max-age` 60 s + `jwks_cache_ttl` 60 s, hence `usable_from` +120 s.
- A revoked kiosk's keys stop verifying within 120 s.
- **Emergency stop:** set `tokenExchangeEnabled: false` on that connection and apply (L-18). Deleting the connection also works ("issuer is not registered").

### Agent key rotation
1. Add the new public key to the agent's inline JWKS and apply.
2. Deploy the agent with the new private key.
3. Remove the old key and apply.

A `JWKS_URI` would be refused on a private address (per the docs).

### Agent disabled (A5)
Set `disabled: true` on the belt in `belts.yaml` and apply.
1. The agent stays in ThunderID but is suspended (admin suspend flow, T7): no new tokens.
2. The generator drops the agent from the gateway allowlist.
3. Its issued tokens die within 900 s.
4. Later applies must not unsuspend it.

### IdP signing key rotation
1. Add the new key to `crypto.keys`. The JWKS publishes both keys.
2. Wait at least as long as the verifiers' cache (60 s).
3. Switch `preferred_key_id`.
4. Remove the old key after the longest token lifetime (900 s).

## 8. Logs and audit
Two event streams record what the IdP issues.

| Stream | Default | Content |
|---|---|---|
| Audit (JSON on stdout, `log_type`) | On | Token issued or refused, client, `grant_type`, outcome, client address. No `idp` or scope. |
| Observability event `TOKEN_ISSUED` | Off; turn on to stdout | Adds scope, subject, `is_delegated`, `actor_sub`. Subject = session ID, never a person. |

- Tokens and scans are never logged (from a grep of the source; L-19 to confirm at `info`).
- This audit plus the gateway and system decision logs is the evidence chain: who exchanged which scan, who called which tool.

## 9. Production
Production needs shared storage and managed keys.

- Postgres; 2+ nodes behind the proxy; `runtime_transient` (assertion `jti`, auth flow state) on Postgres or Redis.
- Signing and TLS keys come from the secret store, mounted as files.
- Config DB backups are optional: the generator rebuilds everything.
- Staff login would federate from the airport's workforce IdP. Not designed (no staff console).

## 10. Failures
Each failure and its effect:

| Failure | Effect |
|---|---|
| IdP down | Our verifiers (kiosk-backend, belt agent, systems) keep the last-known IdP keys, so issued tokens still verify. Belt agent: `scan_failed { exchange_failed }`, alert; public tools work until its cached agent token expires (≤ 900 s). kiosk-backend: `error { agent_unavailable }` once its token needs renewing. The gateway product refuses tokens once its cache expires (mcp-gateway design §8), so tool calls then fail `system_unavailable`. |
| Kiosk JWKS unreachable from the IdP | Exchange returns `400 invalid_request` "Invalid subject_token". The agent has already verified the scan, so it reports `exchange_failed`, doesn't count it against the passenger, and alerts. |
| Generated config rejected | Setup job fails, nothing partial. Import reports each item; rerun is idempotent (L-15). |
| Drift found | Job fails, alert; re-apply restores. |

## 11. Testing
Tests run against the generated config, not a hand setup.

| Test | Checks |
|---|---|
| T1–T9 | The earlier ThunderID runtime tests, added with the build and run against the generated config. |
| T10 | Apply twice: the second run reports no changes; export equals generated. |
| T11 | Admin login from the kiosk app (PKCE, custom scheme): `kiosk:enroll` only for a `belt-admins` member; others get no scope. |
| T12 | A `kiosk-backend` token for belt 7 is refused by belt 6's agent. |
| T13 | Introspection is blocked at the proxy. |
| T14 | Belt with `disabled: true`: apply twice; the agent is still suspended (no token) and absent from the gateway allowlist. |

## 12. Open
- Live checks L-14 to L-19 (`testing/live-checks.md`).
