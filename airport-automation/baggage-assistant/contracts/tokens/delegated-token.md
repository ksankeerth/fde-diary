# Tokens the systems receive

The systems receive two kinds of token. The IdP (ThunderID) issues both as JWT access tokens.

The belt agent sends the token as `Authorization: Bearer`. The gateway forwards it unchanged in `Authorization` (`mcp-auth` `forwardToken: true`, `forwardedTokenHeader: Authorization`). Systems therefore read it the same way with or without the gateway.

All claims below are tested on ThunderID 2.0.0-m3.

## 1. Agent token (public tools)

The agent's own token. It uses `client_credentials` + `private_key_jwt` (ES256; assertion `aud` = IdP issuer), with one `resource` per system.

| Claim | Value |
|---|---|
| `iss` | IdP issuer |
| `sub` | the agent's IdP resource ID (opaque); `sub_type: agent` |
| `client_id` | `baggage-agent-belt-NN`: use this to identify the agent |
| `aud` | one resource server, e.g. `https://airport-ops.meridian.local` |
| `scope` | public scopes only (`scopes.yaml`, `role/baggage-agent`) |
| `act`, `idp`, `tag` | absent |
| lifetime | 900 s (`clientConfig.validityPeriod`; IdP default 3600); cached and reused by the agent |

## 2. Delegated token (passenger tools)

A delegated token is a token the agent gets on the passenger's behalf, through RFC 8693 token exchange. The request carries `subject_token` = kiosk scan, `actor_token` = agent token, one `resource` and `scope`. One scan leads to three exchanges, one per passenger system, in parallel.

| Claim | Value |
|---|---|
| `iss` | IdP issuer |
| `sub` | session ID (`s-…`) from the scan; never the tag |
| `act` | `{ iss, sub: <agent resource ID> }`; presence = delegated |
| `client_id` | `baggage-agent-belt-NN` |
| `idp` | `kiosk-belt-NN` (the scan's issuer) |
| `aud` | one resource server (from `resource`) |
| `grant_type` | `urn:ietf:params:oauth:grant-type:token-exchange` |
| `scope` | requested ∩ resource server ∩ mapping rule `kiosk equals kiosk-belt-NN`; absent if empty |
| `tag`, `method` | from the scan |
| lifetime | 300 s |

IdP agent settings:

- `token.accessToken.userConfig: { attributes: [tag, method], validityPeriod: 300 }`
- `clientConfig: { attributes: [sub_type], validityPeriod: 900 }`

Send both together, because an update replaces `token` whole. The IdP accepts `token.accessToken.user` and silently ignores it.

The agent holds delegated tokens only in memory, per session and per bag. They are never logged and never sent to kiosk-backend.

## Checks

The gateway and the system each check the token.

**Gateway (`mcp-auth`, `mcp-authz`):** signature (IdP JWKS), `iss`, `aud` = this system, `exp`, tool scope, and `client_id` in the tool's allowlist. A disabled agent's issued tokens stay valid until `exp`. Passenger tools also require `grant_type` = token-exchange.

**System, every call:**
1. Verify the token itself (signature, `iss`, `aud`, `exp`). Don't trust the gateway alone.
2. Tool scope present.

**System, passenger tools only:**
3. `act` present and `grant_type` = token-exchange.
4. Binding: `idp` = `kiosk-belt-NN` and `client_id` = `baggage-agent-belt-NN`, same `NN`.
5. Tool argument `tag` = token `tag`.
6. Return only that tag's data, with `tag_suffix`, never the full tag.

| Failure | Response |
|---|---|
| bad or expired token | HTTP `401` |
| missing scope, or `client_id` not allowed | HTTP `403 insufficient_scope` |
| 3 fails | tool error `not_delegated` |
| 4 fails | tool error `binding_mismatch` |
| 5 fails, or no `tag` in token | tool error `tag_mismatch` |

A tool error is an MCP result with `isError: true`, `structuredContent` per `contracts/mcp/tool-error.schema.json`.

## Logging

Logs record decisions, never secrets.

- **Systems** log tool, `client_id`, `idp`, `sub`, `method`, decision and reason. Never the token or the tag.
- **Gateway** uses `log-message` with `payload: false` and `excludeHeaders: [authorization, x-forwarded-authorization]`. Analytics is off.

## Agent behaviour

The belt agent turns one scan into tokens and keeps the tag from the LLM.

- On `POST /scans`, it exchanges for all three systems. It reports `scan_verified` only if all three succeed with the expected scope and the same `tag`.
- The full tag comes from the tokens' `tag`. Code injects it into tool calls; the LLM never gets it.
- When tokens expire (300 s), it returns `scan_required { token_expired, tag_suffix }`. A scan can't be reused (2 min, `jti`).
- It checks the response `scope`, because the IdP silently drops scopes outside the overlap.
