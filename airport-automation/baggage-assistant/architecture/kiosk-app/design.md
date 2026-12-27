# Kiosk app: architecture

The Android tablet app at each baggage belt, built with Kotlin and Jetpack Compose. Status: draft, 2026-12-26.

- **Sources of truth:** [kiosk-session.asyncapi.yaml](../../contracts/websocket/kiosk-session.asyncapi.yaml), [kiosk-backend.openapi.yaml](../../contracts/http/kiosk-backend.openapi.yaml), [scan-assertion.schema.json](../../contracts/tokens/scan-assertion.schema.json). Where this file and a contract differ, the contract wins.
- **Rules:** [guardrails/components/kiosk-app.md](../../guardrails/components/kiosk-app.md), [languages/kotlin.md](../../guardrails/languages/kotlin.md).

## 1. Role
The app shows what kiosk-backend sends, then forgets it.

- **Does:** show the conversation (text and voice), draw cards, open the tag input on request, sign scans, enrol itself, stay locked in kiosk mode.
- **Doesn't:** mask, decide, count limits, time sessions, or call the agent or any system. kiosk-backend does all of that. The app trusts none of its own counts or timers.
- **Its one security job:** sign scans with a key that never leaves the Keystore.

## 2. Layers
Each layer has one rule that keeps logic out of the wrong place.

![Layers](fig-layers.svg)

| Layer | Contents | Rule |
|---|---|---|
| Screens | Welcome, Conversation (+ cards, Stop), Tag input, Admin, Out of service | Observe state only. No I/O. |
| State | `SessionState` (memory), `SetupState` (persisted) | `StateFlow`; written only by controllers |
| Controllers | Session, Scan, Voice, Enrolment, StatusMonitor | One job, one adapter each; no Android UI types |
| Adapters | WebSocket client, Scanner, Pipecat client, AppAuth, REST client | Wrap a library; no business rules |
| Device | Keystore, mic/speaker, Lock Task mode | Platform |

- **Screen = f(state).** The top-level screen is computed from `SetupState` and the connection state (§4, §5). There is no back stack and no navigation library.
- **Maps** (`directions` card `map_ref`): bundled images, one per `get_airport_info` topic: `map-baggage-office`, `map-lost-property`, `map-oversized-baggage`, `map-customs`, `map-transport`, `map-airline-desk`. With an unknown ID, the card shows without a map.
- **Dependencies:** manual constructor injection from one `AppGraph`. No DI framework: the app is small and has fewer moving parts without one.
- **Packages:** `ui`, `state`, `session`, `scan`, `voice`, `enrol`, `status`, `net`, `keys`, `contract` (generated models). One Gradle module. An architecture test (e.g. Konsist) fails the build if `ui` imports `net` or `keys`.

## 3. State
Passenger data stays in memory. Only setup data is persisted.

| | `SessionState` | `SetupState` |
|---|---|---|
| Holds | transcript, cards, open `scan.request`, Stop visibility, voice status | backend URL, belt, kiosk ID, setup step, device certificate, signing `kid`s + `usable_from`, key aliases |
| Stored | memory only | DataStore (no passenger data, no private keys) |
| Cleared | on `session.ended`, `session.reset`, any close, lost connection, `pong` timeout; WebRTC voice and mic closed too | URL or belt change, revoke or replace (wipes both keys and `kid`s) |
| Lifetime | one coroutine scope per session, cancelled at its end | app install |

- The admin's access token is held in memory, only while the admin screen is open. So `ADMIN_SIGNED_IN` is not persisted: after a restart the admin signs in again.
- Never in any store or log: tags, scans, transcripts, nonces, voice tokens, card data.

## 4. Setup states
A kiosk completes setup before it serves passengers.

![Setup states](fig-setup.svg)

- `NO_BACKEND → BACKEND_SET → ADMIN_SIGNED_IN → BELT_ASSIGNED → KEYS_REGISTERED → READY`. Each step except `ADMIN_SIGNED_IN` is persisted, and a restart resumes at the first unfinished one.
- `READY` requires a device certificate and a signing key past `usable_from`.
- `OUT_OF_SERVICE`: `REVOKED` status, close `4001` or `4004`, or an expired certificate (the app checks `not_after` itself). Only an admin clears it, by replacing the kiosk.

