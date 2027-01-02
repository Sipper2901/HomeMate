import {el,input,choose} from "./calendar.js";

const inbox=(host,action,data={})=>host.h.callWS({type:"homemate/inbox",action,...data});
const name=s=>s.attributes.friendly_name||s.entity_id;

export async function badge(host){
  const button=host.shadowRoot.querySelector("[data-inbox]");
  if(!button||host.wall||host.view!=="home")return;
  try{
    const {count}=await inbox(host,"count");
    if(button.isConnected)button.textContent=count?"NotifyMate · "+count:"NotifyMate";
  }catch{/* The inbox remains accessible if the counter cannot load. */}
}

export function scenePicker(host,area,kind){
  const scenes=Object.values(host.h.states).filter(s=>s?.entity_id?.startsWith("scene.")&&s.state!=="unavailable");
  if(!scenes.length)return;
  const panel=el(area,"details","","group");
  const title=kind==="cinema"?"Biograftilstand":"Spiltilstand";
  el(panel,"summary",title);
  const key=host.prefKey+".scene."+kind;
  let saved="";
  try{saved=localStorage.getItem(key)||"";}catch{}
  const select=choose(panel,"Home Assistant-scene",[["","Vælg en scene"],...scenes.map(s=>[s.entity_id,name(s)])],saved);
  const status=el(panel,"small","Valget huskes i denne browser. Scenen aktiveres først, når du trykker Start.");
  status.setAttribute("role","status");
  const run=host.action(panel,"Start "+title.toLowerCase(),async()=>{
    const id=select.value;
    if(!scenes.some(s=>s.entity_id===id))return;
    run.disabled=true;
    try{
      await host.h.callService("scene","turn_on",{entity_id:id});
      status.textContent="Scenen er aktiveret.";
    }catch{status.textContent="Kunne ikke aktivere scenen.";}
    finally{run.disabled=false;}
  });
  run.disabled=!select.value;
  select.onchange=()=>{
    run.disabled=!select.value;
    try{localStorage.setItem(key,select.value);}catch{status.textContent="Valget gælder kun på denne side.";}
  };
}

