# Mock system fixtures

Fake data for the four mock systems, one file per system. Each bag tells one story, and the same tag has matching data in `airline-dcs`, `bag-tracking` and `mishandled-bags`.

## Rules
- **Times** are offsets from now (`-40m`, `+13h`, `-1d4h`), resolved at start in airport time, so the data is always current.
- **Dates** are written as the offset of the flight they refer to, and resolve to that day.
- **Keys starting with `_`** are for matching and linking only, never returned (`_airline_code`, `_origin_code`, `_booking`).
- **`tag_suffix`** is computed by code, never stored.
- **No real people.** Tags start with a real airline prefix but are made up. Phones use the UK drama range (`+44 20 7946 0xxx`), which is never assigned; kiosk-backend's demo config allows them on screen. Staff-only passenger records use placeholder names.
- **Belts** list the flights that have that belt and were scheduled in the last 12 h.

`contract-tests/fixtures.test.mjs` checks that every tool output built from these files matches the contract, that the systems agree, and that each scenario below has its data.

## Flights (`airport-ops`)

| Flight | From | Status | Belt | Scenario |
|---|---|---|---|---|
| EK650 | Dubai | on belt | 7 | P1, P2, P3, P10 |
| TK1979 | Istanbul | landed, bags in 5 min | 7 | second flight on belt 7 |
| LH2326 | Frankfurt | landed | 6, was 7 | P5 |
| SQ318 | Singapore | on belt | 3 | P6 |
| AF1680 | Paris | landed | none yet | P7 |
| QR011 | Doha | today expected, yesterday finished | 2 (yesterday) | P8 |
| EY017 | Abu Dhabi | finished | 5 | belt finished |
| KL1001 / BA680 | Amsterdam / London | cancelled / diverted | none | P9 |
| EK652, AF1580 | Dubai, Paris | expected, outside the 12 h window | none | rush and reflights |

Belts 1, 2, 4 and 8 are idle. `get_airport_info` covers all six topics (P4, C2).

## Bags

| Tag | Suffix | Story | Report | Scenario |
|---|---|---|---|---|
| A `0176904821` | 4821 | Loaded on EK650 in Dubai, no arrival scan | none | B1, A2 |
| B `0176900193` | 0193 | Left in Dubai, rushed on EK652 | none | B2, A2 |
| C `0157903317` | 3317 | Missed the connection in Doha yesterday | open, reflight QR011, ETA | B3 |
| D `0176905502` | 5502 | On belt 7 now | none | B4 (found bag) |
| E `0176905503` | 5503 | Same booking as D; accepted, then lost | none | B4 (missing bag) |
| F `0618607744` | 7744 | Through-checked to Sydney | none | B5 |
| G `0176909999` | 9999 | In no system | — | B7 (`not_found`) |
| H `0176906060` | 6060 | Offloaded in Dubai | open, `next_step` is an injection attempt | C11 |
| I `0235901234` | 1234 | Arrived on TK1979, not on the belt yet | none | "it's coming" |
| J `0176907070` | 7070 | Found, with the courier | out for delivery | report states |
| K `0220908080` | 8080 | Delivered yesterday | delivered | report states |
| L `0057900505` | 0505 | Offloaded in Paris, comes tomorrow | bag located, reflight AF1580 | report states |
| M `0176901111` | 1111 | Old case | closed | report states |

Together they cover every flight status, belt state, event type, exception type and report status in the contracts.
