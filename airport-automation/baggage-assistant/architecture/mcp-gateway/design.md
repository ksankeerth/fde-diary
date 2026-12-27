# MCP gateway: architecture

The Choreo Labs AI gateway runs standalone in front of the four MCP systems. Status: draft, 2026-12-26.

Sources of truth: [scopes.yaml](../../contracts/identity/scopes.yaml), [mcp/tools](../../contracts/mcp/tools/), [delegated-token.md](../../contracts/tokens/delegated-token.md). Rules: [guardrails/components/gateway.md](../../guardrails/components/gateway.md), ADR 0004. Where this file and a contract differ, the contract wins.

Checked in source on 2026-12-26: `wso2/gateway-controllers` `c466aed` (policies), `wso2/api-platform` `3d63a21` (gateway, samples).

## 1. Role
The gateway controls which agent may call which tool.

- **Does:**
  - checks every MCP request's token (signature, `iss`, `aud`, `exp`);
  - enforces per tool the scope, access mode and which agents may call;
  - hides and blocks tools the agent may not use;
  - validates arguments and results against the contracts;
  - logs who called, for whom, with which proof.
- **Doesn't:** check the tag or the kiosk ↔ agent binding (the systems do, ADR 0004), exchange tokens, or see the LLM.

The systems verify the token again. The gateway is one layer, not the only one.

## 2. Components
The deployment is a controller, a runtime, a key manager and four proxies.

| Part | Job |
|---|---|
| `gateway-controller` | Management API. Receives the proxy definitions at setup. No control plane, portal or database. |
| `gateway-runtime` | Router (Envoy) and policy engine. Serves the four MCP proxies. |
| Key manager `thunderid` | `system.keyManagers` entry: `issuer`, `jwks.remote.uri`. JWKS cache ≤ 60 s. |
| Proxies | One `kind: Mcp` per system: `/airport-ops`, `/airline-dcs`, `/bag-tracking`, `/mishandled-bags`, each to its mock system's `/mcp`. |

The belt agent opens one MCP connection per system, because each token's `aud` is one system.

## 3. Policy chain
Every proxy runs these policies in this order.

![Policy chain](fig-chain.svg)

| # | Policy | What it does and why it is here |
|---|---|---|
| 1 | `remove-headers` | Drops incoming `x-agent-id`, `x-access-mode`, `x-subject`, `x-proof-issuer`. Only `mcp-auth` may set them, so logs can't be forged. |
| 2 | `mcp-spec-validation` | Rejects batches, ambiguous JSON, and `Mcp-Method` / `Mcp-Name` headers that don't match the body. Runs before `mcp-authz`, so later policies see a validated request. |
| 3 | `mcp-auth` | Requires a valid token (failure: `401`). Settings below. |
| 4 | `log-message` | One line per request, after identity is known (§6). |
| 5 | `mcp-authz` | Rules per tool (§4). Failure: `403 insufficient_scope`. Runs before `mcp-acl-list`, so a refused staff tool is a `403`, as ADR 0004 says. |
| 6 | `mcp-acl-list` | `mode: deny`, exceptions = the agent's tools. Also filters `tools/list`, so staff tools aren't even listed. Unknown tool: `400` (`-32000`). |
| 7 | `mcp-tool-schema-validator` | Input: arguments against the contract (`tag` 10 digits, closed objects). Output: `structuredContent` against the contract's closed output schema, so a system can't return extra fields such as names. |

`mcp-auth` settings:
- `audiences` = this system's URL. An empty value would skip the check.
- `forwardToken: true`, `forwardedTokenHeader: Authorization`. Systems verify the token, read the same way as on a direct call. No other policy may set `Authorization`, or the token isn't forwarded.
- `claimMappings` (§5).
- All methods are secured, with no exceptions.

## 4. Authorization rules
The rules are generated from `scopes.yaml` and the tool files, never written by hand.

| Rule (`mcp-authz`) | Requires |
|---|---|
| `tools: *`, `methods: tools/list` | `client_id` ∈ allowlist: the enabled `baggage-agent-belt-NN` (invariant 8). A rule that matches nothing allows, so the `*` rule must exist. |
| public tool | its scope |
| passenger tool | its scope and `grant_type` = `urn:ietf:params:oauth:grant-type:token-exchange` (invariant 5) |
| staff tool | its scope (no agent holds it) |

Example, `bag-tracking`:
```yaml
apiVersion: gateway.api-platform.wso2.com/v1
kind: Mcp
metadata: { name: bag-tracking }
spec:
  context: /bag-tracking
  upstream: { url: http://mock-systems:8100/bag-tracking/mcp }
  policies:
    - name: mcp-auth
      version: v1
      params:
        issuers: [thunderid]
        audiences: [https://bag-tracking.meridian.local]
        forwardToken: true
        forwardedTokenHeader: Authorization
        userIdClaim: client_id
        claimMappings: { client_id: x-agent-id, grant_type: x-access-mode, sub: x-subject, idp: x-proof-issuer }
    - name: mcp-authz
      version: v1
      params:
        tools:
          - name: "*"
            claims: { allOf: [{ claim: client_id, values: [baggage-agent-belt-06, baggage-agent-belt-07] }] }
          - name: get_bag_journey
            scopes: { allOf: [bag-events:read] }
            claims: { allOf: [{ claim: grant_type, values: [urn:ietf:params:oauth:grant-type:token-exchange] }] }
          - name: list_bags_on_flight
            scopes: { allOf: [flight-bags:read] }
        methods:
          - name: tools/list
            claims: { allOf: [{ claim: client_id, values: [baggage-agent-belt-06, baggage-agent-belt-07] }] }
    - name: mcp-acl-list
      version: v1
      params: { tools: { mode: deny, exceptions: [get_bag_journey] } }
```
(The full chain is in §3. `remove-headers`, `mcp-spec-validation`, `log-message` and the validator are omitted here.)