export function inboxPage(host,area,status){
  let pending=false, onlyNew=false,scope="all",wake,groupBy="time";
  const draft=new Map();
  let expanded=false;
  host.leaveSpace=()=>{clearTimeout(wake);host.leaveSpace=null;};
  async function load(action="list",args={}){
    if(pending)return;
    pending=true;area.inert=true;
    status.textContent=action==="check"?"Kontrollerer forbindelser og anmodninger…":"Henter beskeder…";
    try{
      const data=await inbox(host,action,args);
      if(!area.isConnected)return;
      if(action==="settings"){draft.clear();expanded=false;}
      area.replaceChildren();
      clearTimeout(wake);
      const family=r=>["discover","board"].includes(r.target);
      const later=r=>r.until>data.now;
      const deferred=data.items.filter(later);
      const categories=[["all",deferred.length?"Aktuelle beskeder":"Alle beskeder"],["family","Familien"],["personal","Personlige"]];
      if(deferred.length)categories.push(["later","Udsatte ("+deferred.length+")"]);
      else if(scope==="later")scope="all";
      const inScope=r=>scope==="later"?later(r):!later(r)&&(scope==="all"||family(r)===(scope==="family"));
      const shown=()=>data.items.filter(r=>inScope(r)&&(!onlyNew||!r.read)).map(r=>r.id);
      const channel=choose(area,"Vis beskeder",categories,scope);
      const bar=el(area,"div","","actions inbox-actions");
      const showLater=host.action(bar,"Vis udsatte",()=>{scope="later";channel.value=scope;paint();},"secondary");
      const boardLink=host.action(bar,"Åbn familietavlen",()=>host.show("board"));
      host.action(bar,"Opdater indbakke",()=>load(),"secondary");
      if(host.can("servers"))host.action(bar,"Tjek nu",()=>load("check"));
      const markAll=host.action(bar,"Læs alle",()=>load("read",{scope,shown:shown()}),"secondary");
      const clear=host.action(bar,"Ryd læste",()=>{
        if(confirm("Fjern læste beskeder i den valgte visning fra din indbakke?"))load("clear",{scope,shown:shown()});
      },"secondary");
      const settings=el(area,"details","","group");
      el(settings,"summary","Beskedindstillinger");
      const club=input(settings,"Nyt fra familien · aktiviteter på tværs af moduler","checkbox",data.club);
      const board=input(settings,"Nye indlæg på familietavlen · kun i indbakken","checkbox",data.board);
      const rewards=input(settings,"Godkendelser, belønninger og køb i indbakken","checkbox",data.rewards!==false);
      const movies=input(settings,"Følg mine Seerr-anmodninger hvert 5. minut","checkbox",data.movies);
      const hours=Array.from({length:24},(_,i)=>[String(i),String(i).padStart(2,"0")+":00"]);
      const tasks=choose(settings,"Påmindelse om egne TaskMate-opgaver",[["-1","Fra"],...hours],String(data.tasks??-1));
      let servers,phone,start,end;
      if(host.can("servers")){
        servers=input(settings,"Giv besked ved forbindelsesfejl og genoprettelse","checkbox",data.servers);
        phone=choose(settings,"Mobilbesked",[["","Kun indbakke"],...data.phones.map(p=>[p,p.replace(/^mobile_app_/,"")])],data.phone);
        const quiet=el(settings,"div","","pair");
        start=choose(quiet,"Ro fra",hours,String(data.start));
        end=choose(quiet,"Ro til",hours,String(data.end));
        el(settings,"small","I roperioden gemmes beskeder kun her. Vælg samme klokkeslæt for at slå ro fra.");
      }
      settings.open=expanded;
      settings.ontoggle=()=>{if(settings.isConnected)expanded=settings.open;};
      for(const [key,field] of Object.entries({board,club,rewards,movies,tasks,servers,phone,start,end})){
        if(!field){draft.delete(key);continue;}
        const prop=field.type==="checkbox"?"checked":"value";
        const original=field[prop];
        if(draft.has(key)){
          const value=draft.get(key);
          if(field.options&&![...field.options].some(o=>o.value===value))draft.delete(key);
          else field[prop]=value;
        }
        field.onchange=()=>{
          if(field[prop]===original)draft.delete(key);
          else draft.set(key,field[prop]);
        };
      }
      host.action(settings,"Gem beskedvalg",()=>load("settings",{board:board.checked,club:club.checked,rewards:rewards.checked,movies:movies.checked,tasks:Number(tasks.value),...(servers?{
        servers:servers.checked,phone:phone.value,start:Number(start.value),end:Number(end.value)}:{})}));
      scenePicker(host,area,"cinema");
      const filter=input(area,"Kun ulæste","checkbox",onlyNew);
      const grouping=choose(area,"Gruppér beskeder",[["time","Nyeste først"],["app","Efter app"],["urgent","Vigtige først"]],groupBy);
      grouping.onchange=()=>{groupBy=grouping.value;paint();};
      const app=r=>({discover:"Nyt fra familien",board:"Familietavlen",servers:"ServerMate",rewardmate:"RewardMate",taskmate:"TaskMate",movies:"MediaMate"})[r.target]||"HomeMate";
      const list=el(area,"div");
      function paint(saved=false){
        const rows=data.items.filter(inScope);
        const unread=rows.filter(r=>!r.read);
        status.textContent=(saved?"Indstillinger gemt. ":"")+unread.length+" ulæste · "+rows.length+" i alt";
        boardLink.hidden=scope!=="family"||!host.appEnabled("board");
        showLater.hidden=!deferred.length||scope==="later";
        if(!showLater.hidden)status.textContent+=" · "+deferred.length+(deferred.length===1?" udsat":" udsatte");
        markAll.hidden=clear.hidden=scope==="later";
        clear.hidden=clear.hidden||onlyNew;
        markAll.disabled=!unread.length;
        clear.disabled=rows.length===unread.length;
        list.replaceChildren();
        const items=onlyNew?unread:rows;
        if(!items.length)el(list,"p",deferred.length&&scope==="all"?"Ingen aktuelle beskeder. Udsatte beskeder vender tilbage i indbakken uden mobilbesked.":onlyNew?"Du har ingen ulæste beskeder.":"Ingen beskeder her endnu. Vælg, hvad du vil følge, under Beskedindstillinger.");
        const heading=r=>groupBy==="app"?app(r):r.urgent?"Vigtige":"Andre beskeder";
        if(groupBy==="app")items.sort((a,b)=>app(a).localeCompare(app(b),"da"));
        if(groupBy==="urgent")items.sort((a,b)=>Number(!!b.urgent)-Number(!!a.urgent));
        let previous;
        for(const row of items){
          if(groupBy!=="time"&&previous!==heading(row)){
            previous=heading(row);
            el(list,"h2",previous);
          }
          const card=el(list,"article","","group");
          card.style.borderLeft="5px solid "+(row.urgent?"#cc7620":row.read?"var(--line)":"var(--accent)");
          el(card,"small",[family(row)?"Familien":row.target==="servers"?"ServerMate":row.target==="rewardmate"?"RewardMate":row.target==="taskmate"?"TaskMate":"MediaMate",
            new Date(row.time).toLocaleString("da-DK",{timeZone:host.h.config.time_zone}),row.read?"Læst":"Ny"].join(" · "));
          el(card,"strong",row.text);
          const actions=el(card,"div","","actions inbox-actions");
          if(later(row)){
            el(card,"small","Vises igen "+new Date(row.until*1000).toLocaleString("da-DK",{
              timeZone:host.h.config.time_zone,weekday:"short",hour:"2-digit",minute:"2-digit"}));
            host.action(actions,"Vis nu",()=>load("resume",{item:row.id}),"secondary");
          }else if(!row.read){
            host.action(actions,"Markér læst",()=>load("read",{item:row.id}),"secondary");
            const duration=choose(actions,"Udsæt i",[["15","15 minutter"],["60","1 time"],["180","3 timer"]],"60");
            const snooze=host.action(actions,"Udsæt en time",()=>load("snooze",{item:row.id,minutes:Number(duration.value)}),"secondary");
            duration.onchange=()=>{snooze.textContent="Udsæt "+duration.selectedOptions[0].text;};
          }
          if(!host.appEnabled(row.target))continue;
          host.action(actions,row.target==="board"?"Se indlæg":row.target==="discover"?"Udforsk":row.target==="servers"?"Vis servere":row.target==="rewardmate"?"Åbn RewardMate":row.target==="taskmate"?"Åbn opgaver":"Vis anmodninger",()=>host.show(row.target,row.target==="board"&&row.post_id?{post:row.post_id}:undefined));
        }
      }
      filter.onchange=()=>{onlyNew=filter.checked;paint();};
      channel.onchange=()=>{scope=channel.value;paint();};
      paint(action==="settings");
      if(deferred.length){
        const seconds=Math.min(...deferred.map(r=>r.until))-data.now;
        wake=setTimeout(()=>{
          if(!area.isConnected)return;
          if(settings.open||pending)status.textContent="En udsat besked er klar. Opdater indbakken, når du er færdig.";
          else load();
        },Math.ceil(seconds*1000)+100);
      }
    }catch{status.textContent="Indbakken kunne ikke opdateres. Prøv igen.";}
    finally{pending=false;area.inert=false;}
  }
  load();
}

