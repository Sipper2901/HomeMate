import {spaces,openSpace,widgets} from "./spaces.js";
import {moments,nextEvent} from "./moments.js";
import {tablet} from "./household.js";
import {routineWeek} from "./routines.js";
import {automationPage} from "./automation.js";

import {fetchPet,petName,loungeStyle,lounge,board,avatar,briefing} from "./lounge.js";
import {badge} from "./hub-ui.js";
import {mediaPage} from "./media.js";
import {suitePanel} from "./tasks.js";
import {familyPage} from "./family.js";
import {appointment, calendarSettings, calendarStyle, calendars, daysPage, el, input, schedule, save} from "./calendar.js";
import {bookChoices, familySources, guide, hints, nextCalendarHint, packageLabels, suggestionSettings} from "./guide.js";
import {familyRow} from "./dashboard.js";
import {books,openBook,personalAgenda} from "./books.js";

import {personalStyles,watchLayout,preferences,personalize,order,scene,greeting} from "./personal.js";
import {wear, dress, openLook, lookOf, css, on, hex} from "./look.js";
const logo = new URL("./homemate.svg",import.meta.url).href;
import {dashboard, dashboardStyles, dateParts, minuteOfDay, agendaTarget} from "./dashboard.js";
const catalog = {
  menumate: ["MenuMate", "Madplan og indkøb", "silverware-fork-knife", "#147a59"],
  barmate: ["BarMate", "Drinks og hjemmebar", "glass-cocktail", "#ae3773"],
  fixmate: ["FixMate", "Service og garantier", "tools", "#a4561e"],
  postmate: ["PostMate", "Pakker, affald og aftaler", "package-variant", "#3b60b1"],
  printmate: ["PrintMate", "3D-print og filament", "printer-3d", "#7751ad"],
  roommate: ["RoomMate", "Rum og enheder", "floor-plan", "#207387"],
  petmate: ["PetMate","Foder, pleje og dyrlæge","paw","#a44468"],
  carmate: ["CarMate","Service, syn og kilometer","car","#3568a2"],
  budgetmate: ["BudgetMate","Månedsbudget og abonnementer","wallet","#176a53"],
  wattmate: ["WattMate", "El, vand og varme", "lightning-bolt", "#956807"]
};

async function timed(request) {
  let timer;
  try {
    return await Promise.race([request,new Promise((_,fail)=>{
      timer=setTimeout(()=>fail(new Error("Intet svar")),9000);
    })]);
  } finally {clearTimeout(timer);}
}

const settings = "/config/integrations/integration/homemate";
const styles = `
.brand img{width:34px;height:34px}
.palette{background:transparent;color:inherit;padding:8px;min-width:44px}
.palette:hover{background:color-mix(in srgb,var(--accent) 15%,transparent)}
:host([data-look=soft]) :is(.tile,.agenda,.summary,article){border-radius:26px;border-color:transparent;box-shadow:0 6px 18px #0001}
:host([data-look=soft]) button{border-radius:26px}
:host([data-look=clean]) :is(.tile,.agenda,.summary,article){border-radius:3px;box-shadow:none}
:host([data-look=clean]) header{border-bottom:3px solid var(--accent)}
:host([data-look=glass]) main{background:radial-gradient(ellipse at 85% 0,color-mix(in srgb,var(--accent) 27%,transparent),transparent 72%)}
:host([data-look=glass]) :is(.tile,.agenda,article){background:color-mix(in srgb,var(--surface) 63%,transparent);backdrop-filter:blur(15px)}
:host([data-look=bold]) :is(.tile,article){background:color-mix(in srgb,var(--tone) 14%,var(--surface));border-color:var(--tone)}
:host([data-look=bold]) header{background:var(--accent);color:var(--on,white)}
:host([data-look=bold]) header nav button[aria-current=page]{background:var(--surface);color:var(--primary-text-color)}

:host{display:block;height:100%;overflow:auto;color:var(--primary-text-color);background:var(--primary-background-color);--accent:#116658;--line:var(--divider-color,#d7e0dc);--surface:var(--card-background-color,var(--primary-background-color,#fff))}
:host input[type=date],:host input[type=time]{color-scheme:light dark}
*{box-sizing:border-box}
header,nav,article,.tile,.brand{display:flex;align-items:center;gap:12px}
header{background:var(--surface);padding:10px max(12px,calc((100% - 1040px)/2));border-bottom:1px solid var(--line);flex-wrap:wrap}
.brand{font-size:20px;letter-spacing:-.6px;font-weight:700;flex:1}
.brand ha-icon{color:#249b83}
main{max-width:1040px;margin:auto;padding:30px 20px 60px}
h1{font-size:clamp(25px,4vw,36px);letter-spacing:-1px;margin:6px 0 20px}
h2{font-size:18px;margin:24px 0 12px}
small,p,time{color:var(--secondary-text-color);line-height:1.55}
p{margin:8px 0 16px}
time{font-size:15px;text-transform:capitalize}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,285px),1fr));gap:12px}
button,a{font:inherit;font-weight:500;cursor:pointer;text-decoration:none;color:var(--on,white);background:var(--accent);border:0;border-radius:12px;padding:12px 16px;min-height:44px;display:inline-flex;align-items:center;justify-content:center}
button:disabled{opacity:.55;cursor:wait}
:is(button,a,summary,input,select,textarea,h1[tabindex]):focus-visible{outline:3px solid var(--primary-color,#319dcc);outline-offset:3px}
nav{gap:4px;flex-wrap:wrap;min-width:0}nav button{max-width:100%;overflow-wrap:anywhere;background:transparent;color:inherit}
nav button[aria-current=page]{background:var(--accent);color:var(--on,white)}
.tile,article{background:var(--surface);border:1px solid var(--line);border-radius:18px;justify-content:start;padding:18px;text-align:left;color:inherit}
.tile:hover{border-color:var(--tone);box-shadow:0 3px 12px #16392912}
.tile>ha-icon:first-child,article>ha-icon{background:color-mix(in srgb,var(--tone) 12%,var(--surface));color:color-mix(in srgb,var(--tone) 75%,currentColor);padding:12px;border-radius:14px;box-sizing:content-box}
strong{font-size:18px;display:block;margin-bottom:3px}
small{display:block;font-size:14px;font-weight:400}
.detail{flex:1;min-width:120px}
article{flex-wrap:wrap}
.list{display:grid;gap:10px}
.app-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:10px;margin:12px 0}
.app-list article{gap:12px;padding:14px;min-width:0;overflow-wrap:anywhere}
.app-list article[hidden]{display:none}
.app-list .detail{min-width:min(100%,145px)}
.app-list button[data-visible=false]{background:var(--accent);color:var(--on,white)}
article button,article a,.secondary{color:inherit;background:transparent;border:1px solid var(--line)}
footer{margin-top:24px}
:host{font-variant-numeric:tabular-nums}
main{line-height:1.45}
.quick button,.spaces button,nav button{min-height:44px}
nav button[aria-current=page]{box-shadow:0 3px 8px #173a3017}
.tile,.summary,.agenda,.spaces .group{box-shadow:0 3px 12px #16392908}
.today h1{letter-spacing:-.04em}
@media(max-width:480px){header nav{width:100%;justify-content:space-between}header nav button{max-width:100%;font-size:14px}main.wizard .group{padding:13px}.spaces .actions>*{max-width:100%}}
@media(prefers-reduced-motion:no-preference){.tile,.launch{transition:box-shadow .16s,border-color .16s}}
[role=alert]:not(:empty){border-left:4px solid #d99021;padding:12px;margin:12px;background:var(--surface)}
.workspace{height:calc(100% - var(--top,70px));overflow:auto}
.workspace.menumate{max-width:960px;margin:auto;padding:16px}
@media(max-width:600px){main{padding:22px 12px}header{gap:4px}nav button{padding:8px 10px}.brand{gap:5px;font-size:17px}.brand ha-icon{display:none}article,.tile{padding:14px}article>ha-icon{display:none}}
`;

