import {el, input, choose} from "./calendar.js";

const services={seerr:"Seerr / Jellyseerr",plex:"Plex",jellyfin:"Jellyfin",sonarr:"Sonarr",
  radarr:"Radarr",prowlarr:"Prowlarr",lidarr:"Lidarr",qbittorrent:"qBittorrent",
  transmission:"Transmission",deluge:"Deluge Web",sabnzbd:"SABnzbd",unraid:"Unraid",
  truenas:"TrueNAS",truenas_rest:"TrueNAS (ældre REST)"};
const call=(host,action,data={})=>host.h.callWS({type:"homemate/media",action,...data});
const errorText=e=>e?.message||"Handlingen mislykkedes. Kontrollér forbindelsen.";
const label=s=>s.attributes.friendly_name||s.entity_id;
const platform=(h,s)=>[h.entities?.[s.entity_id]?.platform,s.entity_id,label(s)].join(" ");
const players=h=>Object.values(h.states).filter(s=>s.entity_id.startsWith("media_player."));
const tabs={movies:"Film",music:"Spotify",consoles:"Konsoller",servers:"Servere"};

export function mediaPage(host,main,view){
  main.classList.add("media-page");
  el(main,"style",`
    .media-page [hidden]{display:none!important}
    .media-page .group{overflow-wrap:anywhere}
    .media-page .console{border-top:4px solid #3475ce}
    .media-page .console strong{font-size:1.24rem}
    .media-page .reading{display:block;font-size:1.35rem;font-weight:650}
    .media-page .pair>.group{margin:4px 0}
    .media-page .actions button[aria-pressed=true]{outline:none}
    .media-page .group button{min-height:44px}
    .media-page progress{width:100%;accent-color:var(--accent)}
  `);
  const nav=el(main,"div","","actions");
  for(const [id,title] of Object.entries(tabs)){
    if(id==="servers"&&!host.h.user.is_admin) continue;
    const b=host.action(nav,title,()=>host.show(id),view===id?"":"secondary");
    b.setAttribute("aria-pressed",view===id);
  }
  el(main,"h1",({movies:"Film i Seerr",music:"Spotify",consoles:"PlayStation og Xbox",servers:"Serverstatus"})[view]);
  const status=el(main,"p");
  status.setAttribute("role","status");
  const area=el(main,"div");
  if(view==="servers"&&host.h.user.is_admin) return servers(host,area,status);
  if(view==="movies") return movies(host,area,status);
  if(view==="music"||view==="consoles") return devices(host,area,status,view==="music");
}

function servers(host,area,status){
  let configs={};
  const cards=el(area,"div","","pair");
  const refresh=host.action(area,"Opdater serverstatus",()=>load());
  const setup=el(area,"details","","group");
  el(setup,"summary","Forbindelser");
  el(setup,"p","Brug serverens baseadresse uden API-sti. Brug HTTPS og nøgler med færrest mulige rettigheder. HTTP sender login ukrypteret. Nøgler gemmes i Home Assistant og kan indgå i backup.");
  const form=el(setup,"form","","group");
  const service=choose(form,"Tjeneste",Object.entries(services),"seerr");
  const url=input(form,"Baseadresse","url","",{placeholder:"https://server.example",required:true,maxLength:500});
  const username=input(form,"Brugernavn","text","",{autocomplete:"off",maxLength:128});
  const token=input(form,"API-nøgle, token eller adgangskode","password","",{autocomplete:"new-password",maxLength:512});
  const share=input(form,"Giv alle familieprofiler søge- og anmodningsadgang via denne Seerr-konto","checkbox",false);
  const warning=el(form,"small","Seerr kan godkende automatisk med API-nøglens rettigheder. Brug kun deling med betroede profiler.");
  const actions=el(form,"div","","actions");
  el(actions,"button","Gem forbindelse").type="submit";
  const remove=host.action(actions,"Fjern forbindelse",()=>{
    if(confirm("Fjern forbindelsen og dens lokale historik?"))load("remove",{service:service.value});
  },"secondary");
  remove.type="button";
  function change(){
    const id=service.value, old=configs[id];
    url.value=old?.url||"";
    username.value=old?.username||"";
    username.parentElement.hidden=!["qbittorrent","transmission"].includes(id);
    username.required=!username.parentElement.hidden;
    token.value="";
    token.placeholder=old?"Tomt felt beholder nøglen ved samme adresse":"";
    token.required=!old;
    share.checked=!!old?.share;
    share.parentElement.hidden=warning.hidden=id!=="seerr";
    remove.hidden=!old;
  }
  service.onchange=change;
  form.onsubmit=e=>{
    e.preventDefault();
    load("save",{service:service.value,url:url.value,key:token.value,username:username.value,share:share.checked});
  };
  async function load(action="settings",args={}){
    if(refresh.disabled)return;
    refresh.disabled=true;
    form.inert=true;
    status.textContent="Henter forbindelser…";
    try{
      configs=await call(host,action,args);
      if(!area.isConnected)return;
      change();
      cards.replaceChildren();
      if(!Object.keys(configs).length){
        setup.open=true;
        status.textContent="Vælg den første tjeneste under Forbindelser.";
        return;
      }
      status.textContent="Kontrollerer serverne…";
      const result=await call(host,"connections");
      for(const [key,value] of Object.entries(result)){
        const card=el(cards,"div","","group");
        el(card,"strong",services[key]);
        el(card,"span",value);
        host.action(card,"Rediger "+services[key],()=>{
          service.value=key;change();setup.open=true;url.focus();
        },"secondary");
      }
      status.textContent="Senest kontrolleret "+new Date().toLocaleTimeString("da-DK");
    }catch(e){status.textContent=errorText(e);}
    finally{refresh.disabled=false;form.inert=false;}
  }
  change();load();
}

