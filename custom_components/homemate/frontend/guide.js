import {el, input, calendars, calendarSettings, busyRules, save, assess, dayStrip, nextDay, dayName} from "./calendar.js";
import {books} from "./books.js";
import {minuteOfDay,agendaTarget} from "./dashboard.js";

const steps=["Velkommen","Vælg moduler","Kalendere","Travle dage","Personlige moduler","Forslag","Forside","Udseende"];
export const packageLabels={
  new:"Ikke installeret",current:"Følger HomeMate",update:"Opdatering klar",
  external:"Separat installation · bevares",changed:"Lokale ændringer · bevares",
  unavailable:"Modulpakke mangler",restart:"Afventer genstart"
};

function moduleSuggestions(host){
  const suggestions=new Map();
  const available=id=>host.data[id]?.package==="current"&&!host.data[id].loaded&&!host.data[id].entries.length;
  const energy=available("wattmate"), printer=available("printmate"), rooms=available("roommate");
  if(!energy&&!printer&&!rooms)return suggestions;
  // Only inspect keys visible to this account and registry metadata. No state values or names.
  for(const id of Object.keys(host.h.states)){
    if(rooms&&/^(light|climate|cover)\./.test(id))suggestions.set("roommate","Saml hjemmets enheder efter rum.");
    const platform=host.h.entities?.[id]?.platform;
    if(energy&&["nordpool","energi_data_service","stromligning"].includes(platform))
      suggestions.set("wattmate","Du har en elpriskilde. Vælg den i WattMate for at planlægge forbruget.");
    if(printer&&["bambu_lab","prusalink","octoprint","moonraker","elegoo_printer","ha_creality_ws"].includes(platform))
      suggestions.set("printmate","Du har en 3D-printerintegration. Vælg printeren i PrintMate.");
  }
  return suggestions;
}

function guideModules(host,content,link){
  const admin=host.h.user.is_admin;
  const modules=Object.entries(host.data);
  if(!admin){
    el(content,"p","En administrator vælger integrationer for hele hjemmet. Du kan vælge din egen visning på trin 5.");
    const active=modules.filter(([,d])=>d.loaded);
    if(!active.length)el(content,"p","Ingen fælles integrationer er aktive endnu. Du kan fortsætte med kalenderen.");
    for(const [id] of active)link("Åbn "+host.nameFor(id),id);
    return;
  }
  el(content,"p","Disse valg gælder hele hjemmet. Du kan fortsætte uden at slå noget til og ændre valgene senere under Moduler.");
  const restart=modules.filter(([,d])=>d.package==="restart").map(([id])=>host.nameFor(id));
  if(restart.length){
    const note=el(content,"p","Genstart Home Assistant for at bruge de nye filer til "+restart.join(", ")+". Gem og luk guiden først.","flag");
    note.setAttribute("role","status");
  }
  const suggested=moduleSuggestions(host);
  for(const match of [true,false]){
    const group=modules.filter(([id])=>suggested.has(id)===match);
    if(!group.length)continue;
    if(suggested.size)el(content,"h2",match?"Forslag ud fra dine enheder":"Andre integrationer");
    const list=el(content,"div","","list");
    for(const [id,d] of group){
      const row=el(list,"article");
      const detail=el(row,"div","","detail");
      el(detail,"strong",host.nameFor(id));
      el(detail,"small",suggested.get(id)||host.descriptionFor(id));
      if(d.loaded){
        el(detail,"small","I brug · "+packageLabels[d.package]);
      }else{
        host.controls(row,id);
      }
    }
  }
  link("Se modulstatus og vedligeholdelse","manage");
}

