import {el,input,choose} from "./calendar.js";

const name=s=>s.attributes.friendly_name||s.entity_id;
const available=s=>s&&!["unknown","unavailable"].includes(s.state);
const clock=n=>Math.floor(n/60)+":"+String(Math.floor(n%60)).padStart(2,"0");
const feature={pause:1,seek:2,volume:4,mute:8,previous:16,next:32,on:128,media:512,
  step:1024,source:2048,stop:4096,play:16384,shuffle:32768,browse:131072,repeat:262144,
  group:524288,enqueue:2097152,search:4194304};
const supports=(s,key)=>!!(s?.attributes.supported_features&feature[key]);
const spotifyUri=value=>{
  const link=value.trim().replace(/^https:\/\/open\.spotify\.com\/(?:intl-[a-z]+\/)?(?:embed\/)?([a-z]+)\/([A-Za-z0-9]{22})\/?(?:[?#].*)?$/,"spotify:$1:$2");
  const m=link.match(/^spotify:(album|artist|playlist|track|episode|show):([A-Za-z0-9]{22})(?:\?.*)?$/);
  return m?"spotify:"+m[1]+":"+m[2]:"";
};
const style=`
.music{display:grid;gap:14px;min-width:0;container-type:inline-size}
.music>*{min-width:0}
.music .group{margin:0;grid-template-columns:minmax(0,1fr)}
.music .playing{background:linear-gradient(130deg,#103943,#195950);color:white;border-radius:22px;padding:20px;display:grid;gap:15px}
.music .track{display:grid;grid-template-columns:minmax(78px,27%) minmax(0,1fr);align-items:center;gap:18px}
.music .track>div:last-child{display:grid;gap:6px;overflow-wrap:anywhere}
.music .playing select,.music progress{max-width:100%}
.music .playing input[type=range]{width:100%}
@container (min-width:720px){.music .playing{padding:26px}.music .track{grid-template-columns:144px minmax(0,1fr)}}
.music .track strong{font-size:clamp(20px,4cqw,30px);letter-spacing:-.03em;line-height:1.12;overflow-wrap:anywhere}
.music .cover{background:radial-gradient(circle,#fde7a5 0 12%,#133d3e 13% 17%,#0b292c 18% 53%,#50978e 54%);border-radius:16px;aspect-ratio:1;display:grid;place-items:center;overflow:hidden;font-size:30px}
.music .cover img{width:100%;height:100%;object-fit:cover;grid-area:1/1}
.music .playing small{color:#d0f1e7}
.music .playing button{border-color:#ffffff55;color:white}
.music .playing .primary{background:#d2f6d4;color:#123933}
.music .playing select{background:#153b40;color:white}
.music .actions{display:flex;gap:8px;flex-wrap:wrap;margin:0}
.music .actions>*{min-width:0;max-width:100%}
.music input[type=range]{accent-color:var(--accent);padding:0;min-height:44px}
.music .playing input[type=range]{accent-color:#e4ffb9}
.music .speaker{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:14px;flex-basis:100%}
.music .group-volume{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;flex-basis:100%;overflow-wrap:anywhere}
.music .speaker span{font-variant-numeric:tabular-nums}
.music .room-actions>button{flex-shrink:0}
.music .room-actions>label{flex:1 1 165px}
@container(max-width:400px){.music .room-actions>*{flex-basis:100%}}
.music summary{cursor:pointer;font-size:17px;font-weight:650}
.music .song{border-top:1px solid var(--line);padding:12px 0;display:grid;gap:8px;overflow-wrap:anywhere}
.music button{min-height:44px}
.music h2{margin:0}
@media(max-width:480px){.music .playing{padding:14px}.music .actions button{padding:10px 12px}.music .track{gap:12px}}
`;

export function musicPage(host,area,status){
  area.className="music";
  el(area,"style",style);
  const h=()=>host.h;
  const players=()=>{
    const states=h().states||{};
    return Object.keys(states).filter(id=>id.startsWith("media_player.")).map(id=>states[id]);
  };
  const platform=s=>h().entities?.[s.entity_id]?.platform||s.entity_id.split(".")[1].split("_")[0];
  const mass=s=>s&&s.attributes.device_class!=="tv"&&(
    h().entities?.[s.entity_id]?.platform?platform(s)==="music_assistant":s.entity_id.startsWith("media_player.music_assistant_"));
  const canTransfer=(a,b)=>available(a)&&available(b)&&mass(a)&&mass(b)&&a.entity_id!==b.entity_id&&
    h().entities?.[a.entity_id]?.config_entry_id===h().entities?.[b.entity_id]?.config_entry_id;
  const spotify=s=>platform(s)==="spotify";
  const button=(node,title,fn,primary=false)=>host.action(node,title,fn,primary?"primary":"secondary");
  const actions=node=>el(node,"div","","actions");
  const section=title=>{
    const d=el(area,"details","","group");el(d,"summary",title);return d;
  };
  const idKey=host.prefKey+".music.player";
  const device=choose(area,"Musikafspiller",[]);
  const current=()=>h().states[device.value];
  let preferred="";
  try{preferred=localStorage.getItem(idKey)||"";}catch{}
  if(!preferred.startsWith("media_player."))preferred="";
  const volumes=new Map();
  const live=el(area,"div"),controls=el(area,"div","","group"),results=el(area,"div");
  const favorites=section("Mine favoritter"),saved=el(favorites,"div");
  const rooms=section("Flere rum og flytning"),queue=section("Fælles kø og sangønsker");
  const timer=section("Sovetimer og vækkeur"),help=section("Forbind musiktjenester");
  el(help,"p","Spotify kræver Premium og en aktiv Spotify Connect-udgang. Åbn Spotify på højttaleren, hvis den mangler på listen.");
  el(help,"p","Forbind tjenester og højttalere i Music Assistant, og vælg derefter rummets afspiller her. Bibliotek, søgning, kø og grupper afhænger af integrationen.");
  let previous="",lastList="",lastTarget="",operation=0,busy=false,tick=()=>{},generation=0;
  let libraryToken=0,queueToken=0,stored=[],ready=false,lastGroup="";
  const failure=e=>{status.textContent=e?.message||"Handlingen mislykkedes. Tjek afspilleren og din adgang.";};
  async function send(service,data={},target=device.value,domain="media_player"){
    if(busy)return false;
    if(!available(current())||!available(h().states[target])){
      status.textContent="Afspilleren er ikke tilgængelig. Kontrollér dit valg.";
      return false;
    }
    const label=name(h().states[target]);
    busy=true;
    const token=++operation;
    status.textContent="Sender til "+label+"…";
    try{
      await h().callService(domain,service,{entity_id:target,...data});
      if(token!==operation||!area.isConnected||!available(h().states[target]))return false;
      status.textContent="Sendt til "+label;
      return true;
    }catch(e){if(token===operation)failure(e);return false;}
    finally{busy=false;}
  }
  async function browse(stack=[],query=""){
    const id=device.value,token=++libraryToken;
    results.textContent="Henter musik…";
    try{
      const data=await h().callWS(query?{type:"media_player/search_media",entity_id:id,search_query:query}:
        {type:"media_player/browse_media",entity_id:id,...(stack.at(-1)||{})});
      if(token!==libraryToken||!area.isConnected)return;
      const rows=query?data.result:data.children;
      results.replaceChildren();
      el(results,"h2",query?"Resultater for "+query:data.title||"Musikbibliotek");
      if(stack.length)button(results,"Tilbage i bibliotek",()=>browse(stack.slice(0,-1)));
      if(!rows?.length){el(results,"p","Ingen resultater.");return;}
      const filter=input(results,"Filtrér listen","search"),list=el(results,"div");
      const draw=()=>{
        list.replaceChildren();
        const matches=rows.filter(r=>r.title?.toLowerCase().includes(filter.value.toLowerCase()));
        let index=0;
        function more(){
          for(const row of matches.slice(index,index+25))song(list,row,stack);
          index+=25;
          if(index<matches.length)button(list,"Vis flere",e=>{e.currentTarget.remove();more();});
        }
        more();
        if(!matches.length)el(list,"p","Ingen match.");
      };
      filter.oninput=draw;draw();
    }catch(e){if(token===libraryToken){results.textContent="Kunne ikke hente musik.";failure(e);}}
  }
  const key="homemate_music_favorites_v1";
  async function save(next){
    if(!ready||busy)return;
    if(next.length>100){status.textContent="Du kan gemme op til 100 favoritter.";return;}
    busy=true;
    try{
      await h().callWS({type:"frontend/set_user_data",key,value:next});
      stored=next;renderSaved();status.textContent="Favoritter opdateret.";
    }catch(e){failure(e);}finally{busy=false;}
  }
  const canQueue=(s,type)=>spotify(s)?["track","episode"].includes(type):supports(s,"enqueue");
  function song(node,row,stack=[],favorite=false){
    const card=el(node,"div","","song");
    el(card,"strong",row.title);
    const bar=actions(card),s=current();
    const info={media_content_id:row.media_content_id,media_content_type:row.media_content_type};
    if(row.can_expand)button(bar,"Åbn",()=>browse([...stack,info]));
    if(row.can_play&&supports(s,"media")){
      button(bar,"Afspil",()=>send("play_media",info),true);
      if(canQueue(s,info.media_content_type)){
        button(bar,"Føj til kø",()=>send("play_media",{...info,enqueue:"add"}));
        if(supports(s,"enqueue")&&!spotify(s))button(bar,"Spil som næste",()=>send("play_media",{...info,enqueue:"next"}));
      }
      if(!favorite)button(bar,"Gem favorit",()=>{
        if(!ready){status.textContent="Favoritter kunne ikke hentes endnu.";return;}
        const entry={...info,title:row.title,player:device.value,can_play:true};
        save([entry,...stored.filter(r=>r.list||r.player!==entry.player||r.media_content_id!==entry.media_content_id)]);
      });
    }
    if(row.can_play)button(bar,"Føj til liste",()=>{
      const list=window.prompt("Navn på ny eller eksisterende liste")?.trim().slice(0,60);
      if(!list||!ready)return;
      const item={...info,title:row.title,player:device.value,can_play:true,list};
      if(!stored.some(r=>r.list===list&&r.player===device.value&&r.media_content_id===info.media_content_id))
        save([...stored,item]);
    });
    if(favorite)button(bar,"Fjern",()=>save(stored.filter(r=>r!==row)));
  }
  function renderSaved(){
    saved.replaceChildren();
    if(!ready){saved.textContent="Henter favoritter…";return;}
    const items=stored.filter(r=>r?.player===device.value);
    if(!items.length)el(saved,"p","Gem musik fra biblioteket eller søgeresultaterne på den valgte afspiller.");
    for(const list of new Set(items.map(r=>r.list||""))){
      const rows=items.filter(r=>(r.list||"")===list);
      el(saved,"h2",list||"Favoritter");
      if(rows.length>1&&rows.every(r=>canQueue(current(),r.media_content_type))){
        button(saved,"Føj hele listen til kø",async e=>{
          const b=e.currentTarget,target=device.value;
          b.disabled=true;
          for(const row of rows){
            if(!b.isConnected||device.value!==target)break;
            if(!await send("play_media",{media_content_type:row.media_content_type,
              media_content_id:row.media_content_id,enqueue:"add"},target))break;
          }
          b.disabled=false;
        });
      }
      for(const row of rows)song(saved,row,[],true);
    }
  }
  h().callWS({type:"frontend/get_user_data",key}).then(data=>{
    stored=Array.isArray(data?.value)?data.value:[];ready=true;renderSaved();
  }).catch(()=>{saved.textContent="Kunne ikke hente dine favoritter.";});
  function sources(s){
    controls.replaceChildren();
    if(supports(s,"search")){
      const form=el(controls,"form","","group");
      const q=input(form,"Søg i musiktjenester","search","",{required:true,maxLength:150,placeholder:"Sang, kunstner, album eller playliste"});
      el(form,"button","Søg");
      form.onsubmit=e=>{e.preventDefault();if(q.value.trim())browse([],q.value.trim());};
    }
    if(supports(s,"browse"))button(controls,"Åbn musikbibliotek",()=>browse());
    if(supports(s,"media")){
      const form=el(controls,"form","","group");
      const uri=input(form,"Spotify-link eller URI","text","",{placeholder:"https://open.spotify.com/playlist/…",maxLength:500,required:true});
      el(form,"button","Afspil på valgt enhed");
      const extra=actions(form),add=el(extra,"button","Sæt link i kø","secondary");
      add.hidden=true;
      uri.oninput=()=>{const id=spotifyUri(uri.value);add.hidden=!id||!canQueue(s,id.split(":")[1]);};
      const favorite=el(extra,"button","Gem link","secondary");
      form.onsubmit=e=>{
        e.preventDefault();
        const id=spotifyUri(uri.value);
        if(!id){status.textContent="Brug et gyldigt Spotify-link eller en Spotify-URI.";return;}
        const info={media_content_type:id.split(":")[1],media_content_id:id};
        if(e.submitter===favorite){
          const title=window.prompt("Titel til favoritter")?.trim().slice(0,120);
          if(title)save([{...info,title,player:device.value,can_play:true},
            ...stored.filter(r=>r.list||r.player!==device.value||r.media_content_id!==id)]);
          return;
        }
        if(e.submitter===add)info.enqueue="add";
        send("play_media",info);
      };
    }
    controls.hidden=!controls.childElementCount;
  }
  function groups(s,all){
    rooms.querySelector("div")?.remove();
    const body=el(rooms,"div","","actions room-actions");
    volumes.clear();
    const members=new Set(s.attributes.group_members||[]);
    const peers=all.filter(p=>p!==s&&available(p)&&platform(p)===platform(s)&&
      h().entities?.[p.entity_id]?.config_entry_id===h().entities?.[s.entity_id]?.config_entry_id);
    for(const peer of peers){
      const id=peer.entity_id;
      if(!members.has(id)||!supports(peer,"volume")||!Number.isFinite(peer.attributes.volume_level))continue;
      const line=el(body,"div","","speaker");
      const slider=input(line,"Lydstyrke · "+name(peer),"range",Math.round(peer.attributes.volume_level*100),{min:0,max:100});
      const percent=el(line,"span");
      const display=()=>{
        percent.textContent=slider.value+" %";
        slider.setAttribute("aria-valuetext",percent.textContent);
      };
      slider.oninput=display;
      display();
      slider.onchange=()=>{
        if(device.value!==s.entity_id||!current()?.attributes.group_members?.includes(id)){
          status.textContent="Gruppen er ændret. Kontrollér højttalerne.";
          return;
        }
        send("volume_set",{volume_level:+slider.value/100},id);
      };
      volumes.set(id,{slider,display});
    }
    const ids=[...members];
    const compatible=()=>device.value===s.entity_id&&ids.includes(device.value)&&ids.length>1&&
      current()?.attributes.group_members?.length===ids.length&&ids.every(id=>{
        const player=h().states[id];
        return current().attributes.group_members.includes(id)&&available(player)&&player.state!=="off"&&
          supports(player,"volume")&&Number.isFinite(player.attributes.volume_level)&&
          platform(player)===platform(current())&&h().entities?.[id]?.config_entry_id===h().entities?.[device.value]?.config_entry_id;
      });
    if(compatible()){
      const line=el(body,"div","","group-volume");
      const lowest=Math.min(...ids.map(id=>h().states[id].attributes.volume_level));
      const level=input(line,"Samme lydstyrke i alle rum (%)","number",Math.round(100*lowest),
        {min:0,max:100,step:1,required:true});
      const names=ids.map(id=>name(h().states[id])).join(", ");
      el(line,"small",names+" · alle får det valgte niveau.");
      button(line,"Anvend på hele gruppen",async()=>{
        if(busy||!level.reportValidity())return;
        if(!compatible()||!line.isConnected){
          status.textContent="Gruppen er ændret. Kontrollér højttalerne.";
          return;
        }
        if(!confirm("Sæt lydstyrken til "+level.value+" % i "+names+"?"))return;
        if(!compatible()||!line.isConnected)return;
        busy=true;
        const token=++operation;
        try{
          await h().callService("media_player","volume_set",{entity_id:ids,volume_level:+level.value/100});
          if(token===operation&&area.isConnected)status.textContent="Lydstyrke sendt til "+names;
        }catch(e){if(token===operation)failure(e);}
        finally{busy=false;}
      });
    }
    if(supports(s,"group")){
      const boxes=peers.filter(p=>!members.has(p.entity_id)&&supports(p,"group")).map(p=>[p.entity_id,input(body,name(p),"checkbox",false)]);
      if(boxes.length)button(body,"Tilføj til gruppe",()=>{
        const group_members=boxes.filter(([,b])=>b.checked).map(([id])=>id);
        if(group_members.length)send("join",{group_members});
        else status.textContent="Vælg mindst én højttaler.";
      });
      if(s.attributes.group_members?.length>1)button(body,"Forlad gruppe",()=>send("unjoin"));
    }
    const destinations=peers.filter(p=>canTransfer(s,p));
    if(destinations.length&&h().services?.music_assistant?.transfer_queue){
      const target=choose(body,"Flyt musikken til",destinations.map(p=>[p.entity_id,name(p)]));
      button(body,"Flyt køen",async()=>{
        const from=device.value,to=target.value;
        if(from!==s.entity_id||!canTransfer(current(),h().states[to])||!h().services?.music_assistant?.transfer_queue){
          status.textContent="Kan ikke flytte køen. Kontrollér begge højttalere.";
          return;
        }
        if(await send("transfer_queue",{source_player:from,auto_play:true},to,"music_assistant")&&device.value===from){
          device.value=to;device.onchange();
        }
      });
    }
    rooms.hidden=!body.childElementCount;
  }
  function sharedQueue(s){
    queue.querySelector("div")?.remove();
    const box=el(queue,"div");
    queue.hidden=!mass(s)||!h().services?.music_assistant?.get_queue;
    if(queue.hidden)return;
    el(box,"p","Alle med adgang til denne afspiller kan tilføje sangønsker via Føj til kø.");
    button(box,"Hent kø",async()=>{
      const token=++queueToken;
      list.textContent="Henter kø…";
      try{
        if(!available(current())||!mass(current())||device.value!==s.entity_id||!h().services?.music_assistant?.get_queue){
          list.textContent="Køen er ikke tilgængelig.";
          return;
        }
        const result=await h().callWS({type:"call_service",domain:"music_assistant",service:"get_queue",
          target:{entity_id:s.entity_id},service_data:{limit:50},return_response:true});
        if(token!==queueToken)return;
        const rows=result.response?.[s.entity_id]?.queue_items;
        list.replaceChildren();
        if(!rows?.length)el(list,"li","Køen er tom.");
        for(const row of rows||[])if(row)el(list,"li",row.name);
      }catch{if(token===queueToken)list.textContent="Ingen aktiv kø eller manglende adgang.";}
    });
    const list=el(box,"ol");
  }
  function timers(s){
    timer.querySelector("div")?.remove();
    const box=el(timer,"div","","group");
    timer.hidden=!["stop","play","pause"].some(k=>supports(s,k));
    if(timer.hidden)return;
    const token=++generation;
    const request=async patch=>{
      try{
        const rows=await h().callWS({type:"homemate/music_timer",...patch});
        if(token!==generation||!Array.isArray(rows))return;
        list.replaceChildren();
        for(const r of rows.filter(r=>r.entity===s.entity_id)){
          const date=new Date(r.at*1000);
          const cancel=button(list,"Annuller "+(r.action==="wake"?"vækning":"sovetimer")+" · "+date.toLocaleString("da-DK"),()=>request({cancel:r.id}));
          cancel.dataset.expires=String(r.at*1000);
        }
        if(patch)status.textContent="Timer opdateret.";
      }catch(e){failure(e);}
    };
    const plan=(action,time)=>request({schedule:{entity:s.entity_id,action,at:Math.floor(time/1000)}});
    if(supports(s,"pause")||supports(s,"stop")){
      const minutes=input(box,"Stop efter minutter","number",30,{min:1,max:720,required:true});
      button(box,"Start sovetimer",()=>{if(minutes.reportValidity())plan(supports(s,"pause")?"pause":"stop",Date.now()+60000*Number(minutes.value));});
    }
    if(supports(s,"play")){
      const wake=input(box,"Vækning · lokal tid på denne enhed","time","07:00",{required:true});
      el(box,"small","Genoptager afspillerens aktuelle kø én gang. Lad afspilleren være tændt, og vælg lydstyrken på forhånd.");
      button(box,"Indstil vækning",()=>{
        if(!wake.reportValidity())return;
        const next=new Date(),[hour,min]=wake.value.split(":").map(Number);
        next.setHours(hour,min,0,0);
        if(+next<=Date.now())next.setDate(next.getDate()+1);
        plan("wake",+next);
      });
    }
    const list=actions(box);request();
  }
  function playing(s){
    live.replaceChildren();tick=()=>{};
    if(!available(s)){
      const message=preferred?"Den valgte afspiller er utilgængelig. Vent på forbindelsen, eller vælg en anden afspiller.":
        "Tilføj en medieafspiller i Home Assistant for at komme i gang.";
      el(live,"p",message,"group").setAttribute("role","status");
      return;
    }
    const a=s.attributes,box=el(live,"div","","playing"),track=el(box,"div","","track");
    const art=el(track,"div","♫","cover");
    if(a.entity_picture){
      try{
        const url=new URL(a.entity_picture,location.origin);
        if(url.origin===location.origin||url.protocol==="https:"){
          const img=el(art,"img");img.alt="";img.referrerPolicy="no-referrer";
          img.onload=()=>{art.firstChild.textContent="";};img.onerror=()=>img.remove();img.src=url.href;
        }
      }catch{}
    }
    const copy=el(track,"div");
    el(copy,"small",({playing:"AFSPILLER",paused:"PAUSE",idle:"KLAR",off:"SLUKKET"})[s.state]||"AFSPILLER");
    el(copy,"strong",a.media_title||a.app_name||name(s));
    el(copy,"span",[a.media_artist,a.media_album_name].filter(Boolean).join(" · "));
    const uri=spotify(s)&&typeof a.media_content_id==="string"&&spotifyUri(a.media_content_id);
    if(uri&&a.media_title&&supports(s,"media")){
      const title=[a.media_title,a.media_artist].filter(Boolean).join(" · ").slice(0,120);
      button(box,"Gem det, der spiller",()=>{
        if(!ready){status.textContent="Vent, til favoritterne er hentet.";return;}
        const entry={title,player:s.entity_id,media_content_id:uri,media_content_type:uri.split(":")[1],can_play:true};
        save([entry,...stored.filter(r=>r.list||r.player!==entry.player||r.media_content_id!==uri)]);
      });
    }
    if(supports(s,"source")&&a.source_list?.length){
      const source=choose(box,"Lydudgang",[["","Vælg"],...a.source_list.map(n=>[n,n])],a.source||"");
      source.onchange=()=>{if(source.value)send("select_source",{source:source.value});};
    }else if(spotify(s))el(box,"small","Start Spotify på en højttaler for at gøre den synlig her.");
    if(a.media_duration>0&&Number.isFinite(a.media_position)){
      const seek=supports(s,"seek"),bar=seek?input(box,"Position","range",0,{min:0,max:a.media_duration}):el(box,"progress");
      bar.max=a.media_duration;
      const text=el(box,"small");
      tick=()=>{
        const elapsed=(Date.now()-Date.parse(a.media_position_updated_at))/1000;
        const pos=Math.min(a.media_duration,a.media_position+(s.state==="playing"?Math.max(0,elapsed||0):0));
        if(!bar.matches(":active,:focus"))bar.value=pos;
        text.textContent=clock(pos)+" / "+clock(a.media_duration);
      };
      tick();
      if(seek)bar.onchange=()=>send("media_seek",{seek_position:+bar.value});
    }
    const bar=actions(box);
    const control=(key,title,service,params={},primary=false)=>{
      if(supports(s,key))button(bar,title,()=>send(service,params),primary);
    };
    if(s.state==="off")control("on","Tænd","turn_on");
    else{
      control("previous","Forrige","media_previous_track");
      if(s.state==="playing")control("pause","Pause","media_pause",{},true);
      else control("play","Afspil","media_play",{},true);
      control("next","Næste","media_next_track");
      control("stop","Stop","media_stop");
      control("mute",a.is_volume_muted?"Slå lyd til":"Lydløs","volume_mute",{is_volume_muted:!a.is_volume_muted});
      control("shuffle",a.shuffle?"Bland · til":"Bland · fra","shuffle_set",{shuffle:!a.shuffle});
      if(supports(s,"repeat")){
        const repeat=choose(box,"Gentag",[["off","Fra"],["one","Nummer"],["all","Alle"]],a.repeat);
        repeat.onchange=()=>send("repeat_set",{repeat:repeat.value});
      }
      if(supports(s,"volume")&&Number.isFinite(a.volume_level)){
        const v=input(box,"Lydstyrke","range",Math.round(100*a.volume_level),{min:0,max:100});
        v.onchange=()=>send("volume_set",{volume_level:+v.value/100});
      }else{
        control("step","Lavere","volume_down");control("step","Højere","volume_up");
      }
    }
  }
  function refresh(){
    if(!area.isConnected)return;
    const all=players(),signature=JSON.stringify(all.map(s=>[s.entity_id,name(s),available(s),platform(s),s.attributes.device_class,
      s.state==="off",supports(s,"group"),supports(s,"volume")&&Number.isFinite(s.attributes.volume_level),h().entities?.[s.entity_id]?.config_entry_id]));
    const listChanged=lastList!==signature;
    if(listChanged){
      lastList=signature;
      if(!preferred)preferred=(all.find(s=>available(s)&&(mass(s)||spotify(s)))||all.find(available)||all[0])?.entity_id||"";
      const options=all.map(s=>new Option(name(s)+(available(s)?"":" · utilgængelig"),s.entity_id));
      if(!all.some(s=>s.entity_id===preferred)){
        const missing=new Option(preferred?"Valgt afspiller mangler":"Ingen afspillere","");
        missing.disabled=true;
        options.unshift(missing);
      }
      device.replaceChildren(...options);
      device.value=options.some(o=>o.value===preferred)?preferred:"";
      device.disabled=!all.length;
    }
    const s=current(),target=JSON.stringify([device.value,available(s),s?.attributes.supported_features,s&&platform(s),s?.attributes.device_class,!!h().services?.music_assistant?.get_queue]);
    if(target!==lastTarget){
      lastTarget=target;previous="";libraryToken++;queueToken++;generation++;operation++;
      status.textContent="";
      volumes.clear();
      results.replaceChildren();
      for(const node of [controls,favorites,rooms,queue,timer])node.hidden=!available(s);
      if(available(s)){sources(s);renderSaved();sharedQueue(s);timers(s);}
      lastGroup="";
    }
    const group=JSON.stringify([s?.attributes.group_members,!!h().services?.music_assistant?.transfer_queue]);
    if(available(s)&&(listChanged||lastGroup!==group)){groups(s,all);lastGroup=group;}
    for(const [id,{slider,display}] of volumes){
      if(slider.matches(":active,:focus"))continue;
      const level=Math.round(h().states[id].attributes.volume_level*100);
      if(+slider.value!==level){
        slider.value=level;
        display();
      }
    }
    const key=JSON.stringify([device.value,s?.state,s?.attributes]);
    if(previous!==key){previous=key;playing(s);}
  }
  device.onchange=()=>{
    preferred=device.value;
    try{localStorage.setItem(idKey,device.value);}catch{}
    status.textContent="";refresh();
  };
  // HA kan sende mange tilstandsændringer mellem to skærmopdateringer.
  let frame=null;
  host.refreshMedia=()=>{
    if(frame!==null)return;
    frame=requestAnimationFrame(()=>{frame=null;refresh();});
  };
  const interval=setInterval(()=>{
    if(document.hidden)return;
    tick();
    for(const b of timer.querySelectorAll("[data-expires]"))if(+b.dataset.expires<=Date.now())b.remove();
  },1000);
  host.stopMusic=()=>{
    if(frame!==null)cancelAnimationFrame(frame);
    clearInterval(interval);host.stopMusic=null;host.refreshMedia=null;
  };
  refresh();
}