// Each account owns its game list and film favourites in Home Assistant.
export async function collection(host,key,change){
  const h=host.h;
  const result=await h.callWS({type:"frontend/get_user_data",key});
  if(!result||!Object.hasOwn(result,"value")||result.value!=null&&!Array.isArray(result.value))throw Error();
  const items=result.value||[];
  if(!change)return items;
  const next=change(items);
  if(next.length>100)throw Error("Listen har plads til 100 titler.");
  if(h.user.id!==host.h.user.id)throw Error();
  await h.callWS({type:"frontend/set_user_data",key,value:next});
  return next;
}

export function gameList(host,area){
  scenePicker(host,area,"gaming");
  const box=el(area,"details","","group");
  el(box,"summary","Mine spil og ønsker");
  const form=el(box,"form","","group");
  const title=input(form,"Spiltitel","text","",{maxLength:90,required:true});
  const system=choose(form,"Platform",["PS5","PS4","Xbox","Steam","Nintendo","Epic Games","Andet"].map(x=>[x,x]));
  const states=[["wish","Ønskeliste"],["owned","På hylden"],["playing","Spiller"],["done","Gennemført"]];
  const stage=choose(form,"Spilstatus",states);
  el(form,"button","Tilføj spil").type="submit";
  const status=el(box,"small");status.setAttribute("role","status");
  const list=el(box,"div");
  async function refresh(change){
    box.inert=true;
    try{
      const rows=await collection(host,"homemate_games_v1",change);
      if(!box.isConnected)return;
      list.replaceChildren();
      status.textContent=states.map(([key,label])=>label+" "+rows.filter(r=>r.stage===key).length).join(" · ");
      for(const row of rows){
        const line=el(list,"div","","group");
        el(line,"strong",row.title+" · "+row.system);
        const select=choose(line,"Status for "+row.title,states,row.stage);
        select.onchange=()=>refresh(items=>items.map(r=>r.id===row.id?{...r,stage:select.value}:r));
        host.action(line,"Fjern spil",()=>{
          if(confirm("Fjern "+row.title+" fra din liste?"))refresh(items=>items.filter(r=>r.id!==row.id));
        },"secondary");
      }
      if(change)title.value="";
    }catch(e){status.textContent=e.message||"Kunne ikke hente eller gemme listen.";}
    finally{box.inert=false;}
  }
  form.onsubmit=e=>{
    e.preventDefault();
    if(!title.value.trim())return;
    const game={id:crypto.randomUUID?.()||String(Date.now()),title:title.value.trim(),system:system.value,stage:stage.value};
    refresh(items=>[game,...items.filter(r=>r.title.toLowerCase()!==game.title.toLowerCase()||r.system!==game.system)]);
  };
  box.addEventListener("toggle",()=>{if(box.open)refresh();});
}

