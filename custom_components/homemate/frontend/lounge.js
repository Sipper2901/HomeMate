import {routines,routineStatus} from "./routines.js";
import {mood,playroom} from "./play.js";
import {zoo,animalPicker} from "./zoo.js";
import {records} from "./books.js";
import {save as savePrefs} from "./calendar.js";
import {el,input,nextDay,dayName,schedule,calendars,assess} from "./calendar.js";
import {mealForDay,shoppingStatus} from "./kitchen.js";
import {weatherNames} from "./personal.js";
import {dateParts,minuteOfDay} from "./dashboard.js";

export const loungeStyle=`
.milo[hidden]{display:none}
.milo{display:flex;align-items:center;text-align:left;gap:14px;width:100%;margin:0 0 16px;padding:12px 18px;border:1px solid var(--line);border-radius:20px;background:linear-gradient(115deg,color-mix(in srgb,var(--accent) 15%,var(--surface)),var(--surface));color:inherit;justify-content:start;overflow-wrap:anywhere}
.milo svg{width:72px;flex:none}
.milo span{display:grid;gap:5px}
@media(prefers-reduced-motion:no-preference){
.milo svg{animation:breathe 4s ease-in-out infinite}
@keyframes breathe{50%{transform:translateY(-4px) rotate(3deg)}}
.wrapped{animation:arrive .4s ease-out}
@keyframes arrive{from{transform:translateY(12px);opacity:0}}
}
.nightclock{border:0;width:100%;height:100%;max-width:none;max-height:none;position:fixed;inset:0;z-index:100;background:radial-gradient(ellipse at 75% 30%,var(--sky),#071525 85%);color:white;display:grid;align-content:center;justify-items:center;gap:20px}
.nightclock b{font-size:clamp(54px,16vw,170px);letter-spacing:-.06em}
.rack{display:grid;gap:5px;padding:10px;border-radius:14px;background:#172634}
.rack button{background:#273c4d;color:white;justify-content:start;text-align:left;gap:12px;border-radius:5px}
.rack i{width:10px;height:10px;border-radius:50%;background:currentColor;box-shadow:0 0 10px;flex:none}
`;

const voices=["Venlig","Jysk","Butler","Dramatisk"];
const hats=["","🎩","👑","🌱"];
export function settings(host){
  try{return JSON.parse(localStorage.getItem(host.prefKey+".milo"))||{};}catch{return {};}
}

