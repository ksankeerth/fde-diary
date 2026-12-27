# Mock systems: architecture

Four fake MCP systems sit behind the gateway: `airport-ops`, `airline-dcs`, `bag-tracking`, `mishandled-bags`. Status: draft, 2026-12-26.

Sources of truth: [mcp/tools](../../contracts/mcp/tools/), [tool-error.schema.json](../../contracts/mcp/tool-error.schema.json), [delegated-token.md](../../contracts/tokens/delegated-token.md), [scopes.yaml](../../contracts/identity/scopes.yaml). Rules: [guardrails/components/mock-systems.md](../../guardrails/components/mock-systems.md), ADR 0004. If this file and a contract differ, the contract wins.

## 1. Role
The mocks stand in for real airport and airline systems, and enforce access themselves.

**Do:**
- Serve exactly the contract tools.
- Verify every token.
- For passenger tools, check delegation, binding and tag.
- Return only that bag's data, with `tag_suffix`.
- Log one decision line per call.
- Serve fake data that drives the scenarios.

**Don't:**
- Trust the gateway or its identity headers.
- Return names, contacts or full tags.
- Store anything a call sends.

Each mock is built like the MCP front of a real system. A production system replaces the fixture store with its own data source. The checks stay the same.

## 2. Components
One process serves all four systems.

![Request checks](fig-checks.svg)

| Component | Job |
|---|---|
| One process, four MCP apps | `mock-systems` container; `/airport-ops/mcp`, `/airline-dcs/mcp`, `/bag-tracking/mcp`, `/mishandled-bags/mcp` (paths from the tool files). Each app has its own audience and fixtures. |
| MCP server | `mcp` 2.4.1 low-level `Server` (`on_list_tools`, `on_call_tool`), streamable HTTP, stateless (the agent opens a session per call). |
| Tool table | Loaded at start from the bundled `contracts/mcp/tools/<system>.tools.json`. `tools/list` returns it as is: schemas come from the contract, not from Python type hints. |
| `TokenCheck` | One module, shared by the four apps (§3). |
| Handlers | One function per tool. Takes validated arguments, returns a dict matching the output schema. |
| `Fixtures` | Read-only, loaded at start (§4). |
| `Faults` | Off unless enabled (§5). |
| Decision log | See §6. |

**Startup** fails closed. The process refuses to start unless:
- tool files, fixtures and IdP settings are present;
- every contract tool has a handler, and every handler a contract tool;
- every fixture validates against the tool's output schema.

## 3. Checks, every call
The token arrives in `Authorization`, where the gateway forwards it. A call through the gateway and a direct call (A16) are therefore checked the same way.

| # | Check | Failure |
|---|---|---|
| 1 | Bearer token present; JWT signature against ThunderID JWKS (cache ≤ 60 s; last-known keys kept if a refresh fails); `alg` allowlist; `iss`; `aud` = this system's resource URL; `exp`, `nbf` (30 s leeway) | HTTP `401` |
| 2 | Tool scope in `scope` | HTTP `403 insufficient_scope` |
| 3 | Arguments valid against the contract input schema | tool error `invalid_argument` |
| | **Passenger tools only:** | |
| 4 | `act` present and `grant_type` = token-exchange | tool error `not_delegated` |
| 5 | `idp` = `kiosk-belt-NN` and `client_id` = `baggage-agent-belt-NN`, same `NN` | tool error `binding_mismatch` |
| 6 | `tag` claim present and = argument `tag` | tool error `tag_mismatch` |
| 7 | Data for that tag only; output with `tag_suffix`, never the full tag | — |

- Checks 1–2 run in HTTP middleware before the MCP layer, for every method, including `initialize` and `tools/list`.
- Staff tools are served because the contract lists them. They need their staff scope, which no belt agent holds.
- A tool error has `isError: true`, `structuredContent` per `tool-error.schema.json`, and only the code in `content`. No internal error text.
- Every handler output is validated against the output schema before it is sent. A mismatch is a bug: the call returns `unavailable` and is logged.

## 4. Fixtures
Fake data, one YAML file per system, in [testing/fixtures/](../../testing/fixtures/README.md). The README tells each bag's story and its scenarios.

- Meridian (`MRD`) data only. Tags look real but are made up. No real people.
- Times are offsets from now (`-40m`, `+13h`, `-1d4h`), resolved at start in airport time (`Europe/…` from config), so the demo is always current. A date is written as the offset of the flight it refers to.
- Keys starting with `_` are for matching only, never returned. Code computes `tag_suffix`.
- Every tag except G (B7, `not_found`) has matching data in all three passenger systems.
- Together the fixtures cover every flight status, belt state, event type, exception type and report status in the contracts.
- `contract-tests/fixtures.test.mjs` builds every tool output from the fixtures and checks it against the contract, the cross-system rules and the scenario data.

## 5. Faults (F3, F4, F5)
Each system can be made to fail on demand.

| Fault | Behaviour |
|---|---|
| `down` | Connection refused |
| `slow` | Delay of n s |
| `error` | `unavailable`, retryable |

- A control endpoint sets faults. It listens on a separate port, bound to the test network only.
- It is off by default; `MOCK_CONTROL=1` enables it.
- The gateway does not route to it.

## 6. Decision log
Each call writes one JSON line:

`system`, `tool`, `client_id`, `grant_type`, `sub`, `idp`, `method`, `decision` (`allow`/`deny`), `reason` (`ok`, `not_delegated`, `binding_mismatch`, `tag_mismatch`, `not_found`, `invalid_argument`, `insufficient_scope`, `invalid_token`), and `trace_id` if present.

- Never logged: the token, the tag, arguments, results (R4). `sub` is the session ID (`s-…`), not a person.
- This log and the gateway's log are the evidence for ID scenarios 1–9.

## 7. Stack
The service ships as one container.

| Part | Choice |
|---|---|
| Language | Python 3.12 |
| MCP | `mcp` 2.4.1 (low-level server, streamable HTTP) |
| HTTP | Starlette (the SDK's ASGI app) on uvicorn; no client certificates needed here |
| JWT | `joserfc` or PyJWT |
| Contract validation | `jsonschema` |
| Logging | `structlog` with the R4 deny-list |

## 8. Testing
Tests cover the contract, each check, the logs and the scenario data.

- **Contract:** `tools/list` per system equals the contract file; every fixture output validates.
- **Checks:** each row of the §3 table, with a minted ThunderID token, direct and through the gateway:

| Case | Expected |
|---|---|
| A2 | `tag_mismatch` |
| A3 | `binding_mismatch` |
| A6 | `401` |
| A16 (direct call) | Same result |
| Agent token on a passenger tool | `403 insufficient_scope`, direct and at the gateway (the scope check runs first) |
| Passenger scope without `act`, test-signed | `not_delegated` |
| B7 | `not_found` |

- **Log grep:** no token, no 10-digit run.
- **Scenario data:** each bag in the fixtures README drives its scenario end to end.

## 9. Open
- The shared API key baseline (A17) is not built; it is a written comparison only.
