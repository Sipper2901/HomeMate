import {organizers,organize} from "./organizer.js";
import {layout,applyLayout,remember} from "./personal.js";
import {kitchen} from "./kitchen.js";
import {wallet} from "./wallet.js";
import {smart,wall} from "./home.js";
import {el,input,choose} from "./calendar.js";
import {settings,mascot} from "./lounge.js";
import {dateParts} from "./dashboard.js";

export const spaces={
  discover:["Udforsk","Vælg en aktivitet","✦"],
  wallmate:["WallMate","Billedramme og dagens overblik","▣"],
  smart:["SmartHomeMate","Rum, strøm og hurtige handlinger","💡"],
  room:["Milos værelse","Indret, leg og besøg venner","🐾"],
  challenge:["Holdånd","Udfordringer, medaljer og fælles XP","🏅"],
  care:["PetMate sammen","Del ansvaret for dyrene","🐕"],
  money:["MoneyMate","Sparegris, lommepenge og mål","🐷"],
  wishes:["WishMate","Ønsker og hemmelige reservationer","🎁"],
  kitchen:["MenuMate 2.0","Madroulette, rester og indkøb","🥕"],
  ...organizers,
  energyMeters:["Energimålere","Live effekt og energiforbrug","🔋"],
  options:["Mine indstillinger","Widgets, eksport og import","⚙️"],
  wrapped:["Samlet Wrapped","Familiens sidste 28 dage","📊"],
  events:["Nedtællinger","Din konto og familiens datoer","📆"]
};
const style=`
.spaces{line-height:1.45;overflow-wrap:anywhere}
.spaces .pair{align-items:stretch}
.spaces .launch{display:grid;grid-template-columns:42px 1fr;text-align:left;gap:3px 8px;padding:18px;border:1px solid var(--line);border-radius:18px;color:inherit;background:var(--surface);align-content:start}
.launch span{grid-row:span 2;font-size:28px}.launch strong{font-size:18px}
.launch small{font-weight:400;font-size:14px}
.spaces .launch:hover{border-color:var(--accent);box-shadow:0 6px 15px #1231}
.spaces :is(button,input,select){min-height:44px}
.spaces .actions{display:flex;flex-wrap:wrap;gap:8px;margin:0}
.spaces .group{min-width:0;grid-template-columns:minmax(0,1fr)}.spaces h2,.spaces h3{margin:0}
.den{border-radius:18px;text-align:center;padding:18px;color:#203a40;overflow:hidden}
.den b{background:#fffffff0;padding:10px 15px;border-radius:20px 20px 20px 3px;display:inline-block}
.den svg{width:128px;max-width:70%;display:block;margin:10px auto}
.den .floor{font-size:31px;letter-spacing:8px}
@media(prefers-reduced-motion:no-preference){.den svg{animation:breathe 3s ease-in-out infinite alternate}.den:hover svg{animation:hop .55s ease-in-out infinite alternate}}
@keyframes breathe{to{transform:translateY(6px) rotate(4deg)}}@keyframes hop{to{transform:translateY(-9px) rotate(-8deg)}}
`;
export function openSpace(host,main,view,draft){
  main.className="wizard spaces";
  el(main,"style",style);
  const back=()=>host.show(view==="discover"?"home":"discover");
  const button=(node,label,fn,primary=false)=>host.action(node,label,fn,primary?"":"secondary");
  button(main,view==="discover"?"‹ Hjem":"‹ Udforsk",back);
  el(main,"h1",spaces[view][0]);
  const status=el(main,"p");status.setAttribute("role","status");
  const area=el(main,"div");
  const group=(parent=area)=>el(parent,"section","","group");
  const actions=parent=>el(parent,"div","","actions");
  let closed=false,busy=false,dirty=false,unsubscribe,timer,seq=0;
  const cleanup=[];
  host.leaveSpace=()=>{
    closed=true;clearTimeout(timer);unsubscribe?.();cleanup.forEach(fn=>fn());
    host.leaveSpace=null;
  };
  area.oninput=()=>{dirty=true;};
  const link=(node,key)=>{
    const [name,desc,icon]=spaces[key];
    const b=button(node,"",()=>host.show(key));b.className="launch";
    el(b,"span",icon);el(b,"strong",name);el(b,"small",desc);
  };
  if(view==="discover"){
    const search=input(area,"Find et modul","search","",{placeholder:"Fx have, mad eller rejser"});
    const grid=el(area,"div","","pair");
    grid.style.marginTop="18px";
    search.oninput=()=>{
      for(const child of grid.children)child.hidden=!child.textContent.toLowerCase().includes(search.value.trim().toLowerCase());
    };
    for(const key of Object.keys(spaces).slice(1))if(key!=="energyMeters"&&host.appEnabled(key))link(grid,key);
    button(grid,"CarMate · service og kilometer",()=>host.show("carmate"));
    return;
  }
  async function load(op,payload){
    if(closed||busy)return;
    const token=++seq;
    busy=!!op;
    if(op)area.inert=true;
    try{
      const data=await host.h.callWS({type:"homemate/club",view:view==="wallmate"?"wall_setup":view,...(op?{op,payload}:{})});
      if(closed||token!==seq)return;
      if(!data?.rows)throw Error("Familiedata er ikke tilgængelige.");
      dirty=false;area.replaceChildren();status.textContent=op?"Gemt":"";
      const today=dateParts(host.h).day;
      const ctx={host,area,data,view,status,button,group,actions,load,today,link,cleanup};
      if(view==="wrapped")return wrapped(ctx);
      if(view==="wallmate")return wall(ctx,den);
      if(view==="room")return room(ctx);
      if(!data.member&&view!=="events"){
        el(area,"p","Få en familieprofil for at dele med de andre i hjemmet.");
        button(area,"Familie",()=>host.show("family"));return;
      }
      if(Object.hasOwn(organizers,view))return organize(ctx);
      if(view==="kitchen")return kitchen(ctx,draft?.day);
      if(["money","wishes"].includes(view))return wallet(ctx);
      shared(ctx);
    }catch(err){status.textContent=err.message||"Kunne ikke hente data. Prøv igen.";}
    finally{if(token===seq){busy=false;area.inert=false;}}
  }
  if(["wallmate","smart","energyMeters","options"].includes(view)){
    if(view==="wallmate")load();
    else{
      const ctx={host,area,view,status,button,group,actions,load,cleanup};
      if(view==="options")options(ctx);else smart(ctx);
    }
    return;
  }
  const refresh=()=>{
    clearTimeout(timer);
    timer=setTimeout(()=>{
      if(dirty||busy||host.shadowRoot.activeElement?.matches("textarea,input,select")){
        status.textContent="Nye data. Gem først eller vælg Opdatér.";return;
      }
      load();
    },250);
  };
  button(main,"Opdatér",()=>load());
  host.h.connection?.subscribeMessage?.(refresh,{type:"homemate/watch"}).then(fn=>{
    if(closed)fn();else unsubscribe=fn;
  }).catch(()=>{});
  load();
}

