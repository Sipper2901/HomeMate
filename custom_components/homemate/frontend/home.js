import {el,input,choose,schedule} from "./calendar.js";
import {settings} from "./lounge.js";
import {dateParts,agendaTarget} from "./dashboard.js";

const label=s=>s.attributes?.friendly_name||s.entity_id;
const display=(host,s)=>host.h.formatEntityState?.(s)??(s.state+" "+(s.attributes?.unit_of_measurement||""));
export function categories(s){
  const domain=s.entity_id.split(".")[0],kind=s.attributes?.device_class;
  const tags=[];
  if(["unavailable","unknown"].includes(s.state))tags.push("offline");
  if(kind==="battery"||s.entity_id.endsWith("_battery"))tags.push("battery");
  if(["window","opening","door","garage_door"].includes(kind))tags.push("window");
  if(["energy","power"].includes(kind))tags.push("energy");
  if(["light","switch","fan","input_boolean"].includes(domain))tags.push("control");
  return tags;
}
export function smart({host,group,actions,button,status,cleanup,view}){
  const top=group(),summary=el(top,"b");
  const mode=choose(top,"Vis",Object.entries({all:"Hele hjemmet",battery:"Batterier",window:"Vinduer og døre",energy:"Energi og effekt",offline:"Utilgængelige",control:"Hurtige handlinger"}),view==="energyMeters"?"energy":"all");
  const filter=input(top,"Find rum eller enhed","search");
  const list=group();
  let last="";
  function draw(){
    const {entities={},devices={},areas={},states={}}=host.h;
    const rows=Object.values(states).map(s=>{
      const reg=entities[s.entity_id],room=areas[reg?.area_id||devices[reg?.device_id]?.area_id]?.name||"Uden rum";
      return {s,room,tags:categories(s)};
    });
    const count=(tag,value)=>rows.filter(r=>r.tags.includes(tag)&&(!value||r.s.state===value)).length;
    summary.textContent=count("control","on")+" tændt · "+count("window","on")+" åbne · "+count("offline")+" utilgængelige";
    const match=rows.filter(({s,room,tags})=>(mode.value==="all"||tags.includes(mode.value))&&
      (room+" "+label(s)+" "+s.entity_id).toLowerCase().includes(filter.value.toLowerCase()));
    match.sort((a,b)=>a.room.localeCompare(b.room,"da")||label(a.s).localeCompare(label(b.s),"da"));
    const key=JSON.stringify(match.map(({s,room})=>[room,s.entity_id,s.last_updated,s.state]));
    if(last===key)return;
    last=key;list.replaceChildren();
    if(!match.length)el(list,"p","Ingen matchende enheder.");
    let previous,shown=0;
    function more(){
      for(const {room,s,tags} of match.slice(shown,shown+60)){
        if(previous!==room){el(list,"h2",room);previous=room;}
        const row=actions(list);
        const info=button(row,label(s)+" · "+display(host,s),()=>host.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId:s.entity_id},bubbles:true,composed:true})));
        if(tags.includes("battery")&&Number(s.state)<=20)info.classList.add("flag");
        if(tags.includes("control")&&["on","off"].includes(s.state)){
          const on=s.state==="on";
          const toggle=button(row,on?"Sluk":"Tænd",async()=>{
            toggle.disabled=true;
            try{
              await host.h.callService(s.entity_id.split(".")[0],on?"turn_off":"turn_on",{entity_id:s.entity_id});
              status.textContent="Sendt til "+label(s);
            }catch{status.textContent="Adgang afvist eller enhed utilgængelig.";}
            finally{toggle.disabled=false;}
          },true);
        }
      }
      shown+=60;
      if(shown<match.length)button(list,"Vis flere",e=>{e.currentTarget.remove();more();});
    }
    more();
  }
  mode.onchange=filter.oninput=draw;draw();
  const timer=setInterval(()=>{if(!document.hidden)draw();},5000);
  cleanup.push(()=>clearInterval(timer));
}