const animals=[
  {name:"Kat",sound:"Mrrrr",head:"M12 52Q10 35 16 17L36 29Q50 25 64 29L84 17Q90 35 88 52Q92 85 50 86Q8 85 12 52",
    detail:'<path d="M22 60L5 56M22 66L6 69M78 60L95 56M78 66L94 69" stroke="#483447" stroke-width="2.5"/>'},
  {name:"Hund",sound:"Vov!",ears:'<path d="M35 30Q7 14 3 56Q9 74 25 54M65 30Q93 14 97 56Q91 74 75 54" fill="#946049"/>',
    detail:'<path d="M44 65v5a6 6 0 0 0 12 0v-5" fill="#fa8494"/><ellipse cx="50" cy="58" rx="8" ry="5" fill="#483447"/>'},
  {name:"Kanin",sound:"Snus snus",ears:'<ellipse cx="31" cy="25" rx="11" ry="30" transform="rotate(-16 31 25)"/><ellipse cx="69" cy="25" rx="11" ry="30" transform="rotate(16 69 25)"/>',
    detail:'<path d="M44 55h12l-6 7Z" fill="#cf667d"/><path d="M46 66v7h8v-7" fill="white" stroke="#483447" stroke-width="2"/>'},
  {name:"Bjørn",sound:"Brum!",ears:'<circle cx="23" cy="30" r="15"/><circle cx="77" cy="30" r="15"/><g fill="#946049" stroke="none"><circle cx="23" cy="30" r="9"/><circle cx="77" cy="30" r="9"/></g>',
    detail:'<ellipse cx="50" cy="57" rx="8" ry="5" fill="#483447"/>'},
  {name:"Ræv",sound:"Yip yip!",head:"M15 45L9 9L37 29Q50 24 63 29L91 9L85 45L96 60L50 89L4 60Z",
    detail:'<path d="M17 57L50 85L83 57Q64 53 50 71Q36 53 17 57" fill="#fff1d2"/><ellipse cx="50" cy="69" rx="7" ry="5" fill="#483447"/>'}
];
const colors=["#ffb365","#d39973","#bcc7d6","#fff9ed","#e9accc","#8bdbbd","#b7a5ed"];
function animalOf(p){
  if(p.symbol)return {name:p.animal,icon:p.symbol,sound:"Mere, tak!"};
  if(typeof p.animal==="number")return animals[p.animal]||animals[0];
  return animals.find(a=>a.name===p.animal)||zoo.find(a=>a.name===p.animal)||animals[0];
}
const nameOf=p=>p.name?.trim()||"Milo";
export async function fetchPet(host){
  const key=host.prefKey+".milo";
  try{
    const previous=localStorage.getItem(key);
    const pet=await host.h.callWS({type:"homemate/pet"});
    if(pet?.animal && localStorage.getItem(key+".remote")!==JSON.stringify(pet) && key===host.prefKey+".milo" && previous===localStorage.getItem(key)){
      localStorage.setItem(key,JSON.stringify({...settings(host),symbol:"",...pet}));
      localStorage.setItem(key+".remote",JSON.stringify(pet));
    }
  }catch{/* Keep the existing browser profile when offline. */}
}
export const petName=host=>nameOf(settings(host));

export function mascot(node,p,sleep){
  const animal=animalOf(p);
  if(animal.icon){
    node.innerHTML=`<svg viewBox="0 0 100 104" aria-hidden="true">
      <circle cx="50" cy="57" r="44" fill="${colors[p.color]||colors[0]}" stroke="#483447" stroke-width="3"/>
      <text x="50" y="79" font-size="61" text-anchor="middle"></text>
      <text x="50" y="33" font-size="31" text-anchor="middle">${hats[p.hat]||""}</text>
      ${sleep?'<text x="76" y="23" font-size="15" font-weight="bold" fill="currentColor">Zz</text>':""}
    </svg>`;
    node.querySelector("text").textContent=animal.icon;
    return;
  }
  node.innerHTML=`<svg viewBox="0 -9 100 101" aria-hidden="true">
    <g fill="${colors[p.color]||colors[0]}" stroke="#483447" stroke-width="4" stroke-linejoin="round">
      ${animal.ears||""}
      <path d="${animal.head||"M15 55C15 12 85 12 85 55Q87 86 50 86Q13 86 15 55"}"/>
    </g>
    ${animal.name==="Ræv"?"":'<ellipse cx="50" cy="65" rx="23" ry="16" fill="#fff1d2"/>'}
    ${animal.detail}
    <path d="${sleep?"M26 50q6 6 12 0m24 0q6 6 12 0":"M32 46v6M68 46v6"}M44 62q3 6 6 0q3 6 6 0" fill="none" stroke="#483447" stroke-width="4" stroke-linecap="round"/>
    <text x="50" y="33" font-size="32" text-anchor="middle"></text></svg>`;
  node.querySelector("text").textContent=hats[p.hat]||"";
}

