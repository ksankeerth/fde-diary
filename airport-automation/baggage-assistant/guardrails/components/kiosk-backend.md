# kiosk-backend (Python)

Rules for building kiosk-backend.

**Must**
- Validate every WebSocket message against its schema; reject unknown fields (ADR 0002).
- Check every scan fully before forwarding it (`checks.kiosk-backend`, ADR 0003).
- Persist the `jti` store and the tag-limit counters.
- Mask every text path with one masker (R13).
- Buffer digit runs; hold finals that end in digits.
- Map belt-agent SSE to WebSocket exactly as the table in the AsyncAPI file says.
- End every turn with `agent.message` or `error`.
- Own the idle timers (20 s / 35 s), barge-in layers (ADR 0007), rate limits and voice token lifecycle.
- Own the scan expiry (120 s) and both tag-limit levels: per session, and per kiosk per hour (failed and distinct verified).
- Count only finals that pass the counted-final rule.
- Authorise runtime calls by certificate serial (ADR 0006).
- Serve JWKS with `max-age=60`, respecting `usable_from` and `retiring`.
- Call each belt agent with its own audience.
- Open the SSE stream before the first turn.

**Must not**
- Change or re-sign a scan.
- Hold delegated tokens or call MCP systems.
- Log text, scans, tokens, nonces, voice tokens or card data (R4).
- Send unmasked text anywhere (audio to the STT provider is the one exception).
- Trust the app's counts or timers.
- Trust `x-forwarded-client-cert`, except from Envoy on the internal listener (ADR 0008).
- Run a Pipecat pipeline with RTVI defaults (design §5).
- Turn data-channel messages into turns (design §5).

**Done when:** scenarios A7, A9–A11, A13–A15, C4–C12, L1–L6, F1–F8, K1–K8 and V1–V10 pass, and contract tests pass.
