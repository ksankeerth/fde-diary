# Python (kiosk-backend, belt agent, mock systems)

Do's and don'ts for the Python services.

| Do | Don't | Why |
|---|---|---|
| Generate Pydantic models from the contracts; set `extra="forbid"` on inbound | Use plain dicts, or `extra="allow"` on inbound | ADR 0002 |
| PyJWT or joserfc with explicit `algorithms` per issuer (`["RS256"]` IdP tokens, `["ES256"]` scans and key proofs); check `typ`; list required claims | Take `algorithms` from the token header; use `verify=False` or `options={"verify_exp": False}` | ADR 0001, 0003 |
| `httpx` with a timeout on every call; TLS verification on | Call without a timeout; use `verify=False` | Hangs, MITM |
| Structured logging (`structlog`) with a deny-list processor for R4 fields | Log whole objects, requests or exceptions with payloads through f-strings | R4 |
| Load secrets from files or env at start; refuse to start if missing | Put secrets in code, or give them defaults | R16 |
| Timezone-aware UTC (`datetime.now(UTC)`) | Naive datetimes | Time-window checks |
| One `asyncio` task per turn, cancelled on a new turn or stop; handle `CancelledError` | Fire-and-forget tasks | Barge-in, ADR 0007 |
| Pin dependencies (`uv.lock`), with Pipecat and langchain-mcp-adapters at the tested versions | Upgrade without pinning | Behaviour is verified per version |
| Keep delegated tokens in a per-session object, never in globals, caches or LangChain memory | Put tokens in prompts, tool results or traces | R5, R11 |
