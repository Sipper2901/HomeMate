"""Indlæs de rigtige modulkomponenter med en lokal testforbindelse."""
import shutil
import tempfile
from rewards import fixture, TODAY, PERSON, GROUPS, TROPHIES
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
modules = sorted(root.glob("modules/*/custom_components/*mate"))
files = {p.name: p / "frontend" for p in modules}
files["homemate"] = root / "custom_components/homemate/frontend"


def respond(route):
    path = route.request.url.split("?")[0].removeprefix("http://test.local/")
    if not path:
        return route.fulfill(content_type="text/html", body="""<!doctype html>
        <meta name="viewport" content="width=device-width">
        <style>body{margin:0;height:100vh;font:16px sans-serif;--primary-background-color:#eff4f5;--secondary-text-color:#556263}</style>
        <homemate-panel></homemate-panel>""")
    name, _, asset = path.partition("/")
    if name == "menumate_static": name = "menumate"
    file = files.get(name, root) / asset
    if name in files and file.resolve().is_relative_to(files[name]) and file.is_file():
        return route.fulfill(path=file)
    return route.abort()


with sync_playwright() as runtime:
    browser = runtime.chromium.launch(executable_path=shutil.which("chromium") if Path("/usr/bin/chromium").is_file() else shutil.which("google-chrome"))
    page = browser.new_page()
    page.set_default_timeout(4000)
    errors = []
    page.on("console", lambda msg: print(msg.text[:280]) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append(exc.stack[:340]))
    page.route("**/*", respond)
    page.goto("http://test.local/")
    page.evaluate("""async ids => {
      customElements.define('home-assistant',class extends HTMLElement {});
      await import('/homemate/panel.js');
      const connection = new EventTarget();
      const listeners = new Map();
      connection.subscribeMessage = async (fn,msg) => {
        if(msg.type==="frontend/subscribe_user_data") {
          listeners.set(fn,msg.key);
          fn({value:null});
        }
        return ()=>listeners.delete(fn);
      };
      connection.sendMessagePromise = async m => {
        if(m.type==="frontend/set_user_data") {
          if(m.key==="homemate_layout_v1") window.savedLayout=m.value;
          else window.savedLook=m.value;
          listeners.forEach((key,fn)=>{if(key===m.key) fn({value:m.value});});
        }
        return {};
      };
      const data = Object.fromEntries(ids.map(id => [id, {package:'current',loaded:true,
        entries:[{id,disabled:null,state:'loaded'}]}]));
      window.host = document.querySelector("homemate-panel");
      window.api = {connection,language:'da',states:{},config:{time_zone:'Europe/Copenhagen'},
        user:{id:'1',is_admin:true,is_owner:true},locale:{language:'da'},callWS:async msg => {
          if(msg.type==="homemate/household"){
            if(msg.budget)window.cap=msg.budget;
            return msg.tablet?{activity:{weeks:[{start:"2026-01-05",count:2,xp:75}],
              scores:[{name:"Liv <test>",count:2}],goal:{title:"Løs fire opgaver",target:4,count:2,missing:1,points:5}}}:
              {budget:window.cap||{limit:0,fixed:0,revision:0},months:[{month:"2026-01",total:3500,receipts:3000,estimates:500}]};
          }
          if(msg.type==="mates/hub") return {today:[{app:"menumate",id:"menumate:dinner",text:"Aftensmad <test>"},{app:"fixmate",level:"now",text:"Skift filter"}],week:[],saved:[{month:14.5,app:"wattmate",text:"El",guess:true}],apps:{},night:[]};
          if(msg.type==='homemate/modules') return {...structuredClone(data),_rights:host.h.user.is_owner?["automation","servers","family","budget","statistics"]:[]};
          if(msg.type==='config_entries/disable') {
            const row = data[msg.entry_id];
            row.loaded = !msg.disabled_by;
            row.entries[0].disabled = msg.disabled_by;
            row.entries[0].state = row.loaded ? 'loaded':'not_loaded';
            return {require_restart:false};
          }
          return {};
        }};
      for(const id of ids) await import('/'+id+'/'+id+(['menumate','roommate'].includes(id)?'-card':'')+'.js');
      host.hass = api;
    }""", [p.name for p in modules])
    # AI vælger fra søgeresultater uden at gemme noget på egen hånd.
    assert page.evaluate("""async()=>{
      const card=document.createElement("menumate-card");
      card.setConfig({});card._lang=()=>"da";card._in={rbweb:"pasta"};card._book={};
      card._prefs=()=>({next_wishes:"Suppe"});card._render=()=>{};card._blur=()=>{};
      let request,saved;
      card._service=async(_,data)=>{
        request=data;
        return {ideas:["Pasta med svampe"],results:[{source:"Mummum",picked:true,title:"<img>",
          url:"https://mummum.dk/pasta",ingredients:["Tomat"],minutes:20},
          {url:"https://mummum.dk.invalid/pasta"}]};
      };
      card._callKeep=(service,data)=>saved=[service,data.next_menu];
      await card._searchSites(true);
      const panel=document.createElement("div");panel.innerHTML=card._webPanel();
      if(!request.suggest||request.search!=="pasta"||panel.querySelector("img")||
        panel.querySelectorAll("a").length!==1||!panel.textContent.includes("AI-valg"))return false;
      const wish=panel.querySelector('[data-act="rb-wish"]'),old=window.confirm;
      try{
        window.confirm=()=>false;card._bookAct(wish);if(saved)return false;
        window.confirm=()=>true;card._bookAct(wish);
        return saved[0]==="set_wishes"&&saved[1]==="Suppe, Pasta med svampe";
      }finally{window.confirm=old;}
    }""")
    # En helt ny bruger uden installerede moduler.
    assert page.evaluate("""()=>{
      const card=document.createElement("menumate-card");
      card._lang=()=>"da";
      card.setConfig({});
      const sample=document.createElement("div");
      sample.innerHTML=card._recipesLine({recipes:[{kind:"dinner",on_menu:false},{kind:"dinner"}]});
      if(sample.querySelector("select").value!=="2"||!sample.querySelector("button").textContent.endsWith("· 1"))return false;
      if(!sample.textContent.includes("søger ikke automatisk"))return false;
      if(!card._recipesLine({own_count:0}).includes("slået fra"))return false;
      const list={store:"Test",items:[
        {key:"x",text:"Brød",can_pay:true,guess:10},
        {key:"y",text:"Mælk",can_pay:true,price:11}]};
      card._render=()=>card.shadowRoot.innerHTML=card._storeList(list,"blue");
      card._render();
      const find=action=>card.shadowRoot.querySelector('[data-act="'+action+'"]');
      if(card.shadowRoot.querySelectorAll('[data-act="estimate-open"]').length!==1)return false;
      card._act(find("estimate-open"));
      card.shadowRoot.querySelector('input').value="12.95";
      let command;
      card._call=(domain,action,data)=>{command=[domain,action,data]};
      card._act(find("estimate-save"));
      return command[1]==="set_price_estimate"&&command[2].key==="x"&&command[2].price===12.95;
    }""")
    page.set_viewport_size({"width":320,"height":700})
    page.evaluate("""async () => {
      window.calls=[];
      window.live=api.callWS;
      api.callWS=async m=>{calls.push(m.type);return {_rights:["automation","servers"]}};
      await host.refresh();
    }""")
    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    page.evaluate("""()=>{
      window.oldApi=api.callWS;
      window.previousHttp=api.callApi;
      api.callApi=async(method,path)=>{
        if(method!=="GET"||!path.includes("filter_entity_id=media_player.ps5"))throw Error(path);
        return [[{state:"playing",last_changed:new Date(Date.now()-3600000).toISOString()},
          {state:"off",last_changed:new Date(Date.now()-1800000).toISOString()}]];
      };
      window.commands=[];
      const storage={};
      let alerts=[{id:"one",time:"2026-03-15T20:01:00Z",target:"movies",text:"Ny film klar",read:false}];
      api.callService=async (...cmd)=>commands.push(cmd);
      api.states={
        "media_player.spotify_liv":{entity_id:"media_player.spotify_liv",state:"playing",
          attributes:{media_title:"Testnummer",supported_features:131072+2048+512+1+4+32,source_list:["Køkken","Stue"],source:"Stue",volume_level:.4}},
        "media_player.xbox":{entity_id:"media_player.xbox",state:"off",attributes:{supported_features:128}},
        "scene.cinema":{entity_id:"scene.cinema",state:"unknown",attributes:{friendly_name:"Biograf"}},
        "sensor.steam":{entity_id:"sensor.steam",state:"online",attributes:{game:"Testspil Steam"}},
        "sensor.ups":{entity_id:"sensor.ups",state:"75",attributes:{friendly_name:"UPS-batteri",unit_of_measurement:"%"}},
        "remote.xbox":{entity_id:"remote.xbox",state:"on",attributes:{}},
        "media_player.ps4":{entity_id:"media_player.ps4",state:"on",attributes:{}},
        "media_player.ps5":{entity_id:"media_player.ps5",state:"playing",attributes:{media_title:"Testspil"}},
        "sensor.liv_guld":{entity_id:"sensor.liv_guld",state:"24",attributes:{friendly_name:"Liv PSN-guld"}},
        "button.ps5_wake":{entity_id:"button.ps5_wake",state:"unknown",attributes:{friendly_name:"Væk PS5"}},
        "sensor.ps5_status":{entity_id:"sensor.ps5_status",state:"Online",attributes:{friendly_name:"PS5"}}
      };
      api.services={ps4:{send_command:{}},remote:{send_command:{}},button:{press:{}}};
      api.entities={"sensor.steam":{platform:"steam_online"},"sensor.ups":{platform:"nut"},"sensor.liv_guld":{platform:"playstation_network",translation_key:"earned_trophies_gold"},
        "media_player.ps5":{platform:"playstation_network"}};
      api.callWS=async m=>{
        if(m.type==="frontend/get_user_data")return {value:storage[m.key]||null};
        if(m.type==="frontend/set_user_data"){storage[m.key]=m.value;return {};}
        if(m.type==="homemate/inbox"){
          if(m.action==="count")return {count:alerts.filter(r=>!r.read&&!(r.until>Date.now()/1000)).length};
          if(m.action==="snooze")alerts.find(r=>r.id===m.item).until=Date.now()/1000+(window.deferSeconds??m.minutes*60);
          if(m.action==="resume")delete alerts.find(r=>r.id===m.item).until;
          if(m.action==="settings"&&m.board)alerts.push({id:"two",target:"board",text:"Nyt indlæg på familietavlen.",time:new Date().toISOString(),read:false});
          if(m.action==="read")alerts[0].read=true;
          if(m.action==="clear")alerts=[];
          return {items:structuredClone(alerts),now:Date.now()/1000,phones:[],movies:true,start:22,end:7};
        }
        if(m.type==="media_player/browse_media")return {title:"Mit bibliotek",children:[
          {title:"Testliste",media_content_type:"playlist",media_content_id:"spotify:playlist:test",can_play:true}]};
        if(m.type!=="homemate/media")return oldApi(m);
        const film={id:123,title:"Fiktiv film <test>",year:"2026",status:"Ukendt",canRequest:true};
        if(m.kind==="tv"){
          const show={...film,kind:"tv",title:"Testserie",seasons:[1,2]};
          if(m.action==="search")return [show];
          if(m.action==="request"){window.season=m.season;return {...show,status:"Sendt",canRequest:false};}
          return {...show,status:"Klar til bestilling"};
        }
        if(m.action==="recent")return [];
        if(m.action==="search")return [film];
        if(m.action==="request"){window.requested=m.movie;return {...film,canRequest:false,status:"Godkendt"};}
        if(m.action==="movie")return {...film,canRequest:false,status:"Tilgængelig"};
        if(m.action==="settings")return {jellyfin:{url:"http://test.local"}};
        if(m.action==="nominate")return [{...film,mine:false,count:0}];
        if(m.action==="vote")return [{...film,mine:true,count:1}];
        if(m.action==="health")return {jellyfin:{ok:true,value:"2 aktive afspilninger"}};
        throw Error(m.action);
      };
    }""")
    click("Film og musik")
    page.get_by_label("Filmtitel").fill("Test")
    click("Søg i Seerr")
    page.once("dialog",lambda d:d.accept())
    click("Anmod om film")
    page.get_by_text("Godkendt",exact=True).wait_for()
    assert page.evaluate("requested")==123
    click("Opdater status")
    page.get_by_text("Tilgængelig",exact=True).wait_for()
    assert page.evaluate("host.scrollWidth<=host.clientWidth")
    click("Gem favorit")
    click("Mine favoritter")
    page.get_by_role("button",name="Fjern favorit").wait_for()
    page.get_by_text("Fiktiv film <test>",exact=True).wait_for()
    page.once("dialog",lambda d:d.accept())
    click("Foreslå til filmaften")
    click("Stem")
    page.get_by_text("1 stemme",exact=True).wait_for()
    page.get_by_label("Søg efter",exact=True).select_option("tv")
    page.get_by_label("Serietitel").fill("Testserie")
    click("Søg i Seerr")
    page.get_by_label("Sæson · Testserie").select_option("2")
    page.once("dialog",lambda d:d.accept())
    click("Anmod om sæson")
    page.get_by_text("Sendt",exact=True).wait_for()
    assert page.evaluate("window.season")==2
    click("Indbakke")
    page.get_by_text("Ny film klar",exact=True).wait_for()
    assert page.evaluate("""async()=>{
      const {badge}=await import('/homemate/hub-ui.js');
      const b=document.body.appendChild(document.createElement('button'));
      const calls=[];
      const host={view:"home",shadowRoot:{querySelector:()=>b},h:{callWS:async m=>{calls.push(m.action);return {count:3};}}};
      await badge(host);
      await badge({...host,wall:true});
      await badge({...host,view:"movies"});
      b.remove();
      return [calls,b.textContent];
    }""")==[["count"],"NotifyMate · 3"]
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.get_by_text("Beskedindstillinger",exact=True).click()
    board_setting=page.get_by_label("Nye indlæg på familietavlen",exact=False)
    board_setting.check()
    page.get_by_text("Beskedindstillinger",exact=True).click()
    page.get_by_label("Udsæt i",exact=True).select_option("15")
    click("Udsæt 15 minutter")
    page.get_by_text("0 ulæste · 0 i alt · 1 udsat",exact=True).wait_for()
    assert not page.get_by_text("Ny film klar",exact=True).count()
    click("Vis udsatte")
    assert page.get_by_text("Ny film klar",exact=True).is_visible()
    assert not page.get_by_role("button",name="Læs alle").is_visible()
    click("Vis nu")
    assert page.get_by_label("Vis beskeder").input_value()=="all"
    page.evaluate("window.deferSeconds=0.5")
    click("Udsæt en time")
    page.get_by_text("0 ulæste · 0 i alt · 1 udsat",exact=True).wait_for()
    page.get_by_text("1 ulæste · 1 i alt",exact=True).wait_for()
    assert page.get_by_text("Ny film klar",exact=True).is_visible()
    click("Markér læst")
    page.get_by_text("0 ulæste · 1 i alt",exact=True).wait_for()
    page.get_by_text("Beskedindstillinger",exact=True).click()
    assert board_setting.is_checked()
    click("Gem beskedvalg")
    page.get_by_label("Gruppér beskeder").select_option("app")
    assert page.get_by_role("heading",name="Familietavlen",exact=True).is_visible()
    assert page.get_by_role("heading",name="MediaMate",exact=True).is_visible()
    page.get_by_label("Gruppér beskeder").select_option("urgent")
    assert page.get_by_role("heading",name="Andre beskeder",exact=True).is_visible()
    page.get_by_label("Vis beskeder").select_option("family")
    page.get_by_text("1 ulæste · 1 i alt",exact=True).wait_for()
    assert page.get_by_text("Nyt indlæg på familietavlen.",exact=True).is_visible()
    assert not page.get_by_text("Ny film klar",exact=True).count()
    page.get_by_label("Vis beskeder").select_option("personal")
    page.get_by_text("Ny film klar",exact=True).wait_for()
    assert not page.get_by_text("Nyt indlæg på familietavlen.",exact=True).count()
    page.get_by_text("Biograftilstand",exact=True).click()
    page.get_by_label("Home Assistant-scene").select_option("scene.cinema")
    click("Start biograftilstand")
    assert page.evaluate("commands.pop()[2].entity_id")=="scene.cinema"
    click("Spotify")
    page.get_by_label("Lydudgang").select_option("Køkken")
    click("Pause")
    page.get_by_label("Spotify-link eller URI").fill("spotify:playlist:"+"a"*22)
    click("Afspil på valgt enhed")
    assert page.evaluate("commands.map(c=>c[1])")==["select_source","media_pause","play_media"]
    assert page.evaluate("commands[0][2].source")== "Køkken"
    assert page.evaluate("commands[2][2].media_content_type")=="playlist"
    assert page.evaluate("host.scrollWidth<=host.clientWidth")
    click("Åbn musikbibliotek")
    page.get_by_text("Testliste",exact=True).wait_for()
    click("Konsoller")
    page.get_by_text("Online",exact=True).wait_for()
    page.get_by_text("Testspil Steam",exact=True).wait_for()
    page.get_by_text("Mine spil og ønsker",exact=True).click()
    page.get_by_label("Spiltitel",exact=True).fill("Mit nye spil")
    click("Tilføj spil")
    page.get_by_label("Status for Mit nye spil").select_option("playing")
    page.get_by_text("Spiller 1",exact=False).wait_for()
    click("Tænd")
    assert page.evaluate("commands.at(-1)[2].entity_id")=="media_player.xbox"
    click("Startside")
    assert page.evaluate("commands.at(-1)[2].command[0]")=="GoHome"
    page.get_by_label("Konsol",exact=True).select_option("media_player.ps4")
    click("PS")
    assert page.evaluate("commands.at(-1)[0]")=="ps4"
    page.get_by_label("Konsol",exact=True).select_option("media_player.ps5")
    page.get_by_text("Spiller nu",exact=True).wait_for()
    page.get_by_text("Testspil",exact=True).wait_for()
    page.get_by_text("Konsolaktivitet de sidste 7 dage",exact=True).click()
    click("Hent aktivitet")
    page.get_by_text("Anslået aktivitet i alt · 30 min",exact=True).wait_for()
    page.get_by_text("Guld",exact=True).wait_for()
    assert page.get_by_role("button",name="Sluk",exact=True).count()==0
    page.once("dialog",lambda d:d.accept())
    click("Væk PS5")
    assert page.evaluate("commands.at(-1)[2].entity_id")=="button.ps5_wake"
    click("Servere")
    page.get_by_text("UPS-batteri",exact=True).wait_for()
    page.get_by_text("2 aktive afspilninger").wait_for()
    page.get_by_text("Forbindelser",exact=True).click()
    page.get_by_label("Tjeneste",exact=True).select_option("qbittorrent")
    page.get_by_label("Brugernavn").wait_for()
    assert page.evaluate("host.scrollWidth<=host.clientWidth")
    click("Hjem")
    page.evaluate("()=>{api.states={};api.services={};api.entities={};api.callWS=oldApi;api.callApi=previousHttp;}")
    print("Seerr, Spotify, konsoller og servere OK")

    page.evaluate("""()=>{
      const old=api.callWS;
      const done=new Set();
      api.callWS=async m=>{
        if(m.type!=="homemate/play")return old(m);
        if(m.action)done.add(m.action);
        return {day:new Date().toISOString().slice(0,10),done:[...done],hearts:done.size,badge:m.badge||0};
      };
    }""")
    click("Nedtællinger og roulette")
    page.get_by_label("Begivenhed",exact=True).fill("Sommerfest")
    click("Gem nedtælling")
    click("Drej rouletten")
    page.get_by_text("🎯",exact=False).wait_for()
    click("Hjem")
    page.get_by_role("button",name="Sommerfest · I dag",exact=False).wait_for()
    click("Søg og Milo")
    page.evaluate(r"""()=>{
      api.states["ai_task.test"]={entity_id:"ai_task.test",state:"ready",attributes:{friendly_name:"Test AI",supported_features:1}};
      api.services.ai_task={generate_data:{}};
      const call=api.callWS;
      window.aiCalls=[];
      api.callWS=async m=>{
        if(m.type!=="call_service"||m.domain!=="ai_task")return call(m);
        aiCalls.push(m);
        return {response:{data:"Pak <test>\nhttps://invalid.example\nFyld vandflasken"}};
      };
      window.endAi=()=>{api.callWS=call;delete api.states["ai_task.test"];delete api.services.ai_task;};
    }""")
    page.get_by_text("Mine morgen- og aftenrutiner",exact=True).click()
    page.get_by_label("Tid på dagen",exact=True).select_option("morning")
    page.get_by_label("Huskepunkt",exact=True).fill("Hent privat taske")
    click("Tilføj huskepunkt")
    page.get_by_label("Hent privat taske",exact=True).check()
    page.get_by_text("Frivillige idéer med Home Assistant AI",exact=True).click()
    page.get_by_label("Vælg AI-opgave").select_option("ai_task.test")
    assert page.evaluate("aiCalls.length")==0
    click("Send vist instruktion og hent idéer")
    click("Pak <test>")
    assert page.get_by_label("Huskepunkt",exact=True).input_value()=="Pak <test>"
    assert page.evaluate("aiCalls.length===1 && !JSON.stringify(aiCalls).includes('privat taske') && host.prefs.routines.length===1")
    assert not page.get_by_text("https://invalid.example",exact=True).count()
    page.evaluate("endAi()")
    page.get_by_label("Vis antal i Min dag og Ugen").check()
    click("Hjem")
    agenda=page.locator(".agenda")
    agenda.get_by_text("Ugen",exact=True).click()
    more=agenda.locator(".more")
    if more.count():more.click()
    assert "Hent privat taske" not in agenda.inner_text()
    agenda.get_by_text("Morgen · rutine klaret",exact=True).click()
    page.get_by_label("Vis antal i Min dag og Ugen").uncheck()
    page.evaluate("host.period='today';host.all=false")
    click("Hjem")
    click("Mine rutiner")
    assert page.get_by_label("Hent privat taske",exact=True).is_checked()
    page.get_by_label("Hent privat taske",exact=True).uncheck()
    page.once("dialog",lambda d:d.accept())
    click("Fjern huskepunkt")
    assert not page.get_by_label("Hent privat taske",exact=True).count()
    search=page.get_by_label("Søg i HomeMate")
    page.evaluate("""()=>{
      const original=api.callWS;
      window.meals=[];
      window.resetMeals=()=>{api.callWS=original;};
      api.callWS=async m=>{
        if(m.type!=="homemate/club")return original(m);
        if(m.view==="meal"){
          meals.push(m);
          if(meals.length===1)return new Promise(resolve=>window.finishMeal=()=>resolve({day:m.payload.day,name:"Gammelt svar",missing:2}));
          return {day:m.payload.day,name:"Suppe <test>",missing:1};
        }
        return {member:true,rows:[],kitchen:[
          {type:"dish",name:"Nudler",items:["Vand"],votes:0},
          {type:"plan",name:"Tidligere",day:"2000-01-01",items:[],done:[]},
          {type:"plan",name:"Suppe <test>",day:meals.at(-1).payload.day,items:["Løg","Vand"],done:[true,false]}
        ]};
      };
    }""")
    search.fill("Hvad skal vi spise i dag?")
    assert page.evaluate("meals.length")==0
    search.press("Enter")
    search.fill("Hvad mangler vi at købe i morgen?")
    search.press("Enter")
    page.get_by_text("Suppe <test> · 1 vare mangler",exact=True).wait_for()
    page.evaluate("finishMeal()")
    assert not page.get_by_text("Gammelt svar",exact=False).count()
    assert page.evaluate("meals.length===2 && Date.parse(meals[1].payload.day)-Date.parse(meals[0].payload.day)===86400000")
    click("Se indkøbslisten")
    assert "Suppe <test>" in page.locator("main section h2").first.inner_text()
    assert page.get_by_role("button",name="Planlæg",exact=True).is_disabled()
    assert page.get_by_label("Løg",exact=True).is_checked()
    assert not page.get_by_label("Vand",exact=True).is_checked()
    click("Søg og Milo")
    search.fill("Har vi travlt på fredag?")
    search.press("Enter")
    page.get_by_text("Ingen kalendere er valgt.",exact=True).wait_for()
    page.evaluate("resetMeals()")
    search.fill("film")
    page.get_by_role("button", name="Film og serier").wait_for()
    click("Kæl for Milo")
    page.get_by_text("Mrrrr", exact=False).wait_for()
    click("Giv virtuel godbid")
    assert not page.evaluate("!!host.prefs.enabled?.petmate")
    page.evaluate("window.originalRandom=Math.random;Math.random=()=>0.99999;undefined")
    click("Spil vendespil")
    page.evaluate("()=>{Math.random=originalRandom;}")
    for i in (1,4,2,5,3,6):
        click(f"Kort {i}")
    page.get_by_text("Alle tre par på 3 forsøg!",exact=False).wait_for()
    page.get_by_label("Tilbehør",exact=True).select_option("2")
    page.get_by_text("Tilbehør gemt",exact=True).wait_for()
    assert "🏅" in page.locator(".milo").text_content()
    assert not page.evaluate("!!host.prefs.enabled?.petmate")
    page.get_by_label("Kæledyrets navn").fill("Buster")
    assert page.get_by_label("Dyreart").locator("option").count()>100
    page.get_by_label("Dyregruppe").select_option(label="Fugle")
    page.get_by_label("Søg efter dyr").fill("ping")
    page.get_by_label("Dyreart").select_option(label="Pingvin")
    assert "🐧" in page.locator(".milo").text_content()
    page.get_by_label("Søg efter dyr").fill("")
    page.get_by_label("Dyregruppe").select_option(value="")
    for animal in ("Kanin","Bjørn","Ræv","Kat","Hund"):
        page.get_by_label("Dyreart").select_option(label=animal)
        assert animal in page.locator(".milo").inner_text()
    page.get_by_label("Pelsfarve").select_option(label="Mint")
    click("Kæl for Buster")
    page.get_by_text("Vov!",exact=False).wait_for()
    click("Hjem")
    click("Søg og Buster")
    assert page.get_by_label("Kæledyrets navn").input_value()=="Buster"
    assert "Hund" in page.locator(".milo").inner_text()
    assert page.locator(".milo svg g").first.get_attribute("fill")=="#8bdbbd"
    page.get_by_label("Personlighed").select_option(label="Jysk")
    click("Start pauseskærm")
    click("Afslut pauseskærm")
    page.evaluate("""()=>{
      window.beforeBoard=api.callWS;
      api.callWS=async m=>m.type!=="homemate/board"?beforeBoard(m):m.post?
        [{...m.post, name:"Liv", id:"1", counts:[0,0], created:new Date().toISOString()}]:[];
    }""")
    click("Åbn familietavlen")
    page.get_by_label("Indlægstype").select_option("poll")
    page.get_by_label("Besked eller spørgsmål").fill("Pizza?")
    page.get_by_label("Svar adskilt med komma").fill("Ja,Nej")
    click("Send")
    page.get_by_role("button", name="Ja · 0").wait_for()
    assert page.evaluate("host.scrollWidth<=host.clientWidth")
    page.evaluate("""()=>{
      api.callWS=async m=>m.type!=="homemate/board"?beforeBoard(m):[
        {kind:"important",text:"Husk nøglen",name:"Liv",id:"vigtig",counts:[],options:[],
         confirmed:!!m.receipt?.seen,confirmations:Number(!!m.receipt?.seen),created:new Date().toISOString()}];
      host.show("board",{post:"vigtig"});
    }""")
    page.get_by_text("Husk nøglen",exact=True).wait_for()
    click("Jeg har set opslaget")
    page.get_by_text("1 kvittering",exact=True).wait_for()
    click("Fortryd kvittering")
    page.get_by_text("0 kvitteringer",exact=True).wait_for()
    page.evaluate("()=>{api.callWS=beforeBoard;}")
    click("Hjem")
    click("Prøv demo")
    page.evaluate("calls.length=0")
    for name,action,result in [
        ("MenuMate","Byt ret","Pasta med pesto"),
        ("BarMate","Servér en alkoholfri drink","Serveret i dag · 1"),
        ("FixMate","Filter skiftet","Næste filterskift"),
        ("PostMate","Markér pakken som hentet","Pakken er hentet"),
        ("PrintMate","Start prøveprint","Afslut print"),
        ("RoomMate","Sluk alt lys","Stue · Sofa · Slukket"),
        ("WattMate","Planlæg vask kl. 22","Annuller vask"),
        ("PetMate","Giv Luna mad","Fodret ✓"),
        ("CarMate","Kør 100 km","42100"),
        ("BudgetMate","Registrér 100 kr. til indkøb","2900"),
    ]:
        page.locator(".tile").filter(has_text=name).click()
        click(action)
        assert result in page.locator(".scene").inner_text(), name
        assert page.evaluate("host.scrollWidth<=host.clientWidth"), name
        click("Demohjem")
    assert "Pasta med pesto" in page.locator(".overview").inner_text()
    assert "Skift filter" not in page.locator(".overview").inner_text()
    click("Tilpas demo")
    click("Mørkt tema · Fra")
    click("WattMate · Til")
    click("Demohjem")
    assert page.locator(".tile").count()==9
    click("Fortryd")
    assert page.locator(".tile").count()==10
    click("Nulstil")
    assert "Tomatsuppe" in page.locator(".overview").inner_text()
    assert "Skift filter" in page.locator(".overview").inner_text()
    page.evaluate("host.refresh()")
    assert page.evaluate("calls") == []
    click("Afslut demo")
    assert page.locator(".tile").count()==0
    page.evaluate("async ()=>{api.callWS=live;await host.refresh()}")
    click("Tilpas forsiden")
    page.get_by_label("BarMate",exact=True).uncheck()
    page.locator(".option").filter(has_text="WattMate").get_by_role("button",name="Vis øverst").click()
    page.get_by_label("Behold seneste",exact=False).check()
    click("Gem")
    page.locator(".urgent").wait_for()
    page.evaluate("""async()=>{
      const old=api.callWS, prefs=host.prefs;
      const task={app:"postmate",icon:"⚡",text:"Hent taske",note:"Nu",level:"now"};
      const parcel={app:"postmate",icon:"📦",text:"Hent pakke",note:"I dag",level:"now"};
      api.callWS=async m=>m.type==="mates/hub"?{today:[task,parcel],week:[{...task,icon:"☑️",text:"Ugens opgave",day:"2030-01-01"}]}:old(m);
      window.toggleTasks=async enabled=>{
        host.prefs={...prefs,apps:{...prefs.apps,taskmate:enabled},tips:{day:true,post:true}};
        await host.updateOverview(host.seq);
      };
      window.finishTasks=async()=>{api.callWS=old;host.prefs=prefs;await host.updateOverview(host.seq);};
      await toggleTasks(false);
    }""")
    for selector in (".milo",".agenda",".advice"):
        content=page.locator(selector).text_content()
        assert "Hent pakke" in content and "Hent taske" not in content, (selector,content)
    previous_viewport=page.viewport_size
    page.set_viewport_size({"width":320,"height":800})
    actions=page.locator(".advice .actions button")
    assert actions.first.bounding_box()["width"]>240
    assert actions.nth(1).bounding_box()["height"]>=44
    assert page.evaluate("document.documentElement.scrollWidth<=320")
    page.set_viewport_size(previous_viewport)
    page.locator(".advice").get_by_text("Skjul i dag",exact=True).click()
    page.evaluate("host.updateOverview(host.seq)")
    assert "Hent pakke" not in page.locator(".advice").inner_text()
    assert "Hent pakke" in page.locator(".agenda").inner_text()
    page.get_by_text("Vis skjulte forslag (1)",exact=True).click()
    page.locator(".advice").get_by_text("Udsæt 1 time",exact=True).click()
    page.evaluate("async()=>{for(const p of host.mutedHints.values())p.until=1;await host.updateOverview(host.seq)}")
    assert "Hent pakke" in page.locator(".advice").inner_text()
    page.locator(".agenda").get_by_text("Ugen",exact=True).click()
    assert "Ugens opgave" not in page.locator(".agenda").inner_text()
    page.evaluate("toggleTasks(true)")
    assert "Ugens opgave" in page.locator(".agenda").inner_text()
    page.locator(".agenda").get_by_text("Min dag",exact=True).click()
    assert "Hent taske" in page.locator(".agenda").inner_text()
    page.evaluate("""async()=>{
      const original=api.callWS;
      const {dateParts}=await import("/homemate/dashboard.js");
      const day=dateParts(api).day;
      window.weekCalls=[];
      api.callWS=async m=>{
        if(m.view!=="family_week")return original(m);
        weekCalls.push(m.payload);
        if(window.failWeek)throw Error();
        return {week:[{source:"rides",day,time:"23:59",kind:"Afhentning",mine:true},
          {source:"meals",day,count:3}]};
      };
      host.prefs.weekSources={rides:true,meals:true};
      host.prefs.apps.taskmate=false;
      await host.updateOverview(host.seq);
    }""")
    assert page.evaluate("weekCalls")==[{"meals":True}]
    assert "3 varer mangler" in page.locator(".agenda").inner_text()
    assert "Afhentning" not in page.locator(".agenda").inner_text()
    page.evaluate("async()=>{host.prefs.apps.taskmate=true;await host.updateOverview(host.seq)}")
    assert page.evaluate("weekCalls.at(-1)")=={"rides":True,"meals":True}
    page.locator(".agenda").get_by_text("Ugen",exact=True).click()
    assert "Afhentning · din tur" in page.locator(".agenda").inner_text()
    page.evaluate("async()=>{window.failWeek=true;await host.updateOverview(host.seq)}")
    assert "Afhentning" not in page.locator(".agenda").inner_text()
    assert "Familiens uge er ikke tilgængelig" in page.locator(".overview").inner_text()
    page.locator(".agenda").get_by_text("Min dag",exact=True).click()
    assert "Hent pakke" in page.locator(".agenda").inner_text()
    page.evaluate("finishTasks()")
    page.evaluate("""async ()=>{api.callWS=async()=>{throw Error()};await host.refresh()}""")
    assert "Ikke opdateret" in page.locator("[role=alert]").inner_text()
    assert page.locator(".overview").evaluate("e=>e.inert")
    page.evaluate("async ()=>{api.callWS=live;await host.refresh()}")
    assert not page.locator(".overview").evaluate("e=>e.inert")
    assert page.locator(".tile").count()==7
    assert "WattMate" in page.locator(".tile").first.inner_text()
    click("Tilpas forsiden")
    click("Gendan standard")
    click("Gem")
    assert page.locator(".tile").count()==8
    assert page.evaluate("!window.savedLayout")
    click("Tilpas forsiden")
    page.get_by_label("Synkroniser layout",exact=False).check()
    page.get_by_label("Behold seneste",exact=False).check()
    page.get_by_label("BarMate",exact=True).uncheck()
    click("Gem")
    assert page.evaluate("JSON.stringify(savedLayout)===JSON.stringify({barmate:false})")
    page.evaluate("""async ()=>api.connection.sendMessagePromise({
      type:"frontend/set_user_data",key:"homemate_layout_v1",
      value:{order:["wattmate"],offline:false,workPage:"ignored"}
    })""")
    assert page.evaluate("host.prefs.offline && !host.prefs.workPage")
    assert "WattMate" in page.locator(".tile").first.inner_text()
    click("Tilpas forsiden")
    page.evaluate("""async ()=>api.connection.sendMessagePromise({
      type:"frontend/set_user_data",key:"homemate_layout_v1",value:{fixmate:false}
    })""")
    click("Gem")
    page.get_by_text("Kontoens layout er ændret",exact=False).wait_for()
    click("Hent layout fra min konto")
    assert not page.get_by_label("FixMate",exact=True).is_checked()
    page.get_by_label("Synkroniser layout",exact=False).uncheck()
    click("Gendan standard")
    click("Gem")
    assert page.evaluate("savedLayout.fixmate===false && !host.prefs.syncLayout")
    page.evaluate("""() => {
      let name="";
      api.callWS=async m=>{
        if(m.type==="homemate/access"){
          if(m.account)window.areas=m.areas;
          return {labels:{shop:"Butikspriser",xp:"XP"},accounts:[{id:"2",name:"Kim",areas:window.areas||[]}]};
        }
        if(m.type!=="homemate/family") return live(m);
        if(m.change) name=m.change.name;
        return {accounts:[{id:"1",label:"Konto",name}],members:name?[{name,me:true}]:[]};
      };
    }""")
    click("Familie")
    page.get_by_label("Butikspriser").check()
    click("Gem rettigheder")
    page.get_by_text("Rettigheder gemt.",exact=True).wait_for()
    assert page.evaluate("areas.join()")=="shop"
    page.get_by_label("Profilnavn").fill("Liv <test>")
    click("Gem profil")
    page.get_by_text("Liv <test> (dig)",exact=True).wait_for()
    page.once("dialog",lambda dialog:dialog.accept())
    click("Fjern profil")
    page.get_by_text("Ingen synlige familieprofiler",exact=False).wait_for()
    page.evaluate("()=>{api.callWS=live;}")
    click("Til forsiden")
    book, task_key=fixture()
    def task_data(message=None):
        if message:
            if message["action"]=="trophies":
                return {"groups":GROUPS,"trophies":[dict(id=k,**v) for k,v in TROPHIES.items()]}
            assert message["action"]=="move_task" and message["data"]["id"]==task_key
            book.move_task(task_key,message["data"]["status"],PERSON,TODAY,12)
            book.check_won(PERSON,TODAY)
        return dict(today=TODAY.isoformat(),admin=True,pays=True,rights=["tasks","xp","orders","shop","post"],settings=book.settings,game=book.standing(TODAY),
                    tasks=book.all_tasks(),waiting=[],bought=[],wishes=[],pots=[],shop=[],star_rows=[])

    page.expose_function("taskData",task_data)
    page.evaluate("""()=>{
      const link=api.connection;
      const sub=link.subscribeMessage, send=link.sendMessagePromise;
      api.states["person.liv"]={entity_id:"person.liv",attributes:{user_id:"1",friendly_name:"Liv"}};
      link.subscribeMessage=async (fn,m)=>{
        if(m.type!=="postmate/subscribe" || host.view!=="taskmate") return sub(fn,m);
        window.taskUpdate=fn;
        fn(await taskData());
        return ()=>{window.taskUpdate=null;};
      };
      link.sendMessagePromise=async m=>{
        if(m.type!=="postmate/do") return send(m);
        if(m.action==="trophies") return taskData(m);
        taskUpdate(await taskData(m));
        return {};
      };
      window.restorePost=()=>{link.subscribeMessage=sub;link.sendMessagePromise=send;};
    }""")
    page.locator('.tile[data-module="postmate"]').click()
    page.locator("homemate-post-panel").wait_for(state="attached")
    assert page.evaluate("""()=>{
      const panel=host.child;
      return !panel.taskCard() && !panel.gameCard() && !panel.views().includes('data-id="points"') &&
        !panel.views().includes('data-id="1"');
    }""")
    click("Hjem")
    page.locator('.tile[data-module="taskmate"]').click()
    page.evaluate("""()=>{
      const prev=api.callWS;
      api.callWS=async m=>{
        if(m.type!=="homemate/activity")return prev(m);
        if(m.rules)window.rules=m.rules;
        return {rules:{},labels:{meal:"Lav aftensmad"}};
      };
    }""")
    page.locator('[data-act="new-task"]').first.click()
    page.locator('select[name="review"]').select_option("photo")
    page.keyboard.press("Escape")
    page.evaluate("""()=>{
      const panel=host.child, task=panel.data.tasks[0];
      window.savedTask={...task};
      task.by="person.ejer";
      task.review="photo";
      api.states[task.by]={entity_id:task.by,attributes:{friendly_name:"Ejer"}};
      panel.finish(task.id);
    }""")
    page.locator("dialog input[type=file]").first.wait_for(state="attached")
    assert not page.get_by_text("Send uden billede",exact=True).count()
    page.keyboard.press("Escape")
    page.evaluate("""()=>{
      const panel=host.child, task=panel.data.tasks[0];
      task.review="yes";
      panel.finish(task.id);
    }""")
    page.get_by_text("Send uden billede",exact=True).wait_for()
    page.keyboard.press("Escape")
    page.evaluate("()=>{host.child.data.tasks[0]=window.savedTask;}")
    click("XP fra andre moduler")
    page.get_by_label("Lav aftensmad").check()
    page.get_by_label("XP",exact=True).fill("25")
    click("Gem belønninger")
    page.get_by_text("Belønninger gemt.",exact=True).wait_for()
    assert page.evaluate("rules.meal.xp")==25
    page.keyboard.press("Escape")
    search=page.get_by_label("Søg i opgaver",exact=True)
    search.fill("ingen match")
    assert not page.locator('[data-act="task-done"]').count()
    search.fill("STØV")
    page.locator('[data-act="task-done"]').click()
    page.locator('[data-act="my-progress"]').filter(has_text="60 XP").wait_for()
    assert book.balance(PERSON)==25 and "xp50" in book.won[PERSON]
    assert page.evaluate("host.scrollWidth<=host.clientWidth")
    page.locator('[data-act="cheered"]').click()
    page.locator('[data-act="my-progress"]').click()
    page.locator("dialog .cup.won").first.wait_for()
    page.keyboard.press("Escape")
    click("🏆 XP, trofæer og butik")
    page.locator(".players .player").wait_for()
    click("Hjem")
    click("RewardMate")
    page.get_by_role("heading",name="🏆 RewardMate").wait_for()
    click("Hjem")
    page.evaluate("""()=>{
      api.states["scene.game"]={entity_id:"scene.game",state:"off",attributes:{friendly_name:"Spiltid"}};
      api.states["media_player.ps5"]={entity_id:"media_player.ps5",state:"idle",attributes:{friendly_name:"PS5"}};
      const prev=api.callWS;
      let saved=[];
      api.callWS=async m=>{
        if(m.type!=="homemate/rules")return prev(m);
        if(m.action==="add")saved.push({...m.rule,id:"1",enabled:true});
        if(["pause","enable"].includes(m.action))saved[0].enabled=m.action==="enable";
        if(m.action==="remove")saved=[];
        return saved;
      };
    }""")
    click("Familiens uge")
    page.get_by_text("Liv <test> · 2",exact=True).wait_for()
    assert "75 XP" in page.locator("main").inner_text()
    assert page.evaluate("host.scrollWidth<=host.clientWidth")
    click("Hjem")
    click("AutomationMate")
    page.get_by_text("Ny regel",exact=True).click()
    page.get_by_label("Reglens navn").fill("Spil på PS5")
    page.get_by_label("Når enhed",exact=True).select_option("media_player.ps5")
    page.get_by_label("Tilstand eller grænse").fill("playing")
    page.get_by_label("Scene",exact=True).select_option("scene.game")
    click("Gem og aktivér regel")
    page.get_by_text("Aktivér Spiltid",exact=True).wait_for()
    click("Sæt på pause")
    assert page.get_by_role("button",name="Aktivér regel").evaluate("b=>b.matches(':focus')")
    page.keyboard.press("Enter")
    assert page.get_by_role("button",name="Sæt på pause").evaluate("b=>b.matches(':focus')")
    page.once("dialog",lambda d:d.accept())
    click("Slet regel")
    page.get_by_text("Ingen regler endnu.",exact=True).wait_for()
    page.get_by_text("Ny regel",exact=True).click()
    page.get_by_label("Reglens navn").fill("Morgen")
    page.get_by_label("Start regel").select_option("time")
    page.get_by_label("Gentag",exact=True).select_option("week")
    page.get_by_label("Handling",exact=True).select_option("both")
    page.get_by_label("Scene",exact=True).select_option("scene.game")
    page.get_by_label("Opgavetitel").fill("Pak taske")
    page.get_by_label("Opgaveløser").select_option("person.liv")
    click("Gem og aktivér regel")
    page.get_by_text("Mandag til fredag kl. 08:00",exact=True).wait_for()
    page.get_by_text("Pak taske · Liv",exact=True).wait_for()
    click("Hjem")
    page.evaluate("restorePost()")
    print("TaskMate, XP, trofæer, demo, familie og synkronisering OK")
    page.evaluate("""() => {
      api.states={
       "light.room":{attributes:{friendly_name:"Loftslys"},state:"on"},
       "weather.house":{attributes:{friendly_name:"Hjemme",temperature:13},state:"sunny"},
       "calendar.home":{attributes:{friendly_name:"Familie"},state:"off"}};
      api.callApi=async(method,url)=>{
        if(method!=="GET" || !url.startsWith("calendars/calendar.home?")) throw Error("Kalender");
        return [{start:{dateTime:new Date().toISOString()},summary:"Familiefrokost"}];
      };
      host.addEventListener("hass-more-info",e=>window.opened=e.detail.entityId);
    }""")
    click("Tilpas forsiden")
    page.get_by_label("Vejr",exact=True).select_option("weather.house")
    page.get_by_label("Fælles kalender",exact=True).select_option("calendar.home")
    page.get_by_label("Lampe 1",exact=True).select_option("light.room")
    page.get_by_label("Størrelse på BarMate").select_option("wide")
    click("Flyt BarMate op")
    click("Gem")
    page.get_by_text("Familiefrokost",exact=True).wait_for()
    assert "BarMate" in page.locator(".tile").first.inner_text()
    assert page.locator(".wide.tile").count()==1
    assert "13 °C" in page.locator(".scene-actions").inner_text()
    click("Loftslys · Tændt")
    assert page.evaluate("opened")=="light.room"
    click("Indbakke")
    assert "Skift filter" in page.locator(".agenda").inner_text()
    click("I dag")
    click("Vægskærm")
    page.get_by_text("1 vigtigt punkt i dag",exact=True).wait_for()
    assert "Familiefrokost" not in page.locator(".wall").inner_text()
    assert page.locator(".tile").count()==0
    click("Afslut vægskærm")
    click("Tilpas forsiden")
    click("Gendan standard")
    click("Gem")
    print("Kalender, vejr, lys, størrelser og vægskærm OK")
    for width in (320, 390, 768, 1024, 1366):
        page.set_viewport_size({"width":width, "height":1024 if width==768 else 768})
        assert page.locator(".tile").count() == 8
        assert page.locator(".urgent").count() == 1
        assert "Aftensmad <test>" in page.locator("aside").inner_text()
        assert page.evaluate("host.scrollWidth <= host.clientWidth")
        page.locator(".agenda").get_by_text("Ugen",exact=True).click()
        assert page.locator(".agenda nav [aria-current]").evaluate("b=>b.matches(':focus')")
        assert "Ingen planlagte punkter" in page.locator(".agenda").inner_text()
        page.locator(".agenda").get_by_text("I dag",exact=True).click()
        page.locator(".urgent").click()
        assert page.locator("fixmate-panel").count() == 1
        page.locator("header nav button").first.click()
        for module in modules:
            page.locator(".tile").filter(has_text=module.parents[1].name).click()
            page.locator(".workspace > "+("homemate-post-panel" if module.name=="postmate" else module.name+("-card" if module.name=="menumate" else "-panel"))).wait_for(state="attached")
            if width in (320,768) and module.name in ("menumate","fixmate"):
                panel=page.locator(".workspace > *").first
                if module.name=="menumate":
                    panel.evaluate("""card=>{
                      card._ids=()=>({menu:'sensor.menu',pantry:'sensor.pantry',economy:'sensor.economy'});
                      card._hass={...api,states:Object.fromEntries(Object.values(card._ids()).map(entity_id=>
                        [entity_id,{entity_id,state:'0',attributes:{}}]))};
                      card._render();
                    }""")
                tabs=panel.locator('.tabs button[data-act="tab"]' if module.name=="menumate" else 'nav button[data-act="tab"]')
                assert tabs.count()>=2,(module.name,width)
                tabs.nth(1).press("Enter")
                assert tabs.nth(1).get_attribute("aria-pressed")=="true"
                assert tabs.nth(1).evaluate("""b=>b.matches(':focus-visible') &&
                    getComputedStyle(b).outlineStyle!=='none'"""),(module.name,width)
                assert tabs.evaluate_all("""buttons=>buttons.every(b=>b.offsetHeight>=44 &&
                  b.scrollWidth<=b.clientWidth+1 && b.getBoundingClientRect().right<=innerWidth+1)"""),(module.name,width)
                assert tabs.nth(1).evaluate(r"""b=>{
                  const s=getComputedStyle(b);
                  const lum=c=>c.match(/[\d.]+/g).slice(0,3).reduce((sum,x,i)=>{
                    const v=x/255;
                    return sum+[.2126,.7152,.0722][i]*(v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
                  },0);
                  const a=lum(s.color),z=lum(s.backgroundColor);
                  return (Math.max(a,z)+.05)/(Math.min(a,z)+.05)>=4.5;
                }"""),(module.name,width)
            if width == 390:
                page.locator(".palette").click()
                dialog = page.get_by_role("dialog",name="Udseende")
                assert dialog.get_by_text("Kun "+module.parents[1].name,exact=True).count() == 1
                dialog.locator("[data-done]").click()
            page.locator("nav button").first.click()
        page.locator("header nav button").last.click()
        assert page.evaluate("host.scrollWidth <= host.clientWidth")
        if width==320:
            assert page.locator(".list article[data-module]").count()==7
            assert page.locator(".app-list article").count()>=20
            page.get_by_label("Find en indbygget app").fill("MusicMate")
            assert page.locator(".app-list article:visible").count()==1
            page.evaluate("""()=>{
              window.beforeCopy=api.callWS;
              api.callWS=async m=>{
                if(m.key!=="homemate_app_choices_v1")return beforeCopy(m);
                if(m.type==="frontend/get_user_data")return {value:window.appCopy??null};
                if(m.type==="frontend/set_user_data"){window.appCopy=m.value;return {};}
                throw Error();
              };
            }""")
            page.get_by_text("Brug mine appvalg på en anden enhed").click()
            click("Hent mine appvalg")
            page.get_by_text("Ingen gemte appvalg til denne enhed.").wait_for()
            click("Skjul · MusicMate")
            click("Gem appvalg på min konto")
            page.get_by_text("Appvalg gemt på din konto.").wait_for()
            assert page.evaluate("appCopy.music===false && Object.values(appCopy).every(v=>typeof v==='boolean')")
            click("Vis · MusicMate")
            page.evaluate("()=>{appCopy.manage=false;appCopy.wallmate='nej';}")
            page.once("dialog", lambda dialog: dialog.dismiss())
            click("Hent mine appvalg")
            assert page.evaluate("host.appEnabled('music')")
            page.once("dialog", lambda dialog: dialog.accept())
            click("Hent mine appvalg")
            page.get_by_text("Appvalgene er hentet til denne browser.").wait_for()
            assert page.evaluate("host.appEnabled('manage') && host.appEnabled('wallmate')")
            page.evaluate("()=>{window.appCopy=[];}")
            click("Hent mine appvalg")
            page.get_by_text("Kunne ikke overføre appvalg.",exact=False).wait_for()
            assert not page.evaluate("host.appEnabled('music')")
            page.evaluate("()=>{api.callWS=beforeCopy;}")
            assert page.evaluate("JSON.parse(localStorage.getItem(host.prefKey)).apps.music===false")
            click("Hjem")
            assert not page.get_by_role("button",name="MusicMate",exact=True).count()
            click("Film og musik")
            assert not page.get_by_role("button",name="Spotify",exact=True).count()
            click("Hjem")
            click("Personlige moduler")
            click("Vis · MusicMate")
            click("Skjul · WallMate")
            click("Hjem")
            assert page.get_by_role("button",name="MusicMate",exact=True).is_visible()
            click("Udforsk")
            assert not page.get_by_role("button",name="WallMate").count()
            click("Hjem")
            click("Moduler")
            click("Vis · WallMate")
        page.once("dialog", lambda dialog: dialog.accept())
        row = page.locator("article").filter(has_text="WattMate")
        row.get_by_text("Slå fra", exact=True).click()
        row.get_by_text("Slå til", exact=True).click()
        page.locator("nav button").first.click()
        assert page.locator(".tile").count() == 8
        assert page.locator(".urgent").count() == 1
        assert "Aftensmad <test>" in page.locator("aside").inner_text()
        print(width, "OK")
    page.set_viewport_size({"width":360,"height":810})
    page.evaluate("""() => {
      const orig=api.callWS;
      window.books={};window.permitted=[];
      api.entities={};
      api.callWS=async m=>{
        if(m.type==="homemate/calendar_permissions"){
          if(m.allowed) permitted=m.allowed;
          return {options:["calendar.home"],allowed:permitted};
        }
        if(m.type==="homemate/create_appointment"){window.written=m;return true;}
        if(m.type==="frontend/get_user_data")return {value:books[m.key] || null};
        if(m.type==="frontend/set_user_data"){books[m.key]=m.value;return null;}
        return orig(m);
      };
      api.callApi=async(method,url,data)=>{
        if(method==="POST" && data.handler==="remote_calendar")return {type:"form",step_id:"user",flow_id:"abc"};
        if(method==="POST" && url.endsWith("/abc") && data.url==="https://example.invalid/team.ics" && data.verify_ssl){
          api.states["calendar.team"]={attributes:{friendly_name:"Firma"},state:"off"};
          api.entities["calendar.team"]={config_entry_id:"team"};
          return {type:"create_entry",result:{entry_id:"team"}};
        }
        if(method==="GET")return [{start:{dateTime:new Date().toISOString()},summary:url.includes("team")?"Fortrolig samtale":"Nattevagt"}];
        throw Error();
      };
    }""")
    click("Kom i gang")
    assert page.evaluate("""async()=>{
      const {schedule}=await import('/homemate/calendar.js');
      const id="calendar.privat",stamp={day:"2031-01-01"};
      const host={h:{connection:{},user:{id:"a"},config:{time_zone:"Europe/Copenhagen"},
        states:{[id]:{state:"on",attributes:{}}}},prefs:{sources:{[id]:{visible:true}}}};
      const event={start:{dateTime:"2031-01-01T10:00:00Z"},end:{dateTime:"2031-01-01T11:00:00Z"},summary:"Privat"};
      host.h.callApi=async()=>[event];
      if((await schedule(host,stamp)).rows.length!==1)return false;
      delete host.h.states[id];
      if((await schedule(host,stamp)).rows.length)return false;
      host.h.states[id]={state:"on",attributes:{}};
      let finish;
      host.h.callApi=()=>new Promise(resolve=>{finish=resolve;});
      const pending=schedule(host,stamp);
      host.h.user={id:"b"};
      finish([event]);
      return (await pending).rows.length===0;
    }""")
    assert page.evaluate("""async()=>{
      const {nextCalendarHint,hints}=await import('/homemate/guide.js');
      const nextClash=(rows,stamp)=>nextCalendarHint(rows,stamp,{clash:true});
      const day="2030-12-31",tomorrow="2031-01-01",stamp={day,time:"10:00"};
      const event=(start,end,date=day)=>({day:date,app:"calendar",hidden:true,
        text:"Privat aftale",interval:[start,end]});
      const week=[event(600,680,tomorrow),event(540,600),event(550,610),
        event(610,700),event(570,630,tomorrow),{app:"calendar",day,allDay:true}];
      const clash=nextClash(week,stamp);
      const short=[event(610,690),event(620,640),event(710,760)];
      const gap=(rows,at=stamp)=>nextCalendarHint(rows,at,{gap:true});
      if(gap(short)?.gap!==20||gap(short,{day,time:"11:50"})!==null||
        gap([event(570,600),event(630,700)])?.gap!==30||
        gap([event(570,600),event(631,700)])!==null||
        gap([event(630,680),event(680,720)])?.gap!==0||
        gap([event(1400,1440),event(10,30,tomorrow)])!==null||
        nextCalendarHint(short,stamp,{})!==null)return false;
      if(nextClash(week.slice(1),stamp)!==null ||
        nextClash(week,{day,time:"09:59"}).stop!==600)return false;
      const box=document.createElement("div");
      const host={prefs:{tips:{}},data:{},show(view){this.view=view;},
        action(parent,text,fn){
          const button=document.createElement("button");
          button.textContent=text;button.onclick=fn;parent.append(button);return button;
        }};
      hints(host,box,{today:[],week},stamp,null);
      if(box.textContent.includes("overlapper"))return false;
      box.replaceChildren();host.prefs.tips.gap=true;
      hints(host,box,{today:[],week:short},stamp,gap(short));
      box.querySelector(".group button").click();
      if(!box.textContent.includes("20 minutter mellem aftaler")||box.textContent.includes("Privat aftale")||
        host.view!=="days"||host.selectedDay!==day)return false;
      box.replaceChildren();
      host.prefs={tips:{meal:true},busy:{days:{[tomorrow]:"busy"}}};
      host.appEnabled=id=>id==="kitchen";
      host.show=(view,draft)=>{host.view=view;host.draft=draft;};
      hints(host,box,{today:[],week:[]},stamp,null);
      box.querySelector(".group button").click();
      if(host.view!=="kitchen"||host.draft.day!==tomorrow)return false;
      box.replaceChildren();host.prefs.tips.clash=true;
      hints(host,box,{today:[],week},stamp,clash);
      const suggestion=box.querySelector(".group button");
      suggestion.click();
      return suggestion.textContent.includes("i morgen kl. 10:00–10:30") &&
        !box.textContent.includes("Privat aftale") && host.view==="days" && host.selectedDay===tomorrow;
    }""")
    assert page.get_by_role("progressbar",name="Trin i opsætningen").is_visible()
    page.get_by_text("Alle trin",exact=True).click()
    page.get_by_role("button",name="3. Kalendere",exact=True).press("Enter")
    assert page.locator("main h1:focus").inner_text()=="Kalendere"
    page.get_by_text("Alle trin · 2 sprunget over",exact=True).click()
    click("1. Velkommen · Sprunget over")
    click("Spring over")
    click("Gem og luk")
    click("Fortsæt guiden")
    assert page.locator("main h1").inner_text()=="Vælg moduler"
    click("Næste")
    assert page.evaluate("""async()=>{
      const {assess}=await import('/homemate/calendar.js');
      const day="2030-05-01";
      const events=[[480,600],[540,660]].map(interval=>({day,watch:true,interval,text:"Vagt"}));
      const busy=rule=>assess({busy:rule},day,events).busy;
      return !busy({hours:4}) && busy({hours:3}) && busy({count:2}) &&
        !busy({count:2,days:{[day]:"calm"}}) && busy({words:"møde, VAGT"}) &&
        !assess({busy:{count:1}},day,[{day,watch:false,text:"Skjult"}]).busy;
    }""")
    page.get_by_text("Åbn arbejdskalender i en browser",exact=True).click()
    page.get_by_label("Kalenderens webadresse",exact=True).fill("https://portal.invalid/calendar")
    click("Gem genvej")
    page.get_by_text("Indsæt ICS-link fra arbejde",exact=True).click()
    page.get_by_label("ICS-link",exact=True).fill("webcal://example.invalid/team.ics")
    click("Tilføj skrivebeskyttet kalender")
    page.get_by_text("🏢 Arbejde",exact=True).click()
    assert page.get_by_text("Kun visning",exact=True).is_visible()
    assert not page.evaluate("JSON.stringify(localStorage).includes('example.invalid')")
    page.get_by_text("📅 Familie",exact=True).click()
    family=page.locator("details").filter(has_text="calendar.home")
    family.get_by_label("Mit navn").fill("Min private")
    family.get_by_label("Ikon").select_option("🏠")
    family.get_by_label("Vis i samlet kalender").check()
    family.get_by_label("Tillad nye aftaler").check()
    assert page.evaluate("permitted")==["calendar.home"]
    click("Næste")
    page.get_by_label("Ord i titlen").fill("nattevagt")
    click("Gem og fortsæt")
    click("Gem og luk")
    assert page.get_by_role("link",name="Åbn arbejdskalender",exact=True).get_attribute("href")=="https://portal.invalid/calendar"
    click("Travle dage")
    page.get_by_text("Travl · Matcher “nattevagt”",exact=True).wait_for()
    assert "Fortrolig samtale" not in page.locator("main").inner_text()
    assert "🏠 Min private" in page.locator("main").inner_text()
    click("Rolig")
    assert "Rolig · Valgt af dig" in page.locator("main").inner_text()
    selected=page.locator('.busy-days [aria-current="date"]')
    assert "Rolig" in selected.inner_text()
    assert page.get_by_role("button",name="Rolig",exact=True).evaluate("b=>b.matches(':focus')")
    click("Automatisk")
    assert "Travl" in selected.inner_text()
    page.get_by_label("Mindst antal aftaler").fill("4")
    page.locator(".busy-days button").nth(1).click()
    assert page.get_by_label("Mindst antal aftaler").input_value()=="4"
    assert page.locator(".busy-days button").nth(1).get_attribute("aria-current")=="date"
    page.get_by_label("Dato",exact=True).fill("")
    assert page.get_by_text("Vælg en dato.",exact=True).is_visible()
    assert not selected.count()
    page.locator(".busy-days button").first.click()
    click("Hjem")
    click("Kalendere")
    click("Ny aftale")
    page.get_by_label("Opret i",exact=True).select_option("calendar.home")
    assert page.locator("form select option").count()==2
    page.get_by_label("Titel",exact=True).fill("Fodbold")
    page.get_by_label("Start",exact=True).fill("2030-04-04T10:00")
    page.get_by_label("Slut",exact=True).fill("2030-04-04T11:00")
    page.once("dialog",lambda dialog:dialog.accept())
    click("Opret aftale")
    assert page.evaluate("written.calendar")=="calendar.home"
    click("Hjem")
    click("Personlige moduler")
    for app in ("PetMate","CarMate","BudgetMate"):
        page.get_by_label(app+" ·").check()
    click("Til forsiden")
    for app,title,field in [("PetMate","Giv foder","Dyr og opgave"),("CarMate","Syn","Bil og opgave"),("BudgetMate","Elregning","Navn")]:
        page.locator(".tile").filter(has_text=app).click()
        click("Tilføj post" if app=="BudgetMate" else "Tilføj opgave")
        page.get_by_label(field,exact=True).fill(title)
        page.get_by_label("Beløb i").fill("100")
        click("Gem")
        page.get_by_text("Gemt",exact=True).wait_for()
        assert title in page.locator("main").inner_text()
        if app=="BudgetMate":
            page.get_by_text("Fælles husholdningsbudget · MenuMate").click()
            page.get_by_label("Månedsramme i kr.").fill("4000")
            page.get_by_label("Faste udgifter i kr.").fill("1000")
            click("Gem fælles budget")
            page.get_by_text("Fælles budget gemt.",exact=True).wait_for()
            assert "2.965,00" in page.locator("main").inner_text()
            assert page.evaluate("cap.fixed===100000 && cap.limit===400000")
        click("Hjem")
    page.get_by_text("Giv foder",exact=True).wait_for()
    assert page.evaluate("host.scrollWidth<=host.clientWidth")
    click("Søg og Buster")
    click("Åbn PetMate")
    click("Tilføj opgave")
    page.get_by_label("Dyr og opgave").fill("Gåtur")
    page.get_by_label("Rigtigt kæledyr (valgfrit)").fill("Fido")
    page.get_by_label("Gentag efter udførelse").select_option("1")
    click("Gem")
    click("Hjem")
    page.locator(".milo").filter(has_text="Fido · Gåtur").click()
    click("Kæl for Buster")
    assert not page.evaluate("books.homemate_petmate[1].completed")
    click("Åbn PetMate")
    page.once("dialog",lambda d:d.accept())
    page.locator(".group").filter(has_text="Fido").get_by_text("Markér udført").click()
    assert page.evaluate("books.homemate_petmate[1].date>books.homemate_petmate[1].completed")
    click("Søg og Buster")
    page.get_by_text("Buster jubler!",exact=False).wait_for()
    click("Hjem")
    page.locator("[data-event]").click()
    click("Vis familiens resultater")
    page.get_by_text("2 opgaver · 75 XP",exact=True).wait_for()
    click("Hjem")
    print("Guide, abonnement, rettigheder, regler og tre moduler OK")
    page.locator(".palette").click()
    dialog = page.get_by_role("dialog",name="Udseende")
    dialog.locator('[data-k="tone"][data-v="dark"]').click()
    dialog.locator('[data-k="style"][data-v="soft"]').click()
    dialog.locator('[data-all="1"]').click()
    dialog.locator('[data-k="color"][data-v="#b3325f"]').click()
    page.wait_for_function("window.savedLook?.all?.color === '#b3325f'")
    assert page.evaluate("savedLook.homemate.tone==='dark' && host.dataset.look==='soft'")
    assert page.evaluate("host.shadowRoot.querySelector('.tile').style.getPropertyValue('--tone')==='#b3325f'")
    dialog.locator("[data-done]").click()
    page.evaluate("host.hass={...api,user:{id:'2',is_admin:false}}")
    page.get_by_role("button",name="Søg og Milo",exact=True).wait_for()
    assert page.locator("header nav button").all_text_contents() == ["Hjem", "Fælles", "Søg og Milo"]
    page.evaluate("""async () => {
      const original=host.h.callWS;
      host.h.callWS=async m => m.type==="mates/hub" ? {access:"count",count:3} : original(m);
      await host.refresh();
    }""")
    assert "Vigtige punkter i dag: 3" in page.locator(".overview").inner_text()
    assert "Skift filter" not in page.locator(".overview").inner_text()
    assert not errors, errors[:2]
    standalone = browser.new_page()
    standalone.set_default_timeout(4000)
    standalone.on("pageerror", lambda exc: errors.append(str(exc)))
    requests = []
    standalone.on("request", lambda r: requests.append(r.url))
    standalone.set_content((root/"dist/HomeMate-demo.html").read_text())
    standalone.set_viewport_size({"width":320,"height":800})
    for label in ("Familiens dag","Flyt indkøb til 17:15","Simulér et opslag fra Liv","Markér læst","Flyt til Køkken","Fast indkøbsopgave · Fra"):
        standalone.get_by_text(label,exact=True).click()
    demo_text=standalone.locator(".scene").inner_text()
    assert "plads til begge" in demo_text and "Læst · Nyt indlæg" in demo_text
    assert "MusicMate · Køkken" in demo_text and "TaskMate · Tjek" in demo_text
    assert standalone.evaluate("app.scrollWidth<=app.clientWidth")
    standalone.get_by_text("Nulstil",exact=True).click()
    standalone.get_by_text("Prøv 0.9",exact=True).click()
    for name in ("Badetøj","Tandbørste","Milos bold"):
        standalone.get_by_text("Pak "+name,exact=True).click()
    standalone.get_by_text("Godkend 10 XP til 1 kr.",exact=True).click()
    assert "20 XP · 1 kr." in standalone.locator(".scene").inner_text()
    standalone.get_by_text("Nulstil",exact=True).click()
    for width in (320,390,768,1024,1366):
        standalone.set_viewport_size({"width":width,"height":800})
        assert "🔧" in standalone.locator(".urgent").inner_text()
        standalone.locator(".tile").filter(has_text="RoomMate").click()
        standalone.get_by_text("Sluk alt lys",exact=True).click()
        assert standalone.locator('.floor [aria-pressed=true]').count() == 0
        standalone.get_by_text("Afslut demo",exact=True).click()
        standalone.get_by_text("Start demo",exact=True).click()
        assert standalone.locator(".tile").count()==10
        assert standalone.evaluate("app.scrollWidth<=app.clientWidth")
        if width==390:
            with tempfile.TemporaryDirectory() as folder:
                standalone.screenshot(path=Path(folder) / "hm3demo.png")
    assert not errors, errors[:2]
    assert not any(url.startswith("http") for url in requests)
    print("Selvstændig demo OK")
    browser.close()
