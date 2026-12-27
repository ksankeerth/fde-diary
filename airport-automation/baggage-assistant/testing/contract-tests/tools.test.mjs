import Ajv2020 from 'ajv/dist/2020.js'; import addFormats from 'ajv-formats'; import * as yaml from 'js-yaml'; import fs from 'fs'; import path from 'path';
const C = process.argv[2]; const rd = p => fs.readFileSync(path.join(C,p),'utf8');
const ajv = new Ajv2020({strict:false, allErrors:true}); addFormats(ajv);
ajv.addSchema(yaml.load(rd('shared/conversation.schema.yaml'))); ajv.addSchema(JSON.parse(rd('tokens/scan-assertion.schema.json')));
ajv.compile(JSON.parse(rd('mcp/tool-error.schema.json')));
const scopes = yaml.load(rd('identity/scopes.yaml')); let fail=0; const F=(...m)=>{fail++;console.log('FAIL',...m)};
const seen = {};
for (const f of fs.readdirSync(path.join(C,'mcp/tools'))) {
  const d = JSON.parse(rd('mcp/tools/'+f));
  if (scopes.resource_servers[d.server] !== d.resource_server) F('rs mismatch', f);
  for (const t of d.tools) {
    const base = `https://contracts.meridian.local/mcp/tools/${f}`;
    let vin, vout;
    try { vin = ajv.compile({$id: base.replace('.json','-in-'+t.name+'.json'), ...t.inputSchema}); vout = ajv.compile({$id: base.replace('.json','-out-'+t.name+'.json'), ...t.outputSchema}); } catch(e){ F('compile',t.name,e.message); continue; }
    const a = t._meta['local.meridian/access']; const s = scopes.scopes[a.scope];
    if (!s) F('scope not in scopes.yaml', t.name, a.scope);
    else { if (s.class!==a.class) F('class', t.name); if (s.rs!==d.server) F('rs of scope', t.name); if (!(s.tools||[]).includes(t.name)) F('scopes.yaml does not list', t.name); }
    if (a.class==='passenger' && (JSON.stringify(a.injected)!=='["tag"]' || a.llm_selector!=='bag')) F('passenger tool without injected tag/selector', t.name);
    if (a.class!=='passenger' && a.injected) F('injected on non-passenger', t.name);
    if (t.inputSchema.additionalProperties!==false || t.outputSchema.additionalProperties!==false) F('open schema', t.name);
    if (a.class==='passenger' && JSON.stringify(t.outputSchema).match(/"(name|email|phone|tag)"/)) F('personal data field in passenger output', t.name);
    seen[t.name]=1;
    if (t.name==='get_bag_journey') {
      if (vin({tag:'0176123456'})!==true) F('bag journey valid input');
      if (vin({tag:'0176123456', extra:1})) F('bag journey accepts extra');
      if (vin({tag:'BAG-0042'})) F('bag journey accepts bad tag');
      if (!vout({tag_suffix:'3456', events:[{at:'2026-12-20T09:00:00Z', station:'DXB', event:'loaded', flight:'EK650'}]})) F('bag journey valid output', JSON.stringify(vout.errors));
      if (vout({tag_suffix:'0176123456', events:[]})) F('bag journey output accepts full tag');
    }
  }
}
for (const [s,v] of Object.entries(scopes.scopes)) for (const t of v.tools||[]) if(!seen[t]) F('scopes.yaml tool missing from tools files', t);
console.log(fail?`${fail} FAILED`:'ALL PASS', Object.keys(seen).length, 'tools'); process.exit(fail?1:0);
