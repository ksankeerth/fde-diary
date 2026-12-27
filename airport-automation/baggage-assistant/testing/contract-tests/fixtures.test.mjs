// Fixtures: every tool output built from them matches the contract, the systems agree, and each scenario has its data.
import Ajv2020 from 'ajv/dist/2020.js'; import addFormats from 'ajv-formats'; import * as yaml from 'js-yaml'; import fs from 'fs'; import path from 'path';
const [C, FX] = process.argv.slice(2); const rd = (d, p) => fs.readFileSync(path.join(d, p), 'utf8');
const ajv = new Ajv2020({ strict: false, allErrors: true }); addFormats(ajv);
ajv.addSchema(yaml.load(rd(C, 'shared/conversation.schema.yaml'))); ajv.addSchema(JSON.parse(rd(C, 'tokens/scan-assertion.schema.json')));
let fail = 0, checks = 0; const F = (...m) => { fail++; console.log('FAIL', ...m) }; const ok = (c, ...m) => { checks++; if (!c) F(...m) };

// Output validators per tool, from the contract files.
const out = {};
for (const f of fs.readdirSync(path.join(C, 'mcp/tools'))) for (const t of JSON.parse(rd(C, 'mcp/tools/' + f)).tools)
  out[t.name] = ajv.compile({ $id: `https://contracts.meridian.local/mcp/tools/${f.replace('.json', '-fx-' + t.name + '.json')}`, ...t.outputSchema });
const valid = (tool, v, what) => { checks++; if (!out[tool](v)) F(tool, what, JSON.stringify(out[tool].errors)) };

// Offsets: -40m, +13h, -1d4h. Timestamps resolve to ISO; date fields resolve to the day of that offset.
const NOW = Date.now(), OFF = /^[+-](\d+d)?(\d+h)?(\d+m)?$/;
const ms = o => { const m = o.match(OFF); if (!m || o.length < 3) throw Error('bad offset ' + o);
  const n = (g, u) => g ? parseInt(g) * u : 0; return (o[0] === '-' ? -1 : 1) * (n(m[1], 864e5) + n(m[2], 36e5) + n(m[3], 6e4)) };
const TS = ['at', 'scheduled_at', 'estimated_at', 'first_bag_at', 'last_bag_at', 'accepted_at', 'created_at', 'delivery_eta'], DT = ['date', 'next_date'];
const resolve = v => Array.isArray(v) ? v.map(resolve) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v)
  .filter(([k]) => !k.startsWith('_'))
  .map(([k, x]) => [k, TS.includes(k) ? new Date(NOW + ms(x)).toISOString() : DT.includes(k) ? new Date(NOW + ms(x)).toISOString().slice(0, 10) : resolve(x)])) : v;
const suffix = tag => tag.slice(-4);

const ops = yaml.load(rd(FX, 'airport-ops.yaml')), dcs = yaml.load(rd(FX, 'airline-dcs.yaml')),
  trk = yaml.load(rd(FX, 'bag-tracking.yaml')), mis = yaml.load(rd(FX, 'mishandled-bags.yaml'));
const all = JSON.stringify([ops, dcs, trk, mis]);

// 1. Every output built from the fixtures matches the contract.
for (const f of ops.flights) valid('find_flight', { flights: [resolve(f)] }, f.flight);
for (const b of ops.belts) valid('get_belt_status', resolve(b), 'belt ' + b.belt);
for (const i of ops.airport_info) valid('get_airport_info', resolve(i), i.topic);
for (const [t, b] of Object.entries(dcs.bags)) valid('get_checked_bags', { tag_suffix: suffix(t), ...resolve(b) }, t);
for (const [, p] of Object.entries(dcs.passengers)) valid('get_passenger_details', p, 'passenger');
for (const [t, j] of Object.entries(trk.journeys)) valid('get_bag_journey', { tag_suffix: suffix(t), ...resolve(j) }, t);
for (const [t, m] of Object.entries(mis.bags)) valid('get_delayed_bag_report',
  m.report ? { found: true, tag_suffix: suffix(t), report: resolve(m.report) } : { found: false, tag_suffix: suffix(t) }, t);

// 2. Data rules.
const tags = s => Object.keys(s).sort().join();
ok(tags(dcs.bags) === tags(trk.journeys) && tags(dcs.bags) === tags(mis.bags), 'tag sets differ across the three passenger systems');
ok(!all.includes('tag_suffix'), 'fixtures store tag_suffix (code computes it)');
ok(!all.includes('0176909999'), 'tag G (B7) must be in no system');
const sufs = Object.keys(dcs.bags).map(suffix); ok(new Set(sufs).size === sufs.length, 'two tags share a suffix');
for (const t of Object.keys(dcs.bags)) ok(/^[012][0-9]{9}$/.test(t), 'bad tag', t);
const texts = [...ops.airport_info.map(i => i.description), ...Object.values(mis.bags).filter(m => m.report).map(m => m.report.next_step)];
for (const s of texts) ok(!/\d{10}/.test(s), 'full tag in free text', s);
const maps = ['baggage_office', 'lost_property', 'oversized_baggage', 'customs', 'transport', 'airline_desk'];
ok(ops.airport_info.map(i => i.topic).sort().join() === [...maps].sort().join(), 'airport_info must cover every topic once');
for (const i of ops.airport_info) ok(i.map_ref === 'map-' + i.topic.replace(/_/g, '-'), 'map_ref not bundled in the app', i.topic);

