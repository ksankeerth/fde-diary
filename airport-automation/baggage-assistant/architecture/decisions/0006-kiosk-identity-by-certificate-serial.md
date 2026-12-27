# 0006. Kiosk identity by certificate serial

Accepted, 2026-12-26. Contract: [kiosk-backend.openapi.yaml](../../contracts/http/kiosk-backend.openapi.yaml) (`createKiosk`, `revokeKiosk`, `getKioskStatus`).

**Context:** a replacement tablet keeps the kiosk ID (`kiosk-belt-07`), so the IdP's trusted issuer doesn't change. A check by ID alone would let the old tablet back in.

## Decision
- Each tablet is one enrolment with its own certificates and keys.
- Runtime access requires the active certificate serial of the current enrolment. Any other serial (revoked, replaced or rotated away) gets `REVOKED` and close code `4001`.
- Replace (`replace: true`) revokes the old enrolment by serial and `kid`, and starts a new one in `pending`.
- Creating a kiosk that is still `pending` returns the existing one.
- **Rejected:** a new kiosk ID per tablet (the IdP issuer must be registered again each time); revocation by ID (the old tablet looks the same as the new one).
