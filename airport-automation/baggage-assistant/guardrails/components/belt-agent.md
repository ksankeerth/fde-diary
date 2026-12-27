# Belt agent (Python, LangChain, LLM provider from config)

Rules for building the belt agent.

**Must**
- Accept only kiosk-backend's token for its own belt's audience (R17).
- Re-check every scan (ADR 0003).
- Exchange for all three systems or none (ADR 0004).
- Read the full tag from the delegated tokens and inject it into tool calls (ADR 0005).
- Strip `tag` from the LLM's tool schemas; give the LLM `tag_suffix` only (ADR 0005).
- Decide "needs a scan" in the tool registry (R9).
- Build cards in code (R10).
- Never offer staff tools to the LLM (R12).
- Check at startup that its own role holds public scopes only; otherwise refuse to start (R6).
- Keep tokens and history in memory only, per session; drop them at `DELETE` (R5).

**Must not**
- Log tokens, scans, tags, passenger text or tool payloads.
- Let the LLM set `kind` for anything access-related, choose scopes or write card data.
- Retry a scan, or reuse one for a second exchange round.
- Give the LLM a server's tool description or raw tool text.
- Load tools that aren't in the contract files.
- Let the LLM retry after a `tool_denied`-class refusal.

**Done when:** scenarios P1–P11, B1–B12, A1–A6, A12, C1–C3, C8, C9, C11 and F1–F5 pass, and the prompt-injection set (A2, C3, C9) passes.