## 5. Connection and session
From `READY`, the app holds one WebSocket to kiosk-backend.

![Connection and session](fig-runtime.svg)

- **WebSocket:** `wss://…:9443/v1/kiosks/{kioskId}/session`, mutual TLS, subprotocol `meridian.kiosk.v1`.
- **Status:** `GET /status` (mTLS) at start, on every reconnect, every 24 h and when the admin screen opens.
- **Session:** starts with the first `user.message` or `voice.start`. The `session_id` from `session.started` goes on every later message.

Close codes come from the AsyncAPI table:

| Code | App |
|---|---|
| `1000` | Welcome; reconnect at once |
| `1001`, `4003`, lost, no `pong` in 10 s | Clear screen; "Reconnecting…"; backoff 1, 2, 4 … 60 s |
| `4001`, `4004` | Out of service; don't reconnect |
| `4002` | If it is the app's own superseded socket (e.g. after certificate rotation), ignore. Else "Out of service"; retry after 60 s, no admin needed |

- Keep-alive: `ping` every 20 s. Unknown message types and fields are ignored.
- Typed text shows as a pending bubble. `user.message.accepted` replaces it with the masked `text_shown`. An `error` with its `reply_to` removes it.
- The Stop button is visible while a turn runs or speech plays. It sends `agent.stop { turn_id }`.

## 6. Bag question and scan signing
The app signs each scan in the Keystore and never keeps the raw tag.

![Bag question](fig-scan.svg)

- **Tag input:** exists only while a `scan.request` is open. The scanner is always there; typed entry only if `allow_manual` (demo build). It counts down from `expires_in_s`.
- **Closing:** on `scan.accepted`, `scan.rejected { expired | limit_reached }`, `scan.withdrawn`, or the passenger cancelling (`scan.cancel`). On `scan.rejected { invalid }` it stays open for a retry of the same request.
- **Production (scan only):** the tag input shows a fixed line, "Can't scan? Please go to the baggage services desk."
- **Scanner:** CameraX + ML Kit barcode scanning. The format to read from real receipts is to be verified (bag tags are expected to be ITF, 10 digits).

`ScanController`:

1. Checks the tag against `^[012][0-9]{9}$`. If it fails, the app asks again and sends nothing.
2. Builds the assertion and signs it in the Keystore (ES256).
3. Hands back the compact JWS and drops the raw tag.

| Part | Value |
|---|---|
| Header | `alg: ES256`, `typ: kiosk-scan+jwt`, `kid` (RFC 7638 thumbprint of the active key) |
| `iss`, `kiosk` | kiosk ID (`kiosk-belt-NN`) |
| `aud` | `issuer` from `/v1/kiosk-config` |
| `sub` | `session_id` |
| `tag`, `method` | the tag; `scan` or `manual` |
| `nonce` | from the `scan.request` |
| `iat` = `nbf`, `exp` | now; `exp` = `iat` + 60 s (schema allows ≤ 120) |
| `jti` | random UUID |

- **Signing key:** the newest key whose `usable_from` has passed; never a `retiring` one.
- **Time:** `usable_from` is compared with server time, not the tablet clock. The offset comes from the last WebSocket `ts`, or the `Date` header of the last `/status` or enrolment response. Scan claims still use the tablet clock.

## 7. Voice
WebRTC carries audio only. Everything else stays on the WebSocket, so voice and text turns share one path.

![Voice](fig-voice.svg)

- **Start:** `voice.start` → `voice.ready { offer_url, voice_token, ice_servers, expires_in_s }` → the Pipecat Android client (SmallWebRTC) connects to `offer_url` on the normal-TLS port. The app never builds the URL.
- **WebSocket:** carries transcripts (masked), answers and Stop.
- **Echo cancellation:** on (WebRTC); verify on the real tablet (ADR 0007).
- **Stop:** `voice.stop` / `voice.stopped` ends the connection and its token. A new `voice.start` gets a new one.
- **Screen clear:** every path that clears the screen (`session.ended`, `session.reset`, any close, lost connection) also closes the WebRTC connection and the mic.
- **Mic lost:** if mic permission is lost or revoked, or the audio device is gone, the app sends `voice.stop`. Voice turns off and text continues (V8).

