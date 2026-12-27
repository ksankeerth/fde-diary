# 0008. How kiosk-backend reads the kiosk's client certificate

Accepted, 2026-12-26. Design: [kiosk-backend/design.md](../kiosk-backend/design.md) §2, §8. Needed by ADR 0006 (identity by certificate serial).

**Context:** the application code on `:9443` needs the serial and CN of the kiosk's certificate. The server sources were checked on 2026-12-26:

| Server | Passes the client certificate to the app |
|---|---|
| uvicorn 0.58, Hypercorn 0.18, Granian 2.8 | No. They can require one in the handshake, but have no ASGI `tls` extension |
| aiohttp | Yes. `request.get_extra_info("peercert")` (asyncio's SSL transport) gives the verified certificate, serial included |

## Decision
- **Demo (one node):** kiosk-backend serves both listeners with **aiohttp**, as two separate apps in one process. A route on one port can't be reached on the other.
- `:9443` requires a client certificate from kiosk-backend's CA. The handler reads serial and CN from `peercert` and applies ADR 0006.
- **Production (several nodes):** Envoy, standalone or as a service mesh gateway (e.g. Istio), sits in front of kiosk-backend. It:
  - terminates mutual TLS;
  - gives request-level metrics and traces;
  - routes by `kioskId`;
  - forwards the verified certificate in `x-forwarded-client-cert`.
- kiosk-backend accepts that header only on its internal listener. Only Envoy can reach it, over mutual TLS.
- Both sources sit behind one `ClientIdentity` interface, so the ADR 0006 checks are the same code for both.
- Pipecat's `SmallWebRTCRequestHandler` takes a plain request object and runs under aiohttp. It raises FastAPI's `HTTPException`, which the voice handler catches and converts. FastAPI is a dependency, not the server.
- **Rejected:** uvicorn/Hypercorn (the app can't see the certificate); a proxy in the demo (an extra container and a trusted header for no gain on one node); TLS passthrough in production (can't route by path).

## Consequences
- Revoked certificates still pass the handshake, because there is no CRL. The app's serial check refuses them (`4001`), as the contract states.
- A test sends a forged `x-forwarded-client-cert` to the public listener and to `:9443`. Both must ignore it.