function movies(host,area,status){
  const form=el(area,"form","","group");
  const query=input(form,"Filmtitel","search","",{maxLength:100,placeholder:"Søg efter en film…",required:true});
  el(form,"button","Søg i Seerr").type="submit";
  const recent=host.action(area,"Mine seneste anmodninger",()=>load("recent"),"secondary");
  const grid=el(area,"div","","pair");
  async function load(action){
    if(recent.disabled)return;
    form.inert=true;recent.disabled=true;status.textContent="Henter film…";
    grid.replaceChildren();
    try{
      const items=await call(host,action,action==="search"?{query:query.value.trim()}:{});
      if(!area.isConnected)return;
      status.textContent=action==="recent"?"Anmodninger sendt herfra · brug Opdater status for at hente den aktuelle status.":items.length+" film fundet";
      if(!items.length)el(grid,"p",action==="recent"?"Ingen anmodninger endnu.":"Prøv en anden titel.");
      for(const item of items){
        const card=el(grid,"div","","group");
        el(card,"strong",[item.title,item.year].filter(Boolean).join(" · "));
        const state=el(card,"span",item.status);
        state.setAttribute("role","status");
        const actions=el(card,"div","","actions");
        async function update(kind){
          if(actions.inert)return;
          if(kind==="request"&&!confirm("Send en anmodning til Seerr om "+item.title+"?"))return;
          actions.inert=true;state.textContent="Henter status…";
          try{
            const info=await call(host,kind,{movie:item.id});
            state.textContent=info.status;request.hidden=!info.canRequest;
          }catch(e){state.textContent=errorText(e);}
          finally{actions.inert=false;}
        }
        const request=host.action(actions,"Anmod om film",()=>update("request"));
        request.hidden=!item.canRequest;
        host.action(actions,"Opdater status",()=>update("movie"),"secondary");
      }
    }catch(e){status.textContent=errorText(e);}
    finally{form.inert=false;recent.disabled=false;}
  }
  form.onsubmit=e=>{e.preventDefault();load("search");};
  load("recent");
}

function spotifyUri(value){
  const match=value.trim().match(/^(?:spotify:|https:\/\/open\.spotify\.com\/(?:intl-[a-z]+\/)?)(album|artist|playlist|track|episode|show)[:/]([A-Za-z0-9]{22})(?:\?.*)?$/);
  return match?"spotify:"+match[1]+":"+match[2]:"";
}