**Disabling an agent** (A5): set `disabled: true` on its belt in `belts.yaml` (identity-provider design §7).
- ThunderID suspends the agent, so it gets no new tokens.
- The generator drops it from the allowlist and the setup re-applies the proxies, so its issued tokens are refused too.

## 5. Identity in every request
`claimMappings` turn token claims into headers for the logs.

![Three layers](fig-layers.svg)

| Header | Claim | Tells |
|---|---|---|
| `x-agent-id` | `client_id` | which belt's agent |
| `x-access-mode` | `grant_type` | alone (`client_credentials`) or for a passenger (`token-exchange`) |
| `x-subject` | `sub` | the agent, or the passenger session `s-…` |
| `x-proof-issuer` | `idp` | the kiosk that vouched |

Systems receive these headers but must not trust them: they read the forwarded token.

## 6. Logs and metrics
Logs record who called what, without secrets or payloads.

- **`log-message`:** request and response headers only; `payload: false`; `excludeHeaders: [authorization, x-forwarded-authorization]`.
- **`401`s:** `mcp-auth` refuses these before `log-message`. The gateway's access log records status and route, no headers (L-12).
- **Tool and decision:** the log names both on every MCP version. The tool is the body's `method` / `params.name`, available after `mcp-spec-validation`. Whether the product logs it with `payload: false` is checked in L-12 and L-13.
- **Analytics: off** (`[analytics] enabled = false`). The shipped template has it on, which makes the engine read every body.
- **Tracing: off** (`[tracing] enabled = false`, the default). If turned on later, set `tracing.genai.capture_content = false`, because tool arguments carry the tag.
- **Metrics:** Prometheus and the AI gateway's MCP dashboard (rate, latency, rejections per policy).
- **Not in any log:** tokens, tags, tool arguments or results (R4, invariant 10).
- **Arguments mirrored into headers:** no tool schema sets `x-mcp-header` on `tag`. MCP 2026-07-28 would copy it into a `Mcp-Param-*` header, and headers are logged.

## 7. Configuration as code
The gateway's configuration is generated from the contracts.

- A generator reads `scopes.yaml` and `contracts/mcp/tools` and writes four proxy YAMLs and the gateway TOML overrides. Setup applies them through `gateway-controller`.
- CI checks that generated files are up to date, invariants 5, 8 and 10 hold, every tool has a rule, and no staff tool is in an exception list.
- The gateway version is pinned. An upgrade re-runs the chain tests (§9).

## 8. Failures
Each failure has a defined result for the agent.

| Event | Result |
|---|---|
| Gateway down | Agent: `error { system_unavailable, retryable }` (F3) |
| ThunderID JWKS unreachable | Cached keys until the cache expires, then `401`; agent: `system_unavailable` |
| System down | `502` / `503` for that proxy only; agent: partial answer (F4) |
| Result fails the output schema | JSON-RPC `-32021`; agent: `system_unavailable` for that tool; alert |

## 9. Testing
Chain tests run against the running gateway, with tokens minted by ThunderID.

| Chain test | Expected |
|---|---|
| no token | `401` |
| wrong `aud` | `401` |
| expired token (A6) | `401` |
| agent token on a passenger tool (A1) | `403` |
| staff tool (A4) | `403` |
| disabled agent (A5) | `403` |
| `Mcp-Name` header doesn't match the body | rejected |
| batch | rejected |
| `tools/list` | no staff tool listed |
| forged `x-agent-id` | replaced |
| bad `tag` argument | `-32602` |
| extra result field | `-32021` |

- **Log grep** after each run: no token, no 10-digit run, no body.
- **Evidence:** ID scenarios 1–9 in [scenarios.md](../../testing/scenarios.md), from these logs.

## 10. Production
Production adds redundancy to the same design.

- Two or more runtimes behind a load balancer.
- No gateway rate limit for now; the agent's own limit (8 tool calls per turn) stops a looping agent. Add `mcp-ratelimit` (Redis backend) if needed.
- Control plane (applications, subscriptions) in a later post.
- The LLM route through the same gateway is open (see §11).

## 11. Open
- Live checks: [live-checks.md](../../testing/live-checks.md) L-4 (allowlist, log output), L-12 (chain order: a request refused by `mcp-authz` is still logged with identity; `remove-headers` runs before `mcp-auth`'s mappings), L-13 (MCP version the Python SDK negotiates through the gateway).
- Routing LLM calls through the same gateway: later.