export function briefing(host,node,data,stamp){
  const p=settings(host);
  const evening=parseInt(stamp.time)>=18;
  const active=r=>r.app==="family_week"||host.data[r.app]?.loaded||host.prefs.enabled?.[r.app]||
    (r.app==="calendar"&&(host.prefs.sources?.[r.entity]?.visible||host.prefs.calendar===r.entity));
  const next=new Date(stamp.day+"T12:00Z");
  next.setUTCDate(next.getUTCDate()+1);
  const day=evening?next.toISOString().slice(0,10):stamp.day;
  const rows=[...(data.today||[]).filter(r=>!evening||r.level==="now"),
    ...(data.week||[]).filter(r=>r.day===day)].filter(active);
  for(const r of data.today||[])if(r.app==="petmate"&&r.linked&&active(r)&&!rows.includes(r))rows.push(r);
  if(host.prefs.tips?.day){
    const now=minuteOfDay(stamp);
    const rank=r=>r.level==="now"?0:(r.app==="calendar"&&r.interval||r.family==="rides")?1:r.linked?2:r.app==="postmate"?3:4;
    for(let i=rows.length-1;i>=0;i--){
      const r=rows[i];
      if(r.app==="calendar"&&r.day===stamp.day&&r.interval?.[1]<=now)rows.splice(i,1);
    }
    const start=r=>r.interval?.[0]??(r.time?minuteOfDay(r):1440);
    rows.sort((a,b)=>rank(a)-rank(b)||start(a)-start(b));
  }else rows.sort((a,b)=>Number(!!b.linked)-Number(!!a.linked));
  const lines=[...new Set(rows.map(r=>(r.level==="now"?"Nu · ":r.time?r.time+" ":"")+r.text))];
  const routine=routineStatus(host,stamp);
  const weather=host.h.states?.[host.prefs.weather];
  if(weather && weatherNames[weather.state]){
    const {temperature,temperature_unit}=weather.attributes;
    lines.splice(host.prefs.tips?.day?2:rows[0]?.linked?1:0,0,weatherNames[weather.state]+(Number.isFinite(temperature)?" "+temperature+" "+(temperature_unit||"°C"):"")+" lige nu");
  }
  const title=["Her er dit overblik","Det er da til at overskue","Deres program er klar","Situationsrapport fra hovedkvarteret"][p.voice||0];
  const key=JSON.stringify([stamp.time.slice(0,2),host.play,lines,routine,title,p.name,p.animal,p.symbol,p.color,p.hat,evening]);
  if(node.childElementCount&&node.dataset.key===key)return;
  node.dataset.key=key;
  mascot(node,p,parseInt(stamp.time)>=22||parseInt(stamp.time)<6);
  const copy=el(node,"span");
  el(copy,"b",nameOf(p)+" · "+mood(host,node,stamp)+" · "+title+"  ·  "+(evening?"I morgen":"I dag"));
  if(routine)el(copy,"small",routine);
  el(copy,"small",lines.slice(0,2).join("  •  ")+(lines.length>2?"  +"+(lines.length-2):"")||"Ingen punkter at vise");
}

// Genkend kun lokale spørgsmål. Et opslag kræver Enter eller et tryk.
function question(text,stamp){
  const q=text.toLocaleLowerCase("da").replace(/[?.!]+$/,"").replace(/\s+/g," ").trim();
  const match=q.match(/^(hvad skal vi spise|hvad er der til (?:aftensmad|middag)|hvad mangler vi (?:at købe|til aftensmad)|har vi travlt|hvad skal (?:jeg|vi)|hvad står der i kalenderen)(?: (i dag|i aften|i morgen|i overmorgen|på (?:mandag|tirsdag|onsdag|torsdag|fredag|lørdag|søndag)))?$/);
  if(!match)return null;
  const when=match[2]||"i dag";
  const weekday=["søndag","mandag","tirsdag","onsdag","torsdag","fredag","lørdag"].indexOf(when.slice(3));
  const offset=weekday>=0?(weekday-new Date(stamp.day+"T12:00Z").getUTCDay()+7)%7:
    when==="i morgen"?1:when==="i overmorgen"?2:0;
  const meal=/spise|aftensmad|middag|købe/.test(match[1]);
  if(!meal&&when==="i aften")return null;
  return {day:nextDay(stamp.day,offset),meal,busy:match[1]==="har vi travlt"};
}

