"""Exercise the actual ES modules in an isolated Chromium page."""
from pathlib import Path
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
      callWS:async m=>({member:true,kitchen:[{type:'dish',name:'Pasta',items:['Pasta'],votes:0}],lists:[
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
    click("Tænd")
    assert page.evaluate("called[1]") == "turn_on"
    view("room")
    click("Find bolden")
    click("Gæt tallet")
    view("wallmate")
    page.get_by_label("PIN til afslutning", exact=False).fill("1234")
    click("Start WallMate")
    page.keyboard.press("Escape")
    assert page.locator("dialog").is_visible()
    page.get_by_label("PIN", exact=True).fill("2222")
    click("Afslut WallMate")
    assert page.locator("dialog").is_visible()
    page.get_by_label("PIN", exact=True).fill("1234")
    click("Afslut WallMate")
    assert not page.locator("dialog").count()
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
    assert not errors, errors
    print("Milo, SmartHomeMate og WallMate OK")
    browser.close()
