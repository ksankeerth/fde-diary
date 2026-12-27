# Demo and production

The demo build and production run the same contracts and checks. They differ only in how they are deployed.

| | Demo build | Production |
|---|---|---|
| Kiosk mTLS | kiosk-backend (aiohttp) reads the client certificate itself, one node | Envoy or a service mesh gateway in front, passing `x-forwarded-client-cert`; also gives metrics and traces (ADR 0008) |
| Typed tags | Allowed (`allow_manual: true`) | Scan only (`allow_manual: false`, the default). Camera down: the passenger goes to the desk |
| Kiosk CA trust | The app bundles kiosk-backend's demo CA | The airport CA is built into the app |
| Kiosk mode | Device owner set with `adb shell dpm set-device-owner` | Provisioned by the airport's device management |
| Databases | SQLite. ThunderID's resets on every `compose up`, so the setup job runs after each | Postgres for the kiosk-backend store and all four ThunderID databases |
| IdP issuer | `https://localhost:8090` | `https://idp.meridian.local` |
| IdP users | One test admin in `belt-admins`, password from the environment; `baggage-staff` empty | Real admins and staff |
| Systems | Mock MCP servers with fixtures; times are offsets from now, so data is always current | The real systems' MCP fronts, with the same checks |
| Scale | One node per service | Several kiosk-backend instances, kiosks routed by kiosk ID; IdP on 2+ nodes |
| Public numbers (`masking.public_numbers`) | The fixture offices: `+44 20 7946 0100`, `0110`, `0120` (UK drama range, never assigned) | The airport's real desk numbers, matching `airport-ops` |
| Rate limits | In memory | Same design; production limits not set yet |
