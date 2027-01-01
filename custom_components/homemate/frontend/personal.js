export const personalStyles = `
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

export function personalize(host,main,active) {
  main.innerHTML='<h1>Tilpas forsiden</h1><p>Kun for dig i denne browser. Moduler og automatiseringer fortsætter, selv om du skjuler en genvej.</p><div class="options"></div><div class="actions"></div><p role="status"></p>';
  const list=main.querySelector(".options");
  const actions=main.querySelector(".actions");
  let draft={...host.prefs};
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
    if (active.length) list.insertAdjacentHTML("beforeend","<h2>Genveje</h2>");
    for (const id of active) {
      const row=option(id,host.nameFor(id));
      const b=host.action(row,draft.first===id?"★ Øverst":"Vis øverst",()=>{
        draft.first=draft.first===id?null:id;
        paint();
      },"secondary");
      b.setAttribute("aria-pressed",draft.first===id);
    }
  };
  paint();
  host.action(actions,"Gem",()=>{
    host.prefs=draft;
    try {localStorage.setItem(host.prefKey,JSON.stringify(draft));}
    catch {host.note="Din browser kan kun huske valgene, indtil siden lukkes.";}
    host.show("home");
  });
  host.action(actions,"Annuller",()=>host.show("home"),"secondary");
  host.action(actions,"Gendan standard",()=>{draft={};paint();},"secondary");
}