export function serverSensors(host,area){
  const grid=el(area,"div","","pair");
  let previous="";
  host.refreshMedia=()=>{
    const rows=Object.values(host.h.states).filter(s=>{
      const id=s.entity_id;
      const platform=host.h.entities?.[id]?.platform||"";
      return /^(sensor|binary_sensor)\./.test(id)&&
        /^(proxmoxve|synology_dsm|uptime_kuma|nut|systemmonitor|unraid|truenas|docker|pi_hole|adguard|tailscale|unifi)$/.test(platform);
    });
    const key=JSON.stringify(rows.map(r=>[r.entity_id,r.state]));
    if(key===previous)return;
    previous=key;
    grid.replaceChildren();
    for(const s of rows.slice(0,40)){
      const card=el(grid,"div","","group");
      el(card,"small",name(s));
      const unit=s.attributes.unit_of_measurement||"";
      el(card,"strong",s.state+" "+unit);
      if(unit==="%"&&Number.isFinite(Number(s.state))){
        const meter=el(card,"progress");meter.max=100;meter.value=Number(s.state);
        meter.setAttribute("aria-label",name(s));
      }
    }
  };
  host.refreshMedia();
}

export function consoleHistory(host,area,device){
  const panel=el(area,"details","","group");
  el(panel,"summary","Konsolaktivitet de sidste 7 dage");
  el(panel,"p","Estimat ud fra afspillerens status ‘playing’. Flere personer kan bruge samme konsol. Manglende historik kan påvirke tallene.");
  const output=el(panel,"div");
  let generation=0;
  const reset=()=>{
    generation++;
    output.replaceChildren();
    panel.hidden=!device.value;
    load.disabled=false;
  };
  const load=host.action(panel,"Hent aktivitet",async()=>{
    const version=++generation,id=device.value;
    const end=new Date();
    const bounds=Array.from({length:7},(_,i)=>new Date(end.getFullYear(),end.getMonth(),end.getDate()-6+i));
    bounds.push(end);
    load.disabled=true;
    output.textContent="Henter historik…";
    try{
      const query=new URLSearchParams({filter_entity_id:id,end_time:end.toISOString(),significant_changes_only:"0"});
      const data=await host.h.callApi("GET","history/period/"+bounds[0].toISOString()+"?"+query);
      if(version!==generation||!panel.isConnected)return;
      const rows=(data[0]||[]).map(r=>({time:Date.parse(r.last_changed||r.last_updated),state:r.state}))
        .filter(r=>Number.isFinite(r.time)&&r.time<=end).sort((a,b)=>a.time-b.time);
      if(!rows.length){output.textContent="Ingen historik for denne enhed.";return;}
      output.replaceChildren();
      let total=0;
      for(let d=0;d<7;d++){
        let active=0,known=0;
        for(const [i,row] of rows.entries()){
          const duration=Math.min(bounds[d+1],rows[i+1]?.time??end)-Math.max(bounds[d],row.time);
          if(duration<=0||["unknown","unavailable"].includes(row.state))continue;
          known+=duration;
          if(row.state==="playing")active+=duration;
        }
        total+=active;
        const day=bounds[d].toLocaleDateString("da-DK",{weekday:"short",day:"numeric",month:"short"});
        el(output,"div",day+" · "+(known?Math.round(active/60000)+" min":"Ingen data"));
        if(known){
          const bar=el(output,"progress");
          bar.max=Math.max(1,bounds[d+1]-bounds[d]);
          bar.value=active;
          bar.setAttribute("aria-label",day+" · Andel af dagen med aktivitet");
        }
      }
      el(output,"strong","Anslået aktivitet i alt · "+Math.round(total/60000)+" min");
    }catch{
      if(version===generation)output.textContent="Kunne ikke hente aktivitet. Tjek adgang til historik i Home Assistant.";
    }finally{if(version===generation)load.disabled=false;}
  },"secondary");
  device.addEventListener("change",reset);
  reset();
}
