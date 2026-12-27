#!/bin/sh
# Contract tests: examples match schemas, negative cases rejected, scopes/tools invariants.
set -e
cd "$(dirname "$0")"
C=../../contracts
[ -d node_modules ] || npm ci --silent
node ws.test.mjs     $C/websocket/kiosk-session.asyncapi.yaml $C/shared/conversation.schema.yaml
node scan.test.mjs   $C/tokens/scan-assertion.schema.json     $C/shared/conversation.schema.yaml
node tools.test.mjs  $C
node scopes.test.mjs $C/identity/scopes.yaml
node fixtures.test.mjs $C ../fixtures
npx -y @redocly/cli lint $C/http/*.yaml
npx -y @asyncapi/cli validate $C/websocket/kiosk-session.asyncapi.yaml
