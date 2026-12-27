# Identity provider (ThunderID 2.0.0-m3)

Rules for configuring and running the IdP.

**Must**
- Match `scopes.yaml`: roles, the `kiosk equals kiosk-belt-NN` mapping, clients and grants.
- Grant token exchange to belt agents only (R7).
- Agent token settings: `token.accessToken.userConfig: { attributes: [tag, method], validityPeriod: 300 }`, `clientConfig: { attributes: [sub_type], validityPeriod: 900 }`.
- kiosk-backend token setting: `clientConfig.validityPeriod: 900`.
- Set `server.security.jwks_cache_ttl: 60`.
- Set `server.allow_private_addresses: true`, because the kiosk JWKS is on a private address.
- Limit IdP egress to kiosk-backend.
- Pin the image by digest.
- Configure only through the setup job: generated `resources.yaml`, then `POST /import`, then `POST /export`, which must equal it (identity-provider design §6).
- Never edit the generated file or use the console to change config.
- Make the generator write `clientConfig` and `userConfig` together (an update replaces `token` whole).
- Production: use Postgres and `log.level: info`.
- Production: block `/oauth2/introspect` at the proxy.
- Production: expose `/import`, `/export` and the console only to the setup job and admin network.

**Must not**
- Give any client a role with passenger or staff scopes, except through the mapping.
- Enable `client_secret` auth or dynamic client registration.
- Give the management API key to anything but the setup job.

**Done when:** identity-provider design §11 tests T1–T14 pass against the instance the setup job configured.