export function guide(host,main){
  const intro=el(main,"details","","group");
  el(intro,"summary","Kom i gang som familie");
  el(intro,"p","Opret en profil pr. konto i Familie. Vælg rettigheder til opgaver, XP og statistik. Hvert medlem kan åbne Udforsk og selv vælge widgets.");
  host.action(intro,host.can("family")?"Opret familieprofiler":"Se familieprofiler",()=>host.show("family"),"secondary");
  if(host.appEnabled("discover"))host.action(intro,"Åbn Udforsk",()=>host.show("discover"),"secondary");
  const next=el(intro,"div","","actions");
  intro.ontoggle=()=>{
    next.replaceChildren();
    if(!intro.open)return;
    const ids=Object.keys(host.h.states||{});
    if(ids.some(id=>id.startsWith("calendar."))&&!Object.values(calendars(host.prefs)).some(s=>s.visible)){
      host.action(next,"Vælg en kalender til Min dag",()=>host.show("calendars"),"secondary");
    }
    if(host.appEnabled("music")&&ids.some(id=>id.startsWith("media_player."))){
      host.action(next,"Vælg rum i MusicMate",()=>host.show("music"),"secondary");
    }
    if(host.appEnabled("inbox"))host.action(next,"Vælg beskeder i NotifyMate",()=>host.show("inbox"),"secondary");
  };
  const progress=host.prefs.guide || {};
  const i=steps[progress.step]?progress.step:0;
  const skipped=new Set(progress.skipped || []);
  const reached=Math.max(progress.reached||0,progress.step||0);
  const remember=step=>save(host,{guide:{step,reached:Math.max(reached,step),
    skipped:[...skipped],done:step===steps.length && !skipped.size}});
  const jump=(step,mark)=>{
    if(!mark && step>i && i<steps.length){
      for(let n=reached;n<step;n++)skipped.add(n);
    }
    if(mark==="skip") skipped.add(i);
    if(mark==="done") skipped.delete(i);
    remember(step);
    host.show("guide");
    const heading=host.shadowRoot.querySelector("main h1");
    if(heading){
      heading.tabIndex=-1;
      heading.focus({preventScroll:true});
    }
  };
  if(progress.step===steps.length){
    el(main,"h1",skipped.size?"Fortsæt, når det passer dig":"Du er klar");
    el(main,"p",skipped.size?"Vælg et trin, du sprang over.":"Du kan altid åbne guiden igen og ændre dine valg.");
    const bar=el(main,"div","","actions");
    for(const n of skipped)host.action(bar,steps[n],()=>jump(n),"secondary");
    host.action(bar,"Start forfra uden at slette valg",()=>jump(0),"secondary");
    host.action(bar,"Til forsiden",()=>host.show("home"));
    return;
  }
  el(main,"small","Trin "+(i+1)+" af "+steps.length);
  const meter=el(main,"progress");meter.max=steps.length;meter.value=i+1;
  meter.setAttribute("aria-label","Trin i opsætningen");
  el(main,"h1",steps[i]);
  const top=el(main,"div","","actions");
  host.action(top,"Gem og luk",()=>{remember(i);host.show("home");},"secondary");
  host.action(top,"Spring over",()=>jump(i+1,"skip"),"secondary");
  const content=el(main,"div");
  function link(text,target){
    host.action(content,text,()=>{remember(i);host.show(target);},"secondary");
  }
  switch(i){
    case 0:
      el(content,"p","Brug kun det, du har brug for. Valgene gemmes i denne browser på din konto. Spring over for at vende tilbage senere.");
      if(host.can("family"))link("Opret familieprofiler","family");
      host.action(content,"Prøv demo",()=>host.demo(),"secondary");
      break;
    case 1:
      guideModules(host,content,link);
      break;
    case 2:
      calendarSettings(host,content,()=>host.show("guide"));break;
    case 3:
      busyRules(host,content,()=>jump(i+1,"done"));
      content.querySelector("form button").textContent="Gem og fortsæt";
      break;
    case 4: {
      bookChoices(host,content);
      const apps=el(content,"details","","group");
      el(apps,"summary","Vælg synlige apps i denne browser");
      apps.ontoggle=()=>{
        if(!apps.open)return;
        apps.ontoggle=null;
        host.appChoices(apps);
      };
      break;
    }
    case 5:
      suggestionSettings(host,content);break;
    case 6:
      el(content,"p","Vælg vejr, lys og dine vigtigste genveje. Tryk på Gem, og fortsæt guiden fra forsiden.");
      link("Tilpas forsiden","personal");break;
    case 7:
      el(content,"p","Brug paletten foroven til farve, tema, kontrast og større tekst.");
      host.action(content,"Vælg udseende",()=>host.shadowRoot.querySelector(".palette").click(),"secondary");
  }
  const nav=el(main,"div","","actions");
  if(i)host.action(nav,"Tilbage",()=>jump(i-1),"secondary");
  if(i!==3)host.action(nav,i===steps.length-1?"Afslut":"Næste",()=>jump(i+1,"done"));
  const menu=el(main,"details","","guide");
  el(menu,"summary",skipped.size?"Alle trin · "+skipped.size+" sprunget over":"Alle trin");
  steps.forEach((text,n)=>host.action(el(menu,"div","","actions"),(n+1)+". "+text+(skipped.has(n)?" · Sprunget over":""),()=>jump(n),"secondary"));
}

