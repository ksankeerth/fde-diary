# 0001. Scan assertion format

Accepted, 2026-12-26. Contract: [scan-assertion.schema.json](../../contracts/tokens/scan-assertion.schema.json). Affects: kiosk app, kiosk-backend, identity provider.

**Context:** the kiosk signs each bag-tag scan as a JWT (ES256, `typ: kiosk-scan+jwt`). The claims are agreed. This record settles four format details.

## 1. `aud`: one `https` string, from config
- The value equals `issuer` from `GET /v1/kiosk-config`. It is never hard-coded and never a list.
- **Why:** the IdP requires `aud` to be its own address (tested), and that address differs per environment.
- **Rejected:** hard-coding (breaks across environments); a list (valid for several receivers, and more to check).

## 2. Closed header: `alg` (ES256), `typ`, `kid` only
- No `jwk`, `jku`, `x5u`, `x5c`, `crit`.
- **Why:** these headers carry or point to a key, so a forged token can bring its own. The keys are already in the kiosk's JWKS.
- **Rejected:** ignoring unknown headers (one library may not ignore them); `x5c` (not needed).
- **Cost:** adding a header later is a contract change.

## 3. Clock skew 30 s; `jti` kept until `exp` + 30 s
- Scan lifetime is ≤ 120 s. kiosk-backend does the replay check, because the IdP doesn't track `jti` (tested).
- **Why:** tablet and server clocks drift. After `exp` plus the skew, expiry rejects the scan anyway.
- **Rejected:** no skew (random rejections); 5 min (longer replay window); keeping `jti` forever (the table grows without limit).

## 4. `jti`: random UUID
- **Why:** it is unique without coordination, junk is cheap to reject before lookup, and it matches the IdP test.
- **Rejected:** any string (junk gets stored); a per-kiosk counter (needs state on the tablet and is guessable).

## Consequences
- The app fetches `issuer` before it can sign a scan.
- Each check in the schema's `checks` becomes a negative test.
- Test tokens use real formats: a tag like `0176123456`, not `BAG-0042`.
- Changing any of these needs a new decision record.
