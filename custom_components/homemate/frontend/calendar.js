import {dateParts} from "./dashboard.js";

export const calendarStyle=`
.wizard{max-width:760px;margin:auto}
.wizard h1{font-size:clamp(23px,5cqw,31px);margin:18px 0}
.wizard label,.wizard legend{font-weight:550;min-width:0;display:grid;gap:6px;overflow-wrap:anywhere}
.wizard input,.wizard select,.wizard textarea{color:inherit;background:var(--surface);font:inherit;font-weight:400;font-size:16px;min-width:0;width:100%;max-width:100%;padding:11px;border:1px solid var(--line);border-radius:11px;min-height:46px}
.wizard .check{display:flex;align-items:center;gap:12px;min-height:46px;cursor:pointer}
.wizard input[type=checkbox]{width:24px;min-height:24px;height:24px;flex-shrink:0;accent-color:var(--accent)}
.wizard fieldset,.wizard .group{background:var(--surface);border:1px solid var(--line);border-radius:18px;min-width:0;margin:14px 0;padding:16px;display:grid;gap:12px}
.wizard .pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,205px),1fr));gap:12px}
.wizard progress{width:100%;accent-color:var(--accent)}
.wizard .actions{margin:12px 0}
.wizard [role=status]{font-weight:550;overflow-wrap:anywhere}
.wizard button,.wizard a{overflow-wrap:anywhere}
.wizard .group p{margin:0}
.wizard summary{padding:10px 0;cursor:pointer}
.wizard form.group[hidden]{display:none}
.wizard [aria-pressed=true]{outline:2px solid currentColor;outline-offset:-5px}
.busy-days{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px;margin:12px 0 18px}
.busy-days button{display:grid;min-width:0;gap:5px;padding:10px 3px;font-size:14px;align-content:center}
.busy-days button span{line-height:1.35}
.wizard .day-actions button{flex:1 0 auto;max-width:100%}
@container(max-width:550px){
  .busy-days{grid-template-columns:repeat(4,minmax(0,1fr))}
  .wizard .day-actions button{padding-inline:6px}
  .wizard .day-actions button.meal{flex-basis:100%}
}
@container(max-width:310px){.busy-days{grid-template-columns:repeat(3,minmax(0,1fr))}}
.busy-days button[aria-current=date]{outline:2px solid currentColor;outline-offset:-5px}
.busy-days .busy{background:#ffdfaa;color:#623906}
.wizard .flag{background:#ffdfaa;color:#623906;border-radius:10px;padding:10px}
`;

export function el(parent,tag,text="",cls=""){
  const n=document.createElement(tag); n.className=cls;n.textContent=text;parent.append(n);return n;
}
export function input(parent,title,type,value="",attrs={}){
  const label=el(parent,"label",title,type==="checkbox"?"check":"");
  const field=el(label,"input");
  field.type=type;
  if(type==="checkbox"){field.checked=!!value;label.prepend(field);}
  else field.value=value;
  Object.assign(field,attrs);
  return field;
}
export function choose(parent,title,options,value){
  const field=el(el(parent,"label",title),"select");
  field.setAttribute("aria-label",title);
  for(const [id,name] of options) field.add(new Option(name,id));
  if(value!==undefined) field.value=value;
  return field;
}
export function save(host,patch){
  const prefs={...host.prefs,...patch};
  try {localStorage.setItem(host.prefKey,JSON.stringify(prefs));}
  catch {host.note="Browseren kan kun gemme valgene midlertidigt.";}
  host.prefs=prefs;
  host.calendarCache=null;
}
const icons=["📅","🏢","🏠","👪","👤","🎒","⚽","🏥","🚗","🐾","🎂","✈️","💼","🎵","🌿","🛠️","🗓️","💜","💙","💚"];
export function calendars(prefs) {
  const values={...prefs.sources};
  if(prefs.calendar && !values[prefs.calendar]) values[prefs.calendar]={visible:true,watch:true,icon:"📅"};
  return values;
}
function nameOf(host,id,source){
  return [source?.icon || "📅",source?.name || host.h.states?.[id]?.attributes?.friendly_name || id].join(" ");
}
export function nextDay(day,i){
  return new Date(Date.parse(day+"T12:00:00Z")+i*86400000).toISOString().slice(0,10);
}
export function dayName(day){
  return new Date(day+"T12:00:00Z").toLocaleDateString("da-DK",{weekday:"short",day:"numeric",month:"short",timeZone:"UTC"});
}

