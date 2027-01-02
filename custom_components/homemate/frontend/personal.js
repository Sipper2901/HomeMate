export const personalStyles = `
.option select{max-width:100%;padding:10px;font:inherit;min-height:44px;background:var(--surface);color:inherit;border:1px solid var(--line);border-radius:10px}
.option[draggable=true]{cursor:grab}
.option.drag{box-shadow:inset 0 0 0 3px var(--accent)}
section .wide{grid-column:1/-1}
section .small{padding:9px;min-height:54px}
section .small small,section .small ha-icon:last-child{display:none}
.scene-actions{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.scene-actions:empty{display:none}
.scene-actions button{overflow-wrap:anywhere;max-width:100%}
.wall .clock{font-size:clamp(48px,12cqw,116px)}
.wall .today{flex-wrap:wrap}
.wall .count{font-size:clamp(24px,5cqw,44px);line-height:1.35}
@container(max-width:450px){.agenda nav button{min-width:0;padding:7px 4px;font-size:14px}}

.quick,.actions,.practice,.option{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.quick{margin-bottom:18px}
.quick button{padding:10px 14px}
.option{background:var(--surface);border-radius:16px;margin:8px 0;padding:14px;justify-content:space-between}
.option label{display:flex;align-items:center;gap:12px;min-height:44px;cursor:pointer}
.option input{width:24px;height:24px;accent-color:var(--accent)}
.option button{padding:10px}
.demo{--on:white;--surface:#fff;--line:#d5e0dc;--primary-text-color:#18302d;--secondary-text-color:#485f5c;background:#f3f7f6;color:var(--primary-text-color);min-height:100%}
.demo.night{--surface:#1c3135;--line:#516769;--primary-text-color:#fff;--secondary-text-color:#c3d6d6;background:#102123}
.practice{position:sticky;top:0;z-index:5;justify-content:space-between;padding:10px max(12px,calc((100% - 1000px)/2));background:#ffe5a7;color:#4a340b}
.practice strong{font-size:15px}.leave{background:#48340d}
.scene{margin-top:22px}
.scene>button,.scene>div:not(.overview,.floor)>button{margin:0 6px 8px 0}
.scene button[aria-pressed=true]{outline:2px solid currentColor;outline-offset:-5px}
.floor{display:grid;grid-template-columns:1fr 1fr;gap:4px;padding:5px;border:3px solid var(--line);margin:18px 0}
.floor button{min-height:116px;border-radius:4px;background:#35454d;color:white}
.floor button[aria-pressed=true]{background:#ffdf8d;color:#42300f}
details.guide{background:var(--surface);padding:16px;border-radius:16px;margin:16px 0}
.guide summary{cursor:pointer;min-height:44px;line-height:44px;font-weight:bold}
.guide li{line-height:1.55;margin-bottom:12px}
@container(max-width:450px){.actions{align-items:stretch}.quick button,.actions button{flex:1;padding:9px;font-size:14px}.practice{padding:8px}.practice strong{font-size:14px}.leave{padding:10px}}
`;

export function preferences(host) {
  host.prefKey="homemate.home."+host.h.user?.id;
  try {
    const value=JSON.parse(localStorage.getItem(host.prefKey));
    return value && typeof value==="object" && !Array.isArray(value)?value:{};
  } catch {return {};}
}

const layoutKey="homemate_layout_v1";

// Only share display options. Never copy calendar data, device choices or offline access.
export function layout(prefs,ids) {
  const result={};
  for(const key of ["overview","summary","descriptions",...ids]){
    if(typeof prefs[key]==="boolean") result[key]=prefs[key];
  }
  for(const id of ids){
    const size=prefs["size_"+id];
    if(["small","normal","wide"].includes(size)) result["size_"+id]=size;
  }
  if(Array.isArray(prefs.order)) result.order=[...new Set(prefs.order.filter(id=>ids.includes(id)))];
  if(ids.includes(prefs.first)) result.first=prefs.first;
  return result;
}

export function applyLayout(prefs,value,ids){
  const next={...prefs};
  for(const key of ["overview","summary","descriptions","order","first",...ids,...ids.map(id=>"size_"+id)]) delete next[key];
  return {...next,...layout(value,ids)};
}

export function remember(host,prefs){
  host.prefs=prefs;
  try {localStorage.setItem(host.prefKey,JSON.stringify(prefs));}
  catch {host.note="Din browser kan kun huske valgene, indtil siden lukkes.";}
}

