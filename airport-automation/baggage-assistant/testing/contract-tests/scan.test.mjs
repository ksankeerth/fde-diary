import Ajv2020 from 'ajv/dist/2020.js'; import addFormats from 'ajv-formats'; import * as yaml from 'js-yaml'; import fs from 'fs';
const [scanPath, sharedPath] = process.argv.slice(2);
const scan = JSON.parse(fs.readFileSync(scanPath,'utf8')); const shared = yaml.load(fs.readFileSync(sharedPath,'utf8'));
const ajv = new Ajv2020({strict:false, allErrors:true}); addFormats(ajv); ajv.addSchema(shared);
const v = ajv.compile(scan); let fail=0;
const ex = scan.examples[0]; const ok = v(ex); if(!ok) fail++; console.log(ok?'PASS':'FAIL','example', ok?'':JSON.stringify(v.errors));
const c = o => JSON.parse(JSON.stringify(o));
const neg = [
 ['alg none', e=>{e.header.alg='none'}],
 ['alg HS256', e=>{e.header.alg='HS256'}],
 ['wrong typ (key proof)', e=>{e.header.typ='kiosk-key-proof+jwt'}],
 ['embedded jwk header', e=>{e.header.jwk={kty:'EC'}}],
 ['jku header', e=>{e.header.jku='https://evil.example/jwks.json'}],
 ['missing kid', e=>{delete e.header.kid}],
 ['extra claim (name)', e=>{e.claims.name='Jane Doe'}],
 ['tag wrong format', e=>{e.claims.tag='BAG-0042'}],
 ['tag first digit 3', e=>{e.claims.tag='3176123456'}],
 ['iss not a kiosk', e=>{e.claims.iss='meridian-bag-agent'}],
 ['sub is the tag', e=>{e.claims.sub='0176123456'}],
 ['aud as array', e=>{e.claims.aud=['https://thunderid.meridian.local']}],
 ['aud plain http', e=>{e.claims.aud='http://thunderid.meridian.local'}],
 ['unknown method', e=>{e.claims.method='nfc'}],
 ['missing nonce', e=>{delete e.claims.nonce}],
 ['missing jti', e=>{delete e.claims.jti}],
 ['missing nbf', e=>{delete e.claims.nbf}],
 ['jti not uuid', e=>{e.claims.jti='1'}],
];
for (const [why,f] of neg){ const e=c(ex); f(e); const r=!v(e); if(!r) fail++; console.log(r?'PASS':'FAIL','rejects:',why); }
console.log(fail?`${fail} FAILED`:'ALL PASS'); process.exit(fail?1:0);
