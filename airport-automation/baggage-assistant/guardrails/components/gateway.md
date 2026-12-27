# MCP gateway (AI gateway, standalone)

Rules for configuring the gateway.

**Must**
- `mcp-auth`: IdP key manager, `audiences` = the system's URL, `forwardToken: true`, `forwardedTokenHeader: Authorization`.
- `mcp-authz`: require the scope per tool.
- `mcp-authz`: for passenger tools, also require `grant_type` = token-exchange.
- `mcp-authz`: apply a `client_id` allowlist (scopes.yaml invariant 8).
- `log-message`: `payload: false`, `excludeHeaders: [authorization, x-forwarded-authorization]`.
- Order the chain per mcp-gateway design §3: `mcp-spec-validation` before `mcp-authz`; `remove-headers` before `mcp-auth`.
- Turn analytics and tracing off (invariant 10). If tracing is turned on later, set `capture_content = false`.
- Generate the proxy YAML from `scopes.yaml` and the tool files; never edit it by hand.

**Must not**
- Log bodies or tokens.
- Allow a tool with no rule (a rule that matches nothing allows).

**Done when:** scenarios A1, A4, A5 and A6 pass, a log grep finds no token or tag, and the chain tests in mcp-gateway design §9 pass.