function ask(host,results,question,stamp){
  const {day,meal,busy}=question;
  if(meal&&!host.appEnabled("kitchen"))return;
  const button=host.action(results,(meal?"Se aftensmad":busy?"Tjek travlhed":"Se aftaler")+" · "+dayName(day),async()=>{
    button.disabled=true;
    results.querySelector("[role=status]")?.remove();
    const answer=el(results,"span","Henter …");
    answer.setAttribute("role","status");
    const {connection}=host.h,account=host.h.user?.id;
    const current=()=>answer.isConnected&&host.h.connection===connection&&host.h.user?.id===account&&!host.wall;
    if(meal){
      const plan=await mealForDay(host,day);
      if(!current())return;
      if(!plan){
        answer.textContent="Madplanen er ikke tilgængelig.";
        button.disabled=false;
        return;
      }
      answer.textContent=plan.name?plan.name+" · "+shoppingStatus(plan.missing):"Der er ingen ret i MenuMate 2.0 den dag.";
      host.action(results,plan.name?"Se indkøbslisten":"Planlæg aftensmad",()=>host.show("kitchen",{day}),"secondary");
    }else{
      const sources=Object.values(calendars(host.prefs)).some(s=>s.visible);
      host.calendarCache=null;
      const {rows,errors}=await schedule(host,stamp).catch(()=>({rows:[],errors:["Kalender"]}));
      if(!current())return;
      const events=rows.filter(r=>r.day===day);
      const state=assess(host.prefs,day,events);
      const manual=host.prefs.busy?.days?.[day];
      const count=events.length===1?"1 aftale":events.length+" aftaler";
      answer.textContent=!sources&&!(busy&&manual)?"Ingen kalendere er valgt.":
        errors.length&&!(busy&&manual)?"Kalenderen er ufuldstændig. Se kendte aftaler på dagen.":
        busy?(state.busy?"Travl dag":"Rolig dag")+" · "+state.reason:count+" i de valgte kalendere";
      if(!sources&&!manual)host.action(results,"Vælg kalendere",()=>host.show("calendars"),"secondary");
      else host.action(results,"Se dagen",()=>{host.selectedDay=day;host.show("days");},"secondary");
    }
    button.remove();
    answer.tabIndex=-1;
    answer.focus();
  });
  button.dataset.question="";
}

