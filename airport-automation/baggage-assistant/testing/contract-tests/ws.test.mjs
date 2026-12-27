import Ajv2020 from 'ajv/dist/2020.js'; import addFormats from 'ajv-formats'; import * as yaml from 'js-yaml'; import fs from 'fs';
const [wsPath, sharedPath] = process.argv.slice(2);
const ws = yaml.load(fs.readFileSync(wsPath,'utf8')); const shared = yaml.load(fs.readFileSync(sharedPath,'utf8'));
const ajv = new Ajv2020({strict:false, allErrors:true}); addFormats(ajv);
ajv.addSchema(shared);
ajv.addSchema({$id:'https://contracts.meridian.local/websocket/kiosk-session.asyncapi.yaml', components:{schemas:ws.components.schemas}});
const v = n => ajv.getSchema(`https://contracts.meridian.local/websocket/kiosk-session.asyncapi.yaml#/components/schemas/${n}`);
let fail=0;
for (const [k,m] of Object.entries(ws.components.messages)) {
  const n = m.payload.$ref.split('/').pop(); const val = v(n);
  for (const ex of m.examples||[]) { const ok=val(ex.payload); if(!ok) fail++; console.log(ok?'PASS':'FAIL', k, '/', ex.name, ok?'':JSON.stringify(val.errors)); }
  // type const must equal message name
  const t = ws.components.schemas[n].properties.type.const; if (t!==m.name){fail++; console.log('FAIL name/type mismatch',k,t,m.name);}
}
const neg = [
 ['EnvelopeUserMessage', {v:1,type:'user.message',id:'u-1',ts:'2026-12-20T10:15:00Z',payload:{text:'hi',tag:'EK123456'}}, 'extra field in user.message'],
 ['EnvelopeScanResult', {v:1,type:'scan.result',id:'u-5',session_id:'s-9fQ2xLmA7kWp3RtZ',ts:'2026-12-20T10:16:10Z',payload:{request_id:'r-3',assertion:'not-a-jws'}}, 'assertion not a JWS'],
 ['EnvelopeScanResult', {v:1,type:'scan.result',id:'u-5',ts:'2026-12-20T10:16:10Z',payload:{request_id:'r-3',assertion:'a.b.c'}}, 'scan.result without session_id'],
 ['EnvelopeAgentCard', {v:1,type:'agent.card',id:'m-5',session_id:'s-9fQ2xLmA7kWp3RtZ',turn_id:'t-1',ts:'2026-12-20T10:15:03Z',payload:{card_id:'c-1',kind:'bag_journey',title:'Your bag',data:{tag_suffix:'EK123456',current:{location:'x',status:'y'},events:[]}}}, 'full tag in bag_journey card'],
 ['EnvelopeAgentCard', {v:1,type:'agent.card',id:'m-5',session_id:'s-9fQ2xLmA7kWp3RtZ',turn_id:'t-1',ts:'2026-12-20T10:15:03Z',payload:{card_id:'c-1',kind:'directions',title:'Desk',data:{place:'Desk',description:'Go left',passenger_name:'Jane'}}}, 'name in directions card'],
 ['EnvelopeAgentMessage', {v:1,type:'agent.message',id:'m-9',session_id:'s-9fQ2xLmA7kWp3RtZ',turn_id:'t-4',ts:'2026-12-20T10:17:02Z',payload:{text:'x',kind:'admin',spoken:false}}, 'unknown reply kind'],
 ['EnvelopeUserMessage', {v:2,type:'user.message',id:'u-1',ts:'2026-12-20T10:15:00Z',payload:{text:'hi'}}, 'wrong protocol version'],
];
const E = (type, payload, extra={}) => ({v:1,type,id:'m-1',session_id:'s-9fQ2xLmA7kWp3RtZ',ts:'2026-12-20T10:15:03Z',payload,...extra});
neg.push(
 ['EnvelopeAgentStop', E('agent.stop',{reason:'x'},{turn_id:'t-4'}), 'agent.stop with payload'],
 ['EnvelopeScanRequest', E('scan.request',{request_id:'r-3',nonce:'Zk3pQ8vN2mLx7RtYw4sBcA',reason:'bag_lookup',expires_in_s:120,attempts_left:3},{turn_id:'t-2'}), 'scan.request without allow_manual'],
 ['EnvelopeVoiceTranscript', E('voice.transcript',{text:'hi',final:false}), 'transcript without utterance_id'],
 ['EnvelopeAgentCard', E('agent.card',{card_id:'c-1',kind:'directions',title:'Desk',data:{place:'Desk',description:'Left',map_ref:'https://evil.example/x.png'}},{turn_id:'t-1'}), 'map_ref as a URL'],
 ['EnvelopeAgentCard', E('agent.card',{card_id:'c-1',kind:'belt_status',title:'Belt',data:{belt:'07',state:'idle',flights:[]}},{turn_id:'t-1'}), 'belt with leading zero'],
 ['EnvelopeAgentCard', E('agent.card',{card_id:'c-1',kind:'delayed_report',title:'Report',data:{reference:'DXBEK12345',status:'open',created_at:'2026-12-20T10:00:00Z',next_step:'x'}},{turn_id:'t-1'}), 'report card without tag_suffix'],
);
const pos = [
 ['EnvelopeScanWithdrawn', E('scan.withdrawn',{request_id:'r-3',reason:'superseded'},{turn_id:'t-2'}), 'scan.withdrawn'],
 ['EnvelopeScanRejected', E('scan.rejected',{reason:'limit_reached',attempts_left:0},{turn_id:'t-2'}), 'limit_reached without request_id'],
 ['EnvelopeAgentCard', E('agent.card',{card_id:'c-2',kind:'flight_belt',title:'EK650',data:{flight:'EK650',airline:'Emirates',origin:'DXB',status:'landed'}},{turn_id:'t-1'}), 'flight card, belt not assigned'],
 ['EnvelopeAgentCard', E('agent.card',{card_id:'c-3',kind:'checked_bags',title:'Bags',data:{tag_suffix:'3456',bags_on_booking:2,checked_to:'SYD',through_checked:true}},{turn_id:'t-1'}), 'checked_bags card'],
 ['EnvelopeAgentCard', E('agent.card',{card_id:'c-4',kind:'bag_journey',title:'Bag',data:{tag_suffix:'3456',current:{location:'DXB',status:'rushed'},events:[],exception:{type:'rush',next_flight:'EK652'}}},{turn_id:'t-1'}), 'journey with exception'],
 ['EnvelopeAgentMessage', E('agent.message',{text:'Goodbye. Tap the screen to start a new conversation.',kind:'goodbye',spoken:true},{turn_id:'t-kb-3'}), 'goodbye from kiosk-backend'],
 ['EnvelopeAgentStop', E('agent.stop',{},{turn_id:'t-4'}), 'agent.stop'],
];
for (const [n,msg,why] of pos){ const val=v(n); const ok=val(msg); if(!ok) fail++; console.log(ok?'PASS':'FAIL','accepts:',why, ok?'':JSON.stringify(val.errors)); }
for (const [n,msg,why] of neg){ const ok=!v(n)(msg); if(!ok) fail++; console.log(ok?'PASS':'FAIL','rejects:',why); }
console.log(fail? `${fail} FAILED` : 'ALL PASS'); process.exit(fail?1:0);