export async function schedule(host,stamp){
  const sources=calendars(host.prefs);
  const ids=Object.keys(sources).filter(id=>id.startsWith("calendar.") && sources[id]?.visible);
  if(!ids.length) return {rows:[],errors:[]};
  const connection=host.h.connection,account=host.h.user?.id;
  const readable=id=>!!host.h.states?.[id]&&host.h.states[id].state!=="unavailable";
  const settings=()=>JSON.stringify([host.h.config?.time_zone,calendars(host.prefs),host.prefs.busy?.words]);
  const selected=settings();
  const key=JSON.stringify([account,stamp.day,selected,
    ids.map(id=>[readable(id),host.h.states?.[id]?.last_updated])]);
  const cache=host.calendarCache;
  if(cache?.key===key && cache.connection===connection && connection?.connected!==false && Date.now()-cache.time<60000) return cache.result;
  const start=new Date(Date.parse(stamp.day+"T00:00:00Z")-86400000);
  const end=new Date(+start+9*86400000);
  const params=new URLSearchParams({start:start.toISOString(),end:end.toISOString()});
  const result=Promise.all(ids.map(async id=>{
    const source=sources[id],title=nameOf(host,id,source);
    let timer;
    try{
      if(connection?.connected===false||!readable(id))throw Error();
      const events=await Promise.race([
        host.h.callApi("GET","calendars/"+encodeURIComponent(id)+"?"+params),
        new Promise((_,fail)=>{timer=setTimeout(fail,6000);})
      ]);
      if(connection!==host.h.connection||connection?.connected===false||account!==host.h.user?.id||!readable(id))throw Error();
      const rows=[];
      for(const event of events){
        const from=event.start?.dateTime, to=event.end?.dateTime;
        if(from && !Number.isFinite(Date.parse(from))) continue;
        const local=from?dateParts(host.h,new Date(from)):null;
        const first=local?.day || event.start?.date;
        if(!first) continue;
        const validEnd=from && to && Date.parse(to)>Date.parse(from);
        const last=validEnd?dateParts(host.h,new Date(Date.parse(to)-1)).day:
          event.end?.date?nextDay(event.end.date,-1):first;
        const finish=validEnd?dateParts(host.h,new Date(to)):null;
        for(let i=0;i<7;i++){
          const day=nextDay(stamp.day,i);
          if(day<first || day>last) continue;
          const time=first===day?local?.time || "":"";
          const minutes=t=>Number(t.slice(0,2))*60+Number(t.slice(3,5));
          const begin=time?minutes(time):0;
          const stop=finish?.day===day?minutes(finish?.time):1440;
          rows.push({day,time,text:source.private?"Optaget":event.summary || "Aftale",
            app:"calendar",entity:id,source:title,watch:source.watch!==false,
            privateMatch:!!(source.private && source.watch!==false && termsOf(host.prefs.busy).some(t=>String(event.summary||"").toLocaleLowerCase("da").includes(t))),
            hidden:!!source.private,interval:validEnd?[begin,stop]:null,allDay:!from});
        }
      }
      return {rows};
    } catch {return {rows:[],error:title};}
    finally {clearTimeout(timer);}
  })).then(parts=>{
    if(connection!==host.h.connection||connection?.connected===false||account!==host.h.user?.id||settings()!==selected)
      return {rows:[],errors:["Kalendervalg eller forbindelse ændret"]};
    return {rows:parts.flatMap(p=>p.rows).sort((a,b)=>(a.day+a.time).localeCompare(b.day+b.time)),
    errors:parts.filter(p=>p.error).map(p=>p.error)};
  });
  host.calendarCache={key,connection,time:Date.now(),result};
  return result;
}