function devices(host,area,status,music){
  const isPS5=x=>/playstation[ _-]*5|ps5/i.test(platform(host.h,x));
  const consolePattern=/playstation|xbox|\bps[345n]\b|(?:^|[._ ])ps[345n](?:[._ ]|$)/i;
  const options=players(host.h).filter(s=>music?
    /spotify|music_assistant|music assistant/i.test(platform(host.h,s)):consolePattern.test(platform(host.h,s)));
  const all=players(host.h);
  el(area,"p",music?"Vælg din Spotify-konto i Home Assistant og derefter en aktiv Spotify Connect-enhed. En Music Assistant-afspiller med Spotify kan også bruges.":"Status og betjening kommer fra Home Assistant. Knapper vises kun for funktioner, som afspilleren understøtter.");
  const device=choose(area,music?"Musikafspiller":"Konsol",[["","Vælg enhed"],...all.map(s=>[s.entity_id,label(s)])],options[0]?.entity_id||"");
  if(!options.length)el(area,"p",music?"Ingen Spotify-afspiller fundet automatisk. Tilføj Spotify i Home Assistant, eller vælg en kompatibel afspiller ovenfor.":"Ingen konsolafspiller fundet automatisk. Brug Home Assistants Xbox- eller PlayStation-integration eller vælg enheden ovenfor.");
  const live=el(area,"div");
  const play=music?el(area,"form","","group"):null;
  let uri,submit;
  if(music){
    uri=input(play,"Spotify-link eller URI","text","",{placeholder:"https://open.spotify.com/playlist/…",maxLength:500,required:true});
    submit=el(play,"button","Afspil på valgt enhed");
    submit.type="submit";
    play.onsubmit=e=>{
      e.preventDefault();
      const id=spotifyUri(uri.value);
      if(!id){status.textContent="Brug et gyldigt Spotify-link eller en Spotify-URI.";return;}
      send("play_media",{media_content_type:id.split(":")[1],media_content_id:id});
    };
  }
  const library=el(area,"div");
  let browsing=0;
  async function browse(stack=[]){
    const stamp=++browsing;
    const id=device.value;
    const parent=stack.at(-1);
    library.textContent="Henter bibliotek…";
    try{
      const data=await host.h.callWS({type:"media_player/browse_media",entity_id:id,...(parent||{})});
      if(stamp!==browsing||!area.isConnected||id!==device.value)return;
      library.replaceChildren();
      el(library,"h2",data.title||"Bibliotek");
      if(parent)host.action(library,"Tilbage i bibliotek",()=>browse(stack.slice(0,-1)),"secondary");
      for(const row of data.children||[]){
        const entry=el(library,"div","","option");
        el(entry,"strong",row.title);
        const info={media_content_id:row.media_content_id,media_content_type:row.media_content_type};
        if(row.can_expand)host.action(entry,"Åbn",()=>browse([...stack,info]),"secondary");
        if(row.can_play)host.action(entry,"Afspil",()=>send("play_media",info));
      }
    }catch{if(stamp===browsing)library.textContent="Biblioteket kunne ikke åbnes.";}
  }
  const sensors=el(area,"div","","pair");
  let previous="",pending=false;
  async function send(service,data={},domain="media_player",id=device.value){
    if(pending||!host.h.states[id])return;
    pending=true;area.inert=true;
    status.textContent="Sender til "+label(host.h.states[id])+"…";
    try{
      await host.h.callService(domain,service,{entity_id:id,...data});
      status.textContent="Kommando sendt.";
    }catch(e){status.textContent=errorText(e);}
    finally{pending=false;area.inert=false;}
  }
  function refresh(){
    if(!area.isConnected)return;
    const s=host.h.states[device.value];
    const info=music?[]:Object.values(host.h.states).filter(x=>/^(binary_sensor|sensor)\./.test(x.entity_id)&&consolePattern.test(platform(host.h,x)));
    const remotes=music?[]:Object.values(host.h.states).filter(x=>x.entity_id.startsWith("remote.") && /xbox/i.test(platform(host.h,x)));
    const buttons=music?[]:Object.values(host.h.states).filter(x=>x.entity_id.startsWith("button.")&&isPS5(x)&&x.state!=="unavailable"&&
      /(?:^|[ _.-])(wake|wake_up|rest|rest_mode|standby|væk|hviletilstand|power_on|turn_on|tænd)(?:$|[ _.-])/i.test(platform(host.h,x)));
    const key=JSON.stringify([buttons.map(label),remotes.map(r=>[r.entity_id,r.state]),device.value,s?.state,s?.attributes,info.map(x=>[x.entity_id,x.state])]);
    if(key===previous)return;
    previous=key;
    live.replaceChildren();sensors.replaceChildren();
    const psnNames={trophy_level:"Trofæniveau",trophy_level_progress:"Næste niveau",
      earned_trophies_platinum:"Platin",earned_trophies_gold:"Guld",earned_trophies_silver:"Sølv",
      earned_trophies_bronze:"Bronze",last_online:"Senest online",now_playing:"Spiller nu",
      online_status:"PSN-status",online_id:"Spiller"};
    if(!music && (buttons.length || (s && isPS5(s)) || info.some(isPS5))){
      const ps5=el(sensors,"div","","group console");
      ps5.style.gridColumn="1 / -1";
      el(ps5,"strong","PlayStation 5");
      el(ps5,"span","PlayStation Network viser spilaktivitet. Trofæer hører til PSN-kontoen på tværs af spil og konsoller.");
      if(host.h.services?.button?.press){
        for(const b of buttons)host.action(ps5,label(b),()=>{
          if(confirm("Kør "+label(b)+"?"))send("press",{},"button",b.entity_id);
        },"secondary");
      }
    }
    for(const x of info){
      const card=el(sensors,"div","","group");
      const entry=host.h.entities?.[x.entity_id];
      const field=entry?.translation_key;
      const title=entry?.platform==="playstation_network"&&psnNames[field];
      el(card,"strong",title||label(x));
      if(title)el(card,"small",label(x));
      let value=({availabletoplay:"Klar til spil",availabletocommunicate:"Online",busy:"Optaget",
        offline:"Offline",unavailable:"Utilgængelig",unknown:"Ukendt"})[x.state]||x.state;
      if((field==="last_online"||x.attributes.device_class==="timestamp")&&Number.isFinite(Date.parse(x.state))){
        value=new Date(x.state).toLocaleString("da-DK",{timeZone:host.h.config.time_zone});
      }
      el(card,"span",value+(x.attributes.unit_of_measurement||""),"reading");
      if(field==="trophy_level_progress" && Number.isFinite(Number(x.state))){
        const meter=el(card,"progress");
        meter.max=100;meter.value=Number(x.state);
        meter.setAttribute("aria-label","Fremskridt mod næste PSN-niveau");
      }
    }
    if(host.h.services?.remote?.send_command)for(const r of remotes){
      if(["unknown","unavailable"].includes(r.state))continue;
      const card=el(sensors,"div","","group");
      el(card,"strong","Xbox · "+label(r));
      const buttons=el(card,"div","","actions");
      for(const [text,command] of [["Startside","GoHome"],["Tilbage","GoBack"],["Guide","ShowGuide"],["Afspil","Play"],["Pause","Pause"]]){
        host.action(buttons,text,()=>send("send_command",{command:[command]},"remote",r.entity_id),"secondary");
      }
    }
    if(play)play.hidden=true;
    if(!s)return;
    const a=s.attributes,f=a.supported_features||0;
    const box=el(live,"div","","group");
    el(box,"strong",a.media_title||a.app_name||label(s));
    const psn=host.h.entities?.[s.entity_id]?.platform==="playstation_network";
    el(box,"span",[a.media_artist,a.media_album_name,a.source,psn?({playing:"Spiller nu",on:"Online",off:"Ingen aktiv session"})[s.state]||s.state:({playing:"Afspiller",paused:"Pause",idle:"Klar",off:"Slukket",on:"Tændt",unavailable:"Utilgængelig"})[s.state]||s.state].filter(Boolean).join(" · "));
    if(["unavailable","unknown"].includes(s.state))return;
    if((f&2048)&&a.source_list?.length){
      const source=choose(box,music?"Lydudgang":"Spil eller kilde",[["","Vælg"],...a.source_list.map(n=>[n,n])],a.source||"");
      source.onchange=()=>{if(source.value)send("select_source",{source:source.value});};
    }
    const bar=el(box,"div","","actions");
    const button=(flag,name,service)=>{
      if(f&flag)host.action(bar,name,()=>{
        if(service!=="turn_off"||confirm("Sluk "+label(s)+"?"))send(service);
      },"secondary");
    };
    if(s.state==="off")button(128,"Tænd","turn_on");
    else{
      button(16,"Forrige","media_previous_track");
      if(s.state==="playing")button(1,"Pause","media_pause");
      else button(16384,"Afspil","media_play");
      button(32,"Næste","media_next_track");
      if(!music)button(256,"Sluk","turn_off");
      if((f&4)&&typeof a.volume_level==="number"){
        const volume=input(box,"Lydstyrke","range",Math.round(100*a.volume_level),{min:0,max:100,step:1});
        volume.onchange=()=>send("volume_set",{volume_level:Number(volume.value)/100});
      }
    }
    if(play)play.hidden=!(f&512);
    if(f&131072)host.action(box,music?"Åbn musikbibliotek":"Vis spil og apps",()=>browse(),"secondary");
    if(!music && host.h.services?.ps4?.send_command && /ps4/i.test(platform(host.h,s)) && s.state!=="off"){
      const remote=el(box,"div","","actions");
      for(const [text,cmd] of [["←","left"],["↑","up"],["↓","down"],["→","right"],["OK","enter"],["Tilbage","back"],["PS","ps"]]){
        host.action(remote,text,()=>send("send_command",{command:cmd},"ps4"),"secondary");
      }
    }
    if(music && (f&2048) && !(f&512))el(box,"small","Vælg en aktiv lydudgang for at starte afspilning. Spotify kræver normalt Premium.");
    if(!bar.childNodes.length&&!f)el(box,"small","Denne enhed viser kun status.");
  }
  device.onchange=()=>{++browsing;library.replaceChildren();status.textContent="";refresh();};
  host.refreshMedia=refresh;
  refresh();
}
