# Meridian baggage assistant: architecture overview

A voice and text kiosk at each baggage belt of Meridian (fictional) airport. Passengers ask about flights and belts. After scanning their bag tag, they also ask about that bag. Status: draft, 2026-12-27.

The design is production-grade. How the demo build differs is in [deployment/demo-and-production.md](../deployment/demo-and-production.md).

## 1. Components
Each component, its job and its design doc.

![Components](fig-overview.svg)

| Component | What it is | Job | Design |
|---|---|---|---|
| Kiosk app | Android tablet, Kotlin/Compose, kiosk mode | Show the reply and cards, speak the reply; sign scans with a Keystore key | [kiosk-app](kiosk-app/design.md) |
| kiosk-backend | Python (aiohttp, Pipecat) | Own sessions; mask all text; voice; limits; enrol kiosks (CA, JWKS) | [kiosk-backend](kiosk-backend/design.md) |
| Belt agent ×N | Python, one per belt (`belt-agent-NN`) | Run the LLM loop; decide in code which tools need a scan; exchange scans; hold delegated tokens; build cards | [belt-agent](belt-agent/design.md) |
| ThunderID | Identity provider, 2.0.0-m3 | Issue every token; config generated from `scopes.yaml` | [identity-provider](identity-provider/design.md) |
| MCP gateway | Choreo Labs AI gateway | Per-tool policy: token, scope, agent allowlist, schemas; logs | [mcp-gateway](mcp-gateway/design.md) |
| Systems ×4 | MCP servers: airport-ops (public data) and 3 with passenger data (mocks in the demo) | Verify the token again; check delegation, same belt and tag; return that bag only | [airport-airline-systems](airport-airline-systems/design.md) |
| External | LLM provider, Deepgram (STT/TTS) | See masked text only | |

## 2. Identities
Every caller proves who it is. A delegated token is a token the agent gets on the passenger's behalf.

| Who | Proves it with | Token / check |
|---|---|---|
| Kiosk | mTLS client certificate from kiosk-backend's CA, checked by serial (ADR 0006, 0008) | Revoke: the serial is refused and the kiosk's keys leave its JWKS |
| Passenger | Scan of the bag tag, signed by the kiosk's Keystore key (ADR 0001) | Exchanged for delegated tokens: `sub` = session, `tag`, `idp` = kiosk, `act` = agent, 300 s |
| Belt agent | `private_key_jwt` (ES256) | Agent token: public scopes only, 900 s |
| kiosk-backend → agent | `private_key_jwt` | `agent:converse`, one audience per belt |
| Belt admin | Login in the kiosk app (code + PKCE), group `belt-admins` | `kiosk:enroll`, 900 s |

All scopes, roles and grants are in [scopes.yaml](../contracts/identity/scopes.yaml). The IdP (identity provider) signs with RS256. Kiosks sign scans with ES256.

## 3. A bag question, end to end
Code, not the LLM, decides when a scan is needed and which bag a tool call reads.

![Bag question](fig-journey.svg)

1. The passenger asks, typed or spoken. kiosk-backend masks the text (tag digits → `[TAG]`) and starts a turn on the belt agent.
2. The LLM picks `get_bag_journey`. The registry, which is code, says the tool needs a scan → `scan_required` → the tag input opens.
3. The kiosk signs the scan. kiosk-backend checks the scan and its limits, then forwards the same bytes. The belt agent checks it again (ADR 0003).
4. The agent exchanges the scan three times in parallel, once per passenger system. All three must succeed with the same `tag`, or none is kept.
5. The tool call runs with that bag's token. Code sets `tag`; the LLM never sees it (ADR 0005). The gateway checks the token, scope and agent. The system checks delegation, same belt and tag (ADR 0004).
6. The answer reaches the passenger in two parts:
   - **Card:** a panel of exact facts on the screen, such as the bag's route and last scan. Code builds it from the tool result. The LLM only picks which card to show and can't change what is on it.
   - **Reply:** the words the LLM writes, shown and spoken. The LLM sees the results with only the tag's last digits (`tag_suffix`).

   kiosk-backend masks the reply. The kiosk shows the card and the reply, and speaks the reply only.

## 4. Where each guarantee is enforced
Two independent layers enforce every access rule. Each rule, with its test, is in [system-rules.md](../guardrails/system-rules.md).

| Guarantee | First | Second |
|---|---|---|
| Passenger data needs a scan | Belt agent registry | Gateway: `grant_type` = token exchange; system: `act` present |
| One bag only | Code injects `tag` from the token | System: argument `tag` = token `tag` |
| Same belt only | Agent: scan `iss` = own kiosk | System: `idp` ↔ `client_id`, same `NN` |
| Only belt agents exchange scans | IdP grant | Gateway allowlist per tool |
| Staff tools out of reach | Never given to the LLM | No grant holds staff scopes; gateway refuses |
| A forged or replayed scan fails | kiosk-backend checks, `jti` persisted | Belt agent re-check; IdP signature and `exp` |
| A disabled agent stops | IdP suspend: no new tokens | Gateway allowlist; tokens die in 900 s |
| No tag on screen, in speech, logs or LLM | One masker in kiosk-backend | LLM view has suffix only; log deny-list |
| Tool text can't steer the agent | Prompt treats tool data as data; code builds the view | Code decides access and builds cards |

## 5. Personal data
The full tag travels as little as possible, and nothing about the passenger is stored.

- **Full tag:** only in the scan, the delegated tokens' `tag` and MCP arguments set by code.
- **Stored:** nothing passenger-related. Delegated tokens live in the agent's memory, per session and bag. kiosk-backend persists only `jti`, tag-limit counters and the policy cooldown.
- **Never logged:** tags, scans, tokens, passenger text, card data. Decision logs carry `client_id`, `idp`, session ID, decision and reason.
- **The screen:** cleared on every session end, reset, close or lost connection. Known limit: a passenger who arrives within 35 s of the last one continues that session ([known limits](known-limits.md) 3).

## 6. Failure posture
The system fails closed: a service with missing config or a broken check refuses to start. At run time the passenger gets a partial answer or a clear error, never another passenger's data.

| Failure | Passenger sees |
|---|---|
| One system down or slow (5 s) | Partial answer that says what's missing |
| Gateway down | "System unavailable, try again" |
| IdP down | Public answers while the agent's token lasts; scans fail as "unavailable" (not counted) |
| Belt agent down | "Agent unavailable"; turn ends; idle timers end the session |
| LLM slow or down | "Agent unavailable" after the 30 s turn budget |
| Speech service down | Text keeps working |

## 7. Where to find what

| Need | File |
|---|---|
| Every interface | [contracts/](../contracts/README.md) |
| Why it is this way | [decisions/](decisions/) ADR 0001–0008 |
| Rules no component may break | [guardrails/system-rules.md](../guardrails/system-rules.md); per component: [guardrails/components/](../guardrails/components/) |
| Scenarios and tests | [testing/scenarios.md](../testing/scenarios.md), [testing/live-checks.md](../testing/live-checks.md) |
| Known limits | [known-limits.md](known-limits.md) |
| Demo and production | [deployment/demo-and-production.md](../deployment/demo-and-production.md) |
