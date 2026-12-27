# Meridian baggage assistant

A voice and text kiosk at each baggage belt of Meridian, a fictional airport. Passengers ask about flights and belts. After they scan their bag tag, an AI agent answers about that bag, using delegated tokens that let it read that one bag and nothing else.

**Status:** architecture and contracts done; the build comes next.

| Folder | What's in it |
|---|---|
| [architecture/](architecture/architecture.md) | Overview, one design per component, decision records, known limits |
| [contracts/](contracts/README.md) | Every interface: HTTP, WebSocket, MCP tools, tokens, scopes |
| [guardrails/](guardrails/README.md) | Rules each component must follow |
| [testing/](testing/README.md) | Scenarios, live checks, contract tests, mock data |
| [deployment/](deployment/demo-and-production.md) | How the demo build differs from production |

Run the contract tests (Node 20+):

```sh
testing/contract-tests/run.sh
```

Everything here is made up: the airport, flights, bag tags and phone numbers. No real people or customer data.