export function watchLayout(host,ids){
  const connection=host.h.connection;
  const state=host.layoutState={ids,ready:false,value:null};
  let stopped=false, unsubscribe;
  async function listen(){
    try {
      unsubscribe=await connection.subscribeMessage(({value})=>{
        if(stopped) return;
        state.ready=true;
        state.value=value && typeof value==="object" && !Array.isArray(value)?layout(value,ids):null;
        state.update?.();
        if(!state.value || !host.prefs.syncLayout) return;
        const next=applyLayout(host.prefs,state.value,ids);
        if(JSON.stringify(layout(host.prefs,ids))===JSON.stringify(state.value)) return;
        remember(host,next);
        if(host.data && host.view==="home" && !host.wall) host.show("home");
      },{type:"frontend/subscribe_user_data",key:layoutKey});
      if(stopped) unsubscribe();
    } catch {
      state.failed=true;
      state.update?.();
    }
  }
  listen();
  return ()=>{stopped=true;unsubscribe?.();};
}

export function personalize(host,main,active) {
  main.innerHTML='<h1>Tilpas forsiden</h1><p>Vælg, om din konto skal dele layoutet mellem dine enheder. Moduler og automatiseringer fortsætter, selv om du skjuler en genvej.</p><div class="options"></div><div class="actions"></div><p role="status"></p>';
  const list=main.querySelector(".options");
  const actions=main.querySelector(".actions");
  let draft={...host.prefs};
  const state=host.layoutState;
  let previous=JSON.stringify(state.value);
  const status=main.querySelector("[role=status]");
  const sync=document.createElement("div");
  list.before(sync);
  const label=document.createElement("label");
  label.className="option";
  const check=document.createElement("input");
  check.type="checkbox";
  check.checked=!!draft.syncLayout;
  label.append(check,"Synkroniser layout på denne enhed");
  sync.append(label);
  const info=document.createElement("p");
  sync.append(info);
  const load=host.action(sync,"Hent layout fra min konto",()=>{
    draft=applyLayout(draft,state.value,state.ids);
    previous=JSON.stringify(state.value);
    status.textContent="Layout hentet. Tryk Gem for at bruge det.";
    paint();
  },"secondary");
  const update=()=>{
    load.hidden=!state.value;
    info.textContent=state.failed?"Kontoen er utilgængelig. Du kan gemme lokalt uden synkronisering.":
      !state.ready?"Henter layout fra din konto…":
      check.checked?"Gem deler genveje, størrelser, rækkefølge og visning af overblik, resumé og forklaringer. Andre valg bliver på enheden.":
      "Gem gælder kun denne browser.";
    if(check.checked && state.value && !host.prefs.syncLayout) info.textContent+=" Hent først for at bruge kontoens layout. Ellers erstatter Gem det.";
  };
  state.update=()=>{if(main.isConnected) update();};
  check.onchange=update;
  update();
  let dragging;
  function move(id,index) {
    const ids=order(active,draft).filter(x=>x!==id);
    ids.splice(index,0,id);
    draft.order=ids;
    draft.first=ids[0];
    paint();
    list.querySelector('[data-name="'+id+'"] input')?.focus({preventScroll:true});
  }
  const paint=()=>{
    list.replaceChildren();
    function option(key,title) {
      const row=document.createElement("div");
      row.className="option";
      const label=document.createElement("label");
      const check=document.createElement("input");
      check.type="checkbox";
      check.checked=key==="offline"?draft[key]===true:draft[key]!==false;
      check.onchange=()=>draft[key]=check.checked;
      label.append(check,title);
      row.append(label);
      list.append(row);
      return row;
    }
    option("overview","Dagens overblik");
    option("offline","Behold seneste overblik ved forbindelsesfejl");
    list.insertAdjacentHTML("beforeend","<p>Kun på en privat skærm. Oplysninger kan stadig ses, hvis forbindelsen afbrydes. De gemmes ikke på disken.</p>");
    option("summary","Mad, elpris og besparelser");
    option("descriptions","Forklaring under appnavne");
    list.insertAdjacentHTML("beforeend","<h2>Fra Home Assistant</h2><p>Vælg de oplysninger, der skal vises i dagens overblik. Tryk på en lampe for at åbne dens betjening.</p>");
    selectEntity(host,list,draft,"weather","Vejr","weather");
    if(!draft.sources) selectEntity(host,list,draft,"calendar","Fælles kalender","calendar");
    else elLink();
    function elLink(){
      const note=document.createElement("p");
      note.textContent="Rediger kalendere under Hjem → Kalendere.";
      list.append(note);
    }
    selectEntity(host,list,draft,"light","Lampe 1","light");
    selectEntity(host,list,draft,"light2","Lampe 2","light");
    if (active.length) list.insertAdjacentHTML("beforeend","<h2>Genveje</h2><p>Træk et kort, eller brug pilene. Vælg størrelse ved hvert modul.</p>");
    for (const [index,id] of order(active,draft).entries()) {
      const name=host.nameFor(id);
      const row=option(id,name);
      row.dataset.name=id;
      row.draggable=true;
      row.ondragstart=e=>{dragging=id;e.dataTransfer.setData("text/plain",id);};
      row.ondragover=e=>{if(dragging){e.preventDefault();row.classList.add("drag");}};
      row.ondragleave=()=>row.classList.remove("drag");
      row.ondragend=()=>{dragging=null;};
      row.ondrop=e=>{e.preventDefault();if(dragging)move(dragging,index);dragging=null;};
      const controls=document.createElement("div");
      controls.className="actions";
      row.append(controls);
      const size=document.createElement("select");
      size.setAttribute("aria-label","Størrelse på "+name);
      for(const [key,text] of [["normal","Normal"],["small","Lille"],["wide","Bred"]]) size.add(new Option(text,key));
      size.value=draft["size_"+id] || "normal";
      size.onchange=()=>draft["size_"+id]=size.value;
      controls.append(size);
      for(const [offset,label] of [[-1,"op"],[1,"ned"]]) {
        const button=host.action(controls,offset<0?"↑":"↓",()=>move(id,index+offset),"secondary");
        button.disabled=index+offset<0 || index+offset>=active.length;
        button.setAttribute("aria-label","Flyt "+name+" "+label);
      }
      host.action(controls,index===0?"★ Øverst":"Vis øverst",()=>move(id,0),"secondary").disabled=index===0;
    }
  };
  paint();
  host.action(actions,"Gem",async ()=>{
    if(!Object.keys(draft).length){
      for(const key of ["enabled","sources","guide","busy","tips","weekSources","routineWeek","routines","workPage"])if(host.prefs[key])draft[key]=host.prefs[key];
    }
    draft.syncLayout=check.checked;
    if(check.checked){
      if(!state.ready){
        status.textContent="Ingen forbindelse til kontoens layout. Prøv igen eller slå synkronisering fra.";
        return;
      }
      if(previous!==JSON.stringify(state.value) && state.value){
        status.textContent="Kontoens layout er ændret. Hent det før du gemmer.";
        return;
      }
      main.inert=true;
      try {
        await host.h.connection.sendMessagePromise({type:"frontend/set_user_data",key:layoutKey,value:layout(draft,state.ids)});
      } catch {
        status.textContent="Layoutet kunne ikke gemmes på kontoen. Prøv igen.";
        return;
      } finally {main.inert=false;}
      if(!main.isConnected || host.layoutState!==state) return;
    }
    remember(host,draft);
    host.show("home");
  });
  host.action(actions,"Annuller",()=>host.show("home"),"secondary");
  host.action(actions,"Gendan standard",()=>{draft={};paint();},"secondary");
}