export function lounge(host,main,active,spaces={},openRoutines=false){
  main.className="wizard";
  el(main,"h1","Husets hjørne");
  const search=input(main,"Søg i HomeMate","search","",{placeholder:"Fx tænd køkken, madplan eller chat"});
  el(main,"small",host.appEnabled("kitchen")?"Spørg fx “Hvad skal vi spise i morgen?” eller “Har vi travlt på fredag?”":"Spørg fx “Har vi travlt på fredag?”");
  const results=el(main,"div","","actions");
  search.onkeydown=e=>{
    if(e.key==="Enter"&&!e.isComposing&&question(search.value,dateParts(host.h))){
      e.preventDefault();
      results.querySelector("[data-question]")?.click();
    }
  };
  routines(host,main,openRoutines);
  if(host.appEnabled("room"))host.action(main,"Milos værelse",()=>host.show("room"),"secondary");
  const pages={moments:"Nedtællinger, roulette og Wrapped",home:"Hjem",family:"Familie",board:"Familietavle · chat, opslag, afstemninger og Wrapped",
    calendars:"Kalendere",days:"Travle dage",appointment:"Ny aftale",movies:"Film og serier",music:"MusicMate · Spotify, musik, radio og højttalere",
    consoles:"Konsoller",inbox:"NotifyMate",extras:"Personlige moduler",guide:"Kom i gang"};
  for(const [key,[name,desc]] of Object.entries(spaces))pages[key]=name+" · "+desc;
  if(host.can("servers"))pages.servers="ServerMate · serverrack";
  if(host.h.user.is_admin)pages.manage="Moduler";
  if(host.can("automation"))pages.automation="AutomationMate";
  if(host.data.postmate?.loaded)pages.rewardmate="RewardMate";
  for(const id of active)pages[id]=host.nameFor(id);
  search.oninput=()=>{
    results.replaceChildren();
    const q=search.value.trim().toLowerCase();
    if(!q)return;
    const stamp=dateParts(host.h);
    const intent=question(q,stamp);
    if(intent){
      ask(host,results,intent,stamp);
      if(!results.childElementCount)results.textContent="Ingen resultater";
      return;
    }
    for(const [id,title] of Object.entries(pages)){
      if(!host.appEnabled(id))continue;
      if((id+" "+title+" "+(active.includes(id)?host.descriptionFor(id):"")).toLowerCase().includes(q))host.action(results,title,()=>host.show(id),"secondary");
    }
    for(const [id,s] of Object.entries(host.h.states||{})){
      const command=q.match(/^(tænd|sluk) (.+)$/);
      if(command&&/^(light|switch|fan)\./.test(id)&&results.childElementCount<30&&
          (s.attributes?.friendly_name||id).toLowerCase().includes(command[2])){
        host.action(results,(command[1]==="tænd"?"Tænd ":"Sluk ")+(s.attributes?.friendly_name||id),async e=>{
          const b=e.currentTarget;b.disabled=true;
          try{
            await host.h.callService(id.split(".")[0],command[1]==="tænd"?"turn_on":"turn_off",{entity_id:id});
            b.textContent="Sendt ✓";
          }catch{b.textContent="Kunne ikke udføre handlingen";b.disabled=false;}
        });
      }
      const name=s.attributes?.friendly_name||id;
      if((id+" "+name).toLowerCase().includes(q)&&results.childElementCount<40)
        host.action(results,name+" · "+s.state,()=>host.dispatchEvent(new CustomEvent("hass-more-info",
          {detail:{entityId:id},bubbles:true,composed:true})),"secondary");
    }
    if(!results.childElementCount)results.textContent="Ingen resultater";
  };
  if(host.appEnabled("board"))host.action(main,"Åbn familietavlen",()=>host.show("board"));
  const p=settings(host);
  el(main,"h2","Mit kæledyr");
  const pet=el(main,"div","","milo");
  const group=el(main,"div","","group");
  const draw=()=>{
    mascot(pet,p,false);
    const feeling=mood(host,pet,dateParts(host.h));
    el(pet,"b",nameOf(p)+" · "+animalOf(p).name+" · "+(p.pets||0)+" kæl · "+feeling);
    cuddle.textContent="Kæl for "+nameOf(p);
    host.shadowRoot.querySelector("nav [aria-current]").textContent="Søg og "+nameOf(p);
  };
  function save(){
    draw();
    try{localStorage.setItem(host.prefKey+".milo",JSON.stringify(p));}
    catch{el(group,"small","Valget kunne ikke gemmes på enheden.");}
  }
  const cuddle=host.action(group,"",()=>{
    p.pets=(p.pets||0)+1;
    save();
    reward(animalOf(p).sound);
  });
  const reward=playroom(host,group,cuddle,draw);
  const name=input(group,"Kæledyrets navn","text",nameOf(p),{maxLength:24,placeholder:"Milo"});
  name.oninput=()=>{p.name=name.value.trim();save();};
  name.onblur=()=>{name.value=nameOf(p);};
  animalPicker(group,animalOf(p).name,value=>{p.animal=value;p.symbol="";save();},el,input);
  const own=el(group,"details");
  el(own,"summary","Mangler dit dyr?");
  const species=input(own,"Navn på arten","text",p.symbol?p.animal:"",{maxLength:40,placeholder:"Fx axolotl"});
  const symbol=input(own,"Symbol eller emoji","text",p.symbol||"🐾",{maxLength:12});
  host.action(own,"Brug eget dyr",()=>{
    if(!species.value.trim()){species.focus();return;}
    p.animal=species.value.trim();
    p.symbol=symbol.value.trim()||"🐾";
    save();
    host.show("lounge");
  },"secondary");
  draw();
  for(const [key,label,values] of [
    ["color","Pelsfarve",["Gylden","Kanel","Grå","Creme","Rosa","Mint","Lavendel"]],
    ["voice","Personlighed",voices],["hat","Hat",["Ingen","Høj hat","Krone","Spire"]],["avatar","Min TaskMate-avatar",["Ingen","🦊","🐼","🐲","🦉"]]]){
    const select=el(el(group,"label",label),"select");
    values.forEach((v,i)=>select.add(new Option(v,i)));
    select.value=p[key]||0;
    select.onchange=()=>{p[key]=select.selectedIndex;save();};
  }
  el(group,"small","På dyr med emoji ændrer pelsfarven rammen omkring dyret.");
  el(group,"small","Ændringer gemmes her på enheden. Gem på kontoen for at bruge dyret på andre enheder ved næste åbning.");
  const message=el(group,"small");
  message.setAttribute("role","status");
  const sync=host.action(group,"Gem kæledyr på min konto",async()=>{
    sync.disabled=true;
    const {color=0,hat=0,voice=0,avatar=0,symbol=""}=p;
    try{
      await host.h.callWS({type:"homemate/pet",pet:{name:nameOf(p),animal:animalOf(p).name,color,hat,voice,avatar,symbol}});
      message.textContent="Gemt på kontoen.";
    }catch{message.textContent="Kun gemt på denne enhed.";}
    finally{sync.disabled=false;}
  });
  const care=el(main,host.prefs.enabled?.petmate?"div":"details","","group");
  el(care,host.prefs.enabled?.petmate?"h2":"summary","Mit rigtige kæledyr");
  el(care,"small","Knyt opgaver til din virtuelle ven i PetMate. Kun din konto ser dem. Virtuelle kæl tæller aldrig som pasning.");
  host.action(care,host.prefs.enabled?.petmate?"Åbn PetMate":"Aktivér PetMate",()=>{
    if(!host.prefs.enabled?.petmate)savePrefs(host,{enabled:{...host.prefs.enabled,petmate:true}});
    host.show("petmate");
  });
  if(host.prefs.enabled?.petmate){
    records(host,"petmate").then(rows=>{
      if(!care.isConnected)return;
      const today=dateParts(host.h).day;
      const linked=rows.filter(r=>r.real);
      const done=linked.filter(r=>r.completed===today).length;
      if(done)el(care,"b",nameOf(p)+" jubler! "+done+" opgaver klaret i dag ❤️");
      for(const row of linked.filter(r=>!r.done).sort((a,b)=>a.date.localeCompare(b.date)))
        el(care,"span",(row.date<today?"Forsinket":row.date===today?"I dag":row.date)+" · "+row.real+" · "+row.name);
    }).catch(()=>el(care,"small","Opgaverne kunne ikke hentes."));
  }
  host.action(main,"Start pauseskærm",()=>{
    const clock=el(main,"dialog","","nightclock");
    clock.showModal();
    const time=el(clock,"b"),date=el(clock,"div");
    function tick(){
      const stamp=dateParts(host.h);
      time.textContent=stamp.time;date.textContent=stamp.date;
      clock.style.setProperty("--sky",parseInt(stamp.time)<6||parseInt(stamp.time)>=18?"#433676":"#127b83");
    }
    tick();
    const timer=setInterval(()=>clock.isConnected?tick():clearInterval(timer),10000);
    host.action(clock,"Afslut pauseskærm",()=>{clearInterval(timer);clock.remove();search.focus();},"secondary").focus();
    clock.oncancel=()=>clock.querySelector("button").click();
  },"secondary");
  search.focus();
}

