/** Dagens overblik. Alle navne og beløb indsættes som tekst. */
export const dashboardStyles = `
:host{container-type:inline-size}
.today{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:4px 0 18px}
.today h1{margin:0 0 4px}
.clock{font-size:clamp(28px,5cqw,52px);font-weight:550;letter-spacing:-.04em;font-variant-numeric:tabular-nums}
.board{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:16px;align-items:start}
.board:has(aside:empty){grid-template-columns:1fr}
aside:empty{display:none}
aside{display:grid;gap:12px}
.summary,.agenda{background:var(--surface);border:1px solid var(--line);border-radius:20px;overflow:hidden}
.summary{display:grid;text-align:left;justify-content:stretch;gap:5px;padding:18px;color:inherit;overflow-wrap:anywhere;min-width:0}
.summary b{font-size:23px;letter-spacing:-.5px}
.summary:first-child{background:var(--highlight,#11594f);color:var(--on,#fff);border-color:transparent}
.summary:first-child small{color:inherit}
.summary span{display:flex;align-items:center;gap:10px;font-size:15px}
.advice .actions{margin-bottom:12px;padding:10px;background:var(--surface);border:1px solid var(--line);border-radius:16px}
.advice .actions button{min-height:44px;overflow-wrap:anywhere;min-width:0}
.advice .actions button:first-child{flex:1;text-align:left;font-weight:600}
@container(max-width:620px){.advice .actions button:first-child{flex:1 0 100%}}
.agenda nav{padding:10px;justify-content:space-between;border-bottom:1px solid var(--line)}
.agenda nav button{flex:1}
.agenda p{padding:20px;margin:0}
.event{display:flex;align-items:center;justify-content:start;gap:12px;padding:14px 16px;width:100%;text-align:left;color:inherit;background:transparent;border-radius:0;overflow-wrap:anywhere}
.event+.event{border-top:1px solid var(--line)}
.event span{flex:1;min-width:0}
.event b{font-size:16px;line-height:1.35}
.event.urgent{border-left:4px solid #d97736}
.event.urgent small{font-weight:bold}
.event:hover,.summary:hover{box-shadow:inset 0 0 0 2px #3a9986}
.more{margin:8px 14px 14px}
nav button,.summary,.tile,.event,article button,article a{touch-action:manipulation;min-height:46px}
@container(max-width:740px){
 .board{grid-template-columns:1fr;gap:12px}
 aside{grid-template-columns:repeat(auto-fit,minmax(min(215px,100%),1fr))}
 main{padding:18px 12px calc(38px + env(safe-area-inset-bottom))}
 .summary{padding:15px}.summary b{font-size:20px}
 header{gap:4px;padding:8px}.brand{font-size:17px}.brand ha-icon{display:none}
 nav button{padding:8px 10px}
 section{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
 .tile{align-items:flex-start;flex-direction:column;gap:9px;padding:13px}
 .tile .detail{min-width:0}.tile strong{font-size:16px}.tile small{font-size:13px}
 .tile>ha-icon:last-child,article>ha-icon{display:none}
 .tile>ha-icon:first-child{padding:8px}
}
@container(max-width:540px){
 header nav{width:100%;justify-content:space-evenly}
 header nav button{flex:1 0 auto;padding-inline:5px;min-width:44px}
 header nav button:not([data-search]){white-space:nowrap}
 header nav button[data-search]{flex:1 1 74px}
 .brand{justify-content:center;margin-right:0}
 .event{padding:13px 10px;gap:8px}
 .agenda nav{padding:6px}
}
@container(max-width:300px){section{grid-template-columns:1fr}nav{flex-wrap:wrap}}
`;

function add(parent,tag,text,css="") {
  const node = document.createElement(tag);
  node.className = css;
  if (text != null) node.textContent = text;
  parent.append(node);
  return node;
}

export function dateParts(hass, now=new Date()) {
  const timeZone = hass.config?.time_zone;
  const format = (lang,options) => new Intl.DateTimeFormat(lang,{timeZone,...options}).format(now);
  return {
    day:format("sv-SE",{year:"numeric",month:"2-digit",day:"2-digit"}),
    date:format("da-DK",{weekday:"long",day:"numeric",month:"long"}),
    time:format("da-DK",{hour:"2-digit",minute:"2-digit"}).replace(".",":").padStart(5,"0")
  };
}

