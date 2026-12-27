# System rules

No component may break these rules. Each has a test. A PR that breaks one is rejected, whatever else it fixes.

| # | Rule | Why | Proven by |
|---|---|---|---|
| R1 | Kiosk private keys (mTLS, scan signing) are non-exportable Android Keystore keys | A copied key makes a fake kiosk | App test: key `isInsideSecureHardware` / not exportable |
| R2 | The full tag exists only in the scan JWT, the delegated tokens' `tag`, and MCP arguments set by code | Tags identify a passenger's bag | Log and payload scans for 10-digit tags (A, C scenarios) |
| R3 | The scan passes from kiosk to IdP byte for byte; nobody re-signs or rebuilds it | The proof must come from the kiosk | KB, BA forward the original string; test compares bytes |
| R4 | Never log tags, scans, tokens, `nonce`, `voice_token`, passenger text, card `data` or request bodies | Logs leak | Log deny-list filter; a test greps logs after every scenario |
| R5 | Delegated tokens live only in the belt agent's memory, per session and bag; drop them at session end | A stored token is a stolen token | BA never persists tokens; restart test (F1) |
| R6 | `role/baggage-agent` holds public scopes only; otherwise the agent refuses to start | Passenger data needs a scan | Startup check; CI on `scopes.yaml` |
| R7 | Only belt agents have the token-exchange grant | Any holder could turn a scan into a passenger token (ADR 0004) | IdP config export check; T6 |
| R8 | Systems verify the token, `tag` and `idp`↔`client_id` themselves | The gateway can be bypassed (ADR 0004) | A2, A3, A16 |
| R9 | Code (the tool registry) decides whether a tool needs a scan, never the LLM | An LLM can be talked out of it | A1 |
| R10 | Code builds cards from tool results; the LLM only chooses which | A public screen must not show LLM-made data | C11; schema validation in KB |
| R11 | The LLM never sees or sets the full tag | Prompt injection can't redirect a lookup (ADR 0005) | A2; tool schema test |
| R12 | Never give staff tools to the LLM | Least privilege | A4; tool list test |
| R13 | One masker in kiosk-backend covers every text path (in, out, partial, final, cards, labels) | One gap leaks on a public screen | C5–C12 |
| R14 | The server enforces and persists scan replay (`jti`), tag limits and the policy cooldown. Rate limits are server-side, in memory (one node always serves a kiosk). | The kiosk can't be trusted to count | A7, A10, A11 |
| R15 | The app clears passenger content on any session end, reset, close or lost connection | Protects it from the next passenger | L1–L6, F6, F7 |
| R16 | Fail closed: with missing or invalid config, refuse to start; defaults deny (`allow_manual: false`, auth required) | Misconfiguration must not open access | Start each service with an empty config |
| R17 | Same belt only: agent N accepts kiosk N's scans and kiosk-backend's token for belt N | A relayed scan must not work (ADR 0004) | A3 |