export function order(ids,prefs) {
  const saved=Array.isArray(prefs.order)?prefs.order:[prefs.first];
  return [...new Set([...saved.filter(id=>ids.includes(id)),...ids])];
}

function selectEntity(host,box,draft,key,label,domain) {
  const line=document.createElement("label");
  line.className="option";
  line.append(label);
  const select=document.createElement("select");
  select.setAttribute("aria-label",label);
  select.add(new Option("Fra",""));
  for (const [id,state] of Object.entries(host.h.states || {})) {
    if(id.startsWith(domain+".")) select.add(new Option(state.attributes?.friendly_name || id,id));
  }
  select.value=draft[key] || "";
  select.onchange=()=>draft[key]=select.value;
  line.append(select);
  box.append(line);
}

export function greeting(time) {
  const hour=Number(time.slice(0,2));
  return hour<5?"Godnat":hour<11?"Godmorgen":hour<18?"Goddag":"Godaften";
}

export const weatherNames={
  sunny:"Sol",cloudy:"Skyet",partlycloudy:"Let skyet",rainy:"Regn",pouring:"Kraftig regn",
  snowy:"Sne",fog:"Tåge",windy:"Blæst","clear-night":"Klart","windy-variant":"Blæst",
  lightning:"Torden","lightning-rainy":"Torden og regn",hail:"Hagl","snowy-rainy":"Slud",exceptional:"Usædvanligt vejr"
};

export function scene(host,box) {
  const prefs=host.prefs;
  const states=host.h.states || {};
  const fragment=document.createDocumentFragment();
  function more(entity) {
    host.dispatchEvent(new CustomEvent("hass-more-info",{detail:{entityId:entity},bubbles:true,composed:true}));
  }
  if(prefs.weather?.startsWith("weather.")) {
    const weather=states[prefs.weather];
    if(weather && weatherNames[weather.state]) {
      const a=weather.attributes;
      const temperature=Number.isFinite(a.temperature)?a.temperature.toLocaleString("da-DK")+" "+(a.temperature_unit||"°C"):"";
      host.action(fragment,[weatherNames[weather.state],temperature].filter(Boolean).join(" · "),()=>more(prefs.weather),"secondary");
    }
  }
  for(const id of new Set([prefs.light,prefs.light2])) {
    if(!id?.startsWith("light.") || !states[id]) continue;
    const entity=states[id];
    const state=entity.state==="on"?"Tændt":entity.state==="off"?"Slukket":"Ikke tilgængelig";
    host.action(fragment,(entity.attributes.friendly_name||id)+" · "+state,()=>more(id),"secondary");
  }
  box.append(fragment);
}