function termsOf(rule){
  return (rule?.words || "").toLocaleLowerCase("da").split(",").map(t=>t.trim()).filter(Boolean);
}
export function assess(prefs,day,rows){
  const rule=prefs.busy || {};
  const forced=rule.days?.[day];
  if(forced) return {busy:forced==="busy",reason:"Valgt af dig"};
  const events=rows.filter(r=>r.day===day && r.watch && (!r.allDay || rule.allDay));
  if(events.some(r=>r.privateMatch)) return {busy:true,reason:"En skjult titel matcher din regel"};
  const terms=termsOf(rule);
  const hit=terms.find(t=>events.some(r=>!r.hidden && r.text.toLocaleLowerCase("da").includes(t)));
  if(hit) return {busy:true,reason:"Matcher “"+hit+"”"};
  if(rule.count>0 && events.length>=rule.count) return {busy:true,reason:events.length+" aftaler"};
  let stop=0, minutes=0;
  for(const [a,b] of events.map(e=>e.interval).filter(Boolean).sort((a,b)=>a[0]-b[0])){
    minutes+=Math.max(0,b-Math.max(a,stop));stop=Math.max(b,stop);
  }
  if(rule.hours>0 && minutes>=rule.hours*60) return {busy:true,reason:minutes+" min. med aftaler"};
  return {busy:false,reason:"Ingen regel udløst"};
}

export function dayStrip(host,parent,rows,stamp,errors,select){
  const strip=el(parent,"div","","busy-days");
  const buttons=[];
  for(let i=0;i<7;i++){
    const day=nextDay(stamp.day,i);
    const button=host.action(strip,"",()=>{
      if(select)select(day);
      else{host.selectedDay=day;host.show("days");}
    },"secondary");
    el(button,"span",i?dayName(day):"I dag");
    buttons.push({day,button,label:el(button,"b")});
  }
  function update(){
    for(const {day,button,label} of buttons){
      const result=assess(host.prefs,day,rows);
      label.textContent=result.busy?"Travl":errors&&!host.prefs.busy?.days?.[day]?"Ukendt":"Rolig";
      button.className=result.busy?"busy":"secondary";
      button.title=result.reason;
      if(select&&day===host.selectedDay)button.setAttribute("aria-current","date");
      else button.removeAttribute("aria-current");
    }
  }
  update();
  return update;
}

export function busyRules(host,parent,done=()=>host.show("days")){
  const r=host.prefs.busy || {};
  el(parent,"p","Markér dage selv, eller lad én af reglerne nedenfor være nok. Tomt felt eller 0 slår reglen fra.");
  const form=el(parent,"form","","group");
  const pair=el(form,"div","","pair");
  const count=input(pair,"Mindst antal aftaler","number",r.count || "",{min:0,max:1000});
  const hours=input(pair,"Mindst antal timer","number",r.hours || "",{min:0,max:24,step:0.25});
  const words=input(form,"Ord i titlen, adskilt med komma","text",r.words || "",{placeholder:"Nattevagt, kursus, rejse",maxLength:300});
  const allDay=input(form,"Medtag heldagsaftaler i antal og ord","checkbox",r.allDay);
  el(form,"small","Overlappende timer tæller kun én gang. Kun kalendere med flueben i Brug til travle dage tæller. Ord kan også matches i skjulte titler, hvis kalenderen sender dem. Ved et rent ledig/optaget-abonnement kan du bruge antal og timer.");
  el(form,"button","Gem regler");
  form.onsubmit=e=>{
    e.preventDefault();
    save(host,{busy:{...host.prefs.busy,count:+count.value,hours:+hours.value,words:words.value.trim(),allDay:allDay.checked}});
    done();
  };
}

