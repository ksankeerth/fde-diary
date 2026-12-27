# 0002. One envelope; strict server, tolerant app; no loosening by stealth

Accepted, 2026-12-26. Contracts: [kiosk-session.asyncapi.yaml](../../contracts/websocket/kiosk-session.asyncapi.yaml), [README](../../contracts/README.md).

**Context:** the kiosk is a public device. Anything kiosk-backend accepts is attack surface.

## Decision
- Every WebSocket message is one JSON envelope with a closed schema: `v`, `type`, `id`, `session_id`, `turn_id`, `reply_to`, `ts`, `payload`.
- kiosk-backend rejects anything not in the schema with `bad_message`. After 5 rejections it closes the connection with `4003`.
- The app ignores unknown types and fields.
- Contracts change by addition only. Tightening or loosening a rule in place is a breaking change and needs a new version and a decision record.
- **Why:** free text and open fields add attack surface, and each one can hide a hole. Strict inbound and tolerant outbound lets the server evolve without breaking deployed kiosks.
- **Rejected:** a tolerant server (accepts junk from a public device); a strict app (every new optional field breaks old kiosks); free-form payloads.

## Consequences
- A new capability is a new optional field or message type, and it is reviewed.
- Contract tests reject unknown fields for every inbound message.
