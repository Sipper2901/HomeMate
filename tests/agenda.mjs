import assert from "node:assert/strict";
import {personalAgenda} from "../custom_components/homemate/frontend/books.js";

const stamp={day:"2027-01-02"};
const rows=Array.from({length:500},(_,i)=>({key:String(i),name:"Pasning "+i,date:stamp.day,kind:"Foder"}));
const payload=JSON.stringify({value:rows});
let calls=0, values=0, bytes=0;
const host={prefs:{enabled:{petmate:true,carmate:true}},h:{connection:{},user:{id:"A"},async callWS(m){
  assert.equal(m.type,"frontend/get_user_data");
  calls++;
  values+=rows.length;
  bytes+=Buffer.byteLength(payload);
  return JSON.parse(payload);
}}};
const start=performance.now();
for(let i=0;i<20;i++){
  host.prefs.enabled.carmate=i%2===0;
  const data=await personalAgenda(host,stamp);
  assert.equal(data.today.length,i%2===0?1000:500);
  assert.equal(data.week.length,data.today.length);
}
console.log({calls,values,bytes,ms:performance.now()-start});
assert.equal(calls,11);
host.prefs.enabled.carmate=true;
host.h.callWS=async()=>{throw Error()};
const partial=await personalAgenda(host,stamp);
assert.equal(partial.today.length,500);
assert.equal(partial.error,true);
host.h.user={id:"B"};
assert.equal((await personalAgenda(host,stamp)).today.length,0);
host.h.callWS=async()=>({value:[]});
assert.equal((await personalAgenda(host,stamp)).error,false);
let release;
host.h.connection={};
host.prefs.enabled.carmate=false;
host.h.callWS=()=>new Promise(resolve=>{release=resolve});
const pending=personalAgenda(host,stamp);
host.rights=[];
host.h.callWS=async()=>({value:[]});
await personalAgenda(host,stamp);
release({value:rows});
assert.equal((await pending).today.length,0);
host.prefs.enabled.petmate=false;
host.h.callWS=()=>assert.fail("Skjult kilde");
assert.equal((await personalAgenda(host,stamp)).error,false);

const {routineStatus}=await import("../custom_components/homemate/frontend/routines.js");
const routine={text:"Privat huskepunkt",repeat:"week",period:"morning",done:"2027-01-01"};
host.prefs.routines=[routine];
assert.equal(routineStatus(host,{day:"2027-01-01",time:"08:00"}),"Morgen · dagens rutine klaret");
assert.equal(routineStatus(host,{day:"2027-01-02",time:"08:00"}),"");
assert.equal(routineStatus(host,{day:"2027-01-04",time:"08:00"}),"Morgen · 1 tilbage i din rutine");
assert.equal(routineStatus(host,{day:"2027-01-04",time:"18:00"}),"");
routine.period="evening";
assert.equal(routineStatus(host,{day:"2027-01-04",time:"18:00"}),"Aften · 1 tilbage i din rutine");
host.wall=true;
assert.equal(routineStatus(host,{day:"2027-01-04",time:"18:00"}),"");