## 8. First run and rotation
An admin enrols the kiosk once and rotates keys by hand.

![First run](fig-enrol.svg)

- **Enrolment calls:** normal TLS + the admin's token (`kiosk:enroll`), because no device certificate exists yet.
- **Keys:** EC P-256, non-exportable, StrongBox if present (the emulator's Keystore is software only).
  - mTLS key: CSR → device certificate.
  - Signing key: JWK + signed nonce → `kid`, `usable_from` (+120 s).
- **Rotation** (admin screen, manual):
  - Signing key: register the new key → keep signing with the old one until `usable_from` → switch → retire the old one.
  - mTLS: new key + CSR → new certificate → connect with it. This replaces the old connection (`4002`).
- **Cleanup:** at each admin sign-in the app retires any extra signing key past `usable_from`, keeping only the newest active. This finishes a rotation that was interrupted within 120 s.
- **Revoke or replace:** the app wipes its keys and `kid`s.
- **CA trust:** in production the airport CA is built into the app. The demo build bundles kiosk-backend's demo CA certificate and checks the backend URL's certificate against it.

## 9. Device lockdown
Passengers can't leave the app; only an admin can.

- Lock Task mode as device owner (demo: provisioned with `adb shell dpm set-device-owner`).
- A hidden gesture plus ThunderID login is the only way to the admin screen and out of kiosk mode.
- **Admin sign-in** uses Custom Tabs via AppAuth, not a WebView (RFC 8252). The app, as device owner, adds the browser package to the Lock Task allowlist only for the sign-in. It removes the package right after the redirect, or on cancel or timeout (2 min). Live check L-21.
- The app is the persistent home activity (device owner). It starts on boot and re-enters Lock Task.
- `android:allowBackup="false"` and `FLAG_SECURE` on passenger screens. Release builds strip logging and HTTP body logs.
- Trust only kiosk-backend's CA for both ports.

## 10. Failure handling

| Event | App |
|---|---|
| WebSocket lost / `1001` / `4003` | Clear, "Reconnecting…", backoff |
| `4001`, `4004`, `REVOKED`, certificate expired | Out of service |
| `CERT_EXPIRING`, `CLOCK_SKEW` warning | Shown on the admin screen; passengers unaffected |
| `error { agent_unavailable \| system_unavailable }` | Message in the conversation; session stays |
| `error { voice_unavailable }`, WebRTC fails | Voice off; text continues |
| Camera unavailable | Production: direct to the desk. Demo: typed entry if `allow_manual` |
| App killed / tablet reboot | Fresh start at the welcome screen; nothing to restore (L5) |

## 11. Stack
- Kotlin, Jetpack Compose, coroutines + `StateFlow`
- OkHttp (WebSocket + REST, Keystore `KeyManager`)
- `kotlinx.serialization` (models generated from the contracts, `ignoreUnknownKeys`)
- AppAuth-Android (code + PKCE)
- CameraX + ML Kit
- Pipecat Android `ai.pipecat:client` + `small-webrtc-transport` (pin the newest released pair at build time; check RTVI compatibility)
- DataStore

## 12. Testing
- **Unit:** each controller against fake adapters: envelope order, clearing on every end path, tag format, assertion claims and header, key choice around `usable_from`.
- **Contract:** the generated models parse every example in the contracts; unknown fields and types are ignored.
- **Instrumented:** private keys are not exportable; nothing is written to disk during a session; Lock Task blocks other apps.
- **Scenarios:** B1, B6, B10, B12, L1–L6, F6–F8, K1–K3, V8–V10 ([scenarios.md](../../testing/scenarios.md)).

## 13. Open
Live checks during the build ([live-checks.md](../../testing/live-checks.md)):

- L-6: echo cancellation
- L-7: barcode format
- L-8: Pipecat Android versions
- L-21: Lock Task allowlist for admin sign-in
