# Live checks during the build

Questions only a running system can answer. Run each check when its component is first built. Record the result here and update the linked design or contract.

| # | Check | When | Affects | Result |
|---|---|---|---|---|
| L-1 | Deepgram Nova: how a spoken tag comes out (`numerals`, spacing, split finals) and the confidence on finals | kiosk-backend voice | Masking STT, `voice.min_confidence` (kiosk-backend design §5) | |
| L-2 | WebRTC from the Android emulator to kiosk-backend in Docker on macOS: does it connect directly, or need TURN (coturn)? | first voice call | `ice_servers` config (kiosk-backend design §5) | |
| L-3 | What an interrupted turn records (`interrupted` text vs. what was heard) | barge-in | ADR 0007, V2 | |
| L-4 | AI gateway: the per-tool `client_id` allowlist works, and `log-message` output has no tokens or payload | gateway setup | mcp-gateway design, `delegated-token.md` | |
| L-5 | ThunderID accepts a scan with `nbf` 20 s in the future (source says 30 s leeway) | next ThunderID run | F8 | |
| L-6 | Echo cancellation on the target tablet: the kiosk doesn't interrupt itself | real tablet | ADR 0007, V10 | |
| L-7 | Barcode format on real bag-tag receipts (expected: ITF, 10 digits) | scanner | kiosk-app design §6 | |
| L-8 | The Pipecat Android client and transport versions work with server RTVI 2.5.0 | first voice call | kiosk-app design §11 | |
| L-9 | With the RTVI settings in kiosk-backend design §5, the data channel carries only speaking and readiness messages | first voice call | kiosk-backend design §5 | |
| L-10 | Gemini via `langchain-google-genai` 4.6.1: streamed text and tool calls in one response; parallel calls; thought signatures kept across steps; time to first token with `thinking_level: low` | belt agent first turn | belt-agent design §4, §7 | |
| L-11 | Added latency of one MCP session per call through the gateway (initialize + call); if over 150 ms, pool sessions per token | belt agent tools | belt-agent design §5 | |
| L-12 | Gateway chain: a request refused by `mcp-authz` is still logged with the identity headers; `remove-headers` runs before `mcp-auth` sets them; a forged `x-agent-id` never reaches a log; a `401` leaves an access-log line (status, route, no headers); each log line names the tool and the decision | gateway setup | mcp-gateway design §3 | |
| L-13 | MCP protocol version the Python SDK (`mcp` 2.4.1) negotiates through the gateway; the proxy `specVersion` to set; on that version the log still names the tool and the decision | gateway setup | mcp-gateway design §3 | |
| L-14 | Agents and the kiosk-backend app created by `POST /import` with `private_key_jwt` and inline JWKS get tokens (per the source, file-declared clients may not) | IdP setup job | identity-provider design §6 | |
| L-15 | Import twice reports no changes; normalised export equals `resources.yaml`; an unknown key shows as a diff | IdP setup job | identity-provider design §6 | |
| L-16 | `clientConfig.validityPeriod: 900` for agent and app tokens; the setting for the kiosk app's admin token lifetime; no refresh token issued | IdP setup job | identity-provider design §4 | |
| L-17 | Kiosk app login: public client, PKCE, `com.meridian.kiosk:/oauth2redirect`; `kiosk:enroll` only via group `belt-admins` (flow with `AuthorizationExecutor`) | kiosk app admin screen | IdP design §3, T11 | |
| L-18 | `tokenExchangeEnabled: false` on a connection refuses the next exchange at once | IdP setup job | IdP design §7 | |
| L-19 | At `info`: no token or scan in ThunderID logs; `TOKEN_ISSUED` fields as in source | IdP setup job | identity-provider design §8 | |
| L-20 | Pipecat 1.19.0 user-turn stop strategy and Deepgram endpointing that end a voice turn after `voice.end_of_turn_ms` (1000 ms) of silence; a question with a 600 ms pause stays one turn | first voice call | kiosk-backend design §5 | |
| L-21 | Lock Task allowlist change for admin sign-in: the browser opens, returns via redirect and is blocked again afterwards | first tablet setup | kiosk-app design | |
