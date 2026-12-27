import * as yaml from 'js-yaml'; import fs from 'fs';
const d=yaml.load(fs.readFileSync(process.argv[2],'utf8')); const S=d.scopes; let fail=0; const F=(...m)=>{fail++;console.log('FAIL',...m)};
for (const [g,v] of Object.entries(d.grants)) for (const s of v.scopes){ if(!S[s]) F('unknown scope',g,s); else if(S[s].class!==v.allowed_class) F('class',g,s); }
const staff=Object.keys(S).filter(s=>S[s].class==='staff');
for (const [g,v] of Object.entries(d.grants)) if(g!=='role/baggage-staff' && v.scopes.some(s=>staff.includes(s))) F('staff scope in',g);
const tx=Object.keys(d.clients).filter(c=>d.clients[c].grants.some(x=>x.includes('token-exchange')));
if (tx.join()!=='baggage-agent-belt-NN') F('token exchange on',tx);
for (const [s,v] of Object.entries(S)) if(!d.resource_servers[v.rs]) F('rs',s);
const tools=Object.values(S).flatMap(v=>v.tools||[]); if(new Set(tools).size!==tools.length) F('tool with two scopes');
console.log(fail?`${fail} FAILED`:'ALL PASS', Object.keys(S).length,'scopes,',tools.length,'tools'); process.exit(fail?1:0);