function transport(host,parent,day,open){
  const panel=el(parent,"details");
  el(panel,"summary","Aflevering og afhentning");
  const status=el(panel,"p");
  status.setAttribute("role","status");
  const list=el(panel,"div");
  const form=el(panel,"form","","group");
  form.hidden=true;
  el(form,"small","Alle med en familieprofil kan se turen. Skriv kun det, du vil dele.");
  const kind=choose(form,"Tur",[["Afhentning","Afhentning"],["Aflevering","Aflevering"]]);
  const at=input(form,"Tidspunkt for tur","time","",{required:true});
  const name=input(form,"Hvem og hvor","text","",{required:true,maxLength:80,placeholder:"Fx Bo ved hallen"});
  el(form,"button","Del tur med familien").type="submit";
  const refresh=host.action(panel,"Opdatér ture",()=>load(),"secondary");
  let unsubscribe,expiry,version=0,generation=0,writing=false,again=false;
  function clear(){
    clearTimeout(expiry);
    list.replaceChildren();
    form.hidden=true;
  }
  function stop(){
    ++generation;
    ++version;
    unsubscribe?.();
    unsubscribe=null;
    clear();
    status.textContent="";
  }
  host.leaveSpace=stop;
  function active(){
    return panel.isConnected&&panel.open&&host.leaveSpace===stop&&!host.wall&&host.appEnabled("taskmate");
  }
  function render(data){
    clear();
    form.hidden=!data.offer;
    const open=data.rides.filter(r=>!r.driver).length;
    status.textContent=!data.rides.length?"Ingen fælles ture den dag.":open?open+" uden ansvarlig":"Alle ture er fordelt.";
    for(const row of data.rides){
      const card=el(list,"section","","group");
      el(card,"strong",row.kind+" kl. "+row.at+" · "+row.name);
      el(card,"span",row.mine?"Du har taget turen":row.driver?"Ansvarlig · "+row.driver:row.declined?"Du har meldt pas":"Mangler en ansvarlig");
      const bar=el(card,"div","","actions");
      function respond(action,label){
        host.action(bar,label,()=>{
          if(action==="cancel"&&!confirm("Aflys turen for hele familien?"))return;
          load({action,id:row.id,revision:row.revision});
        },"secondary");
      }
      if(row.mine)respond("release","Giv turen fri");
      else if(!row.driver){
        if(row.declined)respond("reconsider","Fortryd afslag");
        else{
          respond("accept","Jeg tager turen");
          respond("decline","Jeg kan ikke");
        }
      }
      if(row.cancel)respond("cancel","Aflys tur");
    }
    expiry=setTimeout(()=>{clear();status.textContent="Opdatér for at se turene igen.";},60000);
  }
  async function load(change){
    if(!active())return;
    if(writing){again=true;return;}
    const token=++version;
    writing=!!change;
    if(writing)panel.inert=true;
    status.textContent=change?"Gemmer …":"Henter ture …";
    let timer;
    try{
      const data=await Promise.race([
        host.h.callWS({type:"homemate/club",view:"rides",payload:{day,...change},...(change?{op:"ride"}:{})}),
        new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error()),8000);})
      ]);
      if(!active()||token!==version)return;
      if(data?.day!==day||!Array.isArray(data.rides))throw Error();
      if(change?.action==="offer")form.reset();
      render(data);
    }catch(error){
      if(!active()||token!==version)return;
      clear();
      status.textContent=error?.code==="invalid"?error.message:change?"Kunne ikke bekræfte ændringen. Opdatér turene, før du prøver igen.":"Ture er ikke tilgængelige. Kontrollér forbindelse og familieprofil.";
    }finally{
      clearTimeout(timer);
      if(writing&&change){
        writing=false;
        panel.inert=false;
        if(active())refresh.focus({preventScroll:true});
        if(again){again=false;load();}
      }
    }
  }
  form.onsubmit=e=>{
    e.preventDefault();
    load({action:"offer",kind:kind.value,at:at.value,name:name.value.trim()});
  };
  panel.ontoggle=()=>{
    stop();
    if(!active())return;
    load();
    const session=generation;
    host.h.connection?.subscribeMessage?.(()=>{
      if(active()){clear();load();}
    },{type:"homemate/watch"}).then(fn=>{
      if(!active()||session!==generation)fn();
      else unsubscribe=fn;
    }).catch(()=>{});
  };
  if(open)panel.open=true;
}