// Gem kun placering og størrelse. Hver start kræver nye valg af delte data.
function wallLayout(host,g,button,status){
  const labels={calendar:"Kalender",tasks:"Opgaver",meal:"Madplan"};
  const defaults=Object.keys(labels);
  const slot=choose(g,"Skærmlayout",[["1","Skærm 1"],["2","Skærm 2"],["3","Skærm 3"]]);
  const first=choose(g,"Vis øverst",Object.entries(labels));
  const controls=el(g,"div");
  let order,sizes;
  function paint(focus){
    first.value=order[0];
    controls.replaceChildren();
    order.forEach((id,index)=>{
      const row=el(controls,"div","","actions");
      const size=choose(row,labels[id]+" · antal linjer",[["2","2"],["4","4"],["6","6"]],sizes[id]);
      size.onchange=()=>{sizes[id]=size.value;};
      for(const delta of [-1,1]){
        const to=index+delta;
        const move=button(row,delta<0?"Flyt op":"Flyt ned",()=>{
          [order[index],order[to]]=[order[to],order[index]];
          paint(id);
        });
        move.disabled=to<0||to>=order.length;
        move.setAttribute("aria-label",move.textContent+" · "+labels[id]);
      }
      if(id===focus)size.focus();
    });
  }
  function key(){return host.prefKey+".wallLayout."+slot.value;}
  function restore(){
    let saved;
    try{saved=JSON.parse(localStorage.getItem(key()));}catch{}
    order=Array.isArray(saved?.order)&&saved.order.length===3&&defaults.every(k=>saved.order.includes(k))?[...saved.order]:[...defaults];
    sizes=Object.fromEntries(defaults.map(id=>[id,["2","4","6"].includes(saved?.sizes?.[id])?saved.sizes[id]:"6"]));
    status.textContent="";
    paint();
  }
  first.onchange=()=>{order=[first.value,...order.filter(id=>id!==first.value)];paint();};
  slot.onchange=restore;
  restore();
  button(g,"Gem skærmlayout",()=>{
    try{
      localStorage.setItem(key(),JSON.stringify({order,sizes}));
      status.textContent="Rækkefølge og antal linjer gemt på denne enhed.";
    }catch{status.textContent="Browseren kunne ikke gemme layoutet.";}
  });
  return {position:id=>order.includes(id)?order.indexOf(id):order.length,limit:id=>Number(sizes[id])};
}

