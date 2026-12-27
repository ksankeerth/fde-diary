# Frozen decisions

Other code and config depend on these names and boundaries. A change needs a new version **and** a decision record. Never edit in place.

| Area | Frozen | Source |
|---|---|---|
| Scopes | All names in `scopes.yaml` (e.g. `bag-events:read`, `agent:converse`) | `contracts/identity/scopes.yaml` |
| Token claims | `tag`, `method`, `kiosk`, `nonce`, `idp`, `act`, `grant_type`; `typ: kiosk-scan+jwt`, `kiosk-key-proof+jwt` | `contracts/tokens/` |
| Identifiers | `kiosk-belt-NN`, `baggage-agent-belt-NN`, `belt-agent-NN.meridian.local`, `s-…`, `t-…`, `r-…`, `c-…`; belt number without leading zero | `contracts/shared/` |
| Resource servers | The six URLs in `scopes.yaml` | `scopes.yaml` |
| WebSocket | Envelope fields, message `type` names, close codes, subprotocol `meridian.kiosk.v1` | `kiosk-session.asyncapi.yaml` |
| SSE | Event names | `belt-agent.openapi.yaml` |
| Shared enums | Card kinds, reply kinds, scan reasons, error codes, tool error codes | `shared/`, `mcp/tool-error.schema.json` |
| State ownership | Belt agent: conversation and delegated tokens, in memory only. kiosk-backend: session, timers, limits, `jti` store, enrolments (SQLite). No shared database between them. | ADRs 0003–0006 |
| Trust | The IdP is the only token issuer. kiosk-backend's CA is the only device CA. | ADR 0006 |

You may add a value (a new scope, card kind or message type) through review (`review-triggers.md`).
