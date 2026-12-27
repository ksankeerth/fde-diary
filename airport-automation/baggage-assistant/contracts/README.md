# Contracts

This folder defines every interface between components. Code follows these files, not the other way round. If code needs something a contract doesn't allow, change the contract first. That change triggers a review.

## Map

The diagram shows which contract covers each connection.

```mermaid
flowchart LR
  App[Kiosk app] -- "kiosk-session.asyncapi.yaml (WSS, mTLS)" --> KB[kiosk-backend]
  App -- "kiosk-backend.openapi.yaml (admin, voice, JWKS)" --> KB
  App -. "scan-assertion.schema.json (signed scan)" .-> IdP[Identity provider]
  KB -- "belt-agent.openapi.yaml (HTTP + SSE)" --> BA[Belt agent]
  BA -- "token exchange (delegated-token.md)" --> IdP
  BA -- "mcp/tools/*.json (MCP)" --> GW[MCP gateway] --> SYS[Systems]
```

| File | Interface | Owner |
|---|---|---|
| `http/kiosk-backend.openapi.yaml` | Kiosk app → kiosk-backend: config, enrolment, keys, JWKS, status, voice signalling | kiosk-backend |
| `http/belt-agent.openapi.yaml` | kiosk-backend → belt agent: sessions, turns, scans, SSE events | belt agent |
| `websocket/kiosk-session.asyncapi.yaml` | Kiosk app ↔ kiosk-backend: the live session | kiosk-backend |
| `shared/conversation.schema.yaml` | IDs, cards, reply kinds, scan reasons (used by both above) | kiosk-backend + belt agent |
| `tokens/scan-assertion.schema.json` | The kiosk's signed scan (JWT) | kiosk app |
| `tokens/delegated-token.md` | Tokens the systems receive, and their checks | identity |
| `identity/scopes.yaml` | All scopes, roles, mappings, clients, invariants | identity |
| `mcp/tools/*.tools.json` | MCP tools per system: input, output, scope, class | each system |
| `mcp/tool-error.schema.json` | System denials as MCP tool errors | systems |

## Rules

These rules apply to every contract.

1. **Additive only.** Add optional fields, enum values or messages. Never rename, remove or tighten. A breaking change needs a new version (`/v2`, `meridian.kiosk.v2`) and a decision record.
2. **Closed schemas.** Set `additionalProperties: false` wherever data reaches a screen, a log or another system.
3. **Fail closed.** Every HTTP operation requires auth unless marked `security: []`.
4. **Strict senders, tolerant app.** The kiosk app tolerates unknown fields and message types.
5. **No secrets or personal data in examples.** Tags use the real format (`0176123456`) and are clearly fake.
6. **One source per fact.** Scopes live only in `scopes.yaml` and shared shapes only in `shared/`. Reference them with `$ref`; never copy.
7. **Owner review.** Any change to a file here needs the contract owner's review (CODEOWNERS).

## MCP tools (`_meta["local.meridian/access"]`)

Each tool declares its access rules in this block.

- `scope`, `class`: match `identity/scopes.yaml`.
- `class: staff`: never given to the LLM. It is not in the agent's tool list.
- `class: public`: called with the agent's own token.
- `class: passenger`: called with the delegated token for that bag (a token the agent gets on the passenger's behalf).
- `injected: [tag]`: removed from the schema the LLM sees. Code sets it on every call and overwrites any value. The source is the `tag` claim in the verified bag's delegated token.
- `llm_selector: bag`: the LLM sees an optional `bag` argument instead. It takes a verified `tag_suffix` or `new`. Rules: `belt-agent.openapi.yaml` "Verified bags".
- Tool results given to the LLM carry `tag_suffix` only, never the full tag.
- Served `tools/list` schemas are bundled: all `$ref`s are inlined.

## Generated code

Client and server types come from the contracts.

| Component | Language | From |
|---|---|---|
| Kiosk app | Kotlin | OpenAPI (client), AsyncAPI messages (data classes) |
| kiosk-backend, belt agent, systems | Python | OpenAPI (server models), JSON Schemas (Pydantic) |

Never edit generated code by hand. The contract tests check the rules the schemas can't express (`if/then`, `$comment`).

## Checks (CI)

CI validates the contracts with these checks.

| Check | Tool |
|---|---|
| OpenAPI lint | `npx @redocly/cli lint http/*.yaml` |
| AsyncAPI validate | `npx @asyncapi/cli validate websocket/kiosk-session.asyncapi.yaml` |
| Examples match schemas; negative cases rejected | ajv contract tests |
| `scopes.yaml` invariants; tools ↔ scopes | ajv contract tests |

Contract tests: [testing/contract-tests/](../testing/contract-tests/) (`run.sh`).