export function minuteOfDay(stamp){
  const [hours,minutes]=stamp.time.split(":").map(Number);
  return hours*60+minutes;
}

export function familyRow(row){
  const n=row.count;
  const labels={
    rides:[row.kind+(row.mine?" · din tur":" · mangler en ansvarlig"),"Transport","car"],
    meals:["Madplan · "+(n===0?"alle varer krydset af":n===1?"1 vare mangler":n+" varer mangler"),"MenuMate 2.0","silverware-fork-knife"],
    birthday:[n===1?"1 fødselsdag":n+" fødselsdage","BirthdayMate","cake-variant"],
    travel:[n===1?"1 afrejse":n+" afrejser","TravelMate","bag-suitcase"],
    inventory:[n===1?"1 vare på eller under grænsen":n+" varer på eller under grænsen","InventoryMate","package-variant"]
  };
  const [text,source,icon]=labels[row.source];
  return {app:"family_week",family:row.source,day:row.day,time:row.time||"",text,source,icon};
}

export function agendaTarget(row){
  return row.app==="postmate"&&["☑️","⚡"].includes(row.icon)?"taskmate":row.app;
}

export function dashboard(host,box,data,stamp,routines=[]) {
  box.replaceChildren();
  if (!data) {
    add(box,"p","Dagens overblik kunne ikke hentes. Prøver igen om lidt.");
    return;
  }
  if (data.access) {
    add(box,"p",data.access==="count" ? "Vigtige punkter i dag: "+data.count : "Overblikket er skjult for denne konto.");
    return;
  }
  if(data.familyError)add(box,"p","Familiens uge er ikke tilgængelig. Kontrollér din familieprofil eller forbindelsen.");
  if(data.bookError) add(box,"p","Nogle personlige opgaver kunne ikke hentes. Prøv igen senere.");
  if(data.calendarError) add(box,"p","Kalenderen kan ikke hentes. Kontrollér valget under Tilpas forsiden.");
  const board = add(box,"div",null,"board");
  const agenda = add(board,"div",null,"agenda");
  const aside = add(board,"aside");
  const active = id => id==="family_week" || (Object.hasOwn(host.data,id) && host.data[id].loaded) || host.prefs?.enabled?.[id]===true;
  const now = (data.today || []).filter(r=>active(r.app));
  const week = (data.week || []).filter(r=>active(r.app) || (r.app==="calendar" && (r.entity===host.prefs?.calendar || host.prefs?.sources?.[r.entity]?.visible)));
  if(routines.length){
    week.push(...routines);
    week.sort((a,b)=>(a.day||"").localeCompare(b.day||""));
  }
  const showSummary = host.prefs?.summary!==false;
  const dinner = showSummary && now.find(r=>r.id==="menumate:dinner");
  const cheap = showSummary && now.find(r=>r.id==="wattmate:cheap");
  function summary(id,title,main,note) {
    const card = host.action(aside,"",()=>host.show(id),"summary");
    const label = add(card,"span");
    add(label,"ha-icon").setAttribute("icon","mdi:"+host.icon(id));
    add(label,"span",title);
    add(card,"b",main);
    if (note) add(card,"small",note);
  }
  if (dinner) summary("menumate","Aftensmad",dinner.text,dinner.note);
  if (showSummary && active("wattmate")) {
    const sensor = host.h.states?.[host.data.wattmate.price_entity];
    const value = Number(sensor?.state);
    const price = sensor?.state && Number.isFinite(value) ?
      value.toLocaleString("da-DK",{minimumFractionDigits:2,maximumFractionDigits:3})+" "+(sensor.attributes.unit_of_measurement || "kr./kWh") : "";
    if (price || cheap) summary("wattmate",price ? "Elpris nu" : "Billigste tidspunkt",price || cheap.text,
      [price && cheap?.text,cheap?.note].filter(Boolean).join(" · "));
  }
  const saved = (data.saved || []).filter(r=>active(r.app) && Number.isFinite(r.month) && r.month!==0);
  if (showSummary && saved.length) {
    const total = saved.reduce((sum,r)=>sum+r.month,0);
    const money = n=>n.toLocaleString("da-DK",{maximumFractionDigits:2})+" "+(data.currency || "kr.");
    const card = add(aside,"details",null,"summary");
    add(card,"summary","Sparet i denne måned");
    const head = card.querySelector("summary");
    head.style.cursor="pointer";
    add(head,"b",(saved.some(r=>r.guess)?"Ca. ":"")+money(total)).style.display="block";
    for (const item of saved) add(card,"small",item.text+" · "+(item.guess?"ca. ":"")+money(item.month));
  }
  const seen = new Set(now.map(r=>r.app+"|"+r.text));
  const current = now.filter(r=>r!==cheap && (r!==dinner || r.level==="now"));
  const events = week.filter(r=>r.day===stamp.day && !seen.has(r.app+"|"+r.text));
  const minute=minuteOfDay(stamp);
  const ended=r=>r.app==="calendar"&&r.interval&&r.interval[1]<=minute;
  const focus=!!host.prefs?.tips?.day;
  const remaining=focus?events.filter(r=>!ended(r)):events;
  const today = [...current.filter(r=>r.level==="now"),...remaining,...current.filter(r=>r.level!=="now")];
  const render = (restore="") => {
    agenda.replaceChildren();
    const nav = add(agenda,"nav");
    nav.setAttribute("aria-label","Vælg oversigt");
    const modes=[["today",focus?"Min dag":"I dag"],["week","Ugen"],["inbox","Indbakke"]];
    for (const [mode,title] of modes) {
      const button = host.action(nav,title,()=>{host.period=mode;host.all=false;render("nav");});
      if ((host.period || "today")===mode) button.setAttribute("aria-current","page");
    }
    if(restore==="nav")nav.querySelector("[aria-current]")?.focus({preventScroll:true});
    const rows = host.period==="week" ? week : host.period==="inbox" ? now : today;
    if(focus&&(!host.period||host.period==="today")&&remaining.length<events.length){
      add(agenda,"p","Afsluttede aftaler kan ses under Ugen.");
    }
    if (!rows.length) add(agenda,"p",host.period==="week"?"Ingen planlagte punkter i ugen.":host.period==="inbox"?"Indbakken er tom.":"Ingen flere punkter i dag.");
    const limit = Math.max(4,rows.filter(r=>r.level==="now").length);
    for (const row of rows.slice(0,host.all ? rows.length : limit)) {
      const calendar=row.app==="calendar";
      const target=agendaTarget(row);
      const open=()=>{
        if(row.routine)host.show("lounge",{routines:true});
        else if(row.family==="rides"){host.selectedDay=row.day;host.show("days",{rides:true});}
        else if(row.family==="meals")host.show("kitchen",{day:row.day});
        else if(row.family)host.show(row.family);
        else if(calendar){host.selectedDay=row.day;host.show("days");}
        else host.show(target);
      };
      const button = host.action(agenda,"",open,"event"+(row.level==="now"?" urgent":""));
      add(button,"ha-icon").setAttribute("icon",row.routine?"mdi:clipboard-check-outline":calendar?"mdi:calendar":"mdi:"+(row.family?row.icon:host.icon(target)));
      const body = add(button,"span");
      const day = row.day && row.day!==stamp.day ? new Date(row.day+"T12:00:00Z").toLocaleDateString("da-DK",{weekday:"short",day:"numeric",month:"short",timeZone:"UTC"}) : "";
      const when = row.time || (row.when && Number.isFinite(Date.parse(row.when)) ? dateParts(host.h,new Date(row.when)).time : "");
      const underway=focus&&calendar&&row.day===stamp.day&&row.interval&&row.interval[0]<=minute&&!ended(row);
      const priority = row.level==="now" ? "Nu" : row.level==="running"||underway ? "I gang" : "";
      add(body,"small",[priority,day,when,row.routine?"Mine rutiner":calendar||row.family?(row.source || "Kalender"):host.nameFor(target)].filter(Boolean).join(" · "));
      add(body,"b",row.text);
      if (row.note) add(body,"small",row.note);
      add(button,"ha-icon").setAttribute("icon","mdi:chevron-right");
    }
    if (rows.length>limit){
      const more=host.action(agenda,host.all?"Vis færre":"Vis alle ("+rows.length+")",()=>{
        host.all=!host.all;
        render("more");
      },"secondary more");
      more.setAttribute("aria-expanded",String(!!host.all));
      if(restore==="more")(host.all?agenda.querySelectorAll(".event")[limit]:more).focus();
    }
  };
  render();
}
