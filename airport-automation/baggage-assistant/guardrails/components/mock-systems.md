# Mock systems (MCP; airport-ops, airline-dcs, bag-tracking, mishandled-bags)

Rules for building the four mock systems.

**Must**
- Serve exactly the tools in `contracts/mcp/tools/*.json` (bundled schemas).
- Verify every token themselves: signature, `iss`, `aud`, `exp`, scope (R8).
- Read the token from `Authorization` only.
- Check the token in middleware before the MCP layer, for every method.
- Passenger tools: require `act` + `grant_type`.
- Passenger tools: require `idp`↔`client_id` of the same belt.
- Passenger tools: require argument `tag` = token `tag`.
- Passenger tools: return only that tag's data, with `tag_suffix`.
- Validate every output against the contract output schema before sending.
- Return denials as tool errors (`tool-error.schema.json`).
- Log one decision line per call.

**Must not**
- Return names, contacts or full tags in passenger tools.
- Log tokens, tags, arguments or results.
- Trust the gateway's `x-agent-*` headers.
- Build tool schemas from code.
- Enable the fault control port by default.

**Done when:** scenarios A2, A3, A6, A16 and B7 pass, with the expected reason codes in the decision log.