export function bookChoices(host,main){
  el(main,"p","Slå dine egne moduler til her. Oplysninger gemmes under din Home Assistant-bruger. Du kan skjule et modul uden at slette indholdet.");
  for(const [id,[name,desc]] of Object.entries(books)){
    const row=el(main,"div","","option");
    const box=input(row,name+" · "+desc,"checkbox",host.prefs.enabled?.[id]);
    box.onchange=()=>save(host,{enabled:{...host.prefs.enabled,[id]:box.checked}});
  }
}
export const familySources={rides:"taskmate",meals:"kitchen",birthday:"birthday",inventory:"inventory",travel:"travel"};
const familyLabels={rides:"Mine ture og ture uden ansvarlig",meals:"Madplan og antal manglende varer",birthday:"Fødselsdage",inventory:"Lav lagerbeholdning",travel:"Afrejser"};
const tips={day:"Min dag · lad Milo prioritere opgaver og næste aftale",meal:"Hjælp med mad på travle dage",power:"Strøm og usædvanligt forbrug",post:"Pakker og huskeliste",home:"Vedligeholdelse og rum",clash:"Aftaler på samme tid",gap:"Højst 30 minutter mellem aftaler"};
export function suggestionSettings(host,main){
  el(main,"p","Vælg forslag på din forside. De bruger lokale regler og starter ingen apparater. Slå dem til enkeltvis.");
  for(const [key,name] of Object.entries(tips)){
    const box=input(el(main,"div","","option"),name,"checkbox",host.prefs.tips?.[key]);
    box.onchange=()=>save(host,{tips:{...host.prefs.tips,[key]:box.checked}});
  }
  el(main,"h2","Familiens uge i Min dag og hos Milo");
  el(main,"small","Kræver en familieprofil. Der vises tidspunkter og antal uden navne og adresser. Valgene gælder kun dig i denne browser.");
  for(const [key,id] of Object.entries(familySources)){
    if(!host.appEnabled(id))continue;
    const field=input(el(main,"div","","option"),familyLabels[key],"checkbox",host.prefs.weekSources?.[key]===true);
    field.onchange=()=>save(host,{weekSources:{...host.prefs.weekSources,[key]:field.checked}});
  }
}
// Kalenderen leverer lokale minutintervaller for de næste syv dage.
export function nextCalendarHint(rows,stamp,tips){
  if(!tips?.clash&&!tips?.gap)return null;
  const now=minuteOfDay(stamp);
  const timed=rows.filter(r=>r.app==="calendar"&&!r.allDay&&r.interval&&r.day>=stamp.day&&
    r.interval[1]>r.interval[0]);
  timed.sort((a,b)=>a.day.localeCompare(b.day)||a.interval[0]-b.interval[0]);
  let day,end;
  for(const row of timed){
    const [start,stop]=row.interval;
    if(row.day!==day){day=row.day;end=stop;continue;}
    const current=day===stamp.day;
    if(tips.clash&&start<end&&(!current||Math.min(end,stop)>now)){
      return {day,start,stop:Math.min(end,stop)};
    }
    // Merge overlapping appointments so a shorter nested event cannot invent a break.
    if(tips.gap&&start>=end&&start-end<=30&&(!current||start>now)){
      return {day,start:end,stop:start,gap:start-end};
    }
    end=Math.max(end,stop);
  }
  return null;
}

