# Testing

The test material and how to run it.

| Path | What | Run |
|---|---|---|
| `scenarios.md` | Real-world scenarios (positive, negative, edge) | Review; role-play |
| `fixtures/` | Mock systems' fake data, one file per system | Checked by `contract-tests/run.sh` |
| `contract-tests/` | Examples match schemas; negative cases are rejected; `scopes.yaml` ↔ tools invariants; fixtures match the tool outputs and the scenarios; Redocly and AsyncAPI lint | `contract-tests/run.sh` |

`contracts/mcp/generate-tools.py` generates `contracts/mcp/tools/*.json`. Edit the generator, not the JSON.