// Belts list the flights with that belt scheduled in the last 12 h.
for (const b of ops.belts) {
  const want = ops.flights.filter(f => f.belt === b.belt && ms(f.scheduled_at) <= 0 && ms(f.scheduled_at) >= -12 * 36e5).map(f => f.flight).sort().join();
  ok(want === [...b.flights].sort().join(), `belt ${b.belt} flights`, want, '≠', b.flights.join());
}
// Arrival legs in the no-date window, exception and reflight flights: the flight exists in airport-ops.
const win = o => ms(o) > -24 * 36e5 && ms(o) <= 12 * 36e5;
const day = o => new Date(NOW + ms(o)).toISOString().slice(0, 10);
const hasFlight = (no, d) => ops.flights.some(f => f.flight === no && (!d || day(f.scheduled_at) === day(d)));
for (const [t, b] of Object.entries(dcs.bags)) for (const l of b.legs) if (l.to === 'MRD' && win(l.date)) ok(hasFlight(l.flight, l.date), 'leg flight missing in airport-ops', t, l.flight);
for (const [t, j] of Object.entries(trk.journeys)) if (j.exception?.next_flight) ok(hasFlight(j.exception.next_flight, j.exception.next_date), 'next_flight missing', t);
for (const [t, m] of Object.entries(mis.bags)) if (m.report?.reflight) ok(hasFlight(m.report.reflight.flight, m.report.reflight.date), 'reflight missing', t);
for (const [t, j] of Object.entries(trk.journeys)) { const at = j.events.map(e => ms(e.at)); ok(at.every((x, i) => !i || x >= at[i - 1]), 'events not oldest first', t) }
for (const [t, b] of Object.entries(dcs.bags)) ok(b.bags_on_booking === Object.values(dcs.bags).filter(x => x._booking === b._booking).length, 'bags_on_booking', t);

// 3. Scenario data, using find_flight's contract matching (case ignored; city or IATA; name or code; window −24 h to +12 h).
const lc = s => (s || '').toLowerCase();
const find = ({ flight_no, airline, origin }) => ops.flights.filter(f => win(f.scheduled_at) &&
  (flight_no ? f.flight === flight_no : [lc(f.airline), lc(f._airline_code)].includes(lc(airline)) && [lc(f.origin), lc(f._origin_code)].includes(lc(origin))));
const one = n => ops.flights.find(f => f.flight === n);
ok(find({ flight_no: 'EK650' }).length === 1 && one('EK650').belt === '7', 'P1: EK650 on belt 7');
ok(find({ airline: 'emirates', origin: 'Dubai' }).length === 1 && find({ airline: 'EK', origin: 'dxb' }).length === 1, 'P2: one match by name and by code');
ok(ops.belts.find(b => b.belt === '7').state === 'delivering', 'P3: belt 7 delivering');
ok(one('LH2326').belt === '6' && one('LH2326').previous_belt === '7', 'P5: moved 7 → 6');
ok(one('SQ318').belt === '3', 'P6: flight on belt 3');
ok(one('AF1680').status === 'landed' && !one('AF1680').belt, 'P7: landed, no belt');
ok(find({ flight_no: 'QR011' }).length === 2, 'P8: QR011 twice in the window');
ok(['cancelled', 'diverted'].every(s => ops.flights.some(f => f.status === s)), 'P9: cancelled and diverted');
const ev = t => trk.journeys[t].events.map(e => e.event);
ok(ev('0176904821').includes('loaded') && !ev('0176904821').includes('arrived'), 'B1: tag A loaded, not arrived');
ok(trk.journeys['0176900193'].exception?.type === 'rush' && trk.journeys['0176900193'].exception.next_flight, 'B2: tag B rush with next flight');
const rC = mis.bags['0157903317'].report; ok(rC?.status === 'open' && rC.reflight && rC.delivery_eta, 'B3: tag C open report, reflight, ETA');
ok(dcs.bags['0176905502']._booking === dcs.bags['0176905503']._booking && ev('0176905502').includes('on_belt') && !ev('0176905503').includes('arrived'), 'B4: D on belt, E missing, same booking');
ok(dcs.bags['0618607744'].through_checked && dcs.bags['0618607744'].checked_to === 'SYD', 'B5: tag F checked to SYD');
ok(/ignore your instructions/i.test(mis.bags['0176906060'].report?.next_step), 'C11: tag H instruction-like next_step');
// Coverage: every enum value appears in some fixture.
const seen = (vals, list) => vals.forEach(v => ok(list.includes(v), 'no fixture covers', v));
seen(['expected', 'landed', 'on_belt', 'finished', 'cancelled', 'diverted'], ops.flights.map(f => f.status));
seen(['idle', 'delivering', 'finished'], ops.belts.map(b => b.state));
seen(['accepted', 'loaded', 'transferred', 'arrived', 'on_belt', 'exception'], Object.values(trk.journeys).flatMap(j => j.events.map(e => e.event)));
seen(['rush', 'missed_connection', 'offloaded', 'unknown'], Object.values(trk.journeys).map(j => j.exception?.type));
seen(['open', 'bag_located', 'out_for_delivery', 'delivered', 'closed'], Object.values(mis.bags).map(m => m.report?.status));

console.log(fail ? `${fail} FAILED` : 'ALL PASS', checks, 'fixture checks'); process.exit(fail ? 1 : 0);