export function hints(host,box,data,stamp,timing){
  const prefs=host.prefs, tips=prefs.tips || {};
  const rows=data.week.filter(r=>r.app==="calendar");
  if(Object.keys(prefs.busy || {}).length || rows.length) dayStrip(host,box,rows,stamp,data.calendarError);
  const ready=id=>host.data[id]?.loaded;
  const items=[];
  for(const r of data.today){
    if(!ready(r.app))continue;
    if(tips.power && r.id==="wattmate:cheap")items.push(["Flyt en vask? "+r.text,r.app]);
    if(tips.power && r.id?.endsWith(":odd") && ready("fixmate"))items.push([r.text+" · Tjek service i FixMate","fixmate"]);
    if(tips.post && r.app==="postmate" && r.note)items.push([r.text+" · "+r.note,agendaTarget(r)]);
    if(tips.home && ["fixmate","roommate"].includes(r.app) && r.level==="now")items.push([r.text,r.app]);
  }
  if(tips.meal && (host.appEnabled?.("kitchen") || ready("menumate"))){
    for(let i=0;i<7;i++){
      const day=nextDay(stamp.day,i);
      if(!assess(prefs,day,rows).busy)continue;
      const label=i===0?"Travl dag":i===1?"Travl dag i morgen":"Travl dag "+dayName(day);
      items.unshift([label+" · Se madplan og indkøb",host.appEnabled?.("kitchen")?"kitchen":"menumate",day]);
      break;
    }
  }
  if(timing && (timing.gap===undefined?tips.clash:tips.gap)){
    const {day,start,stop,gap}=timing;
    const when=day===stamp.day?"i dag":day===nextDay(stamp.day,1)?"i morgen":dayName(day);
    const time=n=>String(Math.floor(n/60)).padStart(2,"0")+":"+String(n%60).padStart(2,"0");
    const label=gap===undefined?"Aftaler overlapper":gap===0?"Aftaler lige efter hinanden":
      gap+(gap===1?" minut":" minutter")+" mellem aftaler";
    const span=time(start)+(start===stop?"":"–"+time(stop));
    items.unshift([label+" "+when+" kl. "+span+" · Se dagen","days",day]);
  }
  if(!items.length)return;
  const section=el(box,"div","","group");
  // Gem kun valget i panelets hukommelse, aldrig i en delt browserprofil.
  const muted=host.mutedHints??=new Map();
  function paint(focus=false){
    section.replaceChildren();
    const title=el(section,"h2","Milos forslag");
    title.tabIndex=-1;
    const seen=new Set();
    let shown=0,hidden=0;
    for(const [text,view,day=stamp.day] of items){
      const id=JSON.stringify([day,view,text]);
      if(seen.has(id))continue;
      seen.add(id);
      if(muted.has(id)){hidden++;continue;}
      if(shown++>=3)continue;
      const row=el(section,"div","","actions");
      host.action(row,text,()=>{host.selectedDay=day;host.show(view,view==="kitchen"?{day}:undefined);},"secondary");
      const pause=(minutes)=>{
        muted.set(id,{day:stamp.day,until:minutes?Date.now()+minutes*60000:null});
        paint(true);
      };
      for(const [label,minutes] of [["Udsæt 1 time",60],["Skjul i dag",0]]){
        const button=host.action(row,label,()=>pause(minutes),"secondary");
        button.setAttribute("aria-label",label+" · "+text);
      }
    }
    if(hidden)host.action(section,"Vis skjulte forslag ("+hidden+")",()=>{
      for(const id of seen)muted.delete(id);
      paint(true);
    },"secondary");
    if(focus)title.focus();
  }
  paint();
}