export function avatar(host){
  return ["","🦊","🐼","🐲","🦉"][settings(host).avatar]||"";
}

export function board(host,main,post){
  main.className="wizard";
  el(main,"h1","Familietavlen");
  el(main,"small","Alle aktive familieprofiler kan læse de seneste 100 indlæg. Stemmetal vises uden navne.");
  const form=el(main,"div","","group");
  const kind=el(el(form,"label","Indlægstype"),"select");
  for(const [id,title] of Object.entries({chat:"Chat",note:"Opslag",important:"Vigtigt opslag med kvittering",poll:"Afstemning"}))kind.add(new Option(title,id));
  const info=el(form,"small","Alle kan se antal kvitteringer. Kun du ser dit eget svar. At læse en besked i NotifyMate tæller ikke som kvittering.");
  const text=input(form,"Besked eller spørgsmål","text","",{maxLength:400});
  const options=input(form,"Svar adskilt med komma","text","",{maxLength:365});
  kind.onchange=()=>{
    options.parentElement.hidden=kind.value!=="poll";
    info.hidden=kind.value!=="important";
  };
  kind.onchange();
  const bar=el(form,"div","","actions");
  host.action(bar,"Send",()=>load({post:{kind:kind.value,text:text.value,
    options:kind.value==="poll"?options.value.split(",").map(s=>s.trim()):[]}}));
  host.action(bar,"Opdater",()=>load(),"secondary");
  const status=el(main,"div");
  status.setAttribute("role","status");
  const feed=el(main,"div");
  let busy=false;
  async function load(change={}){
    if(busy||!main.isConnected)return;
    busy=true;
    form.inert=feed.inert=true;
    try{
      const rows=await host.h.callWS({type:"homemate/board",...change});
      if(!main.isConnected)return;
      if(change.post)text.value=options.value="";
      status.textContent="";
      feed.replaceChildren();
      const month=dateParts(host.h).day.slice(0,7);
      const current=rows.filter(r=>dateParts(host.h,new Date(r.created)).day.startsWith(month));
      const summary=el(feed,"details","","group wrapped");
      el(summary,"summary","HomeMate Wrapped · Familietavlen denne måned");
      el(summary,"b",current.length+" indlæg · "+current.filter(r=>r.kind==="poll").length+" afstemninger · "+
        current.reduce((sum,r)=>sum+r.counts.reduce((a,b)=>a+b,0),0)+" stemmer");
      if(!rows.length)el(feed,"p","Skriv familiens første besked.");
      if(post&&!rows.some(row=>row.id===post))status.textContent="Det valgte opslag er ikke længere på tavlen.";
      let focus;
      for(const row of rows){
        const card=el(feed,"div","","group");
        card.style.overflowWrap="anywhere";
        if(row.id===(change.receipt?.id||post)){
          card.tabIndex=-1;
          focus=card;
        }
        const stamp=dateParts(host.h,new Date(row.created));
        el(card,"small",({note:"📌 Opslag",chat:"Chat",poll:"Afstemning",important:"Vigtigt opslag"})[row.kind]+" · "+row.name+" · "+stamp.date+" "+stamp.time);
        el(card,"strong",row.text);
        if(row.kind==="important"){
          el(card,"small",row.confirmations===1?"1 kvittering":row.confirmations+" kvitteringer");
          if(!row.own)host.action(card,row.confirmed?"Fortryd kvittering":"Jeg har set opslaget",
            ()=>load({receipt:{id:row.id,seen:!row.confirmed}}),row.confirmed?"secondary":"");
        }
        row.options.forEach((s,i)=>host.action(card,s+" · "+row.counts[i],()=>load({vote:{id:row.id,choice:i}}),
          row.mine===i?"":"secondary").setAttribute("aria-pressed",String(row.mine===i)));
        if(row.can_delete)host.action(card,"Slet",()=>{if(confirm("Slet indlægget?"))load({delete:row.id});},"secondary");
      }
      post=null;
      if(focus)requestAnimationFrame(()=>{
        if(!focus.isConnected)return;
        focus.focus({preventScroll:true});
        focus.scrollIntoView({block:"center"});
      });
    }catch(error){
      feed.replaceChildren();
      status.textContent=error.message||"Tavlen kunne ikke hentes.";
    }finally{busy=false;form.inert=feed.inert=false;}
  }
  load();
  const timer=setInterval(()=>{
    if(!main.isConnected)clearInterval(timer);
    else if(!document.hidden&&!form.matches(":focus-within")&&!feed.matches(":focus-within")&&!feed.querySelector("details[open]"))load();
  },15000);
  host.leaveSpace=()=>{clearInterval(timer);host.leaveSpace=null;};
}