export function wall({host,area,group,button,status,cleanup,data},den){
  const g=group();
  el(g,"p","Vis kun på en betroet skærm. PIN beskytter afslutning af visningen i denne fane. Brug en begrænset HA-konto på en delt tablet.");
  const photos=input(g,"Billedramme · lokale billeder","file","",{accept:"image/jpeg,image/png,image/webp",multiple:true});
  const night=choose(g,"Nattilstand",[["auto","Automatisk kl. 22–06"],["on","Altid"],["off","Aldrig"]]);
  const pin=input(g,"PIN til afslutning (4–8 cifre)","password","",{inputMode:"numeric",maxLength:8,autocomplete:"new-password"});
  const showCalendar=input(g,"Vis valgte kalendere","checkbox",false);
  const showTasks=input(g,"Vis opgaver og madplan","checkbox",false);
  const layout=wallLayout(host,g,button,status);
  const more=el(g,"details");
  el(more,"summary","Flere felter på denne skærm");
  el(more,"small","Vis kun antal eller elpris. Ingen navne, beskedtekster eller sangtitler. Valgene nulstilles, når du forlader opsætningen.");
  const extras={};
  for(const [key,title] of Object.entries({kitchen:"Manglende varer i dag",birthday:"Fødselsdage de næste syv dage",
    inbox:"Ulæste beskeder",smart:"Tændte lys",music:"Aktive afspillere",wattmate:"Elpris nu"})){
    if(host.appEnabled(key)&&(key!=="wattmate"||host.data.wattmate?.price_entity))
      extras[key]=input(more,title,"checkbox",false);
  }
  const rotate=input(more,"Skift mellem felterne hvert halve minut","checkbox",false);
  const quiet=input(g,"Skjul detaljer og billeder kl. 22–06","checkbox",false);
  const counts=input(g,"Diskret visning · kun antal, ingen titler, tider eller fotos","checkbox",false);
  button(g,"Start WallMate",()=>{
    if(!/^[0-9]{4,8}$/.test(pin.value)){status.textContent="Vælg en PIN med 4–8 cifre.";return;}
    const secret=pin.value;pin.value="";
    const urls=Array.from(photos.files).filter(f=>/^image\/(jpeg|png|webp)$/.test(f.type)).slice(0,40).map(f=>URL.createObjectURL(f));
    const d=el(area,"dialog","","wallmate");d.setAttribute("aria-label","WallMate");
    el(d,"style",`
    .wallmate{box-sizing:border-box;position:fixed;inset:0;border:0;width:100vw;height:100dvh;max-height:none;max-width:none;padding:clamp(16px,4vw,70px);background:#eff6f2;color:#123631;--surface:#fff;--line:#c3d4ca}
    .wallmate.dark{background:#07171d;color:#cedbd5;--surface:#10282e;--line:#233f43}
    .wallmate.dark img,.wallmate.dark .den{filter:brightness(.55)}
    .wallmate img{width:100%;height:min(45vh,500px);object-fit:contain;border-radius:20px}
    .wallmate time{font-weight:700;font-size:clamp(48px,10vw,128px);letter-spacing:-.06em}
    .wallmate .pair{grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr))}
    `);
    d.oncancel=e=>e.preventDefault();
    const clock=el(d,"time"),heading=el(d,"h2"),grid=el(d,"div","","pair");
    const media=el(grid,"div"),img=el(media,"img");img.hidden=!urls.length;img.alt="Billedramme";
    const pet=el(media,"div"),agenda=el(grid,"div");
    const unlock=input(d,"PIN","password","",{inputMode:"numeric",maxLength:8,autocomplete:"off"});
    const note=el(d,"p");let attempts=0,blocked=0,index=0,busy=false;
    button(d,"Afslut WallMate",()=>{
      if(Date.now()<blocked){note.textContent="Vent 30 sekunder før næste forsøg.";return;}
      if(unlock.value===secret)return close();
      unlock.value="";note.textContent="Forkert PIN";
      if(++attempts%5===0)blocked=Date.now()+30000;
    });
    let timeout,generation=0,previousMode,page=0;
    const connection=host.h.connection,account=host.h.user?.id;
    const active=()=>d.open&&!document.hidden&&navigator.onLine&&connection===host.h.connection&&
      host.h.user?.id===account&&connection?.connected!==false&&host.appEnabled("wallmate");
    const enabled=key=>extras[key]?.checked&&host.appEnabled(key);
    function conceal(){
      generation++;
      heading.textContent="";
      agenda.replaceChildren();
      pet.replaceChildren();
      img.removeAttribute("src");
      img.hidden=true;
      host.calendarCache=null;
    }
    async function update(){
      if(!active()){conceal();return;}
      const stamp=dateParts(host.h),hour=parseInt(stamp.time);
      const discreet=counts.checked||quiet.checked&&(hour>=22||hour<6);
      if(previousMode!==discreet)conceal();
      previousMode=discreet;
      const session=generation;
      d.classList.toggle("dark",night.value==="on"||night.value==="auto"&&(hour>=22||hour<6));
      clock.textContent=stamp.time;
      const weather=host.h.states?.[host.prefs.weather]||host.h.states?.[Object.keys(host.h.states||{}).find(id=>id.startsWith("weather."))];
      heading.textContent=stamp.date+(weather?" · "+display(host,weather)+" "+(weather.attributes.temperature??"")+" "+(weather.attributes.temperature_unit||""):"");
      if(urls.length&&!discreet){img.hidden=false;img.src=urls[index++%urls.length];}
      if(busy)return;
      busy=true;
      try{
        if(showCalendar.checked)host.calendarCache=null;
        const sources={};
        if(enabled("kitchen"))sources.meals=true;
        if(enabled("birthday"))sources.birthday=true;
        const [calendar,hub,club,family,inbox]=await Promise.race([Promise.all([
          showCalendar.checked?schedule(host,stamp).catch(()=>null):null,
          showTasks.checked?host.h.callWS({type:"mates/hub"}).catch(()=>null):null,
          showTasks.checked&&(host.appEnabled("care")||host.appEnabled("kitchen"))?
            host.h.callWS({type:"homemate/club",view:discreet?"wall_count":"wallmate"}).catch(()=>null):null,
          Object.keys(sources).length?host.h.callWS({type:"homemate/club",view:"family_week",payload:sources}).catch(()=>null):null,
          enabled("inbox")?host.h.callWS({type:"homemate/inbox",action:"count"}).catch(()=>null):null
        ]),new Promise(resolve=>{timeout=setTimeout(()=>resolve([]),8000);})]);
        if(session!==generation)return;
        if(!active()){conceal();return;}
        agenda.replaceChildren();pet.replaceChildren();
        const cards=new Map();
        const section=(id,name,rows,empty,extra=0)=>{
          const card=group(agenda);
          cards.set(id,card);
          el(card,"h3",name);
          const total=rows.length+extra;
          if(!total)el(card,"p",empty);
          if(discreet){
            if(total)el(card,"strong",total===1?"1 punkt":total+" punkter");
            return;
          }
          const limit=layout.limit(id);
          for(const row of rows.slice(0,limit))el(card,"p",[row.day,row.time,row.text].filter(Boolean).join(" · "));
          if(rows.length>limit)el(card,"small","+"+(rows.length-limit)+" flere");
        };
        const events=(calendar?.rows||[]).filter(r=>r.day>=stamp.day);
        if(host.appEnabled("room"))den(pet,settings(host),data.room,discreet?"Hav en dejlig dag!":events[0]?.text||"Hav en dejlig dag!",stamp.day);
        if(showCalendar.checked)section("calendar","Kalender",events,calendar&&!calendar.errors?.length?"Ingen aftaler":"Kalender utilgængelig");
        if(showTasks.checked){
          const rows=hub&&!hub.access?[...(hub.today||[]),...(hub.week||[]).filter(r=>r.day>=stamp.day)]:[];
          const empty=hub&&!hub.access?"Intet planlagt":"Modul mangler eller adgang begrænset";
          if(host.appEnabled("kitchen"))for(const row of club?.kitchen||[])if(row.type==="plan"&&row.day>=stamp.day)rows.push({app:"menumate",day:row.day,text:row.name});
          if(host.appEnabled("care"))for(const row of club?.rows||[])if(row.type==="care"&&!row.done)rows.push({day:row.day,text:row.name});
          section("meal","Madplan",rows.filter(r=>r.app==="menumate"),empty,host.appEnabled("kitchen")?club?.meals||0:0);
          section("tasks","Opgaver",rows.filter(r=>r.app!=="menumate"&&(!r.app||host.appEnabled(agendaTarget(r)))),empty,host.appEnabled("care")?club?.tasks||0:0);
        }
        const metric=(id,title,value)=>{
          if(!enabled(id))return;
          const card=group(agenda);
          cards.set(id,card);
          el(card,"h3",title);
          el(card,"strong",value==null?"Utilgængelig":String(value));
        };
        const total=(source,day)=>family?.week?.reduce((n,r)=>n+(r.source===source&&(!day||r.day===day)?r.count:0),0);
        const meals=family?.week?.some(r=>r.source==="meals"&&r.day===stamp.day);
        metric("kitchen","Indkøb i dag",family?.week&&!meals?"Ingen madplan":total("meals",stamp.day));
        metric("birthday","Fødselsdage · 7 dage",total("birthday"));
        metric("inbox","Ulæste beskeder",inbox?.count);
        if(enabled("smart")||enabled("music")){
          const ids=Object.keys(host.h.states||{});
          const count=(domain,state)=>ids.filter(id=>id.startsWith(domain+".")&&host.h.states[id]?.state===state).length;
          if(enabled("smart"))metric("smart","Tændte lys",count("light","on"));
          if(enabled("music"))metric("music","Aktive afspillere",count("media_player","playing"));
        }
        if(enabled("wattmate")&&!discreet){
          const price=host.h.states?.[host.data.wattmate?.price_entity];
          metric("wattmate","Elpris nu",price?.state&&Number.isFinite(Number(price.state))?display(host,price):null);
        }
        for(const [,card] of [...cards].sort(([a],[b])=>layout.position(a)-layout.position(b)))agenda.append(card);
        if(rotate.checked&&cards.size>1){
          const current=page++%cards.size;
          [...agenda.children].forEach((card,i)=>{if(i!==current)card.remove();});
        }
      }catch{
        agenda.textContent="Kunne ikke opdatere oversigten";
        pet.replaceChildren();
      }finally{clearTimeout(timeout);busy=false;}
    }
    function resume(){
      conceal();
      if(!document.hidden&&navigator.onLine)update();
    }
    connection?.addEventListener?.("disconnected",conceal);
    connection?.addEventListener?.("ready",resume);
    window.addEventListener("offline",conceal);
    window.addEventListener("online",resume);
    document.addEventListener("visibilitychange",resume);
    d.showModal();update();
    const timer=setInterval(update,30000);
    function close(){
      connection?.removeEventListener?.("disconnected",conceal);
      connection?.removeEventListener?.("ready",resume);
      window.removeEventListener("offline",conceal);
      window.removeEventListener("online",resume);
      document.removeEventListener("visibilitychange",resume);
      conceal();
      clearInterval(timer);clearTimeout(timeout);urls.forEach(url=>URL.revokeObjectURL(url));d.close();d.remove();
      cleanup.splice(cleanup.indexOf(close),1);
    }
    cleanup.push(close);
  },true);
}
