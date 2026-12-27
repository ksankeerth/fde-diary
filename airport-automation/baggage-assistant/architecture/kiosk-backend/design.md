# kiosk-backend: architecture

The Python service between the kiosks and their belt agents. Status: draft, 2026-12-26.

- **Sources of truth:** [kiosk-session.asyncapi.yaml](../../contracts/websocket/kiosk-session.asyncapi.yaml), [kiosk-backend.openapi.yaml](../../contracts/http/kiosk-backend.openapi.yaml), [belt-agent.openapi.yaml](../../contracts/http/belt-agent.openapi.yaml), [scan-assertion.schema.json](../../contracts/tokens/scan-assertion.schema.json). Where this file and a contract differ, the contract wins.
- **Rules:** [guardrails/components/kiosk-backend.md](../../guardrails/components/kiosk-backend.md), [languages/python.md](../../guardrails/languages/python.md).

## 1. Role
kiosk-backend owns the passenger session and everything the passenger sends or sees.

- **Does:** own every passenger session; mask all text both ways; run the voice pipeline; call the belt agent and map its stream; check scans and enforce limits; enrol kiosks (internal CA, JWKS).
- **Doesn't:** decide answers (the belt agent does), hold delegated tokens, call MCP systems, or store passenger content.

## 2. Components
The main parts of the service and what each one does.

![Components](fig-components.svg)

| Component | Job |
|---|---|
| `:9443` listener | aiohttp app, mutual TLS. Passenger WebSocket, `/status`. Reads the certificate from `peercert`; CN = `kioskId`, serial = current (ADR 0006, 0008). |
| `:8443` listener | Second aiohttp app, normal TLS. Public (config, JWKS, health), admin (enrolment, `kiosk:enroll`), voice (offer, ICE; `voice_token`). |
| `KioskConnection` | One per WebSocket. Schema validation (`extra="forbid"`), rate limits (counters per kiosk ID), `ping`/`pong`, 60 s silence → `4003`. One send queue, so messages leave in order. |
| `Session` | One per kiosk (§3). Turns, idle timers, open scan request, tag limit, SSE → WebSocket mapping. |
| `Masker` | One module for every text path, in and out (AsyncAPI "Masking"). Pure function plus a small buffer per stream. |
| `AgentClient` | One per session. `httpx` calls to `belt-agent-NN`, SSE reader with `Last-Event-ID`, agent access token per belt audience. |
| `ScanVerifier` | `checks.kiosk-backend` (ADR 0003), `jti` store, tag limits. |
| Voice gateway | Voice tokens and one Pipecat pipeline per voice connection (§5). |
| Enrolment, CA, JWKS | Kiosks, certificates, signing keys, proof nonces; JWKS with `max-age=60`, honouring `usable_from` and `retiring`. |
| `Store` | SQLite (§7). |

**Process model:** one asyncio process. Both listeners run in it as separate aiohttp apps, so a route of one port is never served on the other. Tasks form a tree, cancelled from the top:

- Connection → its session → SSE reader, timers, voice pipeline. Closing a connection cancels everything under it.
- Per turn: one task. A new turn or `agent.stop` cancels it (`CancelledError` handled).

## 3. Session
A session is one passenger's conversation at one kiosk.

![Session and idle](fig-session.svg)

- **One session per kiosk,** in memory. It starts on the first `user.message` or `voice.start`:
  1. `session_id` = `s-` + 16 random characters.
  2. `POST /v1/sessions` to the belt agent.
  3. Its event stream opens before the first turn.