const tiles={...catalog,taskmate:["TaskMate","Opgaver, XP og trofæer","clipboard-check-outline","#91611e"]};

class HomeMatePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this.view = "home";
    this.seq = 0;
    this.resume = () => this.refresh();
  }

  can(area){return this.rights?.includes(area)??false;}

  appEnabled(id){
    return this.prefs?.apps?.[id]!==false;
  }

  appChoices(main){
    const box=el(main,"div","","wizard");
    el(box,"h2","Indbyggede apps · min visning");
    el(box,"p","Vis eller skjul apps i denne browser. Det ændrer ikke adgang, fælles regler, beskeder eller andres visninger.");
    const copy=el(box,"details");
    const summary=el(copy,"summary","Brug mine appvalg på en anden enhed");
    summary.style.cssText="cursor:pointer;padding:14px 0";
    el(copy,"p","Gem en kopi på din Home Assistant-konto. Hent den på den anden enhed. Senere ændringer bliver i den enkelte browser.");
    const actions=el(copy,"div","","actions");
    const status=el(copy,"p");
    status.setAttribute("role","status");
    const search=input(box,"Find en indbygget app","search","",{placeholder:"Fx musik, energi eller opgaver"});
    const list=el(box,"div","","app-list");
    const choices={...spaces,music:["MusicMate","Musik, Spotify, kø og rum"],movies:["MediaMate","Film og serier"],
      consoles:["GameMate","Spil og konsoller"],inbox:["NotifyMate","Familie og personlige beskeder"],
      board:["Familietavle","Chat, opslag og afstemninger"],moments:["Nedtællinger og roulette","Personlige begivenheder"]};
    if(this.can("automation"))choices.automation=["AutomationMate","Regler, scener og opgaver"];
    if(this.can("servers"))choices.servers=["ServerMate","Servere og tjenester"];
    if(this.data.postmate?.loaded){
      choices.taskmate=["TaskMate","Opgaver i PostMate"];
      choices.rewardmate=["RewardMate","Belønninger i PostMate"];
    }
    const rows=[];
    for(const [id,[name,desc]] of Object.entries(choices).sort((a,b)=>a[1][0].localeCompare(b[1][0],"da"))){
      if(["discover","options","energyMeters"].includes(id))continue;
      const row=el(list,"article"),detail=el(row,"span","","detail");
      el(detail,"strong",name);el(detail,"small",desc);
      const toggle=this.action(row,"",()=>{
        save(this,{apps:{...this.prefs.apps,[id]:!this.appEnabled(id)}});
        status.textContent="";
        paint();
      });
      const paint=()=>{
        const enabled=this.appEnabled(id);
        toggle.textContent=enabled?"Skjul":"Vis";
        toggle.setAttribute("aria-label",toggle.textContent+" · "+name);
        toggle.dataset.visible=String(enabled);
      };
      paint();rows.push({row,text:(name+" "+desc).toLocaleLowerCase("da"),id,paint,toggle});
    }
    const key="homemate_app_choices_v1";
    const store=this.action(actions,"Gem appvalg på min konto",()=>transfer(true));
    const load=this.action(actions,"Hent mine appvalg",()=>transfer(false),"secondary");
    const transfer=async upload=>{
      const h=this.h, account=h.user.id;
      const current=()=>box.isConnected&&this.h.connection===h.connection&&this.h.user.id===account;
      const controls=[store,load,...rows.map(item=>item.toggle)];
      for(const button of controls)button.disabled=true;
      status.textContent="Henter appvalg…";
      try{
        const response=await h.callWS({type:"frontend/get_user_data",key});
        if(!current())return;
        if(!response||!Object.hasOwn(response,"value"))throw Error();
        const value=response.value;
        if(value!=null&&(typeof value!=="object"||Array.isArray(value)))throw Error();
        const apps={...this.prefs.apps};
        const changes={};
        for(const {id} of rows){
          if(upload)changes[id]=this.appEnabled(id);
          else if(typeof value?.[id]==="boolean")changes[id]=value[id];
        }
        if(upload){
          if(value&&!confirm("Erstat de gemte valg for apps på denne liste?")){status.textContent="Gemning annulleret.";return;}
          status.textContent="Gemmer…";
          const previous=Object.entries(value||{}).filter(([,v])=>typeof v==="boolean");
          await h.callWS({type:"frontend/set_user_data",key,value:{...Object.fromEntries(previous),...changes}});
          if(current())status.textContent="Appvalg gemt på din konto.";
        }else{
          if(!Object.keys(changes).length){status.textContent="Ingen gemte appvalg til denne enhed.";return;}
          const count=Object.keys(changes).filter(id=>changes[id]!==this.appEnabled(id)).length;
          if(!count){status.textContent="Appvalgene er allerede ens.";return;}
          if(!confirm("Ændr "+count+" appvalg i denne browser?")){status.textContent="Dine lokale valg er bevaret.";return;}
          save(this,{apps:{...apps,...changes}});
          for(const {paint} of rows)paint();
          status.textContent="Appvalgene er hentet til denne browser.";
        }
      }catch{if(current())status.textContent="Kunne ikke overføre appvalg. Tjek forbindelsen og prøv igen.";}
      finally{for(const button of controls)button.disabled=false;}
    };
    const none=el(box,"p","Ingen apps matcher din søgning.");none.hidden=true;
    search.oninput=()=>{
      const q=search.value.trim().toLocaleLowerCase("da");
      for(const {row,text} of rows)row.hidden=!text.includes(q);
      none.hidden=rows.some(({row})=>!row.hidden);
    };
  }

  set hass(value) {
    const changed = this.h?.connection !== value.connection ||
      this.h?.user?.id !== value.user?.id || this.h?.user?.is_admin !== value.user?.is_admin;
    this.h = value;
    if (changed) {
      this.stopMusic?.();
      this.leaveSpace?.();
      ++this.seq;
      this.lastOK=null;
      this.calendarCache=null;
      this.bookCache=null;
      this.mutedHints=null;
      this.selectedDay=null;
      this.prefs = preferences(this);
      this.play=null;
      const key=this.prefKey;
      const play=Promise.resolve().then(()=>value.callWS({type:"homemate/play"})).then(state=>{
        if(this.prefKey===key&&Array.isArray(state?.done))this.play=state;
      }).catch(()=>{});
      this.petReady=Promise.all([fetchPet(this),play]);
      this.stopLayout?.();
      if(this.isConnected) this.stopLayout=watchLayout(this,Object.keys(tiles));
      try {this.wall=localStorage.getItem(this.prefKey+".wall")==="1";} catch {this.wall=false;}
      this.period="today";this.all=false;
      this.view = "home";
      this.data = null;
      this.note = "";
      this.shadowRoot.replaceChildren();
      this.child = null;
      if (this.isConnected) this.refresh();
    }
    this.refreshMedia?.();
    if (this.child) {
      try { this.child.hass = value; }
      catch { this.child.replaceWith("Modulet svarer ikke. Åbn Hjem og prøv igen."); this.child=null; }
    }
  }

  set narrow(value) {
    this.compact = this.clientWidth ? this.clientWidth < 740 : value;
    if (this.child) this.child.narrow = this.compact;
  }

  connectedCallback() {
    if(this.h) this.stopLayout=watchLayout(this,Object.keys(tiles));
    if(this.h&&this.data&&Object.hasOwn(spaces,this.view))this.show(this.view);
    this.refresh();
    window.addEventListener("online",this.resume);
    this.resize = new ResizeObserver(([entry]) => {
      this.narrow = entry.contentRect.width < 740;
      this.fit();
    });
    this.resize.observe(this);
    this.timer = setInterval(this.resume, 15000);
    window.addEventListener("focus",this.resume);
  }

  disconnectedCallback() {
    this.stopMusic?.();
    this.leaveSpace?.();
    this.stopLayout?.();
    this.resize?.disconnect();
    ++this.seq;
    clearInterval(this.timer);
    window.removeEventListener("online",this.resume);
    window.removeEventListener("focus",this.resume);
  }

  async refresh() {
    if (!this.h || this.busy || this.view==="demo" || document.hidden) return;
    if (Object.hasOwn(spaces,this.view))return;
    if (this.data && (["moments","lounge","board","inbox","movies","music","consoles","servers","family","guide","calendars","days","appointment","personal","extras"].includes(this.view) || books[this.view])) return;
    const seq = ++this.seq;
    try {
      const [data] = await Promise.all([timed(this.h.callWS({type:"homemate/modules"})),timed(this.petReady).catch(()=>{})]);
      if (seq !== this.seq || this.busy) return;
      const rights=data._rights||[];
      delete data._rights;
      const sameRights=JSON.stringify(this.rights)===JSON.stringify(rights);
      if(!sameRights){
        this.mutedHints=null;
        this.bookCache=null;
        this.calendarCache=null;
        this.lastOK=null;
      }
      this.rights=rights;
      if (sameRights && this.data && JSON.stringify(data) === JSON.stringify(this.data)) {
        if(this.view==="home" && !this.wall)badge(this);
        if(this.view==="tablet")return this.refreshTablet?.();
        await this.updateOverview(seq);
        return;
      }
      const editing = this.data && this.view==="personal";
      this.data = data;
      if (editing) return;
      if(this.view==="taskmate"){
        if(data.postmate?.loaded) return;
        this.view="home";
      }
      if (catalog[this.view] && data[this.view]?.loaded) return;
      this.show(catalog[this.view] ? "home" : this.view);
    } catch {
      if (seq !== this.seq) return;
      if (this.view==="personal") return;
      if (this.view==="home" && this.shadowRoot.querySelector(".overview") && this.lastOK && this.prefs.offline===true) {
        this.stale();
        return;
      }
      this.data=null;
      this.child=null;
      this.view="home";
      this.shadowRoot.innerHTML=`<style>${styles}</style><main><h1>HomeMate</h1><p role="alert">Ingen forbindelse. Kontrollér dit netværk. Vi prøver igen automatisk.</p></main>`;
      this.action(this.shadowRoot.querySelector("main"),"Prøv igen",this.resume);
    }
  }

  stale() {
    const box=this.shadowRoot.querySelector(".overview");
    const warning=this.shadowRoot.querySelector("[role=alert]");
    warning.textContent="Ikke opdateret · Sidst hentet "+this.lastOK+". ";
    this.action(warning,"Prøv igen",this.resume);
    box.inert=true;
    const shortcuts=this.shadowRoot.querySelector(".scene-actions");
    if(shortcuts) shortcuts.inert=true;
    box.style.opacity=".75";
  }

  appearance() {
    const id = this.view==="taskmate"?"postmate":catalog[this.view] ? this.view : "homemate";
    wear(this,id,this.h,look=>{
      // Modulerne anvender selv deres baggrund og størrelse.
      dress(this,id === "homemate" ? look : {color:look.color},"--accent");
      const color = hex(look.color);
      if (color) this.style.setProperty("--on",on(color));
      this.style.setProperty("--highlight",css(look.color) || "#11594f");
      for (const tile of this.shadowRoot.querySelectorAll("[data-module]")) {
        const name = tile.dataset.module;
        tile.style.setProperty("--tone",css(lookOf(name).color) || tiles[name][3]);
      }
      this.fit();
    });
  }

  fit() {
    const header = this.shadowRoot.querySelector("header");
    if (header) this.style.setProperty("--top",header.offsetHeight+"px");
  }

  icon(id) { return tiles[id][2]; }
  nameFor(id) { return tiles[id][0]; }
  descriptionFor(id) { return tiles[id][1]; }

  async updateOverview(seq) {
    const box = this.shadowRoot.querySelector(".overview");
    if (this.view !== "home") return;
    const stamp = dateParts(this.h);
    const heading=this.shadowRoot.querySelector(".today h1");
    if (!heading) return;
    heading.textContent=greeting(stamp.time);
    this.shadowRoot.querySelector(".clock").textContent = stamp.time;
    this.shadowRoot.querySelector("time").textContent = stamp.date;
    const eventLink=this.shadowRoot.querySelector("[data-event]");
    if(eventLink)eventLink.textContent=nextEvent(this,stamp.day)||"Nedtællinger og roulette";
    if (!box) return;
    const version = box.version = (box.version || 0) + 1;
    const connected=Object.values(this.data).some(d=>d.loaded);
    let data=connected?await timed(this.h.callWS({type:"mates/hub"})).catch(()=>null):{today:[],week:[],saved:[]};
    if (!box.isConnected || seq !== this.seq || box.version !== version) return;
    if(data && !data.access && !this.wall) {
      const sources=Object.fromEntries(Object.entries(familySources)
        .filter(([key,id])=>this.prefs.weekSources?.[key]===true&&this.appEnabled(id)).map(([key])=>[key,true]));
      const [extra,personal,family]=await Promise.all([
        timed(schedule(this,stamp)).catch(()=>({rows:[],errors:["Kalender"]})),
        timed(personalAgenda(this,stamp)).catch(()=>null),
        Object.keys(sources).length?timed(this.h.callWS({type:"homemate/club",view:"family_week",payload:sources})).catch(()=>null):{week:[]}
      ]);
      if(!box.isConnected||seq!==this.seq||box.version!==version)return;
      const shared=Array.isArray(family?.week)?family.week.filter(r=>Object.hasOwn(sources,r.source)&&
        this.appEnabled(familySources[r.source])&&this.prefs.weekSources?.[r.source]===true).map(familyRow):[];
      const visible=row=>this.appEnabled(agendaTarget(row));
      const week=[...(data.week || []),...extra.rows,...shared,...(personal?.week || [])].filter(visible);
      week.sort((a,b)=>(a.day+a.time).localeCompare(b.day+b.time));
      data={...data,week,today:[...(data.today || []),...(personal?.today || [])].filter(visible),
        familyError:!Array.isArray(family?.week),calendarError:extra.errors.length>0,bookError:!personal||personal.error};
    } else {this.calendarCache=null;this.bookCache=null;}
    if (!box.isConnected || seq !== this.seq || box.version !== version) return;
    if (this.wall) {
      const count=data?.access==="count"?data.count:data?.access?null:data?.today?.filter(r=>["now","today"].includes(r.level)).length;
      box.textContent=Number.isInteger(count)?(count===1?"1 vigtigt punkt i dag":count+" vigtige punkter i dag"):data?"Oplysninger er skjult":"Forbindelsen mangler";
      this.shadowRoot.querySelector("[role=alert]").textContent="";
      return;
    }
    if (!data && this.lastOK && this.prefs.offline===true) return this.stale();
    this.lastOK=data && !data.access && !data.week?.some(r=>r.family) ? stamp.date+" kl. "+stamp.time : null;
    box.inert=false;
    box.style.opacity="";
    this.shadowRoot.querySelector("[role=alert]").textContent=this.note;
    const shortcuts=this.shadowRoot.querySelector(".scene-actions");
    if (shortcuts) {
      shortcuts.inert=false;
      const key=JSON.stringify([!!data,data?.access,...[this.prefs.weather,this.prefs.light,this.prefs.light2].map(id=>this.h.states?.[id]?.last_updated)]);
      if(key!==shortcuts.last) {
        shortcuts.last=key;
        shortcuts.replaceChildren();
        if(data && !data.access) scene(this,shortcuts);
      }
    }
    const pet=this.shadowRoot.querySelector(".milo");
    if(pet){
      pet.hidden=!data||!!data.access;
      if(!pet.hidden)briefing(this,pet,data,stamp);
      else {pet.replaceChildren();delete pet.dataset.key;this.mutedHints=null;}
    }
    const sensor = this.h.states?.[this.data.wattmate?.price_entity];
    const tips=this.prefs.tips;
    const timing=data&&!data.access?nextCalendarHint(data.week,stamp,
      data.calendarError?{clash:tips?.clash}:tips):null;
    const now=minuteOfDay(stamp);
    const elapsed=this.prefs.tips?.day&&data?.week?.reduce((count,r)=>{
      if(r.app!=="calendar"||r.day!==stamp.day||!r.interval)return count;
      return count+Number(r.interval[0]<=now)+Number(r.interval[1]<=now);
    },0);
    for(const [id,pause] of this.mutedHints||[]){
      if(pause.day!==stamp.day || (pause.until && pause.until<=Date.now())){
        this.mutedHints.delete(id);
        box.last=null;
      }
    }
    const key = JSON.stringify([stamp.day,timing,elapsed,data?.familyError,data?.bookError,data?.calendarError,data?.today,data?.week,data?.access,data?.count,
      data?.saved,data?.currency,sensor?.state,sensor?.attributes?.unit_of_measurement,!!data]);
    if (key !== box.last) {
      dashboard(this,box,data,stamp,routineWeek(this,stamp.day));
      if(data && !data.access) {
        const info=document.createElement("div");
        info.className="advice";
        box.prepend(info);
        hints(this,info,data,stamp,timing);
      }
      box.last = key;
    }
  }

  async toggle(id, entry) {
    if (this.busy || !this.h.user.is_admin) return;
    if (!entry.disabled && !confirm("Slå " + catalog[id][0] + " fra for hele hjemmet? Automatiseringer kan miste deres sensorer. Data bevares.")) return;
    this.busy = true;
    const seq = ++this.seq;
    this.shadowRoot.querySelectorAll("button").forEach(el => el.disabled = true);
    try {
      const result = await this.h.callWS({
        type:"config_entries/disable", entry_id:entry.id, disabled_by:entry.disabled ? null : "user"
      });
      if (seq === this.seq) this.note = result.require_restart ? "Genstart Home Assistant for at afslutte ændringen." : "";
    } catch {
      this.note = "Ændringen mislykkedes. Tjek integrationen i Indstillinger.";
    } finally {
      this.busy = false;
      this.data = null;
      if (this.isConnected) this.refresh();
    }
  }

  action(parent, label, target, css="") {
    const link = typeof target === "string";
    const el = document.createElement(link ? "a" : "button");
    el.textContent = label;
    el.className = css;
    if (link) el.href = target;
    else el.onclick = target;
    parent.append(el);
    return el;
  }

  wallMode(enabled) {
    this.wall=enabled;
    this.mutedHints=null;
    this.bookCache=null;
    this.calendarCache=null;
    try {
      if(enabled) localStorage.setItem(this.prefKey+".wall","1");
      else localStorage.removeItem(this.prefKey+".wall");
    } catch {this.note="Visningen gælder kun, til siden lukkes.";}
    this.show("home");
  }

  async demo() {
    this.view="demo";
    ++this.seq;
    this.child=null;
    this.scrollTop=0;
    this.shadowRoot.innerHTML=`<style>${styles}${dashboardStyles}${personalStyles}${calendarStyle}${loungeStyle}.wizard [hidden]{display:none}</style>`;
    const token=this.seq;
    const module=await import("./demo.js").catch(()=>null);
    if (token!==this.seq || this.view!=="demo") return;
    if (!module) {
      this.note="Demoen kunne ikke hentes. Kontrollér forbindelsen og prøv igen.";
      return this.show("home");
    }
    module.startDemo(this.shadowRoot,catalog,()=>{
      this.view="home";
      this.shadowRoot.textContent="Henter dit hjem…";
      this.data=null;
      this.refresh();
    });
  }

  show(view,draft) {
    this.stopMusic?.();
    this.leaveSpace?.();
    if(!this.appEnabled(view))view="extras";
    this.rewardStart=view==="rewardmate";
    if(this.rewardStart)view="taskmate";
    const root = this.shadowRoot;
    const admin = this.h.user.is_admin;
    if (this.wall) view="home";
    if (view === "manage" && !admin) view = "home";
    this.lastOK=null;
    this.refreshMedia=null;
    this.refreshTablet=null;
    this.view = view;
    this.child = null;
    this.scrollTop = 0;
    root.innerHTML = `<style>${styles}${dashboardStyles}${personalStyles}${calendarStyle}${loungeStyle}.wizard [hidden]{display:none}</style><header><ha-menu-button></ha-menu-button>
      <span class="brand"><img src="${logo}" alt="">HomeMate</span><button class="palette" title="Udseende" aria-label="Udseende"><ha-icon icon="mdi:palette-outline"></ha-icon></button><nav></nav></header>
      <div role="alert"></div><main></main>`;
    root.querySelector("ha-menu-button").hass = this.h;
    if(this.wall) {
      root.querySelector("header").remove();
      const main=root.querySelector("main");
      main.className="wall";
      main.innerHTML='<div class="today"><div><h1></h1><time></time></div><span class="clock"></span></div><p class="count overview"></p><p>Vægskærm · Kun antal vises</p>';
      this.action(main,"Afslut vægskærm",()=>this.wallMode(false),"secondary");
      this.updateOverview(this.seq);
      return;
    }
    const target = view==="taskmate"?"postmate":catalog[view] ? view : "homemate";
    root.querySelector(".palette").onclick = () => openLook(this.h,target,{
      accent:catalog[target]?.[3] || "#116658"
    });
    this.appearance();
    const nav = root.querySelector("nav");
    nav.setAttribute("aria-label","Hovedmenu");
    const active = Object.keys(catalog).filter(id => this.data[id]?.loaded || (books[id] && this.prefs.enabled?.[id]));
    if(this.data.postmate?.loaded && view!=="manage"&&this.appEnabled("taskmate")) active.push("taskmate");
    for (const [page,text] of [["home","Hjem"],["tools","Fælles"],["lounge","Søg og "+petName(this)],["manage","Moduler"]]) {
      if (!active.some(id=>!books[id]) && page === "tools") continue;
      if (!admin && page === "manage") continue;
      const button = this.action(nav,text,event=>{
        this.show(page);
        if(event.detail===0){
          const heading=root.querySelector("main h1")||root.querySelector("main");
          heading.tabIndex=-1;
          heading.focus({preventScroll:true});
        }
      });
      if(page==="lounge")button.dataset.search="";
      if (view === page) button.setAttribute("aria-current","page");
    }
    root.querySelector("[role=alert]").textContent = this.note;
    const main = root.querySelector("main");
    if(Object.hasOwn(spaces,view))return openSpace(this,main,view,draft);
    if(view==="tablet" && this.can("statistics"))return tablet(this,main);
    if(view==="automation" && this.can("automation")){main.className="wizard";return automationPage(this,main,draft);}

    if(view==="moments")return moments(this,main);
    if(view==="lounge")return lounge(this,main,active,spaces,draft?.routines);
    if(view==="board")return board(this,main,draft?.post);
    if(["inbox","movies","music","consoles","servers","family","guide","calendars","days","appointment","extras"].includes(view) || books[view]){
      main.className="wizard";
      if(["inbox","movies","music","consoles","servers"].includes(view))return mediaPage(this,main,view);
      if(view==="family")return familyPage(this,main);
      if(view==="guide")return guide(this,main);
      if(view==="days")return daysPage(this,main,draft?.rides);
      if(view==="appointment")return appointment(this,main);
      if(view==="extras"){
        el(main,"h1","Personlige moduler");bookChoices(this,main);
        el(main,"h2","Forslag");suggestionSettings(this,main);
        this.appChoices(main);
        this.action(main,"Til forsiden",()=>this.show("home"));
        return;
      }
      if(books[view])return openBook(this,main,view);
      el(main,"h1","Mine kalendere");
      const bar=el(main,"div","","actions");
      this.action(bar,"Ny aftale",()=>this.show("appointment"));
      this.action(bar,"Travle dage",()=>this.show("days"),"secondary");
      calendarSettings(this,main,()=>this.show("calendars"));
      return;
    }
    if (view==="taskmate" || catalog[view]) {
      const moduleId=view==="taskmate"?"postmate":view;
      const space = document.createElement("div");
      space.className = "workspace " + view;
      if(view==="menumate"&&this.appEnabled("kitchen"))this.action(main,"MenuMate 2.0 · familiens madvalg",()=>this.show("kitchen"));
      if(view==="menumate")main.append(space);else main.replaceWith(space);
      this.fit();
      this.mount(space,view === "menumate" ? "menumate-card" : moduleId+"-panel",moduleId);
      return;
    }
    if (view === "tools" && active.length) {
      this.mount(main,"mates-card");
      return;
    }
    if (view === "personal") return personalize(this,main,active);
    const manage = view === "manage";
    if (manage) {
      const problems=Object.values(this.data).filter(d=>d.entries.some(e=>!e.disabled && e.state!=="loaded")).length;
      const used=Object.values(this.data).filter(d=>d.loaded).length;
      main.innerHTML = `<h1>Moduler</h1><h2>Integrationer · hele hjemmet</h2><strong role="status">${used} i brug · ${problems ? problems+" kræver eftersyn" : "Ingen registrerede opstartsfejl"}</strong><p>Alle syv integrationer følger med HomeMate. Slå til bruger de lokale filer. Opdatér HomeMate i HACS for at opdatere de indbyggede moduler. Separate installationer er markeret nedenfor.</p>
        <details class="guide"><summary>Sådan tilføjer du et modul</summary><ol>
          <li>Alle syv moduler følger med HomeMate. Genstart Home Assistant efter første opsætning.</li>
          <li>Vælg Slå til på det ønskede modul. MenuMate skal kende husstanden.</li>
          <li>Fra en ældre udgave kan du vælge Saml moduler her og genstarte bagefter. Selvstændige installationer og lokale ændringer springes over.</li>
          <li>Brug Slå fra til at holde pause. Slå til genbruger dine data.</li>
        </ol></details><div class="group wizard"></div><div class="list"></div>`;
      this.moduleCheck(main.querySelector(".group"));
      const personal=el(main,"div","","wizard");
      el(personal,"h2","Personlige moduler");bookChoices(this,personal);
      this.appChoices(main);
    } else {
      const stamp = dateParts(this.h);
      main.innerHTML = `<div class="today"><div><h1>${greeting(stamp.time)}</h1><time>${stamp.date}</time></div>
        <span class="clock">${stamp.time}</span></div>`;
      this.action(main,petName(this),()=>this.show("lounge"),"milo").hidden=true;
      const quick=document.createElement("div");
      quick.className="quick";
      main.append(quick);
      const progress=this.prefs.guide;
      this.action(quick,progress?.done?"Opsætningsguide":progress?"Fortsæt guiden":"Kom i gang",()=>this.show("guide"),progress?.done?"secondary":"");
      this.action(quick,"Kalendere",()=>this.show("calendars"),"secondary");
      if(/^https:\/\//i.test(this.prefs.workPage || "")){
        const link=this.action(quick,"Åbn arbejdskalender",this.prefs.workPage,"secondary");
        link.target="_blank";link.rel="noopener noreferrer";
      }
      if(this.prefs.routines?.length)this.action(quick,"Mine rutiner",()=>this.show("lounge",{routines:true}),"secondary");
      this.action(quick,"Travle dage",()=>this.show("days"),"secondary");
      this.action(quick,"Personlige moduler",()=>this.show("extras"),"secondary");
      if(this.appEnabled("inbox"))this.action(quick,"NotifyMate",()=>this.show("inbox"),"secondary").dataset.inbox="1";
      badge(this);
      if(this.appEnabled("music"))this.action(quick,"MusicMate",()=>this.show("music"),"secondary");
      const media=["movies","consoles","servers"].filter(id=>this.appEnabled(id)&&(id!=="servers"||this.can("servers")));
      if(media.length)this.action(quick,media[0]==="movies"?"Film og musik":media[0]==="consoles"?"GameMate":"ServerMate",()=>this.show(media[0]),"secondary");
      if(this.can("automation")&&this.appEnabled("automation"))this.action(quick,"AutomationMate",()=>this.show("automation"),"secondary");
      if(this.data.postmate?.loaded&&this.appEnabled("rewardmate"))this.action(quick,"RewardMate",()=>this.show("rewardmate"),"secondary");

      this.action(quick,"Udforsk",()=>this.show("discover"));
      if(this.appEnabled("moments"))this.action(quick,nextEvent(this,stamp.day)||"Nedtællinger og roulette",()=>this.show("moments"),"secondary").dataset.event="1";
      if(this.appEnabled("board"))this.action(quick,"Familietavle",()=>this.show("board"),"secondary");
      this.action(quick,"Familie",()=>this.show("family"),"secondary");
      this.action(quick,"Prøv demo",()=>this.demo(),active.length?"secondary":"");
      const ready=active.length || this.prefs.routines?.length || Object.values(calendars(this.prefs)).some(c=>c.visible) || this.prefs.busy ||
        Object.entries(familySources).some(([key,id])=>this.prefs.weekSources?.[key]===true&&this.appEnabled(id));
      if(ready) this.action(quick,"Tilpas forsiden",()=>this.show("personal"),"secondary");
      if(this.can("statistics")&&this.data.postmate?.loaded)this.action(quick,"Familiens uge",()=>this.show("tablet"),"secondary");
      if(ready) this.action(quick,"Vægskærm",()=>this.wallMode(true),"secondary");
      widgets(this,main);
      if (!ready) {
        const p = document.createElement("p");
        p.textContent = admin ? "Prøv et fiktivt hjem uden at ændre noget. Når du er klar, vælger du selv, hvad du vil bruge i dit hjem." : "Der er ingen aktive moduler.";
        main.append(p);
        if (admin) this.action(main,"Vælg moduler",()=>this.show("manage"));
      } else {
        if (this.prefs.overview!==false) {
          main.insertAdjacentHTML("beforeend",'<div class="scene-actions"></div><div class="overview">Henter dagens overblik…</div>');
          this.updateOverview(this.seq);
        }
        active.splice(0,active.length,...order(active,this.prefs));
        if (active.some(id=>this.prefs[id]!==false)) {
          main.insertAdjacentHTML("beforeend",'<h2>Genveje</h2><section></section>');
        } else if(active.length) main.insertAdjacentHTML("beforeend","<p>Du har skjult alle genveje. Vælg Tilpas forsiden for at vise dem igen.</p>");
      }
    }
    for (const id of manage ? Object.keys(catalog).filter(k=>!books[k]) : active) {
      if (!manage && this.prefs[id]===false) continue;
      const [name,desc,icon,tone] = tiles[id];
      const row = document.createElement(manage ? "article" : "button");
      row.dataset.module = id;
      row.style.setProperty("--tone",css(lookOf(id).color) || tone);
      row.innerHTML = `<ha-icon icon="mdi:${icon}"></ha-icon><span class="detail"><strong>${name}</strong><small>${desc}</small></span>`;
      main.querySelector(manage ? ".list" : "section").append(row);
      if (manage) this.controls(row,id);
      else {
        if(this.prefs.descriptions===false) row.querySelector("small").remove();
        row.className = "tile";
        const size=this.prefs["size_"+id];
        if (["small","wide"].includes(size)) row.classList.add(size);
        row.onclick = () => this.show(id);
        row.insertAdjacentHTML("beforeend",'<ha-icon icon="mdi:chevron-right"></ha-icon>');
      }
    }
  }

  moduleCheck(box) {
    const updates=Object.keys(catalog).filter(id=>this.data[id]?.package==="update");
    if(updates.length){
      const summary=updates.map(id=>catalog[id][0]).join(", ");
      el(box,"h2","Skift til samlet vedligeholdelse");
      el(box,"p","Disse moduler kan følge HomeMate fremover: "+summary+". Indstillinger og data bevares.");
      const note=el(box,"p");
      note.setAttribute("role","status");
      const button=this.action(box,"Saml moduler ("+updates.length+")",async()=>{
        if(this.busy||!this.h.user.is_admin)return;
        if(!confirm("Skift "+summary+" til den indbyggede kode? Tag først en sikkerhedskopi. Genstart Home Assistant bagefter."))return;
        this.busy=true;button.disabled=true;
        const connection=this.h.connection;
        try{
          const answer=await this.h.callWS({type:"homemate/combine",domains:updates});
          if(!answer?.restart?.length)throw Error("Kontrollér modulstatus før du prøver igen.");
          if(connection!==this.h.connection)return;
          this.note="Modulerne er samlet. Genstart Home Assistant for at bruge den nye kode.";
          this.data=null;
        }catch(e){note.textContent=e.message||"Kunne ikke samle modulerne. Kontrollér igen.";}
        finally{
          this.busy=false;button.disabled=false;
          if(!this.data&&this.isConnected)this.refresh();
        }
      });
    }
    const run=this.action(box,"Kontrollér moduler",async()=>{
      run.disabled=true;
      report.textContent="Kontrollerer filer og entiteter…";
      try{
        const data=await this.h.callWS({type:"homemate/module_check"});
        if(!box.isConnected)return;
        report.replaceChildren();
        let countUpdates=0;
        for(const [id,row] of Object.entries(data)){
          const entries=Object.entries(row.entries);
          const details=el(report,"details");
          const count=entries.reduce((n,[,ids])=>n+ids.length,0);
          const status=row.hacs?"Separat i HACS · bevares":packageLabels[row.package];
          el(details,"summary",catalog[id][0]+" · "+status+" · "+count+(count===1?" entitet":" entiteter"));
          if(row.hacs)el(details,"p","Lad modulet blive i HACS. Afinstallation kan fjerne hele modulmappen.");
          if(!entries.length)el(details,"small","Ingen konfigurationsposter.");
          for(const [entry,ids] of entries){
            el(details,"small","Konfigurationspost · "+entry);
            for(const entity of ids)el(details,"div",entity);
          }
          if(row.package==="update"&&row.hacs!==true&&row.hacs!==null)countUpdates++;
        }
        if(Object.values(data).some(row=>row.hacs===null)){
          el(report,"p","HACS-status er ukendt. Filændringer er sat på pause. Kontrollér HACS og prøv igen.");
        }
        if(countUpdates){
          el(report,"p","Vælg Konfigurer og derefter Opdatér alle. Genstart efter opdateringen.");
          this.action(report,"Åbn fælles opdatering ("+countUpdates+")",settings);
        }
      }catch{report.textContent="Kontrollen mislykkedes. Tjek administratoradgang og forbindelse.";}
      finally{run.disabled=false;}
    },"secondary");
    const report=el(box,"div");
    report.style.overflowWrap="anywhere";
  }

  activationControls(row,id,status) {
    const menu=id==="menumate";
    let adults,children,form;
    const run=async(restore=false)=>{
      if(this.busy||!this.h.user.is_admin)return;
      if(menu&&!restore&&!adults.value.trim()&&!children.value.trim()){
        status.textContent="Skriv mindst ét navn.";adults.focus();return;
      }
      this.busy=true;
      const session=this.h.connection;
      const payload={type:"homemate/activate",domain:id};
      if(menu)Object.assign(payload,restore?{restore:true}:{adults:adults.value,children:children.value});
      row.inert=true;status.textContent="Starter "+catalog[id][0]+"…";
      try{
        const result=await this.h.callWS(payload);
        if(session!==this.h.connection)return;
        if(result.restore_available){
          status.textContent="MenuMate har tidligere indstillinger.";
          form.replaceChildren();
          this.action(form,"Gendan tidligere MenuMate",()=>run(true));
          this.action(form,"Andre valg","/_my_redirect/config_flow_start?domain=menumate","secondary");
          return;
        }
        this.note=result.loaded?catalog[id][0]+" er slået til.":"Modulet er oprettet. Kontrollér opstarten.";
        this.data=null;
      }catch(e){status.textContent=e.message||"Kunne ikke starte modulet. Kontrollér opsætningen.";}
      finally{
        row.inert=false;this.busy=false;
        if(!this.data&&this.isConnected)this.refresh();
      }
    };
    if(menu){
      form=el(row,"details","","wizard");
      form.style.flexBasis="100%";
      el(form,"summary","Indstil MenuMate");
      adults=input(form,"Voksne adskilt af komma","text","",{placeholder:"Fx Alex, Sam",maxLength:400});
      children=input(form,"Børn med alder","text","",{placeholder:"Fx Alma 6, Karl 3",maxLength:400});
      el(form,"small","Du kan vælge allergier, butikker og beskeder under Konfigurer i Home Assistant.");
    }
    this.action(form||row,"Slå til",()=>run()).setAttribute("aria-label","Slå til · "+catalog[id][0]);
  }

  controls(row,id) {
    const data = this.data[id];
    const state = data.package;
    const status = document.createElement("small");
    row.querySelector(".detail").append(status);
    if (state === "new") {
      status.textContent = "Vælg Konfigurer under HomeMate";
      this.action(row,"Installér",settings);
      return;
    }
    if (state === "restart") {
      status.textContent = "Genstart Home Assistant";
      return;
    }
    status.textContent=(state==="current"?"Følger HomeMate · ":"")+(data.loaded?"I brug":data.entries.length?"Sat på pause":"Klar til opsætning");
    if(state==="current"&&!data.entries.length){
      status.textContent="Indbygget · ikke aktiv";
      this.activationControls(row,id,status);
      return;
    }
    if (state === "update") this.action(row,"Opdater",settings);
    if (state === "changed") status.textContent = "Lokale ændringer bevares";
    if (state === "external") {
      status.textContent += " · Installeret separat. Se under Konfigurer, om filerne kan flyttes til HomeMate.";
      this.action(row,"Tjek flytning",settings);
    }
    if (state === "unavailable") status.textContent = "Modulpakke mangler";
    if (!data.entries.length && state !== "unavailable") {
      if (this.h.panels?._my_redirect) {
        this.action(row,"Sæt op","/_my_redirect/config_flow_start?domain="+id);
      } else {
        el(row.querySelector(".detail"),"small","Vælg Tilføj integration → "+catalog[id][0]);
        this.action(row,"Sæt op","/config/integrations");
      }
    }
    for (const [index,entry] of data.entries.entries()) {
      const suffix = data.entries.length > 1 ? " ("+(index+1)+")" : "";
      if (entry.disabled && entry.disabled !== "user" || !entry.disabled && entry.state !== "loaded") {
        status.textContent=entry.disabled ? "Deaktiveret af Home Assistant" : ({
          setup_retry:"Venter på forbindelse. Home Assistant prøver igen.",
          setup_error:"Kunne ikke starte. Tjek opsætning og log.",
          migration_error:"Opgradering mislykkedes. Tjek backup og log.",
          setup_in_progress:"Starter …"
        }[entry.state] || "Ikke startet. Kontrollér opsætningen.");
        this.action(row,"Tjek opsætning"+suffix,"/config/integrations/integration/"+id);
      }
      if (!entry.disabled || entry.disabled === "user") {
        const label = (entry.disabled ? "Slå til" : "Slå fra")+suffix;
        this.action(row,label,()=>this.toggle(id,entry)).setAttribute("aria-label",label+" · "+catalog[id][0]);
      }
    }
  }

  mount(container,tag,id) {
    if (!id) {
      container.textContent = "Indlæser fællesmenuen… ";
      this.action(container,"Genindlæs",()=>location.reload());
    }
    if (id) {
      container.textContent = "Indlæser "+this.nameFor(this.view)+"… ";
      if (id !== "menumate") this.action(container,"Åbn separat",this.view==="taskmate"?"/postmate?tasks":"/"+id);
      else this.action(container,"Genindlæs",()=>location.reload());
    }
    timed(customElements.whenDefined(tag)).then(() => {
      if (!container.isConnected) return;
      const element = tag==="postmate-panel"?suitePanel(this.view==="taskmate"):document.createElement(tag);
      if(this.rewardStart && this.view==="taskmate")element.lane="points";
      if (tag.endsWith("-card")) element.setConfig({type:"custom:"+tag});
      else {
        element.panel = this.h.panels?.[id] || {config:{}};
        element.route = {prefix:"/"+id,path:""};
      }
      element.narrow = this.compact ?? this.clientWidth < 700;
      if(this.view==="taskmate")element.avatarIcon=avatar(this);
      element.hass = this.h;
      container.replaceChildren(element);
      this.child = element;
    }).catch(error => {
      console.error("HomeMate",tag,error);
      if (!container.isConnected) return;
      container.textContent = "Indholdet kunne ikke vises. ";
      this.action(container,"Genindlæs",()=>location.reload());
      if (id && id !== "menumate") this.action(container,"Åbn separat",this.view==="taskmate"?"/postmate?tasks":"/"+id);
    });
  }
}
if (!customElements.get("homemate-panel")) customElements.define("homemate-panel", HomeMatePanel);
