# 0005. The LLM never sees or sets the full tag

Accepted, 2026-12-26. Contracts: [mcp/tools](../../contracts/mcp/tools/) `_meta`, [README](../../contracts/README.md) "MCP tools".

**Context:** the tag decides whose bag data a tool returns, so the LLM must not control it.

## Decision
- The `tag` argument of passenger tools is removed from the schema the LLM sees. On every call, code sets it from the verified bag's delegated token and overwrites any value.
- The LLM picks a bag with the `bag` argument:

  | `bag` value | Result |
  |---|---|
  | A verified `tag_suffix` | The call runs for that bag |
  | `new` | `scan_required { another_bag }`. The pending call then runs with the newly verified bag, so a wrong suffix can't loop |
  | Left out, with 2+ bags | The LLM asks which bag |

- Tool results, errors and prompts given to the LLM carry `tag_suffix` only.
- **Why:** a prompt injection such as "check bag 0176123457" can't redirect a lookup if the model can't supply the tag. Tested with langchain-mcp-adapters: code overwrites a fake `tag` from the model.
- **Rejected:** letting the LLM pass the tag and relying on the system's `tag_mismatch`. It works, but it makes the system the only guard and puts tags in prompts.

## Consequences
- The agent strips injected arguments when it loads MCP tools. A contract test checks that every passenger tool declares `injected: [tag]`.