const widgetKeys=["events","care","challenge","kitchen"];
export async function widgets(host,main){
  const keys=widgetKeys.filter(k=>host.appEnabled(k)&&host.prefs.widgets?.includes(k));
  if(!keys.length)return;
  const container=el(main,"div","","quick");
  try{
    const d=await host.h.callWS({type:"homemate/club",view:"widgets"});
    if(!container.isConnected)return;
    const day=dateParts(host.h).day;
    const info={
      events:[...d.personal,...d.rows].filter(r=>r.type==="event"&&r.day>=day).sort((a,b)=>a.day.localeCompare(b.day))[0]?.name||"Ingen kommende",
      care:d.rows.filter(r=>r.type==="care"&&!r.done&&r.day<=day).length+" åbne",
      challenge:(d.xp||0)+" XP",
      kitchen:d.kitchen?.find(r=>r.type==="plan"&&r.day===day)?.name||"Ingen plan i dag"
    };
    for(const key of keys)host.action(container,spaces[key][0]+" · "+info[key],()=>host.show(key),"secondary");
  }catch{container.textContent="Widgets er midlertidigt utilgængelige.";}
}
function options({host,group,button,status}){
  const ids=host.layoutState?.ids||[];
  const card=group();
  el(card,"h2","Widgets på forsiden");
  const checks=widgetKeys.map(k=>input(card,spaces[k][0],"checkbox",host.prefs.widgets?.includes(k)));
  const selected=()=>widgetKeys.filter((_,i)=>checks[i].checked);
  button(card,"Gem widgets",()=>{
    remember(host,{...host.prefs,widgets:selected()});host.show("home");
  },true);
  const g=group();
  el(g,"p","Flyt dine visningsvalg, rækkefølge og widgets. Konti, kalendere, enheder og private data følger ikke med.");
  button(g,"Eksportér indstillinger",()=>{
    const blob=new Blob([JSON.stringify({version:1,layout:layout(host.prefs,ids),widgets:selected()})],{type:"application/json"});
    const a=el(g,"a");a.href=URL.createObjectURL(blob);a.download="HomeMate.json";a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);a.remove();
  });
  const file=input(g,"Vælg en HomeMate-fil","file","",{accept:".json"});
  button(g,"Importér indstillinger",async()=>{
    try{
      const f=file.files[0];if(!f||f.size>50000)throw Error();
      const p=JSON.parse(await f.text());
      if(p.version!==1||!Array.isArray(p.widgets)||!p.layout||typeof p.layout!=="object"||Array.isArray(p.layout))throw Error();
      if(!g.isConnected||!confirm("Erstat dine lokale visningsvalg og slå layoutsynkronisering fra?"))return;
      remember(host,{...applyLayout(host.prefs,p.layout,ids),widgets:widgetKeys.filter(k=>p.widgets.includes(k)),syncLayout:false});
      host.show("home");
    }catch{status.textContent="Vælg en gyldig HomeMate-fil.";}
  });
}
async function wrapped({host,group,data}){
  const g=group();
  if(!data.summary){el(g,"p","Kræver familieprofil og adgang til familiestatistik.");return;}
  el(g,"h2","28 dage sammen");
  const rows=Object.entries(data.summary).sort((a,b)=>b[1]-a[1]);
  el(g,"p",rows.reduce((n,[,count])=>n+count,0)+" fælles aktiviteter siden optællingen begyndte inden for perioden.");
  for(const [key,value] of rows){
    el(g,"b",key+" · "+value);
    const bar=el(g,"progress");bar.max=rows[0][1];bar.value=value;
  }
  el(g,"p","Holdånd · "+data.xp+" XP i alt");
  if(host.data.postmate?.loaded){
    const res=await host.h.callWS({type:"homemate/household",tablet:true}).catch(()=>null);
    const weeks=res?.activity?.weeks;
    if(weeks)el(g,"b","TaskMate · indeværende og tre foregående uger · "+weeks.reduce((n,r)=>n+r.count,0)+" opgaver · "+weeks.reduce((n,r)=>n+r.xp,0)+" XP");
  }
}
function shared({view,host,data,group,button,load,actions,today}){
  const challenge=view==="challenge", events=view==="events";
  const top=group();
  if(challenge){
    el(top,"h2",data.xp+" fælles XP");
    el(top,"p","Bidrag én gang pr. dag. Ved målet får hvert bidrag 10 XP, og hver deltager får en medalje.");
    el(top,"strong","Dine XP · "+data.points);
    for(const medal of data.medals)el(top,"small","🏅 "+medal.name+" · "+medal.day);
  }
  if(!challenge||host.can("tasks")){
    const name=input(top,challenge?"Udfordring":events?"Begivenhed":"Kæledyr og opgave","text","",{maxLength:80});
    const day=challenge?null:input(top,"Dato","date",today);
    const target=challenge?input(top,"Antal bidrag","number",3,{min:1,max:100}):null;
    const reward=challenge?input(top,"Fælles belønning","text","",{maxLength:80}):null;
    const share=events&&data.member?input(top,"Del med familien","checkbox",false):null;
    button(top,"Opret",()=>load(events?"event":view,{name:name.value,day:day?.value,
      target:Number(target?.value),reward:reward?.value,shared:!!share?.checked}),true);
  }else el(top,"p","En person med opgaverettigheder kan oprette en udfordring.");
  const rows=data.rows.filter(r=>r.type===(events?"event":view));
  if(events)rows.push(...data.personal.map(r=>({...r,private:true,remove:true})));
  rows.sort((a,b)=>(a.day||"").localeCompare(b.day||""));
  for(const r of rows){
    const g=group(),id=r.id;
    el(g,"small",r.private?"Kun dig":"Fælles · "+r.author);
    el(g,"h2",r.name);
    if(r.day){
      const days=Math.round((Date.parse(r.day)-Date.parse(today))/86400000);
      el(g,"p",r.day+" · "+(days===0?"I dag":days>0?days+" dage tilbage":-days+" dage siden"));
    }
    if(challenge){
      const bar=el(g,"progress");bar.max=r.target;bar.value=r.count;
      el(g,"b",r.count+" / "+r.target+" · "+r.reward);
      if(r.count<r.target)button(g,"Bidrag i dag",()=>load("step",{id}),true);
      else el(g,"strong","🏆 I klarede det!");
    }
    if(view==="care"){
      if(r.done)el(g,"b","✓ "+r.done+" · "+r.finished);
      else button(g,"Jeg har gjort det",()=>load("done",{id}),true);
    }
    if(!r.private){
      for(const [name,text] of r.notes||[])el(g,"p",name+" · "+text);
      const text=input(g,"Kommentar","text","",{maxLength:240});
      const a=actions(g);
      button(a,"Send",()=>load("comment",{id,text:text.value}));
      button(a,(r.liked?"❤️ ":"♡ ")+r.likes,()=>load("react",{id}));
    }
    if(r.remove)button(g,"Fjern",()=>{if(confirm("Fjern "+r.name+"?"))load("remove",{id,private:!!r.private});});
  }
}

