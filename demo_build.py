"""Pak den samme demo som en selvstændig dansk HTML-fil uden netværksadgang."""
from pathlib import Path


def build_demo(frontend: Path, target: Path):
    panel = (frontend / "panel.js").read_text()
    common = panel[panel.index("const catalog ="):panel.index("class HomeMatePanel")]
    styles = (frontend / "personal.js").read_text().split("export function preferences")[0]
    dashboard = (frontend / "dashboard.js").read_text()
    demo = (frontend / "demo.js").read_text()
    demo = demo[demo.index("const dishes ="):]
    logo = (frontend / "homemate.svg").read_text()
    code = "\n".join((common, styles, dashboard, demo))
    assert "import " not in code and "</script" not in code
    target.write_text("""<!doctype html>
<html lang="da"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>HomeMate · Prøv et fiktivt hjem</title>
<style>body{margin:0;font:16px system-ui,sans-serif;background:#f3f7f6;color:#173c3b}
#app{height:100vh;height:100dvh}svg{width:88px;height:88px}
.welcome{margin:auto;max-width:480px;padding:12vh 22px;line-height:1.55}
.welcome button{background:#116658;color:white;font:inherit;border:0;border-radius:12px;padding:14px 22px;cursor:pointer}</style>
<div id="app"></div>
<template id="welcome"><div class="welcome">""" + logo + """
<h1>Prøv HomeMate</h1><p>Prøv familiens weekendtur, madroulette og de klassiske moduler i HomeMate 0.9. Du behøver ingen konto eller enheder. Intet gemmes.</p>
<button>Start demo</button></div></template>
<script type="module">
""" + code + """
const icons={paw:"🐾",car:"🚗",wallet:"👛","silverware-fork-knife":"🍽️","glass-cocktail":"🍹",tools:"🔧","package-variant":"📦",
"printer-3d":"🖨️","floor-plan":"🏠","lightning-bolt":"⚡","chevron-right":"›"};
customElements.define("ha-icon",class extends HTMLElement {
  static get observedAttributes(){return ["icon"]; }
  attributeChangedCallback(){this.setAttribute("aria-hidden","true");this.textContent=icons[this.getAttribute("icon")?.slice(4)] || "";}
});
const app=document.getElementById("app");
const root=app.attachShadow({mode:"open"});
const style=document.createElement("style");
style.textContent=styles+dashboardStyles+personalStyles;
const welcome=document.getElementById("welcome");
function finish(){
  root.replaceChildren(document.querySelector("style").cloneNode(true),welcome.content.cloneNode(true));
  root.querySelector("button").onclick=begin;
}
function begin(){
  app.scrollTop=0;
  root.replaceChildren(style);
  startDemo(root,catalog,finish);
}
begin();
</script></html>
""")
