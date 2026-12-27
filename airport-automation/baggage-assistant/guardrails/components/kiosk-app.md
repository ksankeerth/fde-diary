# Kiosk app (Android, Kotlin)

Rules for building the kiosk app.

**Must**
- Use two non-exportable Keystore keys (mTLS, scan signing), in StrongBox if present (R1).
- Run the mTLS client with the Keystore key; trust only kiosk-backend's CA.
- Follow `kiosk-session.asyncapi.yaml`: one envelope per frame; ignore unknown types and fields.
- Accept tag input only while a `scan.request` is open; allow typed entry only if `allow_manual`.
- Sign scans with a key whose `usable_from` has passed.
- Set the scan's `aud` to `issuer` from `/v1/kiosk-config`.
- Clear passenger content on session end, reset, close, lost connection or `pong` timeout (R15).
- Close WebRTC voice and the mic at the same time.
- Draw cards natively from the fixed card kinds.
- Show the Stop button while an answer plays.
- Check `/status` at start, on reconnect and every 24 h.
- Show "Out of service" on `REVOKED`, `4001`, `4004` or an expired certificate.
- Use Lock Task mode (device owner); no other app is reachable.

**Must not**
- Store or log tags, scans, transcripts or tokens.
- Leave `android:allowBackup` on.
- Build URLs itself (`offer_url` comes from `voice.ready`).
- Render cards with HTML or a WebView.
- Retry after `4001` or `4004`.
- Retry after `4002` sooner than 60 s.

**Done when:** scenarios B1, B6, B10, B12, L1–L6, F6–F8, K1–K3 and V8–V10 pass, and a key extraction attempt fails.
