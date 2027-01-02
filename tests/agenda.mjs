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

const {routineStatus,routineWeek}=await import("../custom_components/homemate/frontend/routines.js");
const routine={text:"Privat huskepunkt",repeat:"week",period:"morning",done:"2027-01-01"};
host.prefs.routines=[routine];
assert.equal(routineStatus(host,{day:"2027-01-01",time:"08:00"}),"Morgen · dagens rutine klaret");
assert.equal(routineStatus(host,{day:"2027-01-02",time:"08:00"}),"");
assert.equal(routineStatus(host,{day:"2027-01-04",time:"08:00"}),"Morgen · 1 tilbage i din rutine");
assert.equal(routineStatus(host,{day:"2027-01-04",time:"18:00"}),"");
routine.period="evening";
assert.equal(routineStatus(host,{day:"2027-01-04",time:"18:00"}),"Aften · 1 tilbage i din rutine");
assert.deepEqual(routineWeek(host,"2027-03-26"),[]);
host.prefs.routineWeek=true;
const spring=routineWeek(host,"2027-03-26");
assert.deepEqual(spring.map(r=>r.day),["2027-03-26","2027-03-29","2027-03-30","2027-03-31","2027-04-01"]);
assert(!JSON.stringify(spring).includes(routine.text));
host.wall=true;
assert.deepEqual(routineWeek(host,"2027-03-26"),[]);
assert.equal(routineStatus(host,{day:"2027-01-04",time:"18:00"}),"");

const {schedule,assess}=await import("../custom_components/homemate/frontend/calendar.js");
const school="calendar.school",missing="calendar.missing";
const weekHost={prefs:{busy:{count:2},sources:{[school]:{visible:true,private:true},[missing]:{visible:true}}},
  h:{config:{time_zone:"Europe/Copenhagen"},connection:{},user:{id:"A"},states:{[school]:{state:"on"}}}};
const schoolEvents=["2027-03-26","2027-03-29","2027-03-29"].map(day=>({
  summary:"Privat skole",start:{dateTime:day+"T07:00:00Z"},end:{dateTime:day+"T08:00:00Z"}
}));
let reads=0;
weekHost.h.callApi=async()=>{reads++;return schoolEvents;};
const loadWeek=()=>schedule(weekHost,{day:"2027-03-26"});
const schoolWeek=await loadWeek();
assert.equal(schoolWeek.errors.length,1);
assert.deepEqual(schoolWeek.rows.map(r=>r.time),["08:00","09:00","09:00"]);
assert(!JSON.stringify(schoolWeek).includes("Privat skole"));
assert(assess(weekHost.prefs,"2027-03-29",schoolWeek.rows).busy);
await loadWeek();
assert.equal(reads,1);
weekHost.h.connection={};
await loadWeek();
assert.equal(reads,2);
weekHost.h.config.time_zone="UTC";
assert.equal((await loadWeek()).rows[0].time,"07:00");
weekHost.h.connection={};
weekHost.h.callApi=()=>new Promise(resolve=>{release=resolve;});
const delayed=loadWeek();
weekHost.prefs.sources[school].visible=false;
release(schoolEvents);
assert.deepEqual((await delayed).rows,[]);
console.log("Skole, sommertid, utilgængelig kilde, forbindelsesskift og fravalg under hentning OK");
