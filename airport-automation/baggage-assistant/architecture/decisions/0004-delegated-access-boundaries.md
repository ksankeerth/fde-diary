# 0004. Delegated access boundaries

Accepted, 2026-12-26. Contracts: [delegated-token.md](../../contracts/tokens/delegated-token.md), [scopes.yaml](../../contracts/identity/scopes.yaml), [tool-error.schema.json](../../contracts/mcp/tool-error.schema.json).

**Context:** a delegated token lets the agent act for a passenger. These rules limit who can get one and where it works.

## Decision
1. **Same belt only.** The belt-NN agent accepts scans only from `kiosk-belt-NN`. Each agent has its own audience (`https://belt-agent-NN.meridian.local`). Systems check that `idp` matches `client_id`.
2. **Systems verify tokens themselves.** They check signature, `iss`, `aud` and `exp`, even behind the gateway.
3. **Fail closed on a missing `tag`.** A passenger tool called with a token that has no `tag` returns `tag_mismatch`.
4. **Two error layers.** Gateway refusals stay HTTP `401`/`403`. System refusals are MCP tool errors with a `code`, so the agent can act on them.
5. **All or nothing.** A scan counts as verified only if all three exchanges succeed with the expected scope and the same `tag`.
6. **Only belt agents may exchange scans.** The IdP doesn't limit delegated scopes to the client's own role (tested). Any client with the token-exchange grant could therefore turn a kiosk scan into a passenger token. No other client gets the grant; the IdP refuses them with `unauthorized_client` (tested).

- **Why:** each rule stops a different failure: a scan relayed from another belt, a gateway bypass, an IdP misconfiguration, a partial login.
- **Rejected:** a shared agent audience (one compromised agent can replay KB's token on another belt); trusting the gateway (single point of failure); partial verification (confusing state and half access).

## Consequences
- Every rule has a negative test (scenarios A2, A3, A6, A16, B11).
