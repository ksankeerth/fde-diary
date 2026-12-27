# Kotlin (kiosk app)

Do's and don'ts for the kiosk app code.

| Do | Don't | Why |
|---|---|---|
| `KeyGenParameterSpec` with `setIsStrongBoxBacked(true)` when available; EC P-256; purpose SIGN only | Generate keys in software or import them | R1 |
| OkHttp with a `KeyManager` over the Keystore key; a `TrustManager` for kiosk-backend's CA only | Trust the system CA store; disable hostname checks | mTLS identity |
| `kotlinx.serialization` with generated models, `ignoreUnknownKeys = true` | Write JSON maps by hand; fail on unknown fields | Tolerant app (ADR 0002) |
| Turn `HttpLoggingInterceptor` off and strip `Log` calls in release (R8 shrinker rules) | Log request or response bodies, or WebSocket frames | R4 |
| Hold scan and transcript text in memory only; clear it on session end | Put passenger data in Room, DataStore, files or `Bundle`s | R15 |
| `android:allowBackup="false"`; `FLAG_SECURE` on passenger screens | Allow screenshots, backups or recents thumbnails | Public screen |
| One coroutine scope per session; cancel it on session end | Use `GlobalScope`; let work outlive the session | Stale data on screen |
| Use the system clock and show `CLOCK_SKEW` to the admin. One exception: compare key `usable_from` with server time. | Correct the clock in app code (scan `iat`/`exp` always come from the system clock) | ADR 0001 |
