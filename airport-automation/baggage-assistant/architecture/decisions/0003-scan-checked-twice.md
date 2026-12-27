# 0003. The scan is checked by kiosk-backend and the belt agent

Accepted, 2026-12-26. Contracts: [scan-assertion.schema.json](../../contracts/tokens/scan-assertion.schema.json) `checks`, [belt-agent.openapi.yaml](../../contracts/http/belt-agent.openapi.yaml) `postScan`.

**Context:** ThunderID verifies signature, `iss`, `aud`, `exp` and `nbf`. It still accepts any `typ`, extra claims, a 24 h lifetime and any tag format (tested 2026-12-26).

## Decision
- kiosk-backend checks the full contract before it forwards a scan:

  | Check | Rule |
  |---|---|
  | Header and claims | Header as in the contract; claims are closed |
  | Tag | Matches the tag format |
  | `iss`/`kiosk` | Equals the connection |
  | `sub` | Equals the session |
  | `nonce` | Equals the open request |
  | Time window | `nbf` = `iat`, `iat` ≤ now + 30 s, lifetime ≤ 120 s |
  | `jti` | Unseen |
  | `method` | Checked |

- The belt agent repeats the same checks. It verifies the signature against the kiosk JWKS, requires `iss` to be its own kiosk, and requires a `jti` it hasn't seen.
- `nbf` is required, so ThunderID also refuses future-dated scans.
- **Why:** with one checker, one bug is enough to accept a bad scan. The IdP doesn't fill the gap.
- **Rejected:** relying on the IdP (it doesn't enforce this contract); checking only in kiosk-backend (a compromised or buggy kiosk-backend passes anything).

## Consequences
- Both components share one scan-check library and its negative tests.