export async function daysPage(host,main,openRides=false){
  const stamp=dateParts(host.h);
  el(main,"h1","Travle dage");
  const box=el(main,"div");
  const day=input(box,"Dato","date",host.selectedDay || stamp.day);
  const picker=el(box,"div");
  const result=el(box,"div","","group");
  let updateStrip;
  function paint(rows,errors){
    host.leaveSpace?.();
    host.leaveSpace=null;
    const value=day.value;
    if(!value){result.textContent="Vælg en dato.";host.selectedDay=null;updateStrip();return;}
    host.selectedDay=value;
    updateStrip();
    const state=assess(host.prefs,value,rows);
    result.replaceChildren();
    const manual=host.prefs.busy?.days?.[value];
    const outside=value<stamp.day || value>nextDay(stamp.day,6);
    const heading=el(result,"strong",!manual && outside?"Regler vurderes i den kommende uge":
      !state.busy && !manual && errors?"Ufuldstændig kalender":(state.busy?"Travl":"Rolig")+" · "+state.reason);
    heading.setAttribute("role","status");
    if(errors)el(result,"small","En eller flere kalendere svarer ikke.");
    const bar=el(result,"div","","actions day-actions");
    if(value>=stamp.day&&!outside&&host.appEnabled("kitchen"))host.action(bar,"Planlæg aftensmad",()=>host.show("kitchen",{day:value}),"secondary meal");
    for(const [key,label] of [["busy","Travl"],["calm","Rolig"],["","Automatisk"]]){
      const b=host.action(bar,label,()=>{
        const rule=host.prefs.busy || {},days={...rule.days};
        if(key) days[value]=key; else delete days[value];
        save(host,{busy:{...rule,days}});paint(rows,errors);
        result.querySelector('[aria-pressed="true"]')?.focus({preventScroll:true});
      },(manual || "")===key?"":"secondary");
      b.setAttribute("aria-pressed",(manual || "")===key);
    }
    if(!outside&&host.appEnabled("taskmate"))transport(host,result,value,openRides);
    openRides=false;
    const events=rows.filter(r=>r.day===value);
    if(!events.length&&!outside&&!errors)el(result,"small","Ingen aftaler i de valgte kalendere.");
    for(const event of events){
      const clock=n=>String(Math.floor(n/60)).padStart(2,"0")+":"+String(n%60).padStart(2,"0");
      const time=event.interval?event.interval.map(clock).join("–"):event.allDay?"Hele dagen":event.time;
      el(result,"small",[time,event.source,event.text].filter(Boolean).join(" · "));
    }
  }
  el(main,"h2","Automatiske regler");busyRules(host,main);
  el(result,"small","Henter dine aftaler …");
  const {rows,errors}=await schedule(host,stamp);
  if(!main.isConnected)return;
  day.onchange=()=>paint(rows,errors.length);
  updateStrip=dayStrip(host,picker,rows,stamp,errors.length,value=>{
    day.value=value;
    paint(rows,errors.length);
  });
  paint(rows,errors.length);
}