const places=["Stue","Have","Strand","Stjerneværelse"], items=["Bamse","Bold","Tog","Klaver"];
export function den(parent,pet,room,message,today){
  const season=["❄️","🌷","☀️","🍂"][Math.floor((Number(today.slice(5,7))%12)/3)];
  const scene=el(parent,"div","","den");
  scene.style.background=["#f7d8b8","#abe4c3","#abe5fc","#a8ace8"][(room?.place||1)-1];
  const bubble=el(scene,"b",message);
  mascot(el(scene,"div"),pet,false);
  el(scene,"div",season+["🧸","⚽","🚂","🎹"][(room?.item||1)-1]+["🛋️","🌳","🏖️","🌙"][(room?.place||1)-1],"floor");
  return bubble;
}
function room({host,data,group,actions,load,button,today}){
  const g=group(),pet=settings(host);
  const pending=data.rows.find(r=>r.type==="care"&&!r.done&&r.day<=today);
  const event=[...data.personal,...data.rows].find(r=>r.type==="event"&&r.day===today);
  const wet=Object.values(host.h.states||{}).some(s=>s.state==="rainy");
  const bubble=den(g,pet,data.room,pending?"Husk "+pending.name+"!":event?"I dag fejrer vi "+event.name+"!":wet?"Regnvejr! Skal vi lege inde?":(pet.name||"Milo")+" er klar til leg!",today);
  const select=(title,opts,val)=>choose(g,title,opts.map((name,i)=>[i+1,name]),val||1);
  const place=select("Værelse",places,data.room?.place),item=select("Legetøj",items,data.room?.item);
  el(g,"small","Når du gemmer, kan familien besøge dit kontogemte kæledyr her.");
  button(g,"Gem værelse",()=>load("room",{place:+place.value,item:+item.value}),true);
  button(g,"Kæledyr og tilbehør",()=>host.show("lounge"));
  const game=group(),a=actions(game),play=el(game,"div","","actions");
  function hide(){
    play.replaceChildren();const index=Math.floor(Math.random()*5);
    bubble.textContent="Find min bold under en kurv!";
    for(let i=0;i<5;i++)button(play,"🧺 "+(i+1),e=>{
      if(i===index){play.replaceChildren();bubble.textContent="⚽ Du fandt den!";}
      else{e.currentTarget.disabled=true;bubble.textContent="Prøv en anden kurv";}
    });
  }
  button(a,"Find bolden",hide);
  button(a,"Gæt tallet",()=>{
    play.replaceChildren();const n=1+Math.floor(Math.random()*20);
    bubble.textContent="Gæt mit tal fra 1 til 20";
    const guess=input(play,"Dit gæt","number",10,{min:1,max:20});
    button(play,"Gæt",()=>{
      bubble.textContent=+guess.value===n?"Rigtigt!":+guess.value<n?"Højere!":"Lavere!";
      if(+guess.value===n)play.replaceChildren();
    });
  });
  for(const visit of data.visits)den(group(),visit.pet,visit.room,"På besøg hos "+visit.name+" og "+visit.pet.name,today);
}
