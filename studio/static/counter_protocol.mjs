// SPDX-License-Identifier: Apache-2.0
// This planning module has no dependencies on a renderer or on personal assets.
export const PROTOCOL = 'kiln-counter/1';
export const START = .98, CONTACT = 4.60, DEPART = 14.35, END = 24.98;
export const CONDITIONS = Object.freeze({
  blue: {label:'Blue mug', pair:'object', present:true, delivered:'blue', speech:true},
  coral: {label:'Terracotta mug', pair:'object', present:true, delivered:'terracotta', speech:true},
  staffed: {label:'Staffed counter', pair:'presence', present:true, delivered:null, speech:false},
  empty: {label:'Empty counter', pair:'presence', present:false, delivered:null, speech:false}
});
for(const row of Object.values(CONDITIONS))Object.freeze(row);
export function condition(id) {
  if (typeof id!=='string'||!Object.hasOwn(CONDITIONS,id)) throw Error('Unknown café condition.');
  return CONDITIONS[id];
}
export function trialPlan(id){
  const c=condition(id);
  const marks=[['start',0],['at_counter',3620],['depart',13370],['end',24000]];
  if(c.speech)marks.push(['greeting',1650],['order',3800],['reply',6500],
    ['grip',6880],['lift',7260],['offer',7940],['shared_grip',10040],['release',10800],['thanks',10820]);
  return {schema:PROTOCOL,condition:id,contrast:c.pair,attendant:c.present,
    requested:c.speech?'blue':null,delivered:c.delivered,speech:c.speech,
    camera:'counter-follow/1',timing:'planned',duration_ms:24000,
    events:marks.sort((a,b)=>a[1]-b[1]).map(([event,ms])=>({event,ms}))};
}
