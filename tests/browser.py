"""Indlæs de rigtige modulkomponenter med en lokal testforbindelse."""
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
    browser = runtime.chromium.launch(executable_path="/usr/bin/chromium")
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
      const listeners = new Set();
      connection.subscribeMessage = async (fn,msg) => {
        if(msg.type==="frontend/subscribe_user_data") listeners.add(fn);
        return ()=>listeners.delete(fn);
      };
      connection.sendMessagePromise = async m => {
        if(m.type==="frontend/set_user_data") {
          window.savedLook=m.value;
          listeners.forEach(fn=>fn({value:m.value}));
        }
        return {};
      };
      const data = Object.fromEntries(ids.map(id => [id, {package:'current',loaded:true,
        entries:[{id,disabled:null,state:'loaded'}]}]));
      window.host = document.querySelector("homemate-panel");
      window.api = {connection,language:'da',states:{},config:{time_zone:'Europe/Copenhagen'},
        user:{id:'1',is_admin:true},locale:{language:'da'},callWS:async msg => {
          if(msg.type==="mates/hub") return {today:[{app:"menumate",id:"menumate:dinner",text:"Aftensmad <test>"},{app:"fixmate",level:"now",text:"Skift filter"}],week:[],saved:[{month:14.5,app:"wattmate",text:"El",guess:true}],apps:{},night:[]};
          if(msg.type==='homemate/modules') return structuredClone(data);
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
    for width in (320, 390, 768, 1024, 1366):
        page.set_viewport_size({"width":width, "height":1024 if width==768 else 768})
        assert page.locator(".tile").count() == 7
        assert page.locator(".urgent").count() == 1
        assert "Aftensmad <test>" in page.locator("aside").inner_text()
        assert page.evaluate("host.scrollWidth <= host.clientWidth")
        page.locator(".agenda").get_by_text("Ugen",exact=True).click()
        assert "Ingen planlagte punkter" in page.locator(".agenda").inner_text()
        page.locator(".agenda").get_by_text("I dag",exact=True).click()
        page.locator(".urgent").click()
        assert page.locator("fixmate-panel").count() == 1
        page.locator("header nav button").first.click()
        for module in modules:
            page.locator(".tile").filter(has_text=module.parents[1].name).click()
            page.locator(".workspace > "+module.name+("-card" if module.name=="menumate" else "-panel")).wait_for(state="attached")
            if width == 390:
                page.locator(".palette").click()
                dialog = page.get_by_role("dialog",name="Udseende")
                assert dialog.get_by_text("Kun "+module.parents[1].name,exact=True).count() == 1
                dialog.locator("[data-done]").click()
            page.locator("nav button").first.click()
        page.locator("header nav button").last.click()
        assert page.evaluate("host.scrollWidth <= host.clientWidth")
        page.once("dialog", lambda dialog: dialog.accept())
        row = page.locator("article").filter(has_text="WattMate")
        row.get_by_text("Slå fra", exact=True).click()
        row.get_by_text("Slå til", exact=True).click()
        page.locator("nav button").first.click()
        assert page.locator(".tile").count() == 7
        assert page.locator(".urgent").count() == 1
        assert "Aftensmad <test>" in page.locator("aside").inner_text()
        print(width, "OK")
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
    assert page.locator("header nav button").count() == 2
    page.evaluate("""async () => {
      const original=host.h.callWS;
      host.h.callWS=async m => m.type==="mates/hub" ? {access:"count",count:3} : original(m);
      await host.refresh();
    }""")
    assert "Vigtige punkter i dag: 3" in page.locator(".overview").inner_text()
    assert "Skift filter" not in page.locator(".overview").inner_text()
    assert not errors, errors[:2]
    browser.close()
