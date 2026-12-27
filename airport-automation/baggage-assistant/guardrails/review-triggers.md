# Review triggers

A change to anything below needs the architect's review (CODEOWNERS), however small.

| Trigger | Why |
|---|---|
| Any file in `contracts/` | Other components depend on it |
| IdP config: clients, grants, roles, mappings, token settings, `jwks_cache_ttl` | Controls who can get which token |
| Gateway policies (`mcp-auth`, `mcp-authz`, `log-message`, allowlists) | Access and logging |
| A new tool, or a tool's class (`public`/`passenger`/`staff`) | Least privilege |
| The tool registry (which tools need a scan) | R9 |
| The masker's rules | R13 |
| Anything that logs, traces or stores passenger data | R4 |
| Key, certificate or JWT handling (algorithms, lifetimes, skew, caches) | R1, R3, ADR 0001 |
| Timers and limits (idle, tag limit, rate limits, lifetimes) | Privacy and abuse |
| A new external service that receives audio or text (STT, TTS, LLM, analytics) | Data leaves our boundary |
| Prompts and the agent's system instructions | They shape what the LLM may do |
| Android permissions, Lock Task and device-owner settings | Kiosk lockdown |

## CODEOWNERS (to set up with the repo)
```
/contracts/                 @architect
/guardrails/                @architect
/architecture/decisions/    @architect
**/masking/**               @architect
**/tool_registry*           @architect
**/idp-config/**            @architect
**/gateway-config/**        @architect
```
`@architect` is a placeholder for the real reviewer's handle.