- **Auth level:** `anonymous` → `tag_verified` after the first `scan.accepted`. Up to 3 verified bags, named by `tag_suffix`. Never carried over.
- **Turns:** one at a time. A new turn cancels the running one. A turn is a typed message or a counted final (the passenger's whole voice turn, §5). kiosk-backend's own lines (`greeting`, `idle_prompt`, `goodbye`) use `t-kb-<n>`.
- **Idle:**
  - The 20 s timer runs only in "Waiting". Turns, speech and open scans pause it. It restarts at 20 s when all of them end.
  - An expired scan triggers `idle_prompt` once the turn that handles the expiry ends.
  - 15 s later comes `goodbye`, then `session.ended { idle }` once the goodbye has been spoken (≤ 5 s).
  - Input during the goodbye is dropped; the session ends anyway.
- **Policy end:** `session.ended { policy }` is sent once the third refusal has been spoken (≤ 5 s; text: 5 s), like the goodbye.
- **Activity:** typed message, counted final, `scan.result`, `scan.cancel`, `voice.start`, `agent.stop`. Not activity: partials, uncounted finals, `ping`.

Every end path (`session.end`, idle, policy, replaced, revoked, error, connection closed) runs these steps in order:

1. Send `scan.withdrawn` if a scan is open (and `cancelScan` to the agent).
2. Stop voice. Call `DELETE /v1/sessions/{id}` on the agent. This is best effort: the agent also drops the session 30 s after its stream closes.
3. Drop all session memory.
4. Send `session.ended { reason }` and close, if still connected.

## 4. Turns and the belt agent
Each turn goes to the belt agent, and its event stream comes back to the kiosk.

![Turns and recovery](fig-turns.svg)

- **Agent token:** client credentials with `private_key_jwt`, `client_id` `kiosk-backend`, scope `agent:converse`, one audience per belt (`https://belt-agent-NN.meridian.local`). Cached until 30 s before expiry.
- **Mapping:** each SSE event becomes one WebSocket message, per the AsyncAPI table. Text events are masked, and digit runs are buffered across deltas. Cards are validated and dropped if they don't match.
- **Speech:** while voice is on, masked `delta` text also goes to the voice pipeline (§5). `agent.message.spoken` = voice was on for that turn.
- **Stream drop:** reconnect with `Last-Event-ID`. The agent replays from its 2-minute buffer, and events with an `id` already seen are dropped. Re-creating the agent session resets the seen-ID set and `Last-Event-ID`, because IDs start at 1 again.
- **Agent restart:** shows as `404 session_not_found` from any belt-agent call, not only the stream. kiosk-backend then:
  1. sends `scan.withdrawn` if a scan is open;
  2. sends `session.reset`;
  3. re-creates the same `session_id`;
  4. reopens the stream;
  5. resends the unanswered question.
- **Scans:** `scan.result` → `ScanVerifier` → `POST /scans` (assertion unchanged). kiosk-backend owns the 120 s expiry and calls `cancelScan { expired }`. A failed local check keeps the request open for a retry; `limit_reached` cancels it.

## 5. Voice gateway
Pipecat moves audio; the session owns the conversation.

### Pipeline
![Voice pipeline](fig-voice.svg)

No LLM runs inside Pipecat. `AgentBridge`, a custom processor, is the only link between the pipeline and the session, in both directions.

- **Input:** WebRTC in → `RNNoiseFilter` → VAD + turn strategy → Deepgram STT (Nova, interim results) → **Masking STT** (a custom STT subclass) → `AgentBridge`.
- **End of the user's turn:** the Pipecat user-turn stop strategy ends it after `voice.end_of_turn_ms` (1000 ms) of silence. The exact strategy class and Deepgram endpointing settings are open (L-20). All Deepgram finals until then are one turn: sent as partials, then one `final: true` with the joined text.
- **Masking STT** runs before any frame leaves the STT step:
  - Normalises spoken digits and separators, including commas, fillers and trailing punctuation. `oh` becomes 0 only next to another digit or digit word.
  - Shows partials, and Deepgram finals inside a turn, with digit runs of 3+ as `•••`.
  - Masks the joined turn text as one. A turn ending in digits is held up to 1.5 s and joined with the next, repeated while it still ends in digits (≤ 3 turns).
  - Passes on the text and Deepgram's confidence.
- **Counted-final rule:** the session applies it to the whole voice turn from `AgentBridge`.
  - A turn counts with 1+ word at confidence ≥ `voice.min_confidence` (0.6, lowest segment).
  - It needs 2+ words while speech plays, a turn runs, or a scan is open.
  - Others are dropped: not activity, no turn, no scan withdrawn.
- **Output:** masked deltas → `AgentBridge` → sentence aggregator → Deepgram TTS (Aura-2) → output transport → WebRTC out. Cards and personal details are never spoken.
- **Barge-in** (ADR 0007): `MinWordsUserTurnStartStrategy` (2 words while speaking) → `InterruptionFrame` → queued audio dropped. If the turn is still running, `AgentBridge` asks the session to cancel it (`cancelTurn`).
- **Speaking state:** bot started / stopped speaking frames go to the session (idle pause, Stop button, goodbye timing).
- **RTVI locked down:** `PipelineTask` adds RTVI by default (1.19.0). Its defaults send user transcripts (interim and final), the bot's text and metrics over the data channel, unmasked. So the pipeline passes `rtvi_observer_params=RTVIObserverParams(...)` with these settings. The app gets all text only on the WebSocket. Live check L-9.
  - `False`: `user_transcription_enabled`, `user_input_enabled`, `user_llm_enabled`, `bot_output_enabled`, `bot_llm_enabled`, `bot_tts_enabled`, `metrics_enabled`
  - Kept, as indicators: `bot_speaking_enabled`, `user_speaking_enabled`
- **No data-channel turns:** nothing from the app's data channel becomes a turn. RTVI's `send-text` turns client text into LLM frames, but `AgentBridge` accepts only transcription frames from Masking STT and drops everything else.
- **Greeting:** spoken when a voice connection first comes up in a session.

### Connection
![Voice connection](fig-voice-lifecycle.svg)

- **Token:** `voice.start` (≤ 3 per minute) creates a token of 32 random bytes. It is kept as a SHA-256 hash in memory, bound to kiosk + session, with ~60 s to be used.
- **Offer:** `POST …/voice/offer` with `Authorization: Bearer <voice_token>` reaches the session's own `SmallWebRTCRequestHandler` (single-connection mode), which creates the pipeline. The token is then bound to that `pc_id` and accepted only for its ICE `PATCH` and restart calls. The handler raises FastAPI's `HTTPException`, which kiosk-backend converts (ADR 0008).
- **Offer errors:**
  - A second offer for the same session or a reused voice token → `409` (Pipecat's own `400` converted).
  - An expired token, or one for another session or kiosk → `401`.
  - ICE `PATCH` and `restart_pc` on the bound `pc_id` are not reuse.
- **Replace:** `voice.start` while voice is on closes the old peer connection and replaces it.
- **End:** on `voice.stop`, session end, WebRTC closed or a Deepgram failure (`voice.stopped` / `error { voice_unavailable }`). The pipeline is cancelled and the token deleted. Text continues.
- **ICE:** `ice_servers` from config (STUN; TURN for networks without a direct path, e.g. emulator → Docker on macOS).
- **Audio:** goes to Deepgram only; never stored.

## 6. Limits

| Limit | Where |
|---|---|
| Turns ≤ 5 / 10 s; `voice.start` ≤ 3 / min | Per kiosk ID, not per connection, so a reconnect doesn't reset them; memory (one kiosk is always on one node) |
| 5 bad messages → `4003` | `KioskConnection`, memory |
| 3 refusals → `session.ended { policy }` after the third is spoken (§3); 30 s cooldown per kiosk | `Session`; cooldown in the store |
| Tags: session 3 distinct + 3 failed; kiosk/hour 20 failed + 60 distinct | `ScanVerifier`, store |
| Scan `jti` single use | `ScanVerifier`, store |

## 7. Persistence
Only what must hold across restarts is stored. Passenger state stays in memory.

![Persistence](fig-persistence.svg)

| Where | What | Why |
|---|---|---|
| Store (SQLite, WAL) | kiosks, enrolments; certificates (serial, state, `not_after`); signing keys (`kid`, public JWK, state, `usable_from`, retiring until); scan `jti` until `exp` + 30 s; tag-limit counters; policy cooldown | Must hold across restarts (ADR 0006) |
| Files, read at start | internal CA private key, TLS server keys, `private_key_jwt` key, config | Secrets; refuse to start if missing |
| Memory only | last measured clock skew per kiosk (returned in `/status`), sessions, turns, timers, open scan + nonce, voice tokens, pipelines, `Last-Event-ID`, agent tokens, rate-limit windows, key-proof nonces | Passenger state must not outlive the session |
| Never stored | text, transcripts, assertions, audio | Never persisted or logged |

- A periodic task deletes expired rows (`jti`, counters older than an hour).
- Signing key retire: `409 last_signing_key` if it's the last key in state `active`. A `retiring` key doesn't count.
- **kiosk-backend restart:** connections close `1001` and apps reconnect. All sessions are gone, so the passenger starts again. Belt agents drop orphaned sessions after 30 s. `jti` and limits still apply from the store.

## 8. Production
The demo is one instance with SQLite, and aiohttp terminates mutual TLS itself. Production runs several instances behind Envoy or a service mesh gateway, which also gives metrics and traces (ADR 0008).

- Envoy terminates mutual TLS, forwards the verified certificate in `x-forwarded-client-cert`, and routes by `kioskId` (in both the WebSocket and voice offer paths). A kiosk's session, voice pipeline and rate limits stay on one instance.
- Affinity, not shared session state: WebRTC and Pipecat pipelines live in one process and can't move.
- The store moves to Postgres; `jti` gets a unique constraint.
- If an instance is lost, its kiosks reconnect, as after a restart.

## 9. Failure handling

| Event | kiosk-backend |
|---|---|
| Belt agent unreachable / `5xx` | `error { agent_unavailable }`; session stays |
| SSE drop | Reconnect with `Last-Event-ID` (backoff, within 30 s) |
| Turn watchdog: no reconnect within 30 s, or no turn event for 45 s outside a scan wait | `error { agent_unavailable }` closes the turn; idle timers resume, so the idle prompt and goodbye end the session and clear the screen |
| Agent restart (`404` from any belt-agent call) | `session.reset` (§4) |
| ThunderID unreachable for the agent token | `error { agent_unavailable }` |
| `postScan` `401`, `5xx` or timeout | `scan.rejected { unavailable }` (not counted), request closed, `cancelScan`, alert |
| Deepgram unreachable | `error { voice_unavailable }`; text works |
| Kiosk certificate under 14 days left (same threshold as `CERT_EXPIRING`) | Log + alert, checked by the periodic task |
| Slow kiosk (send queue full) | Drop the connection; the app reconnects |
| kiosk-backend restart | §7 |

## 10. Stack
- Python 3.12, asyncio
- aiohttp (both listeners; ADR 0008)
- Pydantic (models generated from the contracts)
- `httpx`
- `pipecat-ai` 1.19.0 (SmallWebRTC transport, Deepgram STT/TTS, `RNNoiseFilter`)
- `joserfc` or PyJWT, with the algorithm set per issuer: IdP tokens `RS256`, kiosk scans and key proofs `ES256`
- `cryptography` (CA, CSR)
- SQLite
- `structlog` with the log deny-list (system rule R4). Pipecat logs with `loguru`; these are routed into `structlog` through the same deny-list, level INFO+.
- Versions pinned with `uv.lock`

## 11. Testing
- **Unit:** masker (every pattern, split digits across deltas and finals, tags spoken with commas, fillers and pauses over 1.5 s, the vectors below), counted-final rule, idle state machine with a fake clock, SSE → WebSocket mapping, end-path order.
- **Masker vectors:**

| Input | Output |
|---|---|
| `+44 20 7946 0958` | `[PHONE]` |
| `555 0142` | `[PHONE]` |
| `AB1234567` | `[ID]` |
| `X12A34567` | `[ID]` |
| `4111 1111 1111 1111` (Luhn) | `[ID]` |
| `4111 1111 1111 1112` | `[NUMBER]` |
| `john at example dot com` | `[EMAIL]` |
| `EK650`, report reference `DXBEK12345` | unchanged |
| outbound `AB1234567` | removed |
| outbound `+44 20 7946 0100` (in `masking.public_numbers`) | unchanged |
| outbound `+44 20 7946 0999` (not in the list) | removed |

- **Logs:** pipeline tests grep all logs, `loguru` lines included, for digit runs.
- **Contract:** every message sent validates against the AsyncAPI schemas; every belt-agent call against its OpenAPI.
- **Pipeline:** recorded audio (hall noise, a read-out tag) through the pipeline with a fake Deepgram: no unmasked frame after the STT step; no RTVI transcript on the data channel.
- **Recovery:** kill the SSE stream, restart the agent, restart kiosk-backend.
- **Scenarios:** A7, A9–A11, A13–A15, C4–C12, L1–L6, F1–F8, K1–K8, V1–V11 ([scenarios.md](../../testing/scenarios.md)).

## 12. Open
Live checks during the build ([live-checks.md](../../testing/live-checks.md)):

- L-1: Deepgram digits, confidence
- L-2: TURN
- L-9: RTVI data channel