function icsForm(host,main,done){
  const form=el(main,"form","","group");
  el(form,"strong","Tilføj arbejdskalender med ICS");
  el(form,"small","Brug kun et godkendt abonnementslink. Linket giver adgang til kalenderen og gemmes af Home Assistant. Andre i hjemmet kan få adgang via Home Assistant. Opret helst et abonnement, der kun viser ledig/optaget. Opdateres normalt en gang i døgnet.");
  const label=input(form,"Navn","text","Arbejde",{required:true,maxLength:55});
  const url=input(form,"ICS-link","password","",{placeholder:"https://… eller webcal://…",required:true,autocomplete:"off"});
  const submit=el(form,"button","Tilføj skrivebeskyttet kalender");
  const status=el(form,"div");status.setAttribute("role","status");
  form.onsubmit=async e=>{
    e.preventDefault();
    if(submit.disabled)return;
    let link;
    try{
      link=new URL(url.value.trim().replace(/^webcal:\/\//i,"https://"));
      if(link.protocol!=="https:" || link.username || link.password || !label.value.trim()) throw Error();
    }catch{status.textContent="Angiv navn og et gyldigt HTTPS- eller webcal-link.";return;}
    status.textContent="Kontrollerer kalenderen …";submit.disabled=true;
    const api="config/config_entries/flow";
    try{
      const flow=await host.h.callApi("POST",api,{handler:"remote_calendar"});
      if(!form.isConnected || flow.type!=="form" || flow.step_id!=="user")throw Error();
      const name=label.value.trim();
      const add=await host.h.callApi("POST",api+"/"+flow.flow_id,{calendar_name:name,url:link.href,verify_ssl:true});
      if(add.type!=="create_entry"){
        status.textContent=add.type==="abort"?"Navnet er allerede i brug. Vælg et andet navn.":"Kunne ikke læse kalenderen. Tjek abonnementslinket og firmaets delingspolitik.";
        return;
      }
      url.value="";
      if(!form.isConnected)return;
      const entry=add.result?.entry_id;
      for(let i=0;i<10;i++){
        const id=Object.keys(host.h.states).find(key=>key.startsWith("calendar.") && entry && host.h.entities?.[key]?.config_entry_id===entry);
        if(id && form.isConnected){
          const sources=calendars(host.prefs);
          sources[id]={name,icon:"🏢",visible:true,watch:true,private:true};
          save(host,{sources});done();return;
        }
        await new Promise(resolve=>setTimeout(resolve,300));
      }
      status.textContent="Tilføjet. Opdater listen og vælg kalenderen. Den kan være lidt tid om at starte.";
    }catch{status.textContent="Kunne ikke bekræfte tilføjelsen. Tjek Remote Calendar under integrationer.";}
    finally{submit.disabled=false;}
  };
}

export async function calendarSettings(host,main,done){
  el(main,"p","Saml kalendere i én ugevisning. Navne og ikoner gælder her i browseren. Ingen aftaler kopieres mellem konti.");
  const sources=calendars(host.prefs);
  el(main,"small","Åbn en kalender for at ændre ikon, navn og adgang. Valg gemmes løbende. Visning er adskilt fra tilladelsen til at oprette aftaler på din konto.");
  const area=el(main,"div");
  const actions=el(main,"div","","actions");
  host.action(actions,"Opdater listen",done,"secondary");
  if(host.h.user.is_admin){
    const connect=el(main,"details","","guide");
    el(connect,"summary","Indsæt ICS-link fra arbejde");
    icsForm(host,connect,done);
    const path=host.h.panels?._my_redirect?"/_my_redirect/config_flow_start?domain=":"";
    host.action(actions,"Tilføj privat kalender",path?path+"local_calendar":"/config/integrations","secondary");
    host.action(actions,"Forbind kalenderkonto","/config/integrations","secondary");
  } else el(main,"small","En administrator kan tilføje et ICS-abonnement eller en ny konto.");
  const web=el(main,"details","","guide");
  el(web,"summary","Åbn arbejdskalender i en browser");
  el(web,"p","Brug firmaets normale kalenderadresse uden hemmelige koder. Adressen gemmes i denne browser. Du logger ind hos firmaet. Ingen aftaler hentes via genvejen.");
  const website=input(web,"Kalenderens webadresse","url",host.prefs.workPage || "",{placeholder:"https://…",autocomplete:"off"});
  const webStatus=el(web,"p");webStatus.setAttribute("role","status");
  host.action(web,"Gem genvej",()=>{
    if(!website.value){save(host,{workPage:""});webStatus.textContent="Genvej fjernet.";return;}
    try{
      const url=new URL(website.value);
      if(url.protocol!=="https:" || url.username || url.password || url.search || url.hash || /\.ics$/i.test(url.pathname))throw Error();
      save(host,{workPage:url.href});webStatus.textContent="Genvej gemt på forsiden.";
    }catch{webStatus.textContent="Brug en HTTPS-adresse uden loginoplysninger, ICS eller parametre.";}
  });
  const status=el(area,"div","Henter kalenderrettigheder …");status.setAttribute("role","status");
  const response=await host.h.callWS({type:"homemate/calendar_permissions"}).catch(()=>null);
  if(!area.isConnected)return;
  const ids=Object.keys(host.h.states).filter(k=>k.startsWith("calendar."));
  status.textContent=!response?.options?"Kan ikke hente skriveadgang. Prøv igen.":ids.length?"":"Ingen kalendere fundet endnu.";
  for(const id of ids){
    const friendly=host.h.states[id].attributes.friendly_name || id;
    const src=sources[id] || {};
    const group=el(area,"details","","guide");
    const title=el(group,"summary",nameOf(host,id,src));
    el(group,"small",friendly+" · "+id);
    const pair=el(group,"div","","pair");
    const name=input(pair,"Mit navn","text",src.name || "",{placeholder:friendly,maxLength:60});
    const icon=choose(pair,"Ikon",icons.map(x=>[x,x]),src.icon || "📅");
    const visible=input(group,"Vis i samlet kalender","checkbox",src.visible);
    const watch=input(group,"Brug til travle dage","checkbox",src.watch!==false);
    const hidden=input(group,"Skjul titler og vis kun Optaget","checkbox",src.private);
    const change=()=>{
      const updated={name:name.value.trim(),icon:icon.value,visible:visible.checked,watch:watch.checked,private:hidden.checked};
      sources[id]=updated;
      save(host,{sources,calendar:""});
      title.textContent=nameOf(host,id,updated);
    };
    for(const field of [name,icon,visible,watch,hidden])field.oninput=change;
    if(response?.options?.includes(id)){
      const allowed=input(group,"Tillad nye aftaler fra HomeMate","checkbox",response.allowed.includes(id));
      allowed.onchange=async()=>{
        const fields=area.querySelectorAll("input[type=checkbox]");
        fields.forEach(f=>f.disabled=true);
        const ids=new Set(response.allowed);
        if(allowed.checked)ids.add(id);else ids.delete(id);
        try{
          const answer=await host.h.callWS({type:"homemate/calendar_permissions",allowed:[...ids]});
          response.allowed=answer.allowed;
          status.textContent="Skriveadgang gemt på din konto.";
        } catch {allowed.checked=!allowed.checked;status.textContent="Ændringen kunne ikke gemmes.";}
        finally{fields.forEach(f=>f.disabled=false);}
      };
    }else el(group,"small","Kun visning");
  }
}

export async function appointment(host,main){
  el(main,"h1","Ny aftale");
  const status=el(main,"p","Henter kalendere …");status.setAttribute("role","status");
  const access=await host.h.callWS({type:"homemate/calendar_permissions"}).catch(()=>null);
  if(!main.isConnected)return;
  const sources=calendars(host.prefs);
  const ids=access?.allowed?.filter(id=>host.h.states[id]) || [];
  if(!ids.length){
    status.textContent=!access?"Kunne ikke hente tilladelserne. Prøv igen.":"Giv først en kalender lov til at modtage nye aftaler. ICS-abonnementer kan kun læses.";
    host.action(main,"Vælg kalendere",()=>host.show("calendars"));return;
  }
  status.textContent="Vælg én kalender. Tidspunkter følger "+host.h.config.time_zone+".";
  const form=el(main,"form","","group");
  const target=choose(form,"Opret i",[["","Vælg kalender"],...ids.map(id=>[id,nameOf(host,id,sources[id])+" · "+id])],"");
  target.required=true;
  const title=input(form,"Titel","text","",{required:true,maxLength:200});
  const start=input(form,"Start","datetime-local","",{required:true});
  const end=input(form,"Slut","datetime-local","",{required:true});
  start.onchange=()=>{if(start.value && !end.value)end.value=new Date(Date.parse(start.value+"Z")+3600000).toISOString().slice(0,16);};
  const button=el(form,"button","Opret aftale");
  form.onsubmit=async e=>{
    e.preventDefault();
    if(button.disabled)return;
    if(!title.value.trim() || end.value<=start.value){status.textContent="Udfyld titel og vælg en sluttid efter starten.";return;}
    if(!confirm("Opret “"+title.value.trim()+"” i "+target.selectedOptions[0].textContent+"?"))return;
    button.disabled=true;
    try{
      await host.h.callWS({type:"homemate/create_appointment",calendar:target.value,summary:title.value.trim(),start:start.value,end:end.value});
      if(!form.isConnected)return;
      host.calendarCache=null;
      form.remove();status.textContent="Aftalen er oprettet.";
      host.action(main,"Til kalenderen",()=>host.show("calendars"));
    }catch(err){
      status.textContent=err?.code==="time"?"Tjek tiderne og skift til sommertid.":"Oprettelsen kunne ikke bekræftes. Tjek kalenderen før du prøver igen.";
      button.disabled=false;
    }
  };
}
