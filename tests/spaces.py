"""Exercise the actual ES modules in an isolated Chromium page."""
from pathlib import Path
from statistics import median
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / "custom_components/homemate/frontend"


def respond(route):
    path = route.request.url.removeprefix("http://test.local/")
    if not path:
        return route.fulfill(content_type="text/html", body='<meta charset=utf-8><style>body{margin:0;font:16px system-ui;--primary-background-color:#eff4f5;--primary-text-color:#173c3b}</style>')
    file = (root / path).resolve()
    if file.is_relative_to(root) and file.is_file():
        return route.fulfill(path=file)
    return route.abort()


with sync_playwright() as runtime:
    browser = runtime.chromium.launch()
    page = browser.new_page(viewport={"width": 320, "height": 720})
    page.set_default_timeout(3000)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.route("**/*", respond)
    page.goto("http://test.local/")
    page.evaluate("""async()=>{
      await import('/panel.js');
      const {spaces}=await import('/spaces.js');
      window.spaces=spaces;
      const host=document.createElement("homemate-panel");
      document.body.append(host);
      host.prefs={};host.prefKey="test";host.data={};host.rights=['tasks','xp','family'];
      host.h={connection:{subscribeMessage:async()=>()=>{}},config:{time_zone:"Europe/Copenhagen"},user:{id:"a"},states:{
        'light.test':{entity_id:'light.test',state:'off',attributes:{friendly_name:'Lampe'}}
      },callService:async(...args)=>window.called=args,
      callWS:async m=>({member:true,kitchen:[{type:'dish',name:'Pasta',items:['Pasta'],votes:0,id:'p',minutes:20,price:45,portions:3},{type:'leftover',name:'Pasta',day:'2090-02-01'}],lists:[
        {type:'travel',day:'2027-02-14',name:'Rom',items:['Pas'],packed:{}},
        {type:'birthday',day:'2000-02-29',name:'Bo'},
        {type:'memory',day:'2026-07-14',name:'Tur',story:'<img src=x>'}
      ],pending:[],ledger:[],accounts:[],wishes:[],rows:[],personal:[],visits:[],medals:[],points:10,xp:20})};
      window.openView=key=>host.show(key);
    }""")

    def click(text):
        page.get_by_role("button", name=text, exact=True).click()

    def view(key):
        page.evaluate("key=>openView(key)", key)

    view("smart")
    menu=page.get_by_role("navigation",name="Hovedmenu")
    menu.get_by_role("button",name="Hjem",exact=True).press("Enter")
    assert menu.locator('[aria-current="page"]').inner_text()=="Hjem"
    assert page.locator("main h1:focus,main:focus").count()==1
    view("smart")
    click("Tænd")
    assert page.evaluate("called[1]") == "turn_on"
    view("room")
    click("Find bolden")
    click("Gæt tallet")
    view("wallmate")
    page.get_by_label("Vis øverst",exact=True).select_option("tasks")
    page.get_by_label("Madplan · antal linjer").select_option("2")
    click("Flyt op · Madplan")
    click("Gem skærmlayout")
    page.get_by_label("Skærmlayout",exact=True).select_option("2")
    assert page.get_by_label("Vis øverst",exact=True).input_value()=="calendar"
    page.get_by_label("Skærmlayout",exact=True).select_option("1")
    assert page.get_by_label("Vis øverst",exact=True).input_value()=="tasks"
    assert page.get_by_label("Madplan · antal linjer").input_value()=="2"
    assert page.evaluate("document.querySelector('homemate-panel').scrollWidth<=innerWidth")
    page.get_by_label("Diskret visning",exact=False).check()
    page.get_by_label("Vis opgaver og madplan").check()
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel"),ws=host.h.callWS;
      window.wallCalls=[];
      const interval=window.setInterval;
      window.setInterval=(callback,ms,...args)=>{
        if(ms===30000)window.wallTick=callback;
        return interval(callback,ms,...args);
      };
      window.restoreInterval=()=>window.setInterval=interval;
      host.h.callWS=m=>{
        wallCalls.push(m.view||m.type);
        if(m.view==="wall_count")return Promise.resolve({meals:4,tasks:0,member:true});
        return m.type==="mates/hub"?Promise.resolve({today:[{app:"postmate",text:"Kun privat"}]}):ws(m);
      };
    }""")
    page.get_by_label("PIN til afslutning", exact=False).fill("1234")
    click("Start WallMate")
    page.get_by_text("1 punkt",exact=True).wait_for()
    assert "Kun privat" not in page.locator("dialog").inner_text()
    assert page.locator("dialog h3").first.inner_text()=="Opgaver"
    page.get_by_text("4 punkter",exact=True).wait_for()
    assert page.evaluate("wallCalls")==["mates/hub","wall_count"]
    page.evaluate("window.dispatchEvent(new Event('offline'))")
    assert not page.locator("dialog h3").count()
    page.evaluate("window.dispatchEvent(new Event('online'))")
    page.get_by_text("4 punkter",exact=True).wait_for()
    assert page.evaluate("""async()=>{
      const count=()=>document.querySelector("homemate-panel").shadowRoot.querySelectorAll("dialog *").length;
      const before=count(), start=performance.now();
      for(let i=0;i<120;i++)await wallTick();
      window.wallTime=performance.now()-start;
      restoreInterval();
      return count()===before && wallCalls.length===244;
    }""")
    print("WallMate · 120 simulerede opdateringer, uændret DOM-størrelse,",round(page.evaluate("wallTime"),1),"ms")
    page.keyboard.press("Escape")
    assert page.locator("dialog").is_visible()
    page.get_by_label("PIN", exact=True).fill("2222")
    click("Afslut WallMate")
    assert page.locator("dialog").is_visible()
    page.get_by_label("PIN", exact=True).fill("1234")
    click("Afslut WallMate")
    assert not page.locator("dialog").count()
    page.evaluate("window.dispatchEvent(new Event('online'))")
    assert page.evaluate("wallCalls.length")==244
    view("wallmate")
    assert not page.get_by_label("Vis opgaver og madplan").is_checked()
    assert page.get_by_label("PIN til afslutning",exact=False).input_value()==""
    assert page.get_by_label("Vis øverst",exact=True).input_value()=="tasks"
    page.get_by_text("Flere felter på denne skærm",exact=True).click()
    for title in ("Tændte lys","Ulæste beskeder","Fødselsdage de næste syv dage","Skift mellem felterne hvert halve minut"):
        page.get_by_label(title,exact=True).check()
    page.evaluate("""()=>{
      const h=document.querySelector("homemate-panel"),ws=h.h.callWS,interval=window.setInterval;
      window.setInterval=(callback,ms,...args)=>{
        if(ms===30000)window.wallTick=callback;
        return interval(callback,ms,...args);
      };
      const events=new EventTarget();
      h.h.connection.addEventListener=events.addEventListener.bind(events);
      h.h.connection.removeEventListener=events.removeEventListener.bind(events);
      window.wallEvent=name=>events.dispatchEvent(new Event(name));
      window.endWall=()=>{h.h.callWS=ws;window.setInterval=interval;};
      h.h.callWS=async m=>{
        if(m.view==="family_week"&&JSON.stringify(m.payload)==='{"birthday":true}')
          return {week:[{source:"birthday",count:3,text:"Privat navn"}]};
        if(m.type==="homemate/inbox"&&m.action==="count")return {count:9};
        throw Error("Uventet opslag");
      };
    }""")
    page.get_by_label("PIN til afslutning",exact=False).fill("4321")
    click("Start WallMate")
    dialog=page.locator("dialog.wallmate")
    assert "Fødselsdage" in dialog.inner_text() and "Privat navn" not in dialog.inner_text()
    assert dialog.locator("h3").count()==1
    page.evaluate("wallTick()")
    assert "Ulæste beskeder" in dialog.inner_text() and "9" in dialog.locator("strong").last.inner_text()
    page.evaluate("wallEvent('disconnected')")
    assert not dialog.locator("h3").count()
    page.evaluate("wallEvent('ready')")
    assert "Tændte lys" in dialog.inner_text()
    assert page.evaluate("""async()=>{
      const size=()=>document.querySelector("homemate-panel").shadowRoot.querySelectorAll("dialog *").length;
      const before=size();
      for(let i=0;i<2880;i++)await wallTick();
      return before===size();
    }""")
    print("WallMate · 2880 simulerede skift med tre felter og stabilt antal DOM-elementer")
    page.get_by_label("PIN",exact=True).fill("4321")
    click("Afslut WallMate")
    page.evaluate("endWall()")
    for key in page.evaluate("Object.keys(spaces)"):
        view(key)
        assert page.locator("main h1").inner_text()
        assert not page.locator("[role=status]").inner_text(), key
        assert page.evaluate("document.querySelector('homemate-panel').scrollWidth<=innerWidth"), key
    view("memory")
    assert page.get_by_text("<img src=x>").is_visible()
    view("discover")
    page.get_by_role("button", name="MoneyMate").click()
    assert page.locator("main h1").inner_text() == "MoneyMate"
    page.evaluate("""async()=>{
      const host=document.querySelector("homemate-panel"),ws=host.h.callWS;
      host.data={postmate:{loaded:true},menumate:{loaded:true},wattmate:{loaded:true,planning:true,price_entity:"sensor.el"}};
      host.rights.push("automation","budget");
      host.h.states["sensor.el"]={entity_id:"sensor.el",state:"3",attributes:{unit_of_measurement:"kr./kWh"}};
      host.h.states["person.test"]={entity_id:"person.test",state:"home",attributes:{}};
      host.h.callWS=async m=>{
        if(m.type==="homemate/energy_appliances"){
          window.applianceReads=(window.applianceReads||0)+1;
          return [{id:"washer",name:"Vask <test>"}];
        }
        if(m.type==="homemate/energy_charge"){
          window.charge=m;
          const runs=[{start:"2030-01-01T11:00Z",end:"2030-01-01T11:30Z",cost:2}];
          return {cost:2,earliest:5,kw:3.6,runs,comparison:[{...runs[0],cost:5}],missing:2};
        }
        if(m.type==="homemate/energy_plan"){
          window.jobs=m.jobs;
          const runs=(t,cost)=>[1,0].map((index,i)=>({index,cost,minutes:90,kwh:index?1.25:1,
            start:new Date(t+i*5400000),end:new Date(t+(i+1)*5400000)}));
          return {cost:2,earliest:4,runs:runs(1900000000000,1),comparison:runs(1899996400000,2)};
        }
        if(m.type==="mates/do"&&m.action==="energy_window"){
          window.estimate=m.data;
          const start="2030-01-01T11:00Z";
          return {start,end:new Date(Date.parse(start)+m.data.minutes*60000).toISOString(),cost:1.5,now:3};
        }
        if(m.type==="homemate/rules"){if(m.rule)window.rule=m.rule;return [];}
        return ws(m);
      };
      const {briefing}=await import("/lounge.js");
      const node=document.createElement("div");
      host.prefs={tips:{day:true},calendar:"calendar.test"};
      const event=(text,start)=>({app:"calendar",entity:"calendar.test",day:"2030-01-01",interval:[start,start+30],text});
      briefing(host,node,{today:[{app:"postmate",level:"now",text:"Haster"}],
        week:[event("Slut",300),event("Senere",840),event("Næste",640)]},{day:"2030-01-01",time:"10:00"});
      window.brief=node.textContent;
      const {dashboard}=await import("/dashboard.js");
      const box=document.createElement("div");
      dashboard(host,box,{today:[],week:[event("Slut",300),event("Nu",590),event("Næste",640)]},
        {day:"2030-01-01",time:"10:00"});
      window.dayText=box.textContent;
      box.querySelectorAll("nav button")[1].click();
      window.weekText=box.textContent;
      host.period="today";
      document.body.append(box);
      dashboard(host,box,{today:[],week:Array.from({length:6},(_,i)=>event("Punkt "+i,640+i*30))},
        {day:"2030-01-01",time:"10:00"});
      box.querySelector(".more").click();
      window.moreFocus=box.querySelectorAll(".event")[4]===document.activeElement;
      box.querySelector(".more").click();
      window.lessFocus=box.querySelector(".more")===document.activeElement;
      box.remove();
      host.period="today";
      host.prefs={};
    }""")
    assert "Haster" in page.evaluate("brief") and "Næste" in page.evaluate("brief") and "Slut" not in page.evaluate("brief")
    assert page.evaluate("dayText.includes('Min dag') && dayText.includes('I gang') && !dayText.includes('Slut') && weekText.includes('Slut')")
    assert page.evaluate("moreFocus && lessFocus")
    assert page.evaluate("""async()=>{
      const host=document.querySelector("homemate-panel");
      const {automationPage}=await import("/automation.js");
      const main=document.createElement("main");
      let scans=0;
      const states=new Proxy(host.h.states,{ownKeys(s){scans++;return Reflect.ownKeys(s);}});
      automationPage({h:{states,callWS:async()=>[]},action:host.action.bind(host)},main);
      return scans===0 && !main.querySelector("option");
    }""")
    view("automation")
    assert not page.locator("main form").count()
    page.get_by_text("Ny regel",exact=True).click()
    templates=page.get_by_label("Opgaveskabelon")
    templates.select_option("week")
    click("Brug som kladde")
    assert page.get_by_label("Gentag",exact=True).input_value()=="sun"
    assert page.get_by_label("Klokkeslæt i Home Assistant").input_value()=="17:00"
    preview=page.locator("form section").filter(has_text="Det sker, når reglen er aktiv")
    assert "Hver søndag kl. 17:00" in preview.inner_text()
    assert "Gennemgå ugens aftaler" in preview.inner_text()
    page.get_by_label("Klokkeslæt i Home Assistant").fill("18:15")
    assert "Hver søndag kl. 18:15" in preview.inner_text()
    page.get_by_label("Klokkeslæt i Home Assistant").fill("17:00")
    page.get_by_label("Reglens navn").fill("Min egen uge")
    templates.select_option("school")
    page.once("dialog",lambda d:d.dismiss())
    click("Brug som kladde")
    click("Opdater regler")
    assert page.get_by_label("Reglens navn").input_value()=="Min egen uge"
    page.once("dialog",lambda d:d.accept())
    click("Brug som kladde")
    assert page.get_by_label("Gentag",exact=True).input_value()=="week"
    assert page.get_by_label("Handling",exact=True).input_value()=="task"
    assert page.evaluate("document.querySelector('homemate-panel').scrollWidth<=innerWidth")
    templates.select_option("laundry")
    page.once("dialog",lambda d:d.accept())
    click("Brug som kladde")
    assert page.get_by_label("Når enhed",exact=True).input_value()==""
    assert not page.locator("main form").evaluate("f=>f.checkValidity()")
    assert page.evaluate("window.rule===undefined")
    page.evaluate("document.querySelector('homemate-panel').prefs.apps={taskmate:false}")
    view("automation")
    page.get_by_text("Ny regel",exact=True).click()
    page.get_by_label("Reglens navn").wait_for()
    assert not templates.count()
    page.evaluate("document.querySelector('homemate-panel').prefs.apps={}")
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      window.oldStates=host.h.states;
      host.h.states={...oldStates,...Object.fromEntries(Array.from({length:10000},(_,i)=>
        ["sensor.test_"+i,{state:"1",attributes:{friendly_name:"Elmåler "+i}}]))};
      host.show("automation",{source:"sensor.test_9876",unit:"kr."});
    }""")
    source=page.get_by_label("Når enhed",exact=True)
    search=page.get_by_label("Søg efter udløsende enhed")
    assert source.input_value()=="sensor.test_9876"
    assert source.locator("option").count()<=102
    search.fill("ELMÅLER 8123")
    search.press("Enter")
    assert source.input_value()=="sensor.test_9876" and source.locator("option").count()==3
    source.select_option("sensor.test_8123")
    search.fill("findes ikke")
    assert source.input_value()=="sensor.test_8123"
    assert "Valgt · sensor.test_8123" in page.get_by_text("Ingen fund.",exact=False).inner_text()
    page.get_by_label("Søg efter enhed til betingelse").fill("sensor.test_8421")
    page.get_by_label("Kun hvis",exact=True).select_option("sensor.test_8421")
    assert page.get_by_label("Skal være i tilstanden").is_visible()
    assert page.evaluate("window.rule===undefined && document.querySelector('homemate-panel').scrollWidth<=innerWidth")
    templates.select_option("school")
    page.once("dialog",lambda d:d.accept())
    click("Brug som kladde")
    assert not search.is_visible() and not page.get_by_label("Kun hvis",exact=True).input_value()
    page.evaluate("document.querySelector('homemate-panel').h.states=oldStates")
    view("energy")
    click("Find billigste tidspunkt")
    page.get_by_text("Spar ca. 1,50 kr.",exact=False).wait_for()
    assert page.evaluate("estimate")=={"kwh":1,"minutes":90,"within":1440}
    page.get_by_label("Antal ens kørsler").fill("2")
    click("Find billigste tidspunkt")
    assert page.evaluate("estimate")=={"kwh":2,"minutes":180,"within":1440}
    first, second = page.locator("p[role=status] span").filter(has_text="Kørsel").all_text_contents()
    assert first.split(" – ")[1] == second.split(" · ")[1].split(" – ")[0]
    page.get_by_label("Skal være færdig inden for antal timer").fill("2")
    click("Find billigste tidspunkt")
    assert page.get_by_text("Fristen er kortere end varigheden.").is_visible()
    assert not page.get_by_text("Kørsel 1 ·").count()
    page.get_by_text("Fleksibel opladning · elbil eller batteri",exact=True).click()
    page.get_by_label("Hold pause fra").select_option("22")
    page.get_by_label("Genoptag fra").select_option("6")
    click("Sammenlign opladning")
    page.get_by_text("Spar ca. 3,00 kr. i forhold",exact=False).wait_for()
    assert page.evaluate("charge.quiet===22 && charge.resume===6 && charge.within===720 && charge.kw===3.6")
    page.get_by_label("Behov ved stikket i kWh").fill("5")
    assert not page.get_by_text("Fleksibel pris",exact=False).count()
    assert page.evaluate("!window.applianceReads")
    page.get_by_text("Planlæg flere apparater",exact=True).click()
    page.get_by_label("Apparat fra WattMate").first.wait_for()
    assert page.evaluate("applianceReads")==1
    page.get_by_label("Antal apparater").select_option("4")
    assert page.locator("fieldset").count() >= 4
    page.get_by_label("Antal apparater").select_option("2")
    page.get_by_label("Forbrug undervejs").last.select_option("early")
    page.get_by_label("Færdig inden for timer").last.fill("3")
    page.get_by_label("Navn",exact=True).first.fill("<img> Test")
    click("Beregn fælles plan")
    page.get_by_text("Besparelse ca. 2,00 kr.",exact=False).wait_for()
    assert page.evaluate("jobs.length===2 && jobs[1].within===180 && jobs[1].profile==='early' && !jobs[0].name")
    assert page.get_by_text("<img> Test · 1,00 kr.").is_visible()
    for width in (768, 320):
        page.set_viewport_size({"width":width,"height":720})
        detail = page.locator("details").filter(has_text="Planlæg flere apparater").first
        assert detail.evaluate("d=>d.scrollWidth<=d.clientWidth && document.body.scrollWidth<=innerWidth")
        assert detail.evaluate("d=>d.querySelectorAll('fieldset')[0].offsetTop===d.querySelectorAll('fieldset')[1].offsetTop") == (width == 768)
    page.get_by_label("Færdig inden for timer").last.fill("1")
    click("Beregn fælles plan")
    assert page.get_by_text("Et apparat tager længere tid end fristen tillader.").is_visible()
    page.get_by_label("Færdig inden for timer").last.fill("3")
    page.get_by_label("Tidligst om timer").last.fill("2")
    click("Beregn fælles plan")
    assert page.get_by_text("Der er for kort tid mellem tidligste start og fristen.").is_visible()
    saved=page.get_by_label("Apparat fra WattMate")
    saved.last.select_option("washer")
    saved.first.select_option("washer")
    click("Beregn fælles plan")
    assert page.get_by_text("Vælg hvert WattMate-apparat højst én gang.").is_visible()
    saved.first.select_option("")
    click("Beregn fælles plan")
    page.get_by_text("Vask <test> · 1,00 kr.").wait_for()
    assert page.evaluate("jobs[1]")=={"machine":"washer","within":180,"after":120}
    assert page.get_by_text("90 min. · 1,25 kWh",exact=True).first.is_visible()
    page.get_by_text("Se planen, der bliver først færdig",exact=True).click()
    assert page.get_by_text("Vask <test> · 2,00 kr.").is_visible()
    assert page.get_by_label("Navn",exact=True).first.input_value()=="<img> Test"
    click("Lav en opgave ved lav elpris")
    page.get_by_label("Tilstand eller grænse").fill("1,25")
    page.get_by_label("Opgaveløser").select_option("person.test")
    click("Gem og aktivér regel")
    assert page.evaluate("rule.source==='sensor.el' && rule.value==='1.25' && rule.op==='below' && !rule.scene")
    page.get_by_text("Ny regel",exact=True).click()
    assert not page.get_by_text("Angiv en grænse i ",exact=False).count()
    assert page.get_by_label("Tilstand eller grænse").input_value()==""
    view("days")
    date=page.get_by_label("Dato",exact=True).input_value()
    assert page.locator(".busy-days button").count()==7
    for width in (320,390,768,1366):
        page.set_viewport_size({"width":width,"height":740})
        assert page.locator(".busy-days").evaluate("n=>n.scrollWidth<=n.clientWidth")
        assert page.locator(".day-actions button").evaluate_all("""buttons=>buttons.length===4&&buttons.every(b=>{
          const range=document.createRange();range.selectNodeContents(b);
          return range.getClientRects().length===1 && b.offsetHeight>=44 && b.scrollWidth<=b.clientWidth;
        })"""),width
    page.set_viewport_size({"width":320,"height":720})
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel"),ws=host.h.callWS;
      window.rideCalls=[];
      let trip;
      host.h.callWS=async m=>{
        if(m.view!=="rides")return ws(m);
        const p=m.payload;
        rideCalls.push(p);
        if(p.action==="offer")trip={...p,id:"ride",revision:1,cancel:true};
        if(p.action==="accept")trip={...trip,mine:true,driver:"Bo",revision:2};
        if(p.action==="release")trip={...trip,mine:false,driver:null,revision:3};
        return {day:p.day,offer:true,rides:trip?[trip]:[]};
      };
      window.finishRide=()=>{host.h.callWS=ws;};
    }""")
    assert page.evaluate("rideCalls.length")==0
    page.get_by_text("Aflevering og afhentning",exact=True).click()
    page.get_by_label("Tidspunkt for tur").fill("15:30")
    page.get_by_label("Hvem og hvor").fill("Bo <test>")
    click("Del tur med familien")
    assert "Afhentning kl. 15:30 · Bo <test>" in page.locator("main").inner_text()
    click("Jeg tager turen")
    page.get_by_text("Du har taget turen",exact=True).wait_for()
    click("Giv turen fri")
    page.get_by_text("Mangler en ansvarlig",exact=True).wait_for()
    assert page.evaluate("rideCalls.map(p=>p.action||'list')")==["list","offer","accept","release"]
    page.get_by_text("Aflevering og afhentning",exact=True).click()
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      host.h.callWS=async m=>new Promise(resolve=>window.sendRide=()=>resolve({
        day:m.payload.day,offer:true,rides:[{name:"Gammel tur",kind:"Aflevering",at:"08:00"}]
      }));
    }""")
    page.get_by_text("Aflevering og afhentning",exact=True).click()
    page.wait_for_function("typeof sendRide==='function'")
    page.locator(".busy-days button").nth(1).click()
    page.evaluate("sendRide()")
    assert "Gammel tur" not in page.locator("main").text_content()
    page.evaluate("finishRide()")
    page.locator(".busy-days button").first.click()
    click("Planlæg aftensmad")
    assert page.get_by_label("Dato for måltid").input_value()==date
    assert page.get_by_text("Fælles husholdningsbudget · MenuMate",exact=True).is_visible()
    assert "Brug rester i Pasta" in page.locator("main").inner_text()
    page.get_by_label("Højst antal minutter").fill("19")
    assert page.get_by_role("button",name="Drej madrouletten").is_disabled()
    page.get_by_label("Højst antal minutter").fill("20")
    page.get_by_label("Højst kr. pr. portion").fill("14")
    assert "Ingen forslag" in page.locator("main").inner_text()
    page.get_by_label("Højst kr. pr. portion").fill("15")
    assert "Brug rester i Pasta" in page.locator("main").inner_text()
    page.evaluate("""()=>{const h=document.querySelector("homemate-panel"),ws=h.h.callWS;
      h.h.callWS=m=>m.view==="pantry"&&m.payload.id==="p"?Promise.resolve({Pasta:"low"}):ws(m);}""")
    for width in (320,768,1366):
        page.set_viewport_size({"width":width,"height":720})
        for mode in ("dark","light"):
            page.emulate_media(color_scheme=mode)
            ratio=page.get_by_label("Højst antal minutter").evaluate("""(field,mode)=>{
              const style=document.body.style;
              style.setProperty("--primary-background-color",mode==="dark"?"#162426":"#eff4f5");
              style.setProperty("--primary-text-color",mode==="dark"?"#eff4f5":"#173c3b");
              const lum=color=>color.match(/[0-9]+/g).slice(0,3).reduce((sum,c,i)=>{
                const x=c/255;
                return sum+[.2126,.7152,.0722][i]*(x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
              },0);
              const s=getComputedStyle(field),a=lum(s.color),b=lum(s.backgroundColor);
              return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
            }""",mode)
            assert ratio>=4.5,(width,mode,ratio)
            assert page.evaluate("document.documentElement.scrollWidth")<=width
    page.set_viewport_size({"width":320,"height":720})
    click("Tjek lager til Pasta")
    assert "Pasta (lav beholdning)" in page.locator("main").inner_text()
    page.get_by_label("Dato for måltid").fill("2090-02-02")
    page.get_by_label("Dato for måltid").blur()
    assert "Brug rester i Pasta" not in page.locator("main").inner_text()
    click("Planlæg fast tjek af rester")
    assert page.get_by_label("Gentag",exact=True).input_value()=="sun"
    assert page.get_by_label("Handling",exact=True).input_value()=="task"
    view("kitchen")
    click("Planlæg en fast indkøbsopgave")
    assert page.get_by_label("Start regel").input_value()=="time"
    assert page.get_by_label("Handling",exact=True).input_value()=="task"
    assert page.get_by_label("Gentag",exact=True).input_value()=="fri"
    page.get_by_label("Opgaveløser").select_option("person.test")
    click("Gem og aktivér regel")
    assert page.evaluate("rule.days==='fri' && rule.at==='15:00' && !rule.source")
    view("inventory")
    click("Lav opgave ved lav beholdning")
    assert page.get_by_label("Start regel").input_value()=="stock"
    assert page.get_by_label("Handling",exact=True).is_disabled()
    assert page.evaluate("rule.days==='fri'")
    page.get_by_label("Opgaveløser").select_option("person.test")
    click("Gem og aktivér regel")
    assert page.evaluate("rule.stock==='low' && rule.task && !rule.at && !rule.source && !rule.scene")
    for source,period in [("inventory","thu"),("travel","sun"),("birthday","sun")]:
        view(source)
        click("Planlæg ugentlig gennemgang")
        assert page.get_by_label("Gentag",exact=True).input_value()==period
        assert page.evaluate("rule.stock==='low'")
    page.evaluate("""()=>{const host=document.querySelector("homemate-panel");host.data={};host.rights=['tasks','xp','family'];}""")
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      const states={},entities={};
      for(const [id,title] of [["a","Stue"],["b","Køkken"]]){
        const entity_id="media_player."+id;
        states[entity_id]={entity_id,state:"playing",attributes:{friendly_name:title,
          media_title:"Test",media_duration:120,media_position:8,volume_level:0.45,supported_features:4194304+2097152+524288+16384+512+7}};
        entities[entity_id]={platform:"music_assistant",config_entry_id:"ma"};
      }
      window.calls=[];
      Object.assign(host.h,{entities,states,services:{music_assistant:{get_queue:{},transfer_queue:{}}},
        callService:async(...a)=>calls.push(a),
        callWS:async m=>{
          if(m.type==="media_player/search_media")return {result:[{title:m.search_query,can_play:true,
            media_content_type:"track",media_content_id:"test://track/1"}]};
          if(m.type==="call_service")return {response:{"media_player.a":{queue_items:[{name:"I køen"}]}}};
          if(m.type==="homemate/music_timer"){window.lastTimer=m;return [];}
          if(m.type==="frontend/set_user_data")window.favorites=m.value;
          return {};
        }});
      host.show("music");
    }""")
    page.get_by_label("Søg i musiktjenester").fill("Testmusik")
    metrics=page.context.new_cdp_session(page)
    metrics.send("Performance.enable",{"timeDomain":"threadTicks"})
    def script_time():
        return next(r["value"] for r in metrics.send("Performance.getMetrics")["metrics"]
                    if r["name"]=="ScriptDuration")
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel"),initial=host.h;
      const states={...initial.states};
      for(let i=0;i<1000;i++){
        const entity_id="sensor.test_"+i;
        states[entity_id]={entity_id,state:"0",attributes:{}};
      }
      window.burst=async()=>{
        for(let i=0;i<50;i++){
          states["sensor.test_"+i].state=String(i);
          host.hass={...initial,states};
        }
        await new Promise(requestAnimationFrame);
      };
      window.restoreMusic=()=>{host.hass=initial;};
    }""")
    samples=[]
    for i in range(14):
        start=script_time()
        page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>burst().then(resolve)))")
        if i>=3:
            samples.append(1000*(script_time()-start))
    print(f"Chromium {browser.version} · MusicMate 50 opdateringer · median {median(samples):.3f} ms script-CPU")
    metrics.detach()
    page.evaluate("restoreMusic()")
    assert page.evaluate("""async()=>{
      const host=document.querySelector("homemate-panel"),original=host.h.states;
      const states={...original};
      let reads=0,scans=0;
      await new Promise(requestAnimationFrame);
      for(let i=0;i<1000;i++){
        const entity_id="sensor.test_"+i;
        Object.defineProperty(states,entity_id,{enumerable:true,get(){
          reads++;return {entity_id,state:"0",attributes:{}};
        }});
      }
      host.h.states=new Proxy(states,{ownKeys(obj){scans++;return Reflect.ownKeys(obj);}});
      try{
        for(let i=0;i<50;i++){
          states["sensor.clock"]={entity_id:"sensor.clock",state:String(i),attributes:{}};
          states["media_player.a"].attributes.media_title="Nummer "+i;
          host.refreshMedia();
        }
        await new Promise(requestAnimationFrame);
        return [reads,scans];
      }finally{host.h.states=original;}
    }""")==[0,1]
    assert page.get_by_text("Nummer 49",exact=True).is_visible()
    click("Søg")
    click("Føj til kø")
    assert page.evaluate("calls.at(-1)[2].enqueue") == "add"
    click("Gem favorit")
    page.once("dialog", lambda d: d.accept("Morgen"))
    page.get_by_role("button", name="Føj til liste",exact=True).first.click()
    assert page.evaluate("favorites[1].list")=="Morgen"
    page.get_by_label("Spotify-link eller URI").fill("spotify:track:"+"b"*22)
    click("Sæt link i kø")
    assert page.evaluate("calls.at(-1)[2].enqueue")=="add"
    assert page.evaluate("favorites[0].title") == "Testmusik"
    page.get_by_text("Fælles kø og sangønsker",exact=True).click()
    click("Hent kø")
    page.get_by_text("I køen",exact=True).wait_for()
    page.get_by_text("Sovetimer og vækkeur",exact=True).click()
    click("Start sovetimer")
    assert page.evaluate("lastTimer.schedule.action") == "pause"
    page.evaluate("""async()=>{
      const host=document.querySelector("homemate-panel");
      window.lastTimer=null;
      host.h.states["media_player.b"].state="unavailable";
      host.refreshMedia();
      await new Promise(requestAnimationFrame);
      host.h.states["media_player.b"].state="playing";
      host.h.states["media_player.a"].attributes.group_members=["media_player.a","media_player.b"];
      host.refreshMedia();
      await new Promise(requestAnimationFrame);
    }""")
    assert page.get_by_label("Søg i musiktjenester").input_value()=="Testmusik"
    assert page.get_by_text("I køen",exact=True).is_visible()
    assert page.evaluate("lastTimer===null")
    page.get_by_text("Flere rum og flytning",exact=True).click()
    volume=page.get_by_label("Lydstyrke · Køkken",exact=True)
    assert volume.input_value()=="45"
    assert page.get_by_role("button",name="Forlad gruppe",exact=True).evaluate("""b=>{
      const r=document.createRange();r.selectNodeContents(b);
      return r.getClientRects().length===1 && b.offsetHeight>=44;
    }""")
    volume.press("ArrowRight")
    assert page.evaluate("calls.at(-1)") == ["media_player","volume_set",{"entity_id":"media_player.b","volume_level":0.46}]
    assert volume.get_attribute("aria-valuetext")=="46 %"
    assert not page.get_by_role("checkbox",name="Køkken").count()
    groupLevel=page.get_by_label("Samme lydstyrke i alle rum (%)",exact=True)
    assert page.evaluate("document.querySelector('homemate-panel').scrollWidth<=innerWidth")
    groupLevel.fill("25")
    before=page.evaluate("calls.length")
    page.once("dialog",lambda d:d.dismiss())
    click("Anvend på hele gruppen")
    assert page.evaluate("calls.length")==before
    page.once("dialog",lambda d:d.accept())
    click("Anvend på hele gruppen")
    assert page.evaluate("calls.at(-1)")==["media_player","volume_set",{"entity_id":["media_player.a","media_player.b"],"volume_level":0.25}]
    page.evaluate("document.querySelector('homemate-panel').h.states['media_player.b'].state='unavailable'")
    click("Anvend på hele gruppen")
    assert page.evaluate("calls.length")==before+1
    page.evaluate("document.querySelector('homemate-panel').h.states['media_player.b'].state='playing'")
    page.evaluate("""async()=>{
      const host=document.querySelector("homemate-panel");
      host.h.states["media_player.a"].attributes.group_members=[];
      host.refreshMedia();
      await new Promise(requestAnimationFrame);
    }""")
    assert not volume.count() and not groupLevel.count()
    assert page.get_by_label("Søg i musiktjenester").input_value()=="Testmusik"
    page.get_by_role("checkbox",name="Køkken").check()
    click("Tilføj til gruppe")
    assert page.evaluate("calls.at(-1)[2].group_members") == ["media_player.b"]
    assert page.evaluate("document.querySelector('homemate-panel').scrollWidth<=innerWidth")
    before=page.evaluate("calls.length")
    page.evaluate("document.querySelector('homemate-panel').h.states['media_player.b'].attributes.device_class='tv'")
    click("Flyt køen")
    assert page.evaluate("calls.length")==before
    page.evaluate("document.querySelector('homemate-panel').refreshMedia()")
    page.get_by_label("Flyt musikken til").wait_for(state="detached")
    page.evaluate("""()=>{const h=document.querySelector('homemate-panel');
      h.h.states['media_player.b'].attributes.device_class="speaker";
      h.refreshMedia();}""")
    click("Flyt køen")
    assert page.evaluate("calls.at(-1)[2].source_player") == "media_player.a"
    assert page.get_by_label("Musikafspiller").input_value()=="media_player.b"
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      host.h.entities["media_player.b"].platform="spotify";
      host.h.states["media_player.b"].attributes.media_artist="Æ".repeat(150);
      host.h.states["media_player.b"].attributes.media_content_id="spotify:track:"+"a".repeat(22);
      host.refreshMedia();
    }""")
    uri=page.get_by_label("Spotify-link eller URI")
    click("Gem det, der spiller")
    click("Gem det, der spiller")
    assert page.evaluate("favorites.filter(r=>r.player==='media_player.b').length") == 1
    uri.fill("https://open.spotify.com/intl-da/embed/track/"+"c"*22+"/?si=test")
    click("Sæt link i kø")
    assert page.evaluate("calls.at(-1)[2].media_content_id")=="spotify:track:"+"c"*22
    uri.fill("spotify:album:"+"d"*22)
    assert not page.get_by_role("button",name="Sæt link i kø").is_visible()
    count=page.evaluate("calls.length")
    uri.fill("https://open.spotify.com.invalid/track/"+"c"*22)
    click("Afspil på valgt enhed")
    assert page.evaluate("calls.length")==count
    for width in (320,768,1440):
        page.set_viewport_size({"width":width,"height":800})
        assert page.locator(".music").evaluate("n=>n.scrollWidth<=n.clientWidth"),width
    page.evaluate("""async()=>{
      const host=document.querySelector("homemate-panel");
      window.lost=host.h.states["media_player.b"];
      delete host.h.states["media_player.b"];
      host.refreshMedia();
      await new Promise(requestAnimationFrame);
    }""")
    device=page.get_by_label("Musikafspiller")
    assert device.input_value()==""
    assert page.get_by_text("Den valgte afspiller er utilgængelig.",exact=False).is_visible()
    assert not page.get_by_role("button",name="Afspil på valgt enhed").is_visible()
    assert page.evaluate("calls.length")==count
    view("music")
    assert device.input_value()==""
    page.evaluate("""async()=>{
      const host=document.querySelector("homemate-panel");
      host.h.states["media_player.b"]=lost;
      lost.state="unavailable";
      host.refreshMedia();
      await new Promise(requestAnimationFrame);
    }""")
    assert device.input_value()=="media_player.b"
    assert not page.locator(".playing").count()
    page.evaluate("""async()=>{
      lost.state="playing";
      document.querySelector("homemate-panel").refreshMedia();
      await new Promise(requestAnimationFrame);
    }""")
    assert device.input_value()=="media_player.b"
    assert page.get_by_role("button",name="Afspil på valgt enhed").is_visible()
    assert page.evaluate("calls.length")==count
    print("MusicMate søgning, favorit, kø, timer, gruppelydstyrke, udfald og flytning OK")
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      host.h.user.is_admin=true;
      host.h.callWS=async m=>m.type==="homemate/module_check"?
        {fixmate:{package:"update",entries:{entry:["sensor.service"]}},
         barmate:{package:"external",entries:{},hacs:true}}:{};
      for(const key of ["fixmate","barmate","roommate","menumate","postmate","wattmate","printmate"])
        host.data[key]={package:"current",entries:[],loaded:false};
      host.show("manage");
    }""")
    click("Kontrollér moduler")
    page.get_by_text("FixMate · Opdatering klar · 1 entitet", exact=True).click()
    assert page.get_by_text("sensor.service", exact=True).is_visible()
    page.get_by_text("BarMate · Separat i HACS · bevares · 0 entiteter", exact=True).click()
    assert page.get_by_text("Afinstallation kan fjerne hele modulmappen.",exact=False).is_visible()
    assert page.get_by_text("Åbn fælles opdatering (1)", exact=True).is_visible()
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      const data=host.data;
      window.activated=[];
      host.h.callWS=async m=>{
        if(m.type==="homemate/activate"){
          window.activated.push(m);
          data[m.domain].loaded=true;
          data[m.domain].entries=[{id:m.domain,state:"loaded",disabled:null}];
          return {loaded:true};
        }
        if(m.type==="homemate/modules")return structuredClone(data);
        return {};
      };
    }""")
    click("Slå til · FixMate")
    page.get_by_role("button", name="Slå fra · FixMate").wait_for()
    page.get_by_text("Indstil MenuMate", exact=True).click()
    page.get_by_label("Voksne adskilt af komma").fill("Alex")
    page.get_by_label("Børn med alder").fill("Alma 6")
    assert page.evaluate("document.querySelector('homemate-panel').scrollWidth<=innerWidth")
    click("Slå til · MenuMate")
    page.get_by_role("button", name="Slå fra · MenuMate", exact=True).wait_for()
    assert page.evaluate("activated.map(m=>m.domain)") == ["fixmate", "menumate"]
    assert page.evaluate("activated[1].children") == "Alma 6"
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      const data=host.data;
      data.fixmate.package="update";
      data.barmate.package="external";
      host.h.callWS=async m=>{
        if(m.type==="homemate/combine"){
          window.combined=m.domains;
          data.fixmate.package="restart";
          return {restart:m.domains};
        }
        if(m.type==="homemate/modules")return structuredClone(data);
        return {};
      };
      host.show("manage");
    }""")
    page.once("dialog", lambda dialog: dialog.dismiss())
    click("Saml moduler (1)")
    assert page.evaluate("window.combined===undefined")
    page.once("dialog", lambda dialog: dialog.accept())
    click("Saml moduler (1)")
    page.get_by_text("Genstart Home Assistant", exact=True).first.wait_for()
    assert page.evaluate("combined") == ["fixmate"]
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      host.prefs.guide={step:1};
      host.h.entities={"sensor.pris":{platform:"nordpool"},"sensor.skjult":{platform:"octoprint"}};
      host.h.states["sensor.pris"]={attributes:{friendly_name:"Privat prisnavn"}};
      host.data.roommate.package="changed";
      host.show("guide");
    }""")
    page.get_by_text("Kom i gang som familie",exact=True).click()
    page.get_by_role("button",name="Vælg rum i MusicMate",exact=True).wait_for()
    assert page.get_by_role("button",name="Vælg beskeder i NotifyMate").is_visible()
    assert page.get_by_text("Forslag ud fra dine enheder",exact=True).is_visible()
    assert page.locator("main article").first.locator("strong").inner_text()=="WattMate"
    assert page.get_by_text("I brug · Afventer genstart",exact=True).is_visible()
    assert page.get_by_text("Lokale ændringer bevares",exact=True).is_visible()
    assert "Privat prisnavn" not in page.locator("main").inner_text()
    assert not page.get_by_text("Du har en 3D-printerintegration.",exact=False).count()
    assert not page.get_by_role("button",name="Slå fra · FixMate").count()
    for width in (320,768,1366):
        page.set_viewport_size({"width":width,"height":740})
        assert page.evaluate("document.querySelector('homemate-panel').scrollWidth<=innerWidth")
        assert menu.get_by_role("button", name="Moduler").evaluate("""button=>{
          const range=document.createRange();
          range.selectNodeContents(button);
          return range.getClientRects().length===1 && button.offsetHeight>=44 && button.offsetWidth>=44;
        }""")
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      host.h.user.is_admin=false;
      host.show("guide");
    }""")
    assert not page.get_by_text("Forslag ud fra dine enheder",exact=True).count()
    assert not page.get_by_role("button",name="Slå til · WattMate").count()
    assert page.get_by_role("button", name="Åbn FixMate").is_visible()
    page.evaluate("""()=>{
      const host=document.querySelector("homemate-panel");
      host.prefs.guide={step:4};
      host.show("guide");
    }""")
    assert not page.locator(".app-list").count()
    page.get_by_text("Vælg synlige apps i denne browser",exact=True).click()
    page.get_by_label("Find en indbygget app").fill("MusicMate")
    click("Skjul · MusicMate")
    assert page.evaluate("!document.querySelector('homemate-panel').appEnabled('music')")
    page.get_by_text("Kom i gang som familie",exact=True).click()
    page.get_by_role("button",name="Vælg beskeder i NotifyMate").wait_for()
    assert not page.get_by_role("button",name="Vælg rum i MusicMate").count()
    print("Indbyggede moduler, guide, MenuMate-husstand og samlet opdatering OK")
    assert not errors, errors
    print("Milo, SmartHomeMate og WallMate OK")
    browser.close()
