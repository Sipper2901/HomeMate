import { openPlanner } from "./planner.js";
// BarMates skærm: panelet i sidemenuen og kortet til dashboards.
import * as L from "./logic.js";
import * as A from "./art.js";
import { translator } from "./text.js";
import { steps, amountText, kindText } from "./steps.js";
import { CSS, dressBar } from "./style.js";
import { follow, lookTitle, openLook, wear } from "./look.js";
import { hubTitle, offerUndo, openHub } from "./hub.js";
import { qrSvg } from "./qr.js";
import * as S from "./shelves.js";
import { cleanCode, readFile, canReadQr, appScanner, scanWithApp } from "./barcode.js";
import { SEASONS, DAYS, HATS, season, seasonal, garland, falling, stand } from "./season.js";
const { esc, icon } = A, CSS_escape = (s) => String(s).replace(/["\\]/g, "\\$&");
const VIEWS = ["bar", "drinks", "mix", "wheel", "wishes", "stock"], VIEW_ICON = { bar: "bar", drinks: "drinks", mix: "mix", wheel: "wheel", wishes: "wish", stock: "stock" };
const ALCOHOL = ["spirit", "liqueur", "wine"], SHELVES = [["bottles", ALCOHOL], ["mixers", ["mixer"]], ["fresh", ["fresh"]]], CAP = 40;
const ONCE = ["itemsave", "itemdel", "foundsave", "pastego", "mixsave", "wishadd", "wishdel", "finish", "one", "tick", "recdel", "shop", "want", "setsave", "undo", "mmhide", "wipe", "open", "settings", "sign", "partyshop", "gueston", "guestoff", "guestnew", "served", "personsave", "persondel", "pstar", "keepersave", "recipesave", "codefind", "gmdel", "gmax", "putby", "putend", "tastego", "tasteend", "tasteoff", "rackup", "rackdown", "racksave", "rackdel", "drank", "istar", "billpeople", "billdel", "billshop"], FORMS = ["guide", "item", "paste", "settings", "savemix", "found", "party", "person", "keeper", "recipe", "getrecipe", "code", "photos", "rack", "newtasting"];
const ALWAYS = ["strong", "wine", "mixers", "fresh"]; // vises også tomme, så en ny bar ved, hvad der kan stå hvor
const CATALOG = new URL("./catalog.json", import.meta.url).href;
let catalog;
const loadCatalog = () => (catalog ||= fetch(CATALOG).then((r) => { if (!r.ok) throw new Error("catalog"); return r.json(); }).catch((e) => { catalog = null; throw e; }));

// Forbindelsen til Home Assistant. Prøveudgaven har sin egen med de samme funktioner.
class HaBackend {
  constructor(el) { this.el = el; }
  ws(m) { return this.el.hass.connection.sendMessagePromise(m); }
  do(action, data = {}) { return this.ws({ type: "barmate/do", action, data }); }
  photos(get) { return this.ws({ type: "barmate/photo", get }).then((r) => r.photos); }
  savePhoto(save, key) { return this.ws({ type: "barmate/photo", save, ...(key ? { key } : {}) }).then((r) => r.photo); }
  // Et underskrevet link virker både i browseren og i Home Assistants egen app
  async saveFile() { const { path } = await this.ws({ type: "auth/sign_path", path: "/api/barmate/backup" }), a = document.createElement("a"); a.href = this.el.hass.hassUrl ? this.el.hass.hassUrl(path) : path; a.download = ""; document.body.append(a); a.click(); a.remove(); }
  scan(images, one) { return this.ws({ type: "barmate/scan", images, one }).then((r) => r.items); }
  prices() { return this.ws({ type: "barmate/prices" }).then((r) => r.found); }
  subscribe(cb) { return follow(this.el.hass.connection, cb, { type: "barmate/subscribe" }); }
  // Efter en genstart er Home Assistant klar, før BarMate er det. Derfor åbner skærmen selv baren igen.
  onReady(cb) { const c = this.el.hass.connection; c.addEventListener("ready", cb); return () => c.removeEventListener("ready", cb); }
  get admin() { return !!this.el.hass?.user?.is_admin; }
  get language() { return this.el.hass?.locale?.language || this.el.hass?.language || "en"; }
  get currency() { return this.el.hass?.config?.currency || "DKK"; }
  // Aftensmaden fra MenuMate
  get dinner() {
    const h = this.el.hass;
    if (this.known !== h?.entities) { this.known = h?.entities; this.dish = Object.keys(h?.entities || {}).find((e) => h.entities[e].platform === "menumate" && h.entities[e].translation_key === "today"); }
    const s = this.dish && h.states[this.dish]?.state;
    return s && !["unavailable", "unknown", "none", "None", ""].includes(s) ? s : "";
  }
}

class Base extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }); this.pics = {}; this.asked = new Set(); this.backend = null; }
  set hass(h) {
    const first = !this._hass; this._hass = h;
    if (!this.backend) this.backend = new HaBackend(this);
    const dinner = this.backend.dinner, changed = this.s && (dinner !== this.dinner || this.lng !== this._t?.lang); this.dinner = dinner;
    if (first && this.isConnected) { this.start(); this.dressUp(); } else if (changed) this.render();
  }
  get hass() { return this._hass; }
  connectedCallback() { if (this.backend) this.start(); this.dressUp(); }
  dressUp() { if (this._hass) wear(this, "barmate", this._hass, (look) => dressBar(this, look)); }
  disconnectedCallback() { this.stop(); this.stopAll?.(); }
  stop() { this.run = null; clearTimeout(this.retry); this.unready?.(); this.unready = null; const un = this.unsub; this.unsub = null; try { Promise.resolve(un?.()).catch(() => {}); } catch { /* forbindelsen er væk */ } }
  async start() {
    this.stop(); const run = (this.run = {}); // en ny start afløser altid den gamle, så der kun er én forbindelse
    try {
      this.cat = await loadCatalog(); if (this.run !== run) return;
      // Lyt først: går forbindelsen, mens der ventes på svar, kommer der hverken svar eller fejl
      this.unready = this.backend.onReady?.(() => this.start());
      const un = await this.backend.subscribe((s) => { if (this.run !== run) return; const old = this.s; this.s = s; this.wantPhotos(); this.render(); if (old) this.arrived?.(old.bar.wishes); else this._parcel?.(); });
      if (this.run !== run) return void Promise.resolve(un()).catch(() => {});
      this.unsub = un;
    } catch { if (this.run !== run) return; if (!this.s) this.waiting(); this.retry = setTimeout(() => this.start(), 4000); }
  }
  waiting() {}
  get lng() { const own = this.s?.bar.settings.language; return (own && own !== "auto" ? own : this.backend?.language || "en").startsWith("da") ? "da" : "en"; }
  get t() { if (this._t?.lang !== this.lng) this._t = translator(this.lng); return this._t; }
  get items() { return [...this.s.bar.items, ...this.s.kitchen]; }
  get recipes() { return [...this.cat.recipes, ...this.s.bar.recipes]; }
  recipe(id) { return this.recipes.find((r) => r.id === id); }
  kind(k) { return this.cat.kinds[k][this.t.lang]; }
  rn = (r) => (this.t.lang === "da" ? r.name : r.en || r.name);
  nf(n, d = 1) { return n.toLocaleString(this.t.lang === "da" ? "da-DK" : "en-GB", { maximumFractionDigits: d }); }
  unitText(n) { return n <= 0 ? this.t("units0") : n === 1 ? this.t("units1") : this.t("units", { n: this.nf(n) }); }
  drinksText(n) { return n === 1 ? this.t("drink1") : this.t("drinkn", { n }); }
  ready() { if (this._readyFor !== this.s) { this._readyFor = this.s; this._ready = this.recipes.filter((r) => L.plan(this.cat, this.items, r).ok); } return this._ready; }
  async wantPhotos() {
    const need = [...this.s.bar.items, ...Object.values(this.s.bar.ratings)].map((x) => x.photo).filter((p) => p && !this.pics[p] && !this.asked.has(p));
    if (!need.length) return; need.forEach((p) => this.asked.add(p));
    for (let i = 0; i < need.length; i += 40) { const part = need.slice(i, i + 40); try { Object.assign(this.pics, await this.backend.photos(part)); this.render(); } catch { part.forEach((p) => this.asked.delete(p)); } }
  }
  // Kun når det er valgt til, MenuMate er installeret, og noget på hylden passer til dagens ret
  pairing() {
    const dish = this.s.bar.settings.pair && this.s.links.menumate ? this.backend.dinner : "", hit = dish && L.pairFood(this.cat, this.items, this.recipes, dish);
    return hit ? { dish, ...hit } : null;
  }
  // Om sommeren og vinteren er det kun ham med hue, der skifter. Ellers så man aldrig den frisure, der er valgt.
  man(mood) { const S = this.s?.bar.settings, key = this.season().key, own = ["winter", "summer"].includes(key) && (S?.look?.hair || "cap") !== "cap"; return A.keeper(mood, S?.keeper, own ? {} : HATS[key], S?.look); }
  // Årstid eller højtid. Regnes om, når dagen skifter.
  season() { const S = this.s?.bar.settings, key = `${L.today()}|${S?.season}|${JSON.stringify(S?.days)}`; if (this._seaFor !== key) { this._seaFor = key; this._sea = S ? season(new Date(), S.days, S.season) : { key: "", names: [] }; } return this._sea; }
  evening() { const h = new Date().getHours(); return h >= 17 || h < 5; }
}

class BarMatePanel extends Base {
  constructor() {
    super();
    this.u = { view: "bar", sel: [], tab: "ready", tag: "", q: "", sort: "sort_name", mix: [], shake: 0, stir: false, fizz: false, mine: true, mixTab: "bottles", src: "w_ready", base: "", wheel: null, angle: 0, stockTab: "all", wishWho: "", wishText: "" };
    this.sheet = null;
    this.shadowRoot.innerHTML = `<style>${CSS}</style><div class="app"><div class="decor" aria-hidden="true"></div><div class="garland" aria-hidden="true"></div><header></header><main></main><nav></nav></div><div class="over" hidden></div><div class="toast" role="status" aria-live="polite"></div>`;
    this.$ = (q) => this.shadowRoot.querySelector(q);
    const root = this.shadowRoot;
    root.addEventListener("click", (e) => this.click(e)); root.addEventListener("submit", (e) => { e.preventDefault(); this.act(e.target.dataset.a, "", e.target); });
    root.addEventListener("input", (e) => this.input(e)); root.addEventListener("change", (e) => this.change(e));
    root.addEventListener("pointerdown", (e) => this.press(e)); for (const x of ["pointerup", "pointercancel"]) root.addEventListener(x, () => this.release(), true);
    root.addEventListener("pointerleave", (e) => { if (e.target === this.holding?.b) this.release(); }, true); // ikke når musen flytter sig hen over en streg i tegningen
    // Træk og slip, når man flytter rundt. At trykke på to steder gør det samme.
    root.addEventListener("dragstart", (e) => { const b = e.target.closest?.("[draggable]"); if (!b || !this.u.moving) return; this.dragged = b.dataset.v; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", this.dragged); });
    root.addEventListener("dragover", (e) => { const r = this.dragged && e.target.closest?.("[data-rack]"); if (!r) return; e.preventDefault(); for (const x of root.querySelectorAll(".over")) if (x !== r) x.classList.remove("over"); r.classList.add("over"); });
    root.addEventListener("dragend", () => { this.dragged = ""; for (const x of root.querySelectorAll(".over")) x.classList.remove("over"); });
    root.addEventListener("drop", (e) => { const id = this.dragged, r = id && e.target.closest?.("[data-rack]"); this.dragged = ""; if (!r) return; e.preventDefault(); const at = e.target.closest("[draggable]")?.dataset.v; if (at !== id) this.saveRacks(S.moveItem(this.rows(), id, r.dataset.rack, at || "")); });
    root.addEventListener("contextmenu", (e) => { if (e.target.closest?.("[data-hold]")) e.preventDefault(); });
    root.addEventListener("keydown", (e) => { if (e.key === "Escape" && this.sheet) this.closeSheet(); });
    // En besked på telefonen åbner /barmate#board, også når baren allerede er åben
    this._place = () => { if (location.hash === "#board" && this.u.view !== "board") { this.closeSheet(); this.u.view = "board"; this.boardMode(true); this.render(); } this._parcel?.(); };
    // En flaske fra en pakke i PostMate: /barmate?new=Campari
    this._parcel = () => {
      const ask = this.s && location.pathname.startsWith("/barmate") && new URLSearchParams(location.search);
      if (!ask || !ask.has("new")) return;
      history.replaceState(history.state, "", location.pathname); this.open({ type: "add", shelf: "bottles", name: ask.get("new").slice(0, 80) });
    };
    this._awake = () => { if (!document.hidden) this.awake(); };
    this._lost = () => this.release(); this.main = this.$("main");
  }
  connectedCallback() { this.waiting(true); super.connectedCallback(); this._place(); this.awake(); document.addEventListener("visibilitychange", this._awake); for (const x of ["location-changed", "hashchange"]) window.addEventListener(x, this._place); window.addEventListener("blur", this._lost); window.addEventListener("pointerup", this._lost); }
  disconnectedCallback() { super.disconnectedCallback(); document.removeEventListener("visibilitychange", this._awake); for (const x of ["location-changed", "hashchange"]) window.removeEventListener(x, this._place); window.removeEventListener("blur", this._lost); window.removeEventListener("pointerup", this._lost); }
  stopAll() { this.release(); clearInterval(this.boardClock); clearInterval(this.clock); clearTimeout(this.spinT); this.spinning = false; this.unlock(); }
  waiting(first) { if (!this.s) this.main.innerHTML = `<p class="wait">${this.t(first ? "loading" : "lost")}</p>`; }

  // ---- tegning ----
  render() {
    if (!this.s) return;
    if (this.holding || this.spinning) { this.late = true; return; }
    if (this.u.offersDay !== L.today()) this.u.offers = undefined; // en tablet kan stå åben i ugevis
    const { t, u } = this, keep = [...this.shadowRoot.querySelectorAll("[data-keep]")].map((e) => [e.dataset.keep, e.scrollLeft, e.scrollTop]), active = this.shadowRoot.activeElement, focus = active?.id && this.main.contains(active) ? [active.id, active.selectionStart] : null, top = this.main.scrollTop;
    u.sel = u.sel.filter((id) => this.items.some((i) => i.id === id && i.left > 0));
    this.$("header").innerHTML = `${this._hass ? `<button class="round menu" data-a="menu" aria-label="Menu">${icon("menu")}</button>` : ""}<button class="sign" data-a="sign" title="${t("bar_name")}"><span>${esc(this.s.bar.settings.name)}</span></button><button class="lamp${this.s.open ? " on" : ""}" data-a="open" aria-pressed="${this.s.open}"><i></i><span>${t(this.s.open ? "is_open" : "is_closed")}</span></button>${this._hass ? `<button class="round" data-a="planner" aria-label="${this.lng === "da" ? "Festplan" : "Party plan"}">🧮</button><button class="round" data-a="hub" aria-label="${esc(hubTitle(this._hass))}" title="${esc(hubTitle(this._hass))}">✨</button>` : ""}<button class="round" data-a="settings" aria-label="${t("settings")}">${icon("gear")}</button>`;
    this.decorate(); this.$(".app").classList.toggle("onboard", u.view === "board");
    this.$("nav").innerHTML = VIEWS.map((v) => `<button data-a="go" data-v="${v}" ${u.view === v ? 'aria-current="page"' : ""}>${icon(VIEW_ICON[v])}<span>${t(v)}</span>${v === "wishes" && this.s.bar.wishes.length ? `<b>${this.s.bar.wishes.length}</b>` : ""}</button>`).join("");
    this.main.className = `v-${u.view}`; this.main.innerHTML = this[u.view]();
    for (const [k, x, y] of keep) { const e = this.shadowRoot.querySelector(`main [data-keep="${k}"]`); if (e) { e.scrollLeft = x; e.scrollTop = y; } }
    if (this.lastView === u.view) this.main.scrollTop = top; this.lastView = u.view;
    if (focus) { const e = this.shadowRoot.getElementById(focus[0]); if (e) { e.focus({ preventScroll: true }); try { e.setSelectionRange(focus[1], focus[1]); } catch { /* ikke et tekstfelt */ } } }
    if (this.sheet && !["item", "add", "found", "import", "paste", "settings", "savemix", "guide", "party", "person", "keeper", "recipe", "getrecipe", "code", "photos", "saved", "rack", "newtasting", "bill"].includes(this.sheet.type)) this.drawSheet();
  }
  decorate() { const { key } = this.season(); if (this.dressed === key) return; this.dressed = key; this.$(".decor").innerHTML = falling(key, innerWidth < 600 ? 9 : 16); this.$(".garland").style.backgroundImage = garland(key) || "none"; }
  shelfItems(groups, all = false) { return this.items.filter((i) => groups.includes(this.cat.kinds[i.kind].g) && (all || i.left > 0)).sort((a, b) => this.order(a) - this.order(b) || a.name.localeCompare(b.name, this.t.lang)); }
  order(i) { return (this._ord ||= Object.fromEntries(Object.keys(this.cat.kinds).map((k, n) => [k, n])))[i.kind]; }
  tile(i, attrs, { sel, sub = "" } = {}) {
    const n = L.bottles(this.cat, i), k = this.cat.kinds[i.kind], count = k.u === "stk" ? Math.floor(i.left) : n;
    return `<button class="tile${sel ? " sel" : ""}" ${attrs} aria-pressed="${!!sel}" title="${esc(i.name)}"><span class="art${k.g === "fresh" ? " fruit" : ""}">${A.thing(k, i)}${count > 1 ? `<b class="x">×${count}</b>` : ""}${i.id.startsWith("mm-") ? '<b class="mm">MM</b>' : ""}${i.keep ? `<b class="lock" title="${this.t("keep")}">${icon("lock")}</b>` : ""}</span><span class="nm">${esc(i.name)}</span>${sub}</button>`;
  }
  shelfName(r) { return r.name || this.cat.shelves[r.id]?.[this.t.lang === "da" ? 0 : 1] || ""; }
  catName(c) { return this.cat.cats[c][this.t.lang]; }
  rows() { if (this._rowsFor !== this.s) { this._rowsFor = this.s; this._rows = S.layout(this.cat, this.s.bar.shelves, this.items); } return this._rows; }
  rack(r, n, all) {
    const { t, u } = this, list = r.items.filter((i) => i.left > 0), lift = u.lift, wine = r.id === "wine", bottles = ["strong", "liqueurs", "wine"].includes(r.id), name = esc(this.shelfName(r));
    const attr = (i) => (u.moving ? `data-a="${lift && lift !== i.id ? "putby" : "lift"}" data-v="${esc(i.id)}" draggable="true"` : S.isWine(this.cat, i) ? `data-a="about" data-v="${esc(i.id)}"` : `data-a="pick" data-v="${esc(i.id)}"`);
    const tools = u.moving ? `<span class="racktools">${lift ? `<button class="btn" data-a="putend" data-v="${esc(r.id)}">${t("put_here")}</button>` : `<button class="round s" data-a="rackup" data-v="${esc(r.id)}" aria-label="${t("rack_up")}: ${name}" ${n ? "" : "disabled"}>${icon("up")}</button><button class="round s" data-a="rackdown" data-v="${esc(r.id)}" aria-label="${t("rack_down")}: ${name}" ${n < all - 1 ? "" : "disabled"}>${icon("down")}</button><button class="round s" data-a="rackname" data-v="${esc(r.id)}" aria-label="${t("rack_name")}: ${name}">${icon("edit")}</button>`}</span>` : "";
    return `<section class="shelf${wine ? " wines" : ""}${u.moving ? " moving" : ""}" data-rack="${esc(r.id)}"><div class="row">${u.moving ? "" : `<button class="tile plus" data-a="add" data-v="${esc(r.id)}"><span class="art">${icon("plus")}</span><span class="nm">${t(list.length ? "add" : r.id === "mixers" ? "add_mixer" : r.id === "fresh" ? "add_fresh" : wine ? "add_wine" : "add_bottle")}</span></button>`}${list.map((i) => this.tile(i, attr(i), { sel: u.moving ? lift === i.id : u.sel.includes(i.id) })).join("")}</div><h2><span>${name}</span>${list.length && !u.moving ? `<em>${bottles ? list.reduce((a, i) => a + L.bottles(this.cat, i), 0) : list.length}</em>` : ""}${tools}${r.id === "fresh" || u.moving ? "" : stand(this.season().key)}</h2></section>`;
  }
  async saveRacks(shelves) { this.u.lift = ""; if (!(await this.send("shelves", { shelves }))) this.render(); }
  uses(r, kind) { return r.ing.some(([k]) => k !== "water" && (k === kind || this.cat.kinds[k].from?.[0] === kind || this.cat.kinds[k].alt?.includes(kind))); }
  selected() { const kinds = [...new Set(this.u.sel.map((id) => this.items.find((i) => i.id === id)?.kind).filter(Boolean))]; return { kinds, names: this.u.sel.map((id) => this.items.find((i) => i.id === id)?.name), list: this.recipes.filter((r) => kinds.every((k) => this.uses(r, k))) }; }
  and(list) { return list.length > 1 ? `${list.slice(0, -1).join(", ")} ${this.t.lang === "da" ? "og" : "and"} ${list.at(-1)}` : list[0] || ""; }
  bar() {
    const { t, u } = this, ready = this.ready();
    let say, more = "", mood = "idle";
    const held = this.items.filter((i) => u.sel.includes(i.id) && i.keep);
    if (u.moving) {
      const x = this.items.find((i) => i.id === u.lift); say = x ? t("move_to", { x: esc(x.name) }) : t("move_say"); mood = x ? "happy" : "idle";
      more = `<div class="acts">${x ? `<button class="btn ghost" data-a="lift" data-v="${esc(x.id)}">${t("cancel")}</button>` : `<button class="btn ghost" data-a="rackname">${icon("plus")} ${t("rack_new")}</button>`}<button class="btn" data-a="moving">${t("done")}</button></div>`;
    } else if (held.length) {
      say = t("keep_sel", { x: this.and(held.map((i) => esc(i.name))) }); mood = "puzzled"; more = `<div class="acts"><button class="btn ghost" data-a="clearsel">${t("clear_sel")}</button></div>`;
    } else if (u.sel.length) {
      const { names, list } = this.selected(), can = list.filter((r) => ready.includes(r)), near = list.filter((r) => L.plan(this.cat, this.items, r).missing.length === 1), x = this.and(names.map(esc));
      say = can.length ? t("with_sel", { x, n: this.drinksText(can.length) }) : `${t("no_sel", { x })} ${near.length ? t("almost_sel", { n: this.drinksText(near.length) }) : ""}`; mood = can.length ? "happy" : "puzzled";
      more = `<div class="picks">${(can.length ? can : near).slice(0, 4).map((r) => this.mini(r)).join("")}</div><div class="acts">${can.length + near.length ? `<button class="btn" data-a="seesel" data-v="${can.length ? "ready" : "almost"}">${t("see")}</button>` : ""}${u.sel.length === 1 ? `<button class="btn ghost" data-a="about" data-v="${esc(u.sel[0])}">${t("about")}</button>` : ""}<button class="btn ghost" data-a="clearsel">${t("clear_sel")}</button></div>`;
    } else {
      const pair = this.pairing(), old = pair ? null : this.first().find((x) => x.late >= 0.75 && x.days && x.drinks.length);
      const sea = this.season(), hi = sea.key ? `${sea.names.length ? t("hi_names", { x: esc(this.and(sea.names)) }) : t(`hi_${sea.key}`)} ` : "", tip = sea.key && !pair && !old ? seasonal(sea.key, ready).slice(0, 2) : [];
      say = `${hi || `${t(this.evening() ? "hello_night" : "hello_day")} `}${ready.length ? (ready.length === 1 ? t("can1") : t("can", { n: ready.length })) : t("can0")}`;
      if (pair) say += ` ${pair.bottle ? t("dinner_b", { d: esc(pair.dish), x: esc(pair.bottle.name) }) : t("dinner_d", { d: esc(pair.dish), x: esc(this.rn(pair.drinks[0])) })}`;
      if (old) say += ` ${t("first_say", { x: esc(old.item.name), n: old.days })}`;
      if (tip.length) say += ` ${t("sea_pick", { x: esc(this.rn(tip[0])) })}`;
      const picks = pair?.drinks || old?.drinks.slice(0, 2) || tip;
      more = ready.length ? `${picks.length ? `<div class="picks">${picks.map((r) => this.mini(r)).join("")}</div>` : ""}<div class="acts"><button class="btn" data-a="tab" data-v="ready">${t("see")}</button><span class="hint">${t("pick_hint")}</span></div>` : `<div class="acts"><button class="btn" data-a="add" data-v="bottles">${t("add_bottle")}</button><button class="btn ghost" data-a="paste">${t("paste")}</button></div>`;
    }
    const racks = this.rows(), shown = racks.filter((r) => u.moving || r.custom || ALWAYS.includes(r.id) || r.items.some((i) => i.left > 0));
    return `<div class="shelves" data-keep="racks">${shown.map((r) => this.rack(r, racks.indexOf(r), racks.length)).join("")}${u.moving ? "" : `<button class="chip mover" data-a="moving">${icon("move")} ${t("move")}</button>`}</div><aside class="host${u.moving ? " moving" : ""}"><div class="bubble">${this.s.bar.settings.keeper ? `<small class="who">${t("says", { x: esc(this.s.bar.settings.keeper) })}</small>` : ""}<p>${say}</p>${more}</div><span class="me" data-a="keeper" title="${t("k_pick")}">${this.man(mood)}</span></aside>`;
  }
  first() { return L.drinkFirst(this.cat, this.s.bar.items, this.ready(), L.today()); }
  buyTips() { if (this._tipsFor !== this.s) { this._tipsFor = this.s; this._basket = L.basketIdeas(this.cat, this.items, this.recipes); this._tips = L.buyNext(this.cat, this.items, this.recipes); } return this._tips; }
  // En ny bestilling fra en gæst
  arrived(before) {
    const known = new Set(before.map((w) => w.id)), w = this.s.bar.wishes.filter((x) => x.order && !known.has(x.id)).at(-1); if (!w) return;
    const r = w.recipe && this.recipe(w.recipe); this.toast(this.t("ordered", { x: w.who, y: r ? this.rn(r) : w.text }), null, 7000); navigator.vibrate?.(80); if (this.u.view === "board") this.chime();
  }
  mini(r) { return `<button class="mini" data-a="drink" data-v="${esc(r.id)}">${A.drink(r)}<span>${esc(this.rn(r))}</span></button>`; }
  units(r) { return L.units(this.cat, r); }
  card(r, p) {
    const rate = this.s.bar.ratings[r.id], pic = this.pics[rate?.photo];
    return `<button class="card${p.ok ? "" : " no"}" data-a="drink" data-v="${esc(r.id)}"><span class="pic">${A.photoOr(pic, A.drink(r))}</span><strong>${esc(this.rn(r))}</strong><small>${p.ok ? this.unitText(this.units(r)) : this.t("missing", { x: esc(this.and(p.missing.slice(0, 3).map((k) => kindText(this.t, this.cat, k)))) + (p.missing.length > 3 ? " …" : "") })}</small>${rate?.stars ? `<span class="stars">${this.stars(rate.stars)}</span>` : ""}</button>`;
  }
  stars(n) { return Array.from({ length: 5 }, (_, i) => `<i class="${i < n ? "on" : ""}">${icon("star", true)}</i>`).join(""); }
  drinks() {
    const { t, u } = this, all = this.recipes.map((r) => ({ r, p: L.plan(this.cat, this.items, r) })), rated = this.s.bar.ratings, sel = u.sel.length ? this.selected() : null;
    const tabs = { ready: (x) => x.p.ok, almost: (x) => x.p.missing.length === 1, all: () => true, mine: (x) => x.r.own || rated[x.r.id]?.stars };
    const q = L.norm(u.q), text = (r) => L.norm([r.name, r.en, ...r.ing.map((i) => (i[0] === "water" ? "" : `${this.cat.kinds[i[0]].da} ${this.cat.kinds[i[0]].en}`))].join(" "));
    const pool = all.filter((x) => tabs[u.tab](x) && (!sel || sel.list.includes(x.r)) && (!q || text(x.r).includes(q))), tags = ["classic", "fresh", "sour", "sweet", "bitter", "strong", "bubbly", "tropical", "coffee", "dessert", "hot", "shot", "party", "light", "zero"].map((g) => [g, pool.filter((x) => x.r.tags.includes(g)).length]).filter((g) => g[1]);
    if (u.tag && !tags.some((g) => g[0] === u.tag)) u.tag = "";
    const list = pool.filter((x) => !u.tag || x.r.tags.includes(u.tag)), by = { sort_name: () => 0, sort_weak: (a, b) => this.units(a.r) - this.units(b.r), sort_strong: (a, b) => this.units(b.r) - this.units(a.r), sort_best: (a, b) => (rated[b.r.id]?.stars || 0) - (rated[a.r.id]?.stars || 0) }[u.sort];
    list.sort((a, b) => by(a, b) || this.rn(a.r).localeCompare(this.rn(b.r), t.lang));
    return `<div class="bar2"><div class="seg">${Object.entries(tabs).map(([k, f]) => `<button data-a="tab" data-v="${k}" aria-pressed="${u.tab === k}">${t(k)} <em>${all.filter(f).length}</em></button>`).join("")}</div><label class="find">${icon("search")}<input id="q" type="search" value="${esc(u.q)}" placeholder="${t("search")}" aria-label="${t("search")}" autocomplete="off"></label></div>
      <div class="chips" data-keep="tags">${sel ? `<button class="chip on" data-a="clearsel">${esc(this.and(sel.names))} ${icon("x")}</button>` : ""}${tags.map(([g, n]) => `<button class="chip" data-a="tag" data-v="${g}" aria-pressed="${u.tag === g}">${t(`t_${g}`)} ${n}</button>`).join("")}<select id="sort" data-c="sort" aria-label="${t("sort_by")}">${["sort_name", "sort_weak", "sort_strong", "sort_best"].map((s) => `<option value="${s}" ${u.sort === s ? "selected" : ""}>${t(s)}</option>`).join("")}</select></div>
      ${u.tab === "mine" ? `<div class="acts own"><button class="btn" data-a="recipeedit">${icon("plus")} ${t("recipe_new")}</button><button class="btn ghost" data-a="getrecipe">${t("get_recipe")}</button></div>` : ""}${u.tab === "almost" && !sel && !q && this.buyTips()[0] ? `<div class="tip">${A.thing(this.cat.kinds[this.buyTips()[0].kind])}<p>${t("buy_tip", { x: esc(kindText(t, this.cat, this.buyTips()[0].kind)), n: this.buyTips()[0].ids.length })}</p><button class="btn" data-a="shop" data-v="${this.buyTips()[0].kind}">${icon("cart")} ${t("to_list")}</button></div>` : ""}
      ${list.length ? `<div class="cards">${list.map((x) => this.card(x.r, x.p)).join("")}</div>` : `<div class="none">${this.man("puzzled")}<p>${t(u.tab === "mine" ? "none_mine" : "none")}</p></div>`}`;
  }
  // ---- bland selv ----
  mixTotal() { return this.u.mix.reduce((s, [k, a]) => s + (this.cat.kinds[k].u === "cl" ? a : this.cat.kinds[k].u === "stk" ? a * (this.cat.kinds[k].cl || 0) : 0), 0); }
  mix() {
    const { t, u } = this, [key, groups] = SHELVES.find((s) => s[0] === u.mixTab), kinds = this.cat.kinds, own = this.shelfItems(groups);
    const list = u.mine ? own.map((i) => ({ kind: i.kind, item: i })).filter((x, i, a) => kinds[x.kind].g !== "fresh" || a.findIndex((y) => y.kind === x.kind) === i) : Object.keys(kinds).filter((k) => k !== "other" && groups.includes(kinds[k].g)).map((k) => ({ kind: k, item: { id: k, name: this.kind(k), kind: k, size: kinds[k].size, left: kinds[k].size } }));
    return `<div class="mixshelf"><div class="bar2"><div class="seg">${SHELVES.map(([k]) => `<button data-a="mixtab" data-v="${k}" aria-pressed="${key === k}">${t(k)}</button>`).join("")}</div><div class="seg"><button data-a="mine" data-v="1" aria-pressed="${u.mine}">${t("my_bottles")}</button><button data-a="mine" data-v="" aria-pressed="${!u.mine}">${t("everything")}</button></div></div>
      <div class="grid" data-keep="mix-${key}">${list.length ? list.map((x) => this.tile(x.item, `data-hold="${x.kind}"`)).join("") : `<p class="none">${t("empty_shelf")}</p>`}</div><p class="hint">${t("pour_hint")}</p></div>
      <div class="mixer"><div class="glassbox"><div class="stream" hidden></div>${A.shaker(this.mixTotal() / CAP, L.blend(this.cat, u.mix), false)}<output class="total">${this.nf(this.mixTotal())} cl</output></div><div class="mixside"><ul class="inmix">${this.mixRows()}</ul>
      <div class="acts"><button class="btn alt" data-hold="!shake" id="shakebtn">${this.shakeText()}</button><button class="btn alt" data-a="stir" aria-pressed="${u.stir}">${t(u.stir ? "stirred" : "stir")}</button></div><div class="acts"><button class="btn big" data-a="serve">${t("serve")}</button><button class="btn ghost" data-a="empty">${t("empty")}</button></div></div></div>`;
  }
  shakeText() { return this.u.shake ? this.t("shaken", { n: this.nf(this.u.shake, 0) }) : this.t("shake"); }
  mixAmount([k, a]) { const u = this.cat.kinds[k].u; return u === "cl" ? `${this.nf(a)} cl` : u === "stk" ? amountText(this.t, this.cat, [k, a]) : `${a}×`; }
  mixRows() {
    const { t, u } = this;
    return u.mix.length ? u.mix.map((m, i) => `<li><span class="dot" style="background:${this.cat.kinds[m[0]].col}"></span><span class="nm">${esc(this.kind(m[0]))}</span><button class="round s" data-a="less" data-v="${i}" aria-label="${t("less")} ${esc(this.kind(m[0]))}">${icon("minus")}</button><b>${this.mixAmount(m)}</b><button class="round s" data-a="more" data-v="${i}" aria-label="${t("more")} ${esc(this.kind(m[0]))}">${icon("plus")}</button></li>`).join("") : `<li class="hint">${t("nothing_in")}</li>`;
  }
  mixDraw() {
    const liq = this.$("#liq"), tot = this.mixTotal(); if (!liq) return;
    liq.setAttribute("y", 176 - 116 * Math.min(1, tot / CAP)); liq.setAttribute("fill", L.blend(this.cat, this.u.mix)); this.$(".total").textContent = `${this.nf(tot)} cl`; this.$(".inmix").innerHTML = this.mixRows();
  }
  mixAdd(kind, amount) {
    const row = this.u.mix.find((m) => m[0] === kind), k = this.cat.kinds[kind], vol = k.u === "cl" ? 1 : k.u === "stk" ? k.cl || 0 : 0;
    if (amount > 0 && vol && this.mixTotal() >= CAP - 0.01) { this.toast(this.t("full")); this.release(); return false; }
    const add = vol && amount > 0 ? Math.min(amount, (CAP - this.mixTotal()) / vol) : amount;
    if (row) row[1] = Math.max(0, L.round(row[1] + add)); else if (add > 0) this.u.mix.push([kind, L.round(add)]);
    this.u.mix = this.u.mix.filter((m) => m[1] > 0); return true;
  }
  step(kind) { const u = this.cat.kinds[kind].u; return u === "-" ? 1 : 0.5; }
  press(e) {
    this.skip = false; const b = e.target.closest?.("[data-hold]"); if (!b || e.button > 0 || this.holding) return;
    const kind = b.dataset.hold;
    if (kind === "!shake") {
      if (this.mixTotal() < 1) return this.toast(this.t("nothing_in"));
      const from = this.u.shake; this.u.fizz ||= this.u.mix.some((m) => this.cat.kinds[m[0]].fizz); this.holding = { kind, b }; this.$(".glassbox .shaker").classList.add("go");
      const run = (now) => { const h = this.holding; if (!h) return; h.t0 ??= now; this.u.shake = Math.min(30, from + (now - h.t0) / 1000); b.textContent = this.t("shaken", { n: this.nf(Math.floor(this.u.shake), 0) }); h.raf = requestAnimationFrame(run); };
      this.holding.raf = requestAnimationFrame(run); return;
    }
    if (this.cat.kinds[kind].u !== "cl") return; // frugt lægges i med et tryk
    this.holding = { kind, b, wait: setTimeout(() => {
      const h = this.holding; if (!h) return; h.pour = true; b.classList.add("pour"); const s = this.$(".stream"); s.hidden = false; s.style.background = this.cat.kinds[kind].col;
      const run = (now) => { if (this.holding !== h) return; const dt = Math.min(0.1, (now - (h.last ?? now)) / 1000); h.last = now; if (dt && !this.mixAdd(kind, dt * 2.4)) return; this.mixDraw(); h.raf = requestAnimationFrame(run); };
      h.raf = requestAnimationFrame(run);
    }, 180) };
  }
  release() {
    const h = this.holding; if (!h) return; this.holding = null; clearTimeout(h.wait); cancelAnimationFrame(h.raf); h.b.classList.remove("pour"); this.shadowRoot.querySelector(".glassbox .shaker")?.classList.remove("go");
    if (h.kind === "!shake") { this.u.shake = Math.max(this.u.shake < 1 ? 1 : 0, Math.round(this.u.shake)); this.skip = true; this.render(); return; }
    if (h.pour) { const s = this.$(".stream"); if (s) s.hidden = true; const row = this.u.mix.find((m) => m[0] === h.kind); if (row) row[1] = Math.max(0.5, Math.round(row[1] * 2) / 2); this.skip = true; this.mixDraw(); }
    if (this.late) { this.late = false; this.render(); }
  }
  // ---- hjulet ----
  wheelPool() {
    const { u } = this, rated = this.s.bar.ratings, wishes = this.s.bar.wishes;
    let list = { w_ready: () => this.ready(), w_fav: () => this.recipes.filter((r) => rated[r.id]?.stars >= 4), w_zero: () => this.recipes.filter((r) => r.tags.includes("zero")), w_all: () => this.recipes,
      w_wish: () => { const ids = new Set(); for (const w of wishes) if (w.recipe) ids.add(w.recipe); else L.suggest(this.cat, this.items, this.recipes, [w.text], 3).forEach((x) => ids.add(x.r.id)); return this.recipes.filter((r) => ids.has(r.id)); } }[u.src]();
    if (u.base) { const g = { rum: ["white_rum", "dark_rum", "overproof_rum"], whisky: ["bourbon", "scotch", "irish_whiskey"] }[u.base] || [u.base]; list = list.filter((r) => r.ing.some((i) => g.includes(i[0]))); }
    return list;
  }
  fillWheel(fresh) {
    const u = this.u, pool = this.wheelPool(), key = `${u.src}|${u.base}`;
    if (!fresh && u.wheel?.key === key && u.wheel.ids.length && u.wheel.ids.every((id) => pool.some((r) => r.id === id))) return;
    const late = new Set(this.s.bar.log.slice(-3).map((l) => l.recipe)), rest = pool.filter((r) => !late.has(r.id)), src = rest.length >= 4 ? rest : pool, ids = src.map((r) => [Math.random(), r.id]).sort((a, b) => a[0] - b[0]).slice(0, 10).map((x) => x[1]);
    u.wheel = { key, ids }; u.angle = 0;
  }
  wheel() {
    const { t, u } = this; this.fillWheel(); const list = u.wheel.ids.map((id) => this.recipe(id)).filter(Boolean);
    return `<div class="wheelbox">${list.length ? A.wheel(list, this.rn, u.angle) : `<div class="none">${this.man("puzzled")}<p>${t("w_none")}</p></div>`}</div><div class="wheelside"><div class="chips wrap">${["w_ready", "w_fav", "w_wish", "w_zero", "w_all"].map((s) => `<button class="chip" data-a="src" data-v="${s}" aria-pressed="${u.src === s}">${t(s)}</button>`).join("")}</div>
      <label class="pick">${t("w_only")}<select id="base" data-c="base"><option value="">${t("w_any")}</option>${[["gin", this.kind("gin")], ["rum", t.lang === "da" ? "Rom" : "Rum"], ["whisky", "Whisky"], ["vodka", this.kind("vodka")], ["tequila", this.kind("tequila")], ["cognac", this.kind("cognac")], ["aperol", "Aperol"], ["limoncello", "Limoncello"]].map(([k, n]) => `<option value="${k}" ${u.base === k ? "selected" : ""}>${esc(n)}</option>`).join("")}</select></label>
      <button class="btn big" data-a="spin" ${list.length ? "" : "disabled"}>${t("spin")}</button><button class="btn ghost" data-a="shuffle" ${this.wheelPool().length > 10 ? "" : "hidden"}>${t("shuffle")}</button></div>`;
  }
  spin() {
    const u = this.u, N = u.wheel.ids.length; if (!N || this.spinning) return;
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, i = Math.floor(Math.random() * N), a = 360 / N, off = (Math.random() - 0.5) * a * 0.7, to = u.angle - (u.angle % 360) + 360 * 6 - i * a + off, id = u.wheel.ids[i], disc = this.$("#disc");
    this.spinning = true; this.$('[data-a="spin"]').disabled = true; disc.style.transition = calm ? "none" : "transform 4.4s cubic-bezier(.12,.72,.1,1)"; disc.getBoundingClientRect(); disc.style.transform = `rotate(${to}deg)`;
    this.spinT = setTimeout(() => { this.spinning = false; u.angle = to; this.render(); this.openDrink(id, { wheel: true }); }, calm ? 50 : 4600);
  }
  // ---- ønsker ----
  wishes() {
    const { t, u } = this, W = this.s.bar.wishes, free = W.filter((w) => !w.recipe), P = this.s.bar.people || [], here = P.filter((p) => u.here?.has(p.id) && p.likes), wants = [...free.map((w) => w.text), ...here.map((p) => p.likes)], all = wants.length > 1 ? L.suggest(this.cat, this.items, this.recipes, wants, 3).filter((x) => x.s > 0) : [];
    return `<div class="wishform"><h2>${t("wish_title")}</h2><form data-a="wishadd"><input id="ww" name="who" maxlength="30" value="${esc(u.wishWho)}" placeholder="${t("wish_who")}" aria-label="${t("wish_who")}" autocomplete="off"><input id="wt" name="text" maxlength="140" value="${esc(u.wishText)}" placeholder="${t("wish_text")}" aria-label="${t("wish_title")}" autocomplete="off"><button class="btn">${t("wish_add")}</button></form><div class="chips wrap" aria-label="${t("quick")}">${[1, 2, 3, 4, 5, 6, 7, 8].map((n) => `<button class="chip" data-a="quick" data-v="${n}">${t(`q${n}`)}</button>`).join("")}</div>
      ${all.length ? `<div class="wish all"><h3>${t("together")}</h3><div class="picks">${all.map((x) => this.mini(x.r)).join("")}</div></div>` : ""}<div class="acts"><button class="btn ghost" data-a="party">${t("party")}</button>${this.s.guest ? `<button class="btn ghost" data-a="guests">${t("guests")}</button><button class="btn ghost" data-a="go" data-v="board">${t("board")}</button><button class="btn ghost" data-a="tasting">${t("ta")}</button>` : ""}${(this.s.bar.nights || []).length ? `<button class="btn ghost" data-a="bill">🧾 ${t("bill")}</button>` : ""}</div>
      <div class="people"><h3>${t("people")}</h3><div class="chips wrap">${P.map((p) => `<button class="chip" data-a="person" data-v="${esc(p.id)}" aria-pressed="${!!u.here?.has(p.id)}">${esc(p.name)}</button>`).join("")}<button class="chip" data-a="person">+ ${t("person_new")}</button></div></div></div>
      <div class="wishlist">${W.length ? W.map((w) => this.wishCard(w)).join("") : `<div class="none">${this.man("idle")}<p>${t("wish_none")}</p></div>`}</div>`;
  }
  wishCard(w) {
    const { t } = this, r = w.recipe && this.recipe(w.recipe), p = r && L.plan(this.cat, this.items, r), hits = r ? [] : L.suggest(this.cat, this.items, this.recipes, [w.text], 3).filter((x) => x.s > 0);
    return `<div class="wish"><button class="round s" data-a="wishdel" data-v="${esc(w.id)}" aria-label="${t("del")}">${icon("x")}</button><h3>${esc(w.who || t(r ? "wish_later" : "guest"))}${w.order ? ` <em>${t("order")}</em>` : ""}</h3><p>${esc(r ? this.rn(r) : w.text)}</p>${r ? `<div class="picks">${this.mini(r)}</div>${p.ok ? "" : `<p class="hint">${t("missing", { x: esc(this.and(p.missing.map((k) => kindText(t, this.cat, k)))) })}</p><button class="btn ghost" data-a="shop" data-v="${p.missing.join()}">${icon("cart")} ${t("to_list")}</button>`}` : hits.length ? `<div class="picks">${hits.map((x) => this.mini(x.r)).join("")}</div>` : `<p class="hint">${t("wish_nomatch")}</p>`}${w.order ? `<div class="acts"><button class="btn" data-a="served" data-v="${esc(w.id)}">${t("done_o")}</button></div>` : ""}</div>`;
  }
  // ---- barskærmen ----
  // Skærmen holdes tændt, og adressen får #board, så en tablet kan stå fast på den
  boardMode(on) {
    clearInterval(this.boardClock); if (this._hass) history.replaceState(history.state, "", on ? "#board" : location.pathname + location.search);
    if (!on) return this.unlock(); this.lock(); try { this.audio ||= new AudioContext(); this.audio.resume?.(); } catch { /* uden lyd */ }
    this.boardClock = setInterval(() => { if (this.u.view === "board" && !this.sheet) this.render(); }, 30000);
  }
  // Browseren slipper skærmen, når siden har været skjult, og Home Assistant kan tage panelet ud og sætte det ind igen
  awake() { if (this.u.view === "board") this.boardMode(true); else if (this.sheet?.type === "guide") this.lock(); }
  chime() { const a = this.audio; if (!a || a.state !== "running") return; [660, 880].forEach((f, i) => { const o = a.createOscillator(), g = a.createGain(), at = a.currentTime + i * 0.16; o.frequency.value = f; g.gain.setValueAtTime(0.0001, at); g.gain.exponentialRampToValueAtTime(0.25, at + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, at + 0.5); o.connect(g).connect(a.destination); o.start(at); o.stop(at + 0.55); }); }
  board() {
    const { t } = this, list = L.tickets(this.s.bar.wishes), wait = (w) => { const m = Math.floor((Date.now() - Date.parse(w.at)) / 6e4); return Number.isFinite(m) ? Math.max(0, m) : 0; };
    return `<div class="boardbar"><h2>${t("board")}</h2>${this.s.open ? "" : `<button class="btn big" data-a="open">${t("g_open")}</button>`}<button class="btn ghost" data-a="go" data-v="wishes">${t("board_exit")}</button></div>${list.length ? `<div class="board">${list.map((k) => {
      const r = k.recipe && this.recipe(k.recipe), n = k.rows.length, p = r && L.plan(this.cat, this.items, r, n), m = wait(k.rows[0]), ids = k.rows.map((w) => w.id).join();
      return `<article class="ticket${m >= 10 ? " old" : ""}"><div class="top">${r ? A.drink(r) : `<span>${icon("wish")}</span>`}<div><h3>${n > 1 ? `<span class="many">${n} ×</span> ` : ""}${esc(r ? this.rn(r) : k.rows[0].text)}</h3><p><b>${esc(this.and(k.rows.map((w) => w.who)))}</b></p><p class="hint">${m ? t("mins", { n: m }) : t("mins0")}</p></div></div>${r ? `<ul>${p.lines.filter((l) => l.ing[2] !== "opt").map((l) => `<li${p.missing.includes(l.ing[0]) && !l.via ? ' class="miss"' : ""}>${amountText(t, this.cat, l.ing, n)} ${esc(l.ing[0] === "water" ? t("hot_water") : kindText(t, this.cat, l.via || l.ing[0]))}</li>`).join("")}</ul>` : `<div class="picks">${L.suggest(this.cat, this.items, this.recipes, [k.rows[0].text], 2).filter((x) => x.s > 0).map((x) => this.mini(x.r)).join("")}</div>`}<div class="acts">${r ? `<button class="btn alt" data-a="boardmake" data-v="${ids}">${t("step_by")}</button>` : ""}<button class="btn big" data-a="served" data-v="${ids}">${icon("check")} ${t("done_o")}</button></div></article>`; }).join("")}</div>` : `<div class="none">${this.man("idle")}<p>${t("board_none")}</p></div>`}`;
  }
  // ---- gæsternes smag ----
  readPerson(s) { const f = this.shadowRoot.querySelector("form.person"); if (f) { s.name = f.elements.name.value; s.likes = f.elements.likes.value; } }
  s_person(s) {
    const { t } = this, p = (this.s.bar.people || []).find((x) => x.id === s.id), had = p ? Object.entries(p.had).map(([id, h]) => ({ r: this.recipe(id), ...h })).filter((x) => x.r).sort((a, b) => b.stars - a.stars || b.n - a.n) : [], tags = p ? L.tasteOf(this.recipes, p).filter((g) => t.has(`t_${g}`)) : [], tries = p ? L.forPerson(this.cat, this.items, this.recipes, p) : [];
    return `<h2>${p ? esc(p.name) : t("person_new")}</h2>${tags.length ? `<p class="tags">${t("person_taste", { x: tags.map((g) => t(`t_${g}`).toLowerCase()).join(", ") })}</p>` : ""}${p ? `<h3>${t("person_try", { x: esc(p.name) })}</h3>${tries.length ? `<div class="picks">${tries.map((r) => this.mini(r)).join("")}</div>` : `<p class="hint">${t("none_ready")}</p>`}` : ""}
      <form data-a="personsave" class="form person"><label>${t("name")}<input id="pn" name="name" maxlength="30" required autocomplete="off" value="${esc(s.name)}"></label><label>${t("likes")}<input id="pl" name="likes" maxlength="140" autocomplete="off" placeholder="${t("likes_ex")}" value="${esc(s.likes)}"></label>${p ? `<label class="check"><input type="checkbox" name="here" ${this.u.here?.has(p.id) ? "checked" : ""}> ${t("person_here")}</label>` : ""}<p class="hint">${t("person_note")}</p><div class="acts"><button class="btn big">${t("save")}</button>${p ? `<button type="button" class="btn ghost" data-a="persondel">${icon("trash")} ${t(s.sure ? "del_sure" : "del")}</button>` : ""}</div></form>
      ${had.length ? `<h3>${t("person_had")}</h3><ul class="had">${had.map((x) => `<li><span class="nm">${esc(this.rn(x.r))}${x.n ? ` <small>${t("times", { n: x.n })}</small>` : ""}</span><span class="rate">${[1, 2, 3, 4, 5].map((n) => `<button type="button" data-a="pstar" data-v="${esc(x.r.id)}:${n}" aria-label="${n}" aria-pressed="${n <= x.stars}">${icon("star", true)}</button>`).join("")}</span></li>`).join("")}</ul>` : ""}`;
  }
  // ---- tilbud ----
  offerBtn(kinds) { return this.s.links.offers && kinds.some((k) => this.u.offers?.[k] === undefined) ? `<button class="btn ghost" data-a="offers" data-v="${kinds.join()}">${this.t("offers")}</button>` : ""; }
  offerRows(kind) {
    const { t } = this, list = this.u.offers?.[kind]; if (list === undefined) return ""; if (list === null) return `<small class="hint">${t("offers_wait")}</small>`; if (!list.length) return `<small class="hint">${t("offers_none")}</small>`;
    return list.map((o) => { const d = o.until && new Date(`${o.until}T12:00`), text = `<b>${esc(this.nf(o.price, 2))} kr.</b> <u>${esc(o.store)}</u> · ${esc(o.name)}${o.size ? ` ${esc(o.size)}` : ""}${d && !Number.isNaN(+d) ? ` · ${t("offer_until", { d: d.toLocaleDateString(t.lang === "da" ? "da-DK" : "en-GB", { day: "numeric", month: "short" }) })}` : ""}`; return o.link ? `<a class="offer" href="${esc(o.link)}" target="_blank" rel="noopener noreferrer">${text}</a>` : `<span class="offer">${text}</span>`; }).join("");
  }
  // ---- aftenens regnskab ----
  // Hvad der blev drukket, mens baren var åben, og hvad hver skal betale, hvis I deler
  billOf(s) {
    const nights = [...(this.s.bar.nights || [])].reverse(), x = nights.find((n) => n.id === s.id) || nights[0]; if (!x) return null;
    s.id = x.id; const people = x.people || x.who.length || 1, total = x.worth + x.extra, named = x.who.reduce((a, w) => a + w.worth, 0);
    return { nights, x, people, total, each: total / people, rest: Math.max(0, x.worth - named), count: Object.values(x.drinks).reduce((a, b) => a + b, 0) };
  }
  billName(id) { const r = this.recipe(id); return id === "bottle" ? this.t("bill_bottle") : r ? this.rn(r) : this.t("bill_gone"); }
  billDay(x) { return new Date(x.from).toLocaleDateString(this.t.lang === "da" ? "da-DK" : "en-GB", { weekday: "long", day: "numeric", month: "long" }); }
  s_bill(s) {
    const { t } = this, b = this.billOf(s); if (!b) return `<h2>${t("bill")}</h2><p>${t("bill_none")}</p>`;
    const { x } = b, drinks = Object.entries(x.drinks).sort((p, q) => q[1] - p[1]), who = [...x.who].sort((p, q) => q.worth - p.worth || q.n - p.n);
    return `<h2>🧾 ${t("bill")}</h2><div class="form">${b.nights.length > 1 ? `<select id="bn" data-c="billpick" aria-label="${t("bill_pick")}">${b.nights.map((n) => `<option value="${esc(n.id)}" ${n === x ? "selected" : ""}>${esc(this.billDay(n))}${n.to ? "" : ` · ${t("bill_now")}`}</option>`).join("")}</select>` : `<p>${esc(this.billDay(x))}${x.to ? "" : ` · ${t("bill_now")}`}</p>`}</div>
      <div class="figs"><div><b>${this.nf(b.count)}</b><span>${t("y_drinks", { n: b.count })}</span></div><div><b>${esc(this.money(b.total))}</b><span>${t("bill_total")}</span></div><div><b>${esc(this.money(b.each))}</b><span>${t("bill_each")}</span></div></div>
      <div class="count"><span>${t("bill_people")}</span><button class="round s" data-a="billpeople" data-v="-1" aria-label="${t("less")}: ${t("bill_people")}">${icon("minus")}</button><b>${b.people}</b><button class="round s" data-a="billpeople" data-v="1" aria-label="${t("more")}: ${t("bill_people")}">${icon("plus")}</button></div>
      <div class="form"><label>${t("bill_extra")}<input id="bx" data-c="billextra" inputmode="decimal" value="${x.extra ? esc(this.plain(x.extra)) : ""}"></label></div>
      ${who.length ? `<h3>${t("bill_who")}</h3><ul class="ings">${who.map((w) => `<li style="display:block"><b>${esc(w.name)}</b> · ${this.nf(w.n)} ${t("y_drinks", { n: w.n })} · ${esc(this.money(w.worth))}</li>`).join("")}${b.rest >= 0.5 ? `<li style="display:block">${t("bill_rest")} · ${esc(this.money(b.rest))}</li>` : ""}</ul>` : ""}
      ${drinks.length ? `<h3>${t("bill_drinks")}</h3><ul class="ings">${drinks.map(([id, n]) => `<li style="display:block">${n} × ${esc(this.billName(id))}</li>`).join("")}</ul>` : ""}${this.billBuy(x)}<p class="hint">${t("bill_note")}</p>
      <div class="acts end"><button class="btn big" data-a="billcopy">${t("bill_copy")}</button><button class="btn ghost" data-a="billdel">${icon("trash")} ${t(s.sure ? "del_sure" : "del")}</button></div>`;
  }
  // Det, der blev hældt op af i aften, og som nu er tomt eller næsten tomt. MenuMate passer selv på sine varer.
  billLow(x) { return this.s.bar.items.filter((i) => (x.poured || {})[i.id] && L.isLow(this.cat, i, this.s.bar.settings.low)); }
  billBuy(x) {
    const { t } = this, low = this.billLow(x); if (!Object.keys(x.poured || {}).length) return "";
    return `<h3>${t("bill_buy")}</h3>${low.length ? `<ul class="ings">${low.map((i) => `<li style="display:block"><b>${esc(i.name)}</b> · ${t(i.left > 0 ? "bill_low" : "bill_empty")}</li>`).join("")}</ul><div class="acts"><button class="btn" data-a="billshop">${this.s.links.shopping ? `${icon("cart")} ${t("fest_list")}` : t("fest_copy")}</button></div>` : `<p>${t("bill_enough")}</p>`}`;
  }
  shopName(i) { return this.cat.kinds[i.kind].u !== "cl" || /\d\s*(cl|ml|l|liter)(?![\p{L}])/iu.test(i.name) ? i.name : `${i.name.slice(0, 68)} ${this.nf(i.size, 2)} cl`; }
  billText(s) {
    const { t } = this, b = this.billOf(s), { x } = b;
    return [`${this.s.bar.settings.name || "BarMate"} · ${this.billDay(x)}`, ...Object.entries(x.drinks).map(([id, n]) => `${n} × ${this.billName(id)}`), "", `${t("bill_total")}: ${this.money(b.total)}`, `${t("bill_split", { n: b.people })}: ${this.money(b.each)}`, ...(x.who.length ? ["", ...x.who.map((w) => `${w.name}: ${this.nf(w.n)} ${t("y_drinks", { n: w.n })} · ${this.money(w.worth)}`)] : [])].join("\n");
  }
  // Kun det, der er ændret, bliver sendt, og kun tallene bliver tegnet om. Ellers kunne to hurtige ændringer slette hinanden
  async billSave(s, change) {
    const b = this.billOf(s); if (!b) return; await this.send("split", { id: b.x.id, ...change }); if (this.sheet !== s || !this.billOf(s)) return;
    const o = this.$(".over"), fresh = document.createElement("div"); fresh.innerHTML = this.s_bill(s);
    for (const at of [".figs", ".count b"]) o.querySelector(at).innerHTML = fresh.querySelector(at).innerHTML;
  }
  // ---- årets bar ----
  money(v) { try { return v.toLocaleString(this.t.lang === "da" ? "da-DK" : "en-GB", { style: "currency", currency: this.backend.currency, maximumFractionDigits: 0 }); } catch { return this.nf(v, 0); } }
  s_year(s) {
    const { t } = this, all = this.s.bar.stats || {}, years = Object.keys(all).sort().reverse(), y = all[s.y] || all[(s.y = years[0])]; if (!y) return `<h2>${t("year")}</h2><p>${t("y_none")}</p>`;
    const n = Object.values(y.drinks).reduce((a, b) => a + b, 0), cl = Object.entries(y.cl).sort((a, b) => b[1] - a[1]), strong = cl.find(([k]) => ALCOHOL.includes(this.cat.kinds[k].g)), litres = cl.reduce((a, x) => a + x[1], 0) / 100, max = Math.max(1, ...y.months), month = (i, w) => new Date(2024, i, 1).toLocaleDateString(t.lang === "da" ? "da-DK" : "en-GB", { month: w }), top = Object.entries(y.drinks).map(([id, k]) => ({ r: this.recipe(id), k })).filter((x) => x.r).sort((a, b) => b.k - a.k || (a.r.id < b.r.id ? -1 : 1)).slice(0, 5), rated = this.s.bar.ratings, best = Object.keys(y.drinks).filter((id) => rated[id]?.stars >= 4 && this.recipe(id)).sort((a, b) => rated[b].stars - rated[a].stars || y.drinks[b] - y.drinks[a]).slice(0, 3);
    const row = (r, i, end) => `<li><button data-a="drink" data-v="${esc(r.id)}"><b>${i + 1}</b>${A.drink(r)}<strong>${esc(this.rn(r))}</strong><span>${end}</span></button></li>`;
    return `<h2>${t("year")} ${s.y}</h2>${years.length > 1 ? `<div class="seg">${years.map((k) => `<button data-a="yearpick" data-v="${k}" aria-pressed="${k === s.y}">${k}</button>`).join("")}</div>` : ""}<div class="figs"><div><b>${this.nf(n)}</b><span>${t("y_drinks", { n })}</span></div><div><b>${this.nf(litres)}</b><span>${t("y_litres")}</span></div>${y.worth ? `<div><b>${this.money(y.worth)}</b><span>${t("y_worth")}</span></div>` : ""}</div>
      ${top.length ? `<h3>${t("y_top")}</h3><ul class="rank">${top.map((x, i) => row(x.r, i, `${x.k} ×`)).join("")}</ul>` : ""}${best.length ? `<h3>${t("y_best")}</h3><ul class="rank">${best.map((id, i) => row(this.recipe(id), i, `<span class="stars">${this.stars(rated[id].stars)}</span>`)).join("")}</ul>` : ""}
      ${n ? `<div class="yearbar" role="img" aria-label="${t("y_month", { x: month(y.months.indexOf(max), "long") })}">${y.months.map((v, i) => `<div>${v || ""}<i style="height:${Math.round((v / max) * 70)}%"></i>${month(i, "narrow")}</div>`).join("")}</div><p>${t("y_month", { x: month(y.months.indexOf(max), "long") })}</p>` : ""}${strong ? `<p>${t("y_kind", { x: esc(this.kind(strong[0])), n: this.nf(strong[1] / 100) })}</p>` : ""}<p class="hint">${t("y_note")}</p>`;
  }
  // ---- lager ----
  stock() {
    const { t, u } = this, S = this.s.bar, limit = S.settings.low, low = S.items.filter((i) => L.isLow(this.cat, i, limit)), n = S.items.filter((i) => ALCOHOL.includes(this.cat.kinds[i.kind].g)).reduce((a, i) => a + L.bottles(this.cat, i), 0), value = S.items.reduce((a, i) => a + (i.price ? (i.left / i.size) * i.price : 0), 0), est = S.items.some((i) => i.est && i.left > 0), bare = S.items.filter((i) => i.price == null && i.left > 0 && ALCOHOL.includes(this.cat.kinds[i.kind].g)).length, buy = this.buyTips(), first = this.first(), loved = S.items.filter((i) => i.stars >= 4).sort((a, b) => b.stars - a.stars || a.name.localeCompare(b.name));
    // En knap for hver hylde, der er noget til. Under den er der en overskrift pr. kategori
    const every = this.shelfItems([...ALCOHOL, "mixer", "fresh"], true), groups = Object.keys(this.cat.cats).map((c) => [c, every.filter((i) => this.cat.kinds[i.kind].c === c)]).filter((g) => g[1].length);
    const shown = [["all", t("all")], ...(low.length ? [["low_only", t("low_only")]] : []), ...(loved.length ? [["loved", `★ ${t("w_fav")}`]] : []), ...Object.keys(this.cat.shelves).filter((s) => groups.some(([c]) => this.cat.cats[c].s === s)).map((s) => [s, this.shelfName({ id: s })])]; if (!shown.some((x) => x[0] === u.stockTab)) u.stockTab = "all";
    const rows = u.stockTab === "low_only" ? [[t("low_only"), low]] : u.stockTab === "loved" ? [[t("w_fav"), loved]] : u.stockTab === "all" ? shown.filter(([k]) => this.cat.shelves[k]).map(([k, name]) => [name, groups.filter(([c]) => this.cat.cats[c].s === k).flatMap(([, list]) => list)]) : groups.filter(([c]) => this.cat.cats[c].s === u.stockTab).map(([c, list]) => [this.catName(c), list]);
    const money = (v) => this.money(v);
    return `<div class="figs"><div><b>${n}</b><span>${t("k_bottles", { n })}</span></div>${value ? `<div><b>${est ? "ca. " : ""}${money(value)}</b><span>${t("k_value")}</span></div>` : ""}<div><b>${this.ready().length}</b><span>${t("k_ready", { n: this.ready().length })}</span></div><div class="${low.length ? "warn" : ""}"><b>${low.length}</b><span>${t("k_low", { n: low.length })}</span></div><div class="acts"><button class="btn" data-a="add" data-v="bottles">${icon("plus")} ${t("add")}</button>${bare ? `<button class="btn ghost" data-a="prices">${t(u.pricing ? "finding" : "find_value")} · ${t("no_price", { n: bare })}</button>` : ""}<button class="btn ghost" data-a="paste">${t("paste")}</button><button class="btn ghost" data-a="year">${t("year")}</button></div></div>
      ${S.items.length + this.s.kitchen.length ? `<div class="chips" data-keep="stock">${shown.map(([k, name]) => `<button class="chip" data-a="stocktab" data-v="${k}" aria-pressed="${u.stockTab === k}">${esc(name)}</button>`).join("")}</div>` : `<div class="none">${this.man("puzzled")}<p>${t("stock_none")}</p></div>`}
      ${this._basket ? `<details class="buy"><summary>${t("basket_idea", { n: this._basket.ids.length })}</summary><strong>${this._basket.kinds.map((kind) => esc(this.kind(kind))).join(" · ")}</strong><p class="hint">${t("basket_note")}</p><span class="links">${this._basket.ids.map((id) => `<button data-a="drink" data-v="${esc(id)}">${esc(this.rn(this.recipe(id)))}</button>`).join("")}</span></details>` : ""}
      <div class="stockgrid"><div>${rows.map(([k, list]) => `<section class="shelf open"><div class="row wrap">${list.map((i) => this.tile(i, `data-a="item" data-v="${esc(i.id)}"`, { sub: this.levelText(i, limit) })).join("")}</div><h2><span>${esc(k)}</span></h2></section>`).join("")}</div>
      ${buy.length || first.length ? `<div class="tips">${first.length ? `<aside class="buy"><h2>${t("first")}</h2>${first.map((x) => `<div class="buyrow">${A.thing(this.cat.kinds[x.item.kind], x.item)}<div><strong>${esc(x.item.name)}</strong><small${x.late >= 1 ? ' class="late"' : ""}>${x.days ? t("open_days", { n: x.days }) : t("open_today")}${x.late >= 1 ? ` · ${t("is_late")}` : ""}</small>${x.drinks.length ? `<span class="links">${x.drinks.map((r) => `<button data-a="drink" data-v="${esc(r.id)}">${esc(this.rn(r))}</button>`).join("")}</span>` : ""}</div></div>`).join("")}<p class="hint">${t("first_hint")}</p></aside>` : ""}${buy.length ? `<aside class="buy"><h2>${t("buy_next")}</h2>${buy.map((b) => `<div class="buyrow">${A.thing(this.cat.kinds[b.kind])}<div><strong>${esc(this.kind(b.kind))}</strong><small>${b.ids.length === 1 ? t("gives1") : t("gives", { n: b.ids.length })}</small><span class="links">${b.ids.slice(0, 3).map((id) => `<button data-a="drink" data-v="${esc(id)}">${esc(this.rn(this.recipe(id)))}</button>`).join("")}</span>${this.offerRows(b.kind)}</div><button class="round" data-a="shop" data-v="${b.kind}" aria-label="${t("to_list")}: ${esc(this.kind(b.kind))}">${icon("cart")}</button></div>`).join("")}${this.offerBtn(buy.map((b) => b.kind))}</aside>` : ""}</div>` : ""}</div>`;
  }
  levelText(i, limit) {
    const { t } = this, k = this.cat.kinds[i.kind], low = L.isLow(this.cat, i, limit);
    const n = L.bottles(this.cat, i), txt = i.left <= 0 ? t("out") : k.u === "cl" && n > 1 ? (ALCOHOL.includes(k.g) ? t("n_bottles", { n }) : t("u_stk", { n: this.nf(n) })) : k.u === "cl" ? (L.level(i) === 1 ? t("unopened") : t("left", { a: this.nf(i.left % i.size || i.size, 0), b: this.nf(i.size, 0) })) : k.u === "stk" ? t("u_stk", { n: this.nf(i.left) }) : t("have");
    return `<span class="lv${low ? " low" : ""}"${k.u === "cl" ? "" : ' style="visibility:hidden"'}><i style="width:${Math.round(L.level(i) * 100)}%"></i></span><small${low ? ' class="low"' : ""}>${txt}</small>`;
  }

  // ---- ark ovenpå ----
  open(sheet) { if (!this.sheet) this.from = this.shadowRoot.activeElement; this.sheet = sheet; this.drawSheet(true); }
  closeSheet() { clearInterval(this.clock); if (this.u.view !== "board") this.unlock(); this.sheet = null; const o = this.$(".over"); o.hidden = true; o.innerHTML = ""; this.from?.isConnected && this.from.focus({ preventScroll: true }); this.render(); }
  drawSheet(first) {
    const o = this.$(".over"), s = this.sheet, y = o.querySelector(".sheet")?.scrollTop || 0, had = this.shadowRoot.activeElement; if (!s) return;
    const mark = !first && had && o.contains(had) ? (had.id ? `#${had.id}` : ["a", "c"].filter((k) => had.dataset[k]).map((k) => `[data-${k}="${had.dataset[k]}"]${["v", "n", "k"].filter((x) => had.dataset[x] != null).map((x) => `[data-${x}="${CSS_escape(had.dataset[x])}"]`).join("")}`)[0]) : "";
    const body = this[`s_${s.type}`](s); if (body == null) return this.closeSheet();
    o.hidden = false; o.innerHTML = `<div class="sheet ${s.type}" role="dialog" aria-modal="true" tabindex="-1"><button class="round x" data-a="close" aria-label="${this.t("close")}">${icon("x")}</button>${body}</div>`;
    const sh = o.firstElementChild; if (first) sh.focus({ preventScroll: true }); else { sh.scrollTop = y; (mark && sh.querySelector(mark) || sh).focus({ preventScroll: true }); }
  }
  openDrink(id, extra = {}) { const prefer = {}, r = this.recipe(id); if (!r) return; for (const s of this.u.sel) { const i = this.items.find((x) => x.id === s); if (i) for (const [k] of r.ing) if (k === i.kind || this.cat.kinds[k]?.alt?.includes(i.kind)) prefer[k] ??= i.id; } this.open({ type: "drink", id, n: 1, prefer, ...extra }); }
  foodLine(x) { const f = L.goodWith(this.cat, x); return f ? `<p class="tags">${this.t("good", { x: this.t(`f_${f}`) })}</p>` : ""; }
  s_drink(s) {
    const { t } = this, r = this.recipe(s.id); if (!r) return null;
    const p = L.plan(this.cat, this.items, r, s.n, s.prefer), rate = this.s.bar.ratings[r.id], pic = this.pics[rate?.photo], u = L.units(this.cat, r, p.lines, this.items);
    return `${s.wheel ? `<p class="spoke">${t("w_result")}</p>` : ""}<div class="dhead"><div class="pic">${A.photoOr(pic, A.drink(r))}</div><div><h2>${esc(this.rn(r))}</h2><p title="${t("units_note")}">${this.unitText(u)}</p><p class="tags">${r.tags.filter((g) => t.has(`t_${g}`) && g !== "zero").map((g) => t(`t_${g}`)).join(" · ")}</p>${this.foodLine({ tags: r.tags })}${rate?.stars ? `<span class="stars">${this.stars(rate.stars)}</span>` : ""}${rate?.note ? `<p class="hint">${esc(rate.note)}</p>` : ""}</div></div>
      <ul class="ings">${p.lines.map(({ ing, via, items }) => { const k = via || ing[0], held = !via && this.items.find((i) => i.keep && i.kind === ing[0]), it = items?.length && this.items.find((i) => i.id === items[0]), miss = p.missing.includes(ing[0]) && !via, same = !via || via === ing[0] ? [] : [t("swap", { a: kindText(t, this.cat, ing[0]), b: this.kind(via) })], choice = it && this.cat.kinds[ing[0]].u === "cl" ? this.items.filter((i) => (i.kind === ing[0] || this.cat.kinds[ing[0]].alt?.includes(i.kind)) && this.cat.kinds[i.kind].u === "cl" && !i.keep && i.left >= ing[1] * s.n) : [];
        return `<li class="${miss ? "miss" : ""}">${ing[0] === "water" ? '<span class="thing"></span>' : A.thing(this.cat.kinds[k], it || {})}<span><b>${amountText(t, this.cat, ing, s.n)} ${esc(ing[0] === "water" ? t("hot_water") : kindText(t, this.cat, ing[0]))}</b>${choice.length > 1 ? `<select data-c="prefer" data-k="${ing[0]}" aria-label="${esc(this.kind(ing[0]))}">${choice.map((c) => `<option value="${esc(c.id)}" ${c.id === it.id ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select>` : `<small>${held ? esc(t("keep_miss", { x: held.name })) : miss ? t("missing", { x: "" }).trim() : same.length ? esc(same[0]) : it ? esc(it.name) : ing[2] === "opt" ? t("optional") : ing[2] === "gar" ? t("garnish") : ""}</small>`}</span></li>`; }).join("")}</ul>
      <div class="count"><span>${t("servings")}</span><button class="round s" data-a="fewer" aria-label="${t("less")}">${icon("minus")}</button><b>${s.n}</b><button class="round s" data-a="extra" aria-label="${t("more")}">${icon("plus")}</button></div>
      <div class="acts end">${p.ok ? `<button class="btn big" data-a="guide">${t("make")}</button>` : `<button class="btn big" data-a="shop" data-v="${p.missing.join()}">${icon("cart")} ${t("to_list")}</button><button class="btn ghost" data-a="guide">${t("make_anyway")}</button>`}${s.wheel ? `<button class="btn alt" data-a="respin">${t("spin")}</button>` : ""}<button class="btn ghost" data-a="want">${t("want")}</button><button class="btn ghost" data-a="recipeedit" data-v="${esc(r.id)}">${t(r.own ? "edit" : "recipe_copy")}</button>${r.own ? `<button class="btn ghost" data-a="share" data-v="${esc(r.id)}">${t("share")}</button><button class="btn ghost" data-a="recdel">${icon("trash")} ${t("del")}</button>` : ""}</div>`;
  }
  s_guide(s) {
    const { t } = this, r = this.recipe(s.id); if (!r) return null;
    if (s.at >= s.steps.length) return this.finishView(s, r);
    const x = s.steps[s.at], fill = (s.at + 1) / s.steps.length;
    return `<div class="prog"><i style="width:${fill * 100}%"></i></div><p class="hint">${esc(this.rn(r))} · ${t("step", { a: s.at + 1, b: s.steps.length })}</p><div class="stepart">${x.shaker ? this.man("shake") : x.glass ? A.drink(r, x.last ? 0.84 : Math.max(0.05, s.at / s.steps.length) * 0.8) : x.kind && x.kind !== "water" ? A.thing(this.cat.kinds[x.kind], x.item || {}) : A.drink(r, 0.5)}</div><h2 class="say">${esc(x.text)}</h2>${x.bottle ? `<p class="from">${esc(x.bottle)}</p>` : ""}${x.note ? `<p class="hint">${esc(x.note)}</p>` : ""}
      ${x.timer ? `<button class="btn alt clock" data-a="timer">${s.left == null ? `${t("timer")} · ${x.timer} s` : s.left > 0 ? `${s.left}` : t("again")}</button>` : ""}<div class="acts end"><button class="btn ghost" data-a="prev" ${s.at ? "" : "disabled"}>${t("back")}</button><button class="btn big" data-a="nextstep">${t(x.last ? "skol" : "next")}</button></div>`;
  }
  finishView(s, r) {
    const { t } = this, pic = s.photo || this.pics[this.s.bar.ratings[r.id]?.photo];
    return `<div class="dhead"><div class="pic">${A.photoOr(pic, A.drink(r))}</div><div><h2>${t("skol")} ${esc(this.rn(r))}</h2><p>${t("how_was")}</p><div class="rate">${[1, 2, 3, 4, 5].map((n) => `<button data-a="star" data-v="${n}" aria-label="${n}" aria-pressed="${n <= s.stars}">${icon("star", true)}</button>`).join("")}</div></div></div><div class="acts">${this.fileBtn("dphoto", t(pic ? "new_photo" : "add_photo"))}</div>${s.used.length ? `<label class="check"><input type="checkbox" data-c="take" ${s.take ? "checked" : ""}> ${t("take_stock")}</label>` : ""}${this.s.bar.people?.length ? `<p>${t("for_who")}</p><div class="chips wrap">${this.s.bar.people.map((p) => `<button class="chip" data-a="who" data-v="${esc(p.id)}" aria-pressed="${!!s.who?.includes(p.id)}">${esc(p.name)}</button>`).join("")}</div>` : ""}<div class="acts end"><button class="btn big" data-a="finish">${t("finish")}</button></div>`;
  }
  fileBtn(c, label) { return `<label class="btn ghost">${icon("camera")} ${label}<input type="file" accept="image/*" data-c="${c}" class="file"></label>`; }
  s_result(s) {
    const { t } = this, x = s.x, hit = x.match && this.recipe(x.match), near = x.near && this.recipe(x.near), name = hit ? esc(this.rn(hit)) : "";
    return `<div class="reaction">${this.man(x.mood)}<div><span class="stars">${this.stars(x.stars)}</span><h2>${t(`s_${x.say}`, { x: name, y: x.loose?.length ? esc(this.and(x.loose.map((k) => kindText(t, this.cat, k)))) : "" })}</h2>${near ? `<p>${t("looks_like", { x: esc(this.rn(near)) })}</p>` : ""}${x.total ? `<p class="hint">${this.nf(x.total)} cl · ${this.unitText(x.units)}</p>` : ""}</div></div>
      <div class="acts end">${hit ? `<button class="btn big" data-a="drink" data-v="${esc(hit.id)}">${t("make_real")}</button>` : x.stars >= 2 ? `<button class="btn big" data-a="savemix">${t("save_mix")}</button>` : ""}<button class="btn ${hit || x.stars >= 2 ? "alt" : "big"}" data-a="close">${t("try_again")}</button>${near ? `<button class="btn ghost" data-a="drink" data-v="${esc(near.id)}">${t("see_recipe")}: ${esc(this.rn(near))}</button>` : ""}<button class="btn ghost" data-a="pourout">${t("pour_out")}</button></div>`;
  }
  // ---- fest og gæster ----
  s_party(s) {
    const { t } = this, list = s.ids.map((id) => this.recipe(id)).filter(Boolean), p = list.length ? L.party(this.cat, this.items, list, s.guests, s.per) : null, ready = this.ready();
    const step = (key, label) => `<div class="count"><span>${t(label)}</span><button class="round s" data-a="partyn" data-v="${key}:-1" aria-label="${t("less")}: ${t(label)}">${icon("minus")}</button><b>${s[key]}</b><button class="round s" data-a="partyn" data-v="${key}:1" aria-label="${t("more")}: ${t(label)}">${icon("plus")}</button></div>`;
    const rest = this.recipes.filter((r) => !s.ids.includes(r.id)).sort((a, b) => ready.includes(b) - ready.includes(a) || this.rn(a).localeCompare(this.rn(b), t.lang));
    return `<h2>${t("party")}</h2><div class="steps2">${step("guests", "fest_guests")}${step("per", "fest_per")}</div><h3>${t("fest_menu")}</h3><div class="picks">${list.map((r) => `<button class="mini" data-a="partydel" data-v="${esc(r.id)}" aria-label="${t("del")}: ${esc(this.rn(r))}">${A.drink(r)}<span>${esc(this.rn(r))}</span>${icon("x")}</button>`).join("")}</div><div class="form"><select id="pa" data-c="partyadd" aria-label="${t("fest_more")}"><option value="">${t("fest_more")}</option>${rest.map((r) => `<option value="${esc(r.id)}">${esc(this.rn(r))}${ready.includes(r) ? " ✓" : ""}</option>`).join("")}</select></div>
      ${p ? `<p>${t("fest_total", { n: p.total })}: ${esc(this.and(p.servings.map((x) => `${x.n} ${this.rn(x.r)}`)))}${p.units ? ` · ${t("fest_units", { n: this.nf(p.units) })}` : ""}</p><h3>${t("fest_buy")}</h3>${p.buy.length ? "" : `<p>${t("fest_have")}</p>`}<ul class="ings">${p.buy.map((x) => `<li>${A.thing(this.cat.kinds[x.kind])}<span><b>${esc(this.buyText(x))}</b>${this.offerRows(x.kind)}</span></li>`).join("")}${p.ice ? `<li>${A.thing(this.cat.kinds.ice)}<span><b>${t("fest_ice", { n: p.ice })}</b></span></li>` : ""}</ul>${list.some((r) => r.tags.includes("zero")) ? "" : `<p class="hint">${t("fest_zero")}</p>`}<div class="acts end"><button class="btn big" data-a="partyshop">${this.s.links.shopping ? `${icon("cart")} ${t("fest_list")}` : t("fest_copy")}</button>${this.offerBtn(p.buy.map((x) => x.kind).slice(0, 20))}</div>` : `<p>${t("fest_none")}</p>`}`;
  }
  // "2 x Gin 70 cl" læses rigtigt af MenuMate
  buyText({ kind, n }) { const k = this.cat.kinds[kind], name = this.kind(kind); return k.u === "cl" ? `${n > 1 ? `${n} x ` : ""}${name} ${this.nf(k.size, 0)} cl` : k.u === "stk" ? `${this.t("pcs", { n })} ${kindText(this.t, this.cat, kind)}` : name; }
  startParty() {
    const rated = this.s.bar.ratings, ready = this.ready().filter((r) => !r.tags.includes("shot") && !r.tags.includes("hot")), by = (r) => rated[r.id]?.stars || 0, list = [...ready].sort((a, b) => by(b) - by(a) || (a.id < b.id ? -1 : 1));
    const strong = list.filter((r) => !r.tags.includes("zero")).slice(0, 2), zero = list.find((r) => r.tags.includes("zero")); this.open({ type: "party", guests: 8, per: 3, ids: [...strong, zero].filter(Boolean).map((r) => r.id) });
  }
  s_guests(s) {
    const { t } = this, G = this.s.guest, admin = this.backend.admin; if (!G) return null;
    if (!G.on) return `<h2>${t("guests")}</h2><p>${t("g_what")}</p><div class="acts end">${admin ? `<button class="btn big" data-a="gueston">${t("g_on")}</button>` : `<p class="hint">${t("g_admin")}</p>`}</div>`;
    const links = G.links.length ? G.links : [{ kind: "internal", url: location.origin + G.path }], link = links.find((l) => l.kind === s.kind) || links.at(-1); s.url = link.url;
    return `<h2>${t("guests")}</h2>${links.length > 1 ? `<div class="seg">${links.map((l) => `<button data-a="guestlink" data-v="${l.kind}" aria-pressed="${l === link}">${t(`g_${l.kind}`)}</button>`).join("")}</div>` : ""}<div class="qrbox">${qrSvg(link.url, t("guests"))}</div><p class="hint">${t(link.kind === "internal" ? "g_wifi" : "g_any")}</p><p>${t(this.s.open ? "g_ready" : "g_shut")}</p>
      <div class="acts end">${this.s.open ? "" : `<button class="btn big" data-a="open">${t("g_open")}</button>`}<button class="btn ghost" data-a="tvopen">📺 ${t("tv")}</button><button class="btn ghost" data-a="tasting">⭐ ${t("ta")}</button><button class="btn ghost" data-a="guestcopy">${t("g_copy")}</button>${admin ? `<button class="btn ghost" data-a="guestnew">${t(s.sure ? "g_new_sure" : "g_new")}</button><button class="btn ghost" data-a="guestoff">${t("g_off")}</button>` : ""}</div>${admin ? this.guestCard() : ""}`;
  }
  // Festskærmen: samme link som gæsterne, men lavet til et TV
  s_tv(s) {
    const { t } = this, G = this.s.guest; if (!G?.on) return null; const url = `${(s.url || location.origin + G.path)}/screen`; s.tv = url;
    return `<h2>${t("tv")}</h2><p>${t("tv_what")}</p><div class="qrbox">${qrSvg(url, t("tv"))}</div><p class="hint" style="overflow-wrap:anywhere;user-select:text">${esc(url)}</p><p class="hint">${t("tv_how")}</p><div class="acts end"><a class="btn big" href="${esc(url)}" target="_blank" rel="noopener">${t("tv_open")}</a><button class="btn ghost" data-a="tvcopy">${t("g_copy")}</button></div>`;
  }
  // ---- smagning ----
  s_newtasting(s) {
    const { t } = this, ready = [...this.ready()].sort((a, b) => this.rn(a).localeCompare(this.rn(b), t.lang));
    return `<h2>${t("ta")}</h2><p>${t("ta_what")}</p><form data-a="tastego" class="form"><label>${t("ta_name")}<input id="tn" name="name" maxlength="60" autocomplete="off" placeholder="${t("ta_name_ex")}" value="${esc(s.name || "")}"></label><label>${t("ta_list")}<textarea id="tl" name="list" rows="5" required placeholder="${esc(t("ta_list_ex"))}">${esc(s.list || "")}</textarea></label>${ready.length ? `<select id="tp" data-c="tastepick" aria-label="${t("ta_pick")}"><option value="">${t("ta_pick")}</option>${ready.map((r) => `<option>${esc(this.rn(r))}</option>`).join("")}</select>` : ""}<label class="check"><input type="checkbox" name="blind" ${s.blind ? "checked" : ""}> ${t("ta_blind")}</label><div class="acts end"><button class="btn big">${t("ta_start")}</button>${this.oldTastings()}</div></form>`;
  }
  oldTastings() { const n = (this.s.tastings || []).length; return n ? `<button type="button" class="btn ghost" data-a="tasted">🏆 ${this.t("ta_old")} (${n})</button>` : ""; }
  // De færdige smagninger med alles stjerner, så I kan købe vinderen igen
  s_tasted(s) {
    const { t } = this, rows = this.s.tastings || [], date = (d) => new Date(`${d}T12:00`).toLocaleDateString(t.lang === "da" ? "da-DK" : "en-GB", { day: "numeric", month: "long", year: "numeric" }), won = (x) => this.and(x.samples.filter((r) => r.won).map((r) => r.name));
    return `<h2>🏆 ${t("ta_old")}</h2>${rows.length ? "" : `<p>${t("ta_old_none")}</p>`}${rows.map((x) => `<details class="old"${s.show === x.id ? " open" : ""}><summary><span><b>${esc(x.name || t("ta"))}</b> · ${esc(date(x.day))}<br>🏆 ${esc(won(x))}</span></summary><ol>${x.samples.map((r) => `<li>${esc(r.name)}${r.votes ? ` · ★ ${this.nf(r.stars)} (${r.votes})` : ""}</li>`).join("")}</ol><button class="btn ghost" data-a="tasteforget" data-v="${esc(x.id)}">${t(s.show === x.id ? "ta_forget" : "del")}</button></details>`).join("")}
      <div class="acts end"><button class="btn big" data-a="tasting">${t("ta")}</button></div>`;
  }
  s_tasting(s) {
    const { t } = this, x = this.s.tasting, G = this.s.guest, admin = this.backend.admin; if (!x) return null;
    const won = x.samples.filter((r) => r.won).map((r) => r.name), name = (r) => esc(r.name || t("ta_glass", { n: r.n }));
    return `<h2>${esc(x.name || t("ta"))}</h2><p>${esc(x.done ? (won.length ? t(won.length > 1 ? "ta_share" : "ta_won", { x: this.and(won) }) : t("ta_nobody")) : t("ta_votes", { n: x.voters }))}</p>${G?.on ? "" : `<p>${t("ta_off")}</p>${admin ? `<div class="acts"><button class="btn" data-a="gueston">${t("g_on")}</button></div>` : `<p class="hint">${t("g_admin")}</p>`}`}<ul class="ings">${x.samples.map((r, n) => `<li style="display:block"><span><b>${x.done ? (r.won ? "🏆" : `${n + 1}.`) : `${r.n}.`} ${name(r)}</b>${x.done && r.votes ? ` · ★ ${this.nf(r.stars)} (${r.votes})` : ""}</span></li>`).join("")}</ul>
      <div class="acts end">${x.done ? `<button class="btn big" data-a="tastenew">${t("ta_again")}</button><button class="btn ghost" data-a="tasteoff">${t("ta_away")}</button>${this.oldTastings()}` : `<button class="btn big" data-a="tasteend">${t(s.sure ? "ta_sure" : "ta_end")}</button>${G?.on ? `<button class="btn ghost" data-a="guests">${t("ta_code")}</button>` : ""}`}</div>`;
  }
  // Hvad gæsterne må se, og hvor meget
  guestCard() {
    const { t } = this, S = this.s.bar.settings, on = (S.guest_menu || []).map((id) => this.recipe(id)).filter(Boolean), ready = this.ready(), max = S.guest_max || 0;
    const rest = this.recipes.filter((r) => !on.includes(r)).sort((a, b) => ready.includes(b) - ready.includes(a) || this.rn(a).localeCompare(this.rn(b), t.lang));
    return `<h3>${t("gm_menu")}</h3><p class="hint">${t(on.length ? "gm_some" : "gm_all")}</p>${on.length ? `<div class="picks">${on.map((r) => `<button class="mini" data-a="gmdel" data-v="${esc(r.id)}" aria-label="${t("del")}: ${esc(this.rn(r))}">${A.drink(r)}<span>${esc(this.rn(r))}${ready.includes(r) ? "" : ` (${t("missing", { x: "" }).trim().toLowerCase()})`}</span>${icon("x")}</button>`).join("")}</div>` : ""}<div class="form"><select id="gma" data-c="gmadd" aria-label="${t("gm_add")}"><option value="">${t("gm_add")}</option>${rest.map((r) => `<option value="${esc(r.id)}">${esc(this.rn(r))}${ready.includes(r) ? " ✓" : ""}</option>`).join("")}</select></div>
      <div class="count"><span>${t("gm_max")}</span><button class="round s" data-a="gmax" data-v="-1" aria-label="${t("less")}">${icon("minus")}</button><b>${max || t("gm_free")}</b><button class="round s" data-a="gmax" data-v="1" aria-label="${t("more")}">${icon("plus")}</button></div><p class="hint">${t("gm_hint")}</p>
      <div class="count"><span>💧 ${t("gm_water")}</span><button class="round s" data-a="gwater" data-v="-1" aria-label="${t("less")}">${icon("minus")}</button><b>${S.guest_water || t("gm_never")}</b><button class="round s" data-a="gwater" data-v="1" aria-label="${t("more")}">${icon("plus")}</button></div><p class="hint">${t("gm_water_hint")}</p>`;
  }
  // ---- egne opskrifter ----
  editRecipe(r, id) {
    const auto = !r; this.open({ type: "recipe", id: id || "", auto, r: r ? { ...r, tags: r.tags.filter((g) => g !== "zero"), ing: r.ing.map((i) => [...i]) } : { name: "", glass: "low", how: "shake", col: "#eebc62", tags: [], ing: [["gin", 4], ["lime_juice", 2]] } });
  }
  readForm(s) {
    const f = this.shadowRoot.querySelector("form.recipe"); if (!f) return; const g = (n) => f.elements[n]?.value, r = s.r;
    Object.assign(r, { name: g("name"), glass: g("glass"), how: g("how"), ing: r.ing.map((_, n) => { const kind = g(`kind${n}`), amount = L.num(g(`amt${n}`)), unit = g(`unit${n}`) || ""; return [kind, amount ?? "", g(`role${n}`) || "", unit]; }) });
    if (!s.auto) r.col = g("col"); else r.col = L.blend(this.cat, r.ing.filter((i) => i[1] > 0 && this.cat.kinds[i[0]]));
  }
  s_recipe(s) {
    const { t } = this, r = s.r, K = this.cat.kinds, opts = (list, sel, label) => list.map((x) => `<option value="${x}" ${x === sel ? "selected" : ""}>${esc(label(x))}</option>`).join("");
    if (s.auto) r.col = L.blend(this.cat, r.ing.filter((i) => i[1] > 0 && K[i[0]]));
    const rows = r.ing.map(([kind, amount, role, unit], n) => { const u = K[kind]?.u, name = kind === "water" ? t("hot_water") : this.kind(kind); return `<li><select name="kind${n}" data-c="ring" id="rk${n}" aria-label="${t("kind")}">${this.kindOptions(kind)}<option value="water" ${kind === "water" ? "selected" : ""}>${t("hot_water")}</option></select><input name="amt${n}" id="ra${n}" inputmode="decimal" value="${amount === "" ? "" : this.plain(amount)}" aria-label="${t("r_amount")}: ${esc(name)}">${u === "-" ? `<select name="unit${n}" id="ru${n}" aria-label="${t("r_unit")}: ${esc(name)}">${opts(L.UNITS.filter((x) => x !== "rim" || kind === "salt"), unit || L.PIECES[kind] || "stk", (x) => t(`un_${x}`))}</select>` : `<span class="unit">${t(u === "stk" ? "un_stk" : "un_cl")}</span>`}<select name="role${n}" id="rr${n}" aria-label="${t("r_role")}: ${esc(name)}">${opts(L.ROLES, role || "", (x) => t(`ro_${x}`))}</select><button type="button" class="round s" data-a="ringdel" data-v="${n}" aria-label="${t("del")}: ${esc(name)}">${icon("x")}</button></li>`; }).join("");
    return `<h2>${t(s.id ? "recipe_edit" : "recipe_new")}</h2><form data-a="recipesave" class="form recipe"><div class="dhead"><div class="pic">${A.drink(r)}</div><div class="fields"><label class="wide">${t("name")}<input id="rn" name="name" maxlength="60" required autocomplete="off" value="${esc(r.name)}"></label><label>${t("r_glass")}<select id="rg" name="glass" data-c="ring">${opts(L.GLASSES, r.glass, (x) => t(`gl_${x}`))}</select></label><label>${t("r_how")}<select id="rh" name="how">${opts(L.METHODS, r.how, (x) => t(`how_${x}`))}</select></label></div></div>
      <h3>${t("r_ing")}</h3><ul class="redit">${rows}</ul><div class="acts"><button type="button" class="btn ghost" data-a="ringadd">${icon("plus")} ${t("r_add")}</button></div><p class="hint">${t("r_hint")}</p>${r.ing.length && !r.ing.some((i) => K[i[0]]?.abv) ? `<p class="hint">${t("r_zero")}</p>` : ""}
      <label class="check"><input type="checkbox" name="auto" data-c="rauto" ${s.auto ? "checked" : ""}> ${t("r_col_auto")}</label>${s.auto ? "" : `<label>${t("r_col")}<input type="color" id="rc" name="col" data-c="ring" value="${r.col}"></label>`}<fieldset><legend>${t("r_tags")}</legend><div class="chips wrap">${L.MARKS.map((g) => `<button type="button" class="chip" data-a="rtag" data-v="${g}" aria-pressed="${r.tags.includes(g)}">${t(`t_${g}`)}</button>`).join("")}</div></fieldset><div class="acts end"><button class="btn big">${t("save")}</button></div></form>`;
  }
  shareText(r) { return `${r.name}\n${r.ing.map((i) => `${amountText(this.t, this.cat, i)} ${i[0] === "water" ? this.t("hot_water") : kindText(this.t, this.cat, i[0])}`).join("\n")}\n\n${L.writeRecipe(r)}`; }
  s_share(s) {
    const { t } = this, r = this.recipe(s.id); if (!r) return null; let code; try { code = qrSvg(L.writeRecipe(r), esc(this.rn(r))); } catch { /* for lang til en kode */ }
    return `<h2>${t("share")}: ${esc(this.rn(r))}</h2>${code ? `<div class="qrbox">${code}</div>` : `<p>${t("share_long")}</p>`}<p class="hint">${t("share_what")}</p><div class="acts end">${navigator.share ? `<button class="btn big" data-a="sharesend">${t("share_send")}</button>` : ""}<button class="btn ${navigator.share ? "ghost" : "big"}" data-a="sharecopy">${t("share_copy")}</button></div>`;
  }
  s_getrecipe(s) { const { t } = this; return `<h2>${t("get_recipe")}</h2><p class="hint">${t("get_hint")}</p><form data-a="getgo" class="form"><textarea id="gr" name="text" rows="6" aria-label="${t("get_recipe")}">${esc(s.text || "")}</textarea><div class="acts"><button class="btn big">${t("get_go")}</button>${appScanner(this._hass) ? `<button type="button" class="btn ghost" data-a="codeapp" data-v="qr">${t("get_scan")}</button>` : canReadQr() ? this.fileBtn("qrphoto", t("get_scan")) : ""}</div></form>`; }
  gotRecipe(text) { const r = L.readRecipe(this.cat, text); if (!r) return this.toast(this.t("e_share"), null, 5000); this.editRecipe(r); }
  // ---- stregkode ----
  s_code(s) {
    const { t } = this;
    const link = s.link && this.s.bar.items.find((i) => i.id === s.link);
    return `<h2>${link ? t("code_of", { x: esc(link.name) }) : t("code_scan")}</h2><div class="scanbox">${appScanner(this._hass) ? `<button class="btn" data-a="codeapp">${icon("camera")} ${t(s.busy ? "code_wait" : "code_scan")}</button>` : this.fileBtn("codephoto", t(s.busy ? "code_wait" : "code_scan"))}</div><form data-a="codefind" class="form"><label>${t("code_type")}<input id="cn" name="code" inputmode="numeric" autocomplete="off" maxlength="20" value="${esc(s.code || "")}" required></label><div class="acts"><button class="btn big">${t(link ? "save" : "code_find")}</button>${link ? `<button type="button" class="btn ghost" data-a="close">${t("skip")}</button>` : this.canScan() ? `<button type="button" class="btn ghost" data-a="photos">${t("no_code")}</button>` : ""}</div></form>${link ? "" : `<p class="hint">${t("code_hint")}</p>`}`;
  }
  async findCode(text) {
    const { t } = this, s = this.sheet, code = cleanCode(text); if (!code) return this.toast(t("e_code"), null, 5000);
    if (s.link) { // koden hører til en flaske, der lige er gemt
      const item = this.s.bar.items.find((i) => i.id === s.link); if (item && (await this.send("items", { items: [{ ...item, code }] }))) { this.closeSheet(); this.toast(t("code_linked"), null, 5000); } return;
    }
    const own = this.s.bar.items.filter((i) => i.code === code).sort((a, b) => !!a.keep - !!b.keep)[0];
    if (own) { this.editItem({ ...own, left: L.round((this.cat.kinds[own.kind].u === "-" ? 0 : own.left) + own.size) }); return this.toast(t("code_more"), null, 6000); }
    s.busy = true; s.code = code; this.drawSheet(); let r; try { r = await this.backend.do("barcode", { code }); } catch (e) { this.fail(e); }
    s.busy = false; if (this.sheet !== s) return; if (!r) return this.drawSheet();
    if (r.item) return this.editItem({ ...r.item, code }); this.editItem({ name: "", kind: "other", size: 70, left: 70, code }); this.sheet.unknown = true; this.drawSheet(); this.shadowRoot.getElementById("in")?.focus();
  }
  s_savemix() { const { t, u } = this; return `<h2>${t("mix_name")}</h2><div class="dhead"><div class="pic">${A.drink(L.mixRecipe(this.cat, u.mix, u, "x", ""))}</div><form data-a="mixsave" class="form"><input id="mixname" name="name" maxlength="60" required autocomplete="off" aria-label="${t("name")}"><button class="btn big">${t("save")}</button></form></div>`; }
  kindOptions(sel) { return Object.keys(this.cat.cats).map((c) => `<optgroup label="${esc(this.catName(c))}">${Object.entries(this.cat.kinds).filter(([, k]) => k.c === c).map(([k]) => `<option value="${k}" ${k === sel ? "selected" : ""}>${esc(this.kind(k))}</option>`).join("")}</optgroup>`).join(""); }
  s_item(s) {
    const { t } = this, i = s.item, k = this.cat.kinds[i.kind], pic = s.photo || this.pics[i.photo];
    if (i.id?.startsWith("mm-")) return `<div class="dhead"><div class="pic">${A.thing(k, i)}</div><div><h2>${esc(i.text || i.name)}</h2><p>${t("mm_item")}</p></div></div>${this.backend.admin ? `<div class="acts end"><button class="btn ghost" data-a="mmhide" data-v="${esc(i.id)}">${t("mm_hide")}</button></div>` : ""}`;
    return `<h2>${t(i.id ? "stock" : "new_item")}</h2>${s.unknown ? `<div class="tip lab"><p>${t("code_new")}</p>${this.canScan() ? `<button class="btn" data-a="photos" data-v="code">${icon("camera")} ${t("label_photo")}</button>` : ""}</div>` : i.check?.length ? `<div class="tip lab"><p>${t("check_it", { x: this.and(i.check.map((c) => t({ size: "f_size", name: "f_name", kind: "f_kind", abv: "f_abv" }[c]))) })}</p></div>` : ""}<form data-a="itemsave" class="form item"><div class="pic">${A.photoOr(pic, A.thing(k, { ...i, left: s.count > 0 ? s.lvl * i.size : 0 }))}</div><div class="fields">${L.goodWith(this.cat, { kind: i.kind }) ? `<div class="wide">${this.foodLine({ kind: i.kind })}</div>` : ""}<label class="wide">${t("name")}<input id="in" name="name" maxlength="80" value="${esc(i.name || "")}" required autocomplete="off"></label><label class="wide">${t("kind")}<select id="ik" name="kind" data-c="kind">${this.kindOptions(i.kind)}</select></label>
      ${k.u === "cl" ? `<label>${t("size")}<input id="is" name="size" inputmode="decimal" value="${this.plain(i.size)}"></label><label>${t("count")}<input id="ic" name="count" inputmode="numeric" value="${s.count}"></label><label class="wide">${t("open")} <output id="lvo">${Math.round(s.lvl * 100)} %</output><input id="il" name="lvl" type="range" min="0" max="100" step="1" value="${Math.round(s.lvl * 100)}"></label>${s.lvl < 1 && s.count > 0 ? `<label>${t("opened")}<input id="io" name="opened" type="date" max="${L.today()}" value="${esc(i.opened || "")}"></label>` : ""}<label>${t("price")}${i.est ? ` (${t("est")})` : ""}<input id="ip" name="price" inputmode="decimal" value="${i.price != null ? this.plain(i.price) : ""}"></label>${k.abv ? `<label>${t("abv")}<input id="ia" name="abv" inputmode="decimal" value="${this.plain(i.abv ?? k.abv)}"></label>` : ""}` : k.u === "stk" ? `<label>${t("amount")}<input id="ic" name="count" inputmode="decimal" value="${this.plain(s.count)}"></label>` : `<label class="check wide"><input type="checkbox" name="there" ${s.count > 0 ? "checked" : ""}> ${t("is_there")}</label>`}${k.u === "cl" ? `<label class="check wide"><input type="checkbox" name="keep" ${i.keep ? "checked" : ""}><span>${t("keep")}<small class="hint">${t("keep_hint")}</small></span></label>` : ""}${k.u === "cl" ? `<details class="wide more" ${s.more || ["from", "grape", "year", "about", "note"].some((f) => i[f]) ? "open" : ""}><summary>${t("more_info")}</summary><div class="fields"><label>${t("from")}<input name="from" maxlength="60" value="${esc(i.from || "")}" autocomplete="off"></label>${k.g === "wine" ? `<label>${t("vintage")}<input name="year" inputmode="numeric" maxlength="4" value="${i.year || ""}" autocomplete="off"></label><label class="wide">${t("grape")}<input name="grape" maxlength="80" value="${esc(i.grape || "")}" autocomplete="off"></label>` : ""}<label class="wide">${t("label_says")}<textarea name="about" rows="2" maxlength="400">${esc(i.about || "")}</textarea></label><label class="wide">${t("my_note")}<textarea name="note" rows="2" maxlength="300">${esc(i.note || "")}</textarea></label></div></details>` : ""}</div>
      <div class="acts end"><button class="btn big">${t("save")}</button>${this.fileBtn("iphoto", t(pic ? "new_photo" : "add_photo"))}${i.id && !i.code && k.u === "cl" ? `<button type="button" class="btn ghost" data-a="codelink" data-v="${esc(i.id)}">${t("code_add")}</button>` : ""}${i.id ? `<button type="button" class="btn ghost" data-a="itemdel">${icon("trash")} ${t(s.sure ? "del_sure" : "del")}</button>` : ""}</div></form>`;
  }
  canScan() { return this.s.links.ai.length > 0 && !!this.s.bar.settings.ai; }
  plain(n) { return String(n).replace(".", this.t.lang === "da" ? "," : "."); }
  s_add(s) {
    const { t } = this;
    if (!["mixers", "fresh"].includes(s.shelf)) {
      const cats = Object.keys(this.cat.cats).filter((c) => !["mixers", "fresh"].includes(this.cat.cats[c].s)), home = cats.filter((c) => this.cat.cats[c].s === s.shelf), list = home.length ? home : cats, now = list.includes(s.cat) ? s.cat : "";
      return `<h2>${t(s.shelf === "wine" ? "add_wine" : "add_bottle")}</h2><div class="scanbox"><button class="btn" data-a="code">${icon("camera")} ${t("code_scan")}</button><button class="btn alt" data-a="photos">${icon("camera")} ${t("scan")}</button><p class="hint">${t("scan_hint")}</p></div><form data-a="addname" class="form"><label class="wide">${t("name")}<input id="an" name="name" maxlength="80" value="${esc(s.name || "")}" placeholder="${s.shelf === "wine" ? "Rioja, Chablis, Prosecco…" : "Tanqueray, Aperol, Baileys…"}" autocomplete="off" required></label><button class="btn big">${t("next")}</button></form><div class="hits" aria-live="polite">${this.hits(s)}</div>
      <h3>${t("pick_kind")}</h3><div class="chips wrap">${list.map((c) => `<button class="chip" data-a="addcat" data-v="${c}" aria-pressed="${now === c}">${esc(this.catName(c))}</button>`).join("")}</div>${now ? `<div class="ticks">${Object.entries(this.cat.kinds).filter(([, k]) => k.c === now).map(([key, k]) => `<div class="tickw"><button class="tile" data-a="addkind" data-v="${key}"><span class="art">${A.thing(k)}</span><span class="nm">${esc(this.kind(key))}</span></button></div>`).join("")}</div>` : ""}<div class="acts end"><button class="btn ghost" data-a="paste">${t("paste")}</button></div>`;
    }
    const mine = this.s.bar.items, cats = Object.keys(this.cat.cats).filter((c) => this.cat.cats[c].s === s.shelf);
    return `<h2>${t(s.shelf === "mixers" ? "add_mixer" : "add_fresh")}</h2><p class="hint">${t("tick")}</p>${s.shelf === "mixers" ? `<div class="acts"><button class="btn alt" data-a="code">${t("code_scan")}</button></div>` : ""}${cats.map((c) => `<h3>${esc(this.catName(c))}</h3><div class="ticks">${Object.entries(this.cat.kinds).filter(([key, k]) => k.c === c && key !== "other").map(([key, k]) => { const have = mine.filter((i) => i.kind === key && i.left > 0), n = have.reduce((a, i) => a + i.left, 0); return `<div class="tickw"><button class="tile${have.length ? " sel" : ""}" data-a="tick" data-v="${key}" aria-pressed="${!!have.length}"><span class="art">${A.thing(k)}</span><span class="nm">${esc(this.kind(key))}</span></button>${k.u === "stk" && n ? `<span class="count"><button class="round s" data-a="one" data-v="${key}:-1" aria-label="${t("less")}">${icon("minus")}</button><b>${this.nf(n)}</b><button class="round s" data-a="one" data-v="${key}:1" aria-label="${t("more")}">${icon("plus")}</button></span>` : ""}</div>`; }).join("")}</div>`).join("")}<div class="acts end"><button class="btn big" data-a="close">${t("done")}</button></div>`;
  }
  hits(s) { return (s.hits || []).map((x, n) => `<button type="button" data-a="hit" data-v="${n}">${A.thing(this.cat.kinds[x.kind], x)}<span><b>${esc(x.name)}</b><small>${[esc(this.kind(x.kind)), `${this.nf(x.size)} cl`, x.abv && `${this.nf(x.abv)} %`].filter(Boolean).join(" · ")}</small></span></button>`).join(""); }
  // Fotos af én flaske fra flere sider eller af flere flasker
  s_photos(s) {
    const { t } = this, slot = (n, label) => `<div class="shot">${s.pics[n] ? `<img src="${s.pics[n].small}" alt="${esc(label)}"><button class="round s" data-a="picdel" data-v="${n}" aria-label="${t("del")}: ${esc(label)}">${icon("trash")}</button>` : `<label class="empty">${icon("camera")}<span>${label}</span><input type="file" accept="image/*" data-c="shot" class="file"${s.one ? "" : " multiple"}></label>`}</div>`;
    const shots = s.one ? [slot(0, t("front")), slot(1, t("backside")), ...(s.pics.length > 1 ? [slot(2, t("side"))] : [])] : [...s.pics.map((_, n) => slot(n, t("photo_n", { n: n + 1 }))), ...(s.pics.length < 6 ? [slot(s.pics.length, t("photo_add"))] : [])];
    return `<h2>${t("scan")}</h2>${s.code ? "" : `<div class="seg"><button data-a="picone" data-v="1" aria-pressed="${s.one}">${t("one_bottle")}</button><button data-a="picone" data-v="" aria-pressed="${!s.one}">${t("many_bottles")}</button></div>`}<p>${t(s.one ? "one_hint" : "many_hint")}</p><div class="shots">${shots.join("")}</div><div class="acts end"><button class="btn big" data-a="picread" ${s.pics.length && !s.busy ? "" : "disabled"}>${s.busy ? (s.one ? t("scanning") : t("reading_n", { a: s.at, b: s.pics.length })) : t("read_label")}</button><button class="btn ghost" data-a="${s.code ? "typein" : "close"}">${t(s.code ? "type_in" : "cancel")}</button></div><p class="hint">${t("photo_tip")}</p>`;
  }
  async readPhotos(s) {
    const { t } = this; if (!this.canScan()) return this.toast(t("e_no_ai"), null, 6000);
    const known = (x) => this.s.bar.items.some((i) => i.left > 0 && L.norm(i.name) === L.norm(x.name)), found = []; let err; s.busy = true;
    for (const [n, group] of (s.one ? [s.pics] : s.pics.map((p) => [p])).entries()) {
      s.at = n + 1; this.drawSheet();
      try { for (const x of await this.backend.scan(group.map((p) => p.big), s.one)) { const same = found.find((f) => L.norm(f.name) === L.norm(x.name) && f.size === x.size); if (same) same.left = Math.max(same.left, x.left); else found.push(x); } } catch (e) { err = e; }
      if (this.sheet !== s) return;
    }
    s.busy = false; if (!found.length) { this.drawSheet(); return err && this.fail(err); }
    if (s.one || (found.length === 1 && !known(found[0]))) { const small = s.pics[0].small; this.editItem({ ...found[0], ...(s.code ? { code: s.code } : {}) }); this.sheet.photo = small; this.sheet.shot = true; this.drawSheet(); return this.toast(t("label_ok"), null, 6000); }
    this.open({ type: "found", list: found.map((x) => ({ ...x, known: known(x), on: !known(x) })) });
  }
  // Efter en ny flaske: lær stregkoden, eller tag den næste
  s_saved(s) {
    const { t } = this;
    return s.link ? `<h2>${t("link_title")}</h2><p>${t("link_text", { x: esc(s.name) })}</p><div class="acts end"><button class="btn big" data-a="codelink" data-v="${esc(s.id)}">${icon("camera")} ${t("code_scan")}</button><button class="btn ghost" data-a="close">${t("skip")}</button></div>` : `<h2>${t("saved")}</h2><p>${t("next_text", { x: esc(s.name) })}</p><div class="acts end"><button class="btn big" data-a="code">${icon("camera")} ${t("scan_next")}</button><button class="btn ghost" data-a="close">${t("done")}</button></div>`;
  }
  s_rack(s) {
    const { t } = this, r = this.rows().find((x) => x.id === s.id);
    return `<h2>${t(r ? "rack_name" : "rack_new")}</h2><form data-a="racksave" class="form"><label class="wide">${t("name")}<input id="rn" name="name" maxlength="30" value="${esc(s.name ?? (r ? this.shelfName(r) : ""))}" placeholder="${t("rack_ex")}" autocomplete="off" required></label><div class="acts end"><button class="btn big">${t("save")}</button>${r?.custom ? `<button type="button" class="btn ghost" data-a="rackdel" data-v="${esc(r.id)}">${icon("trash")} ${t("del")}</button>` : ""}</div>${r?.custom ? `<p class="hint">${t("rack_del_hint")}</p>` : ""}</form>`;
  }
  // Alt om én flaske: hvad den er, hvad den er god til, og hvornår den skal drikkes
  s_about(s) {
    const { t } = this, i = this.items.find((x) => x.id === s.id); if (!i) return null;
    const k = this.cat.kinds[i.kind], w = S.wineInfo(this.cat, i, new Date().getFullYear()), da = t.lang === "da", mm = i.id.startsWith("mm-"), n = this.recipes.filter((r) => this.uses(r, i.kind)).length, fact = (label, value) => (value ? `<dt>${t(label)}</dt><dd>${value}</dd>` : "");
    return `<div class="dhead"><div class="pic">${A.photoOr(this.pics[i.photo], A.thing(k, i))}</div><div><h2>${esc(i.name)}</h2><p>${[esc(this.kind(i.kind)), i.from && esc(i.from), w?.year].filter(Boolean).join(" · ")}</p>${mm ? `<p class="hint">${t("mm_item")}</p>` : `<div class="rate small">${[1, 2, 3, 4, 5].map((x) => `<button data-a="istar" data-v="${x}" aria-label="${x}" aria-pressed="${(i.stars || 0) >= x}">${icon("star", true)}</button>`).join("")}</div>`}</div></div>
      ${w ? `<p>${esc(w[t.lang])}</p>` : ""}<dl class="facts">${w ? fact("good_with", esc(w.food[da ? 0 : 1])) + fact("serve_at", `${w.temp} °C`) + fact("drink_when", w.year ? `<span class="when ${w.state}">${t(`w_${w.state}`)}</span> ${w.first}–${w.last}` : t("w_keep", { a: w.keep[0], b: w.keep[1] })) : fact("good_with", L.goodWith(this.cat, { kind: i.kind }) && t(`f_${L.goodWith(this.cat, { kind: i.kind })}`))}${fact("grape", esc(i.grape || ""))}${fact("strength", i.abv ? `${this.nf(i.abv)} %` : k.abv ? t("about_abv", { n: this.nf(k.abv) }) : "")}${fact("in_stock", k.u === "cl" ? `${t(L.bottles(this.cat, i) === 1 ? "one_btl" : "n_bottles", { n: L.bottles(this.cat, i) })}, ${this.nf(i.left, 0)} cl` : "")}${fact("price", i.price != null ? `${i.est ? "ca. " : ""}${this.money(i.price)}` : "")}${fact("label_says", esc(i.about || ""))}${fact("my_note", esc(i.note || ""))}</dl>${w ? `<p class="hint">${t(w.known ? "w_guide" : "w_general")}</p>` : ""}
      <div class="acts end">${mm ? "" : `<button class="btn" data-a="item" data-v="${esc(i.id)}">${t("edit")}</button>`}${w && !mm && !i.keep ? `<button class="btn alt" data-a="drank" data-v="${esc(i.id)}">${t("drank")}</button>` : ""}${n ? `<button class="btn ghost" data-a="drinkswith" data-v="${esc(i.id)}">${t("drinks_with", { n })}</button>` : ""}</div>`;
  }
  s_found(s) {
    const { t } = this;
    return `<h2>${t("found", { n: s.list.length })}</h2><p class="hint">${t("found_hint")}</p><ul class="found">${s.list.map((x, n) => `<li class="${x.on ? "" : "off"}"><label class="check"><input type="checkbox" data-c="found" data-n="${n}" aria-label="${esc(x.name)}" ${x.on ? "checked" : ""}>${A.thing(this.cat.kinds[x.kind], x)}</label><span class="edit"><input data-c="fname" data-n="${n}" maxlength="80" value="${esc(x.name)}" aria-label="${t("name")}"><select data-c="fkind" data-n="${n}" aria-label="${t("kind")}">${this.kindOptions(x.kind)}</select><small>${[x.abv && `${this.nf(x.abv)} %`, `${this.nf(x.size)} cl`, L.bottles(this.cat, x) > 1 && t("n_bottles", { n: L.bottles(this.cat, x) }), x.price && `ca. ${this.nf(x.price)} ${esc(this.backend.currency)}`].filter(Boolean).join(" · ")}</small>${x.known ? `<small class="low">${t("known")}</small>` : ""}${x.check?.length ? `<small class="low">${t("check_short")}</small>` : ""}</span></li>`).join("")}</ul><div class="acts end"><button class="btn big" data-a="foundsave" ${s.list.some((x) => x.on) ? "" : "disabled"}>${t("paste_go", { n: s.list.filter((x) => x.on).length })}</button></div>`;
  }
  s_paste(s) { const { t } = this; return `<h2>${t("paste")}</h2><p class="hint">${t("paste_hint")}</p><form data-a="pastego" class="form"><textarea id="pt" name="text" rows="9" placeholder="${esc(t("paste_ex"))}" aria-label="${t("paste")}">${esc(s.text || "")}</textarea><p id="pw" class="hint"></p><button class="btn big" id="pb" disabled>${t("paste_go", { n: 0 })}</button></form>`; }
  s_settings(s) {
    const { t } = this, S = this.s.bar.settings, K = this.s.links, admin = this.backend.admin, dis = admin ? "" : "disabled", opt = (list, sel) => `<option value="">${t("no_choice")}</option>${sel && !list.some((e) => e.id === sel) ? `<option value="${esc(sel)}" selected>${esc(sel)} (${t("unavailable")})</option>` : ""}${list.map((e) => `<option value="${esc(e.id)}" ${e.id === sel ? "selected" : ""}>${esc(e.name)}</option>`).join("")}`;
    return `<h2>${t("settings")}</h2><div class="acts">${this._hass ? `<button class="btn alt" data-a="looks">🎨 ${lookTitle(this._hass)}</button>` : ""}${admin ? `<button class="btn alt" data-a="keeper">${t("k_pick")}</button>` : ""}</div>${admin ? "" : `<p class="hint">${t("admin_only")}</p>`}<form data-a="setsave" class="form"><div class="fields"><label>${t("bar_name")}<input id="sn" name="name" maxlength="24" value="${esc(S.name)}" ${dis}></label><label>${t("keeper")}<input id="sk" name="keeper" maxlength="14" value="${esc(S.keeper || "")}" placeholder="${t("keeper_ex")}" autocomplete="off" ${dis}></label><label>${t("language")}<select id="sl" name="language" ${dis}>${[["auto", t("auto")], ["da", "Dansk"], ["en", "English"]].map(([k, n]) => `<option value="${k}" ${S.language === k ? "selected" : ""}>${n}</option>`).join("")}</select></label><label>${t("low_at")}<select id="so" name="low" ${dis}>${[...new Set([10, 25, 33, 50, S.low])].sort((a, b) => a - b).map((n) => `<option value="${n}" ${S.low === n ? "selected" : ""}>${n} %</option>`).join("")}</select></label><label>${t("todo")}<select id="st" name="todo" ${dis}>${opt(K.todo, S.todo)}</select></label><label>${t("scene")}<select id="ss" name="scene" ${dis}>${opt(K.scene, S.scene)}</select></label><label>${t("season")}<select id="sz" name="season" ${dis}>${["auto", "off", ...SEASONS, ...DAYS].map((k) => `<option value="${k}" ${(S.season || "auto") === k ? "selected" : ""}>${t(`sea_${k}`)}</option>`).join("")}</select></label><label>${t("ai")}<select id="sa" name="ai" ${dis}>${opt(K.ai, S.ai)}</select></label><label class="wide">${t("days")}<textarea id="sd" name="days" rows="3" placeholder="${esc(t("days_ex"))}" ${dis}>${esc((S.days || []).map((d) => `${d.day.slice(3)}-${d.day.slice(0, 2)} ${d.name}`.trim()).join("\n"))}</textarea><small class="hint">${t("days_hint")}</small></label>${K.phones ? `<fieldset class="wide phones"><legend>${t("phones")}</legend>${[...K.phones, ...(S.phones || []).filter((p) => !K.phones.some((x) => x.id === p)).map((id) => ({ id, name: `${id} (${t("unavailable")})` }))].map((p) => `<label class="check"><input type="checkbox" name="phones" value="${esc(p.id)}" ${S.phones?.includes(p.id) ? "checked" : ""} ${dis}> ${esc(p.name)}</label>`).join("") || `<p class="hint">${t("phones_none")}</p>`}</fieldset>` : ""}<fieldset class="wide phones"><legend>${t("low_head")}</legend>${["low_tell", "low_shop"].map((k) => `<label class="check"><input type="checkbox" name="${k}" ${S[k] ? "checked" : ""} ${dis}> ${t(k)}</label>`).join("")}<p class="hint">${t("low_hint")}</p></fieldset><label class="check wide"><input type="checkbox" name="menumate" ${S.menumate ? "checked" : ""} ${dis}> ${t("mm_on")}</label>${K.menumate ? `<label class="check wide"><input type="checkbox" name="pair" ${S.pair ? "checked" : ""} ${dis}><span>${t("pair_on")}<small class="hint">${t("pair_hint")}</small></span></label>` : `<p class="hint wide">${t("mm_off")}</p>`}<label class="check wide"><input type="checkbox" name="voice" ${S.voice !== false ? "checked" : ""} ${dis}><span>${t("voice_on")}<small class="hint">${t("voice_hint")}</small></span></label>${S.exclude.length ? `<label class="check wide"><input type="checkbox" name="unhide" ${dis}> ${t("hidden", { n: S.exclude.length })}</label>` : ""}</div><button class="btn big" ${dis}>${t("save")}</button></form>
      <h3>${t("backup")}</h3><p class="hint">${t("backup_what")}</p><div class="form"><div class="acts">${this.backend.saveFile ? `<button class="btn" data-a="savefile">${t("backup_save")}</button>` : ""}${admin ? `<label class="btn ghost">${t("backup_open")}<input type="file" accept=".json,application/json,text/plain" data-c="backup" class="file"></label>` : ""}</div><details><summary>${t("backup_text")}</summary><div class="form"><textarea id="bk" rows="3" placeholder="${t("backup_hint")}" aria-label="${t("backup")}"></textarea><div class="acts"><button class="btn ghost" data-a="copy">${t("backup_copy")}</button><button class="btn ghost" data-a="load" ${dis}>${t("backup_load")}</button></div></div></details><div class="acts"><button class="btn ghost" data-a="wipe" ${dis}>${t(s.sure === "wipe" ? "clear_sure" : "clear")}</button></div></div>`;
  }

  // ---- vælg bartender ----
  // De færdige øverst, og derunder kan hver ting skiftes
  s_keeper(s) {
    const { t } = this, looks = this.cat.looks, same = (k) => Object.keys(looks).every((x) => k[x] === s.look[x]);
    const pick = (key) => `<fieldset><legend>${t(`k_${key}`)}</legend><div class="chips wrap">${(key === "skin" ? [...looks[key]].sort() : looks[key]).map((v) => { const c = A.SWATCH[key]?.[v], n = key === "skin" ? t("k_tone", { n: v }) : t(c ? `c_${v}` : `k_${key}_${v}`); return `<button type="button" class="${c ? "swatch" : "chip"}" data-a="lookset" data-v="${key}:${v}" aria-pressed="${s.look[key] === v}"${c ? ` style="background:${c}" aria-label="${n}" title="${n}"` : ""}>${c ? (s.look[key] === v ? icon("check") : "") : n}</button>`; }).join("")}</div></fieldset>`;
    const shown = Object.keys(looks).filter((k) => (k !== "top" || ["cap", "scarf"].includes(s.look.hair) || s.look.extra === "bowtie") && (k !== "hairc" || !["bald", "cap", "scarf"].includes(s.look.hair) || s.look.beard !== "none"));
    return `<h2>${t("k_pick")}</h2><div class="kpick"><div class="kbig">${A.keeper("idle", s.name, {}, s.look)}</div><div class="kgrid">${A.KEEPERS.map((k, i) => `<button data-a="lookpick" data-v="${i}" aria-pressed="${same(k)}" aria-label="${t("k_nr", { n: i + 1 })}">${A.keeper("idle", "", {}, k)}</button>`).join("")}</div></div>
      <form data-a="keepersave" class="form looks"><label>${t("keeper")}<input id="kn" name="keeper" maxlength="14" value="${esc(s.name)}" placeholder="${t("keeper_ex")}" autocomplete="off"></label>${shown.map(pick).join("")}<p class="hint">${t("k_hats")}</p><div class="acts end"><button class="btn big">${t("save")}</button><button type="button" class="btn ghost" data-a="lookrandom">${t("k_random")}</button></div></form>`;
  }
  s_import(s) {
    const { t } = this, b = s.file.bar, n = (x) => (Array.isArray(x) ? x.length : 0), pics = Object.keys(s.file.photos).length, day = s.file.saved && new Date(s.file.saved);
    const parts = [t("b_items", { n: n(b.items) }), n(b.recipes) && t("b_recipes", { n: n(b.recipes) }), n(b.wishes) && t("b_wishes", { n: n(b.wishes) }), n(b.people) && t("b_people", { n: n(b.people) }), pics && t("b_photos", { n: pics })].filter(Boolean);
    return `<h2>${t("import")}</h2><p>${esc(this.and(parts))}${day && !Number.isNaN(+day) ? ` · ${esc(day.toLocaleDateString(t.lang === "da" ? "da-DK" : "en-GB", { day: "numeric", month: "long", year: "numeric" }))}` : ""}</p><div class="picks shelfpeek">${b.items.filter((i) => this.cat.kinds[i?.kind]).slice(0, 14).map((i) => A.thing(this.cat.kinds[i.kind], i)).join("")}</div>
      <div class="acts end">${s.busy ? `<p>${t("importing")}</p>` : `<button class="btn big" data-a="importadd">${t("import_add")}</button><button class="btn ghost" data-a="importall">${t(s.sure ? "backup_sure" : "import_all")}</button>`}</div><p class="hint">${t("import_hint")}</p>`;
  }
  // Både en hel fil og den kopierede tekst kan læses
  readBackup(text) {
    let d; try { d = JSON.parse(text); } catch { return null; }
    const bar = d?.bar ?? d; if (!Array.isArray(bar?.items) || !bar.items.every((i) => i && typeof i === "object")) return null;
    return { bar, saved: d.saved, photos: d.photos && typeof d.photos === "object" ? d.photos : {} };
  }
  async import(s, add) {
    if (s.busy) return; s.busy = true; this.drawSheet();
    const ok = await this.send("restore", { bar: s.file.bar, add }); if (!ok) { s.busy = false; return this.drawSheet(); }
    let lost = 0;
    for (const [key, photo] of Object.entries(s.file.photos)) try { await this.backend.savePhoto(photo, key); this.asked.delete(key); } catch { lost++; }
    await this.wantPhotos(); if (this.sheet === s) this.closeSheet(); this.toast(lost ? this.t("import_lost", { n: lost }) : this.t("imported", { n: ok.added }));
  }
  // ---- handlinger ----
  toast(text, undo, time) { const e = this.$(".toast"); e.innerHTML = `<span>${esc(text)}</span>${undo ? `<button data-a="undo" data-v="${esc(undo)}">${icon("undo")} ${this.t("undo")}</button>` : ""}`; e.classList.add("on"); clearTimeout(this.tt); this.tt = setTimeout(() => e.classList.remove("on"), time || (undo ? 8000 : 3200)); }
  fail(e) { const k = `e_${{ admin: "admin", unauthorized: "admin" }[e?.code] || e?.message || "other"}`; this.toast(this.t(this.t.has(k) ? k : "e_other")); }
  /** Slettet. I Home Assistant kan det fortrydes lidt endnu. */
  gone(answer) { if (answer.undo && this._hass) offerUndo(this._hass, "barmate", answer.undo); else this.toast(this.t("deleted")); }
  async send(action, data) { try { return (await this.backend.do(action, data)) || {}; } catch (e) { this.fail(e); return null; } }
  click(e) { if (this.audio?.state === "suspended") this.audio.resume().catch(() => {}); const b = e.target.closest?.("[data-a]"), hold = e.target.closest?.("[data-hold]"); if (hold && !b) return this.tap(hold, e); if (e.target.classList?.contains("over")) return FORMS.includes(this.sheet?.type) ? null : this.closeSheet(); if (!b || b.tagName === "FORM" || b.disabled) return; this.act(b.dataset.a, b.dataset.v, b); }
  tap(b, e) {
    if (this.skip) { this.skip = false; return; } const kind = b.dataset.hold;
    if (kind === "!shake") { if (e.detail === 0 && this.mixTotal() >= 1) { this.u.fizz ||= this.u.mix.some((m) => this.cat.kinds[m[0]].fizz); this.u.shake = 4; this.render(); } return; } // tastaturet
    if (this.mixAdd(kind, this.step(kind))) this.mixDraw();
  }
  // Det, der gemmer noget, kører færdigt, før det kan trykkes igen. Ellers kunne et dobbelttryk give to flasker.
  async act(a, v, el) {
    if (this.spinning && a !== "undo") return;
    if (!ONCE.includes(a)) return this.handle(a, v, el);
    if (this.busy) return; this.busy = true;
    try { return await this.handle(a, v, el); } finally { this.busy = false; }
  }
  async handle(a, v, el) {
    const { u, t } = this, s = this.sheet, form = el?.tagName === "FORM" ? new FormData(el) : null;
    switch (a) {
      case "menu": return this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
      case "go": if (v === "board" || u.view === "board") this.boardMode(v === "board"); u.view = v; this.main.scrollTop = 0; return this.render();
      case "open": return this.send("open", { open: !this.s.open });
      case "planner": return openPlanner(this);
      case "hub": return openHub(this._hass);
      case "looks": this.closeSheet(); return openLook(this._hass, "barmate", { accent: "#ff8a1f", base: true, tones: ["", "dark", "black"] });
      case "settings": await this.send("refresh"); return this.open({ type: "settings" });
      case "close": return this.closeSheet();
      case "pick": u.sel = u.sel.includes(v) ? u.sel.filter((x) => x !== v) : [...u.sel, v]; return this.render();
      case "clearsel": u.sel = []; return this.render();
      case "seesel": u.view = "drinks"; u.tab = v; u.tag = u.q = ""; return this.render();
      case "tab": u.view = "drinks"; u.tab = v; return this.render();
      case "tag": u.tag = u.tag === v ? "" : v; return this.render();
      case "drink": return this.openDrink(v);
      case "fewer": s.n = Math.max(1, s.n - 1); return this.drawSheet();
      case "extra": s.n = Math.min(24, s.n + 1); return this.drawSheet();
      case "guide": return this.startGuide(s);
      case "nextstep": clearInterval(this.clock); s.left = null; s.at++; return this.drawSheet(true);
      case "prev": clearInterval(this.clock); s.left = null; s.at = Math.max(0, s.at - 1); return this.drawSheet(true);
      case "timer": return this.startClock(s);
      case "star": s.stars = +v; s.rated = true; return this.drawSheet();
      case "finish": return this.finish(s);
      case "undo": this.$(".toast").classList.remove("on"); if (await this.send("undo", v ? { id: v } : {})) this.toast(t("undone")); return;
      case "want": { const r = this.recipe(s.id); if (this.s.bar.wishes.some((w) => w.recipe === r.id)) return this.toast(t("wanted")); if (await this.send("wish", { wish: { text: r.name.slice(0, 140), who: "", recipe: r.id } })) this.toast(t("wanted")); return; }
      case "recdel": if (!s.sure) { s.sure = true; return this.toast(t("del_sure")); } this.closeSheet(); { const x = await this.send("remove", { what: "recipes", id: s.id }); if (x) this.gone(x); return; }
      case "shop": { if (!this.s.links.shopping) return this.toast(t("no_list")); if (await this.send("shop", { items: v.split(",").map((k) => this.kind(k)) })) this.toast(t("on_list")); return; }
      case "mixtab": u.mixTab = v; return this.render();
      case "mine": u.mine = !!v; return this.render();
      case "less": case "more": { const m = u.mix[+v]; if (m) { this.mixAdd(m[0], this.step(m[0]) * (a === "more" ? 1 : -1)); this.mixDraw(); } return; }
      case "stir": if (this.mixTotal() < 1) return this.toast(t("nothing_in")); u.stir = !u.stir; return this.render();
      case "empty": case "pourout": u.mix = []; u.shake = 0; u.stir = u.fizz = false; return s ? this.closeSheet() : this.render();
      case "serve": return this.open({ type: "result", x: L.taste(this.cat, this.recipes, u.mix, { shake: u.shake, stir: u.stir, fizz: u.fizz }) });
      case "savemix": this.open({ type: "savemix" }); return this.shadowRoot.getElementById("mixname").focus();
      case "mixsave": { const { id: _, ...r } = L.mixRecipe(this.cat, u.mix, u, "", form.get("name").trim()); if (!r.ing.length) return; const ok = await this.send("recipe", { recipe: r }); if (!ok) return; u.mix = []; u.shake = 0; u.stir = u.fizz = false; this.toast(t("saved_mix")); u.view = "drinks"; u.tab = "mine"; this.closeSheet(); return this.openDrink(ok.id); }
      case "recipeedit": { const r = v && this.recipe(v); return r ? this.editRecipe(r.own ? r : { ...r, name: t("mine_of", { x: this.rn(r) }).slice(0, 60) }, r.own ? r.id : "") : this.editRecipe(); }
      case "ringadd": this.readForm(s); if (s.r.ing.length < L.MAX_ING) s.r.ing.push(["orange_juice", ""]); this.drawSheet(); return this.shadowRoot.getElementById(`rk${s.r.ing.length - 1}`)?.focus();
      case "ringdel": this.readForm(s); s.r.ing.splice(+v, 1); return this.drawSheet();
      case "rtag": this.readForm(s); s.r.tags = s.r.tags.includes(v) ? s.r.tags.filter((g) => g !== v) : [...s.r.tags, v]; return this.drawSheet();
      case "recipesave": { this.readForm(s); if (!s.r.name.trim()) return this.toast(t("e_name")); const r = L.cleanRecipe(this.cat, { ...s.r, id: s.id }); if (!r) return this.toast(t("e_recipe"), null, 5000); const ok = await this.send("recipe", { recipe: r }); if (!ok) return; u.view = "drinks"; u.tab = "mine"; u.tag = u.q = ""; this.closeSheet(); this.toast(t("r_saved")); return this.openDrink(ok.id); }
      case "share": return this.open({ type: "share", id: v });
      case "sharecopy": { const text = this.shareText(this.recipe(s.id)); try { await navigator.clipboard.writeText(text); this.toast(t("copied")); } catch { this.toast(text, null, 15000); } return; }
      case "sharesend": { const r = this.recipe(s.id); try { await navigator.share({ title: r.name, text: this.shareText(r) }); } catch { /* fortrudt */ } return; }
      case "getrecipe": return this.open({ type: "getrecipe" });
      case "getgo": s.text = form.get("text"); return this.gotRecipe(s.text);
      case "code": return this.open({ type: "code" });
      case "codefind": return this.findCode(form.get("code"));
      case "codeapp": { const got = await scanWithApp(appScanner(this._hass), t(v ? "get_scan" : "code_scan"), t(v ? "get_scan" : "code_show"), t(v ? "close" : "code_type")); if (this.sheet !== s) return; if (got.aborted) return this.shadowRoot.getElementById(v ? "gr" : "cn")?.focus(); return v ? this.gotRecipe(got.text) : this.findCode(got.text); }
      case "gmdel": return this.send("settings", { settings: { guest_menu: this.s.bar.settings.guest_menu.filter((x) => x !== v) } });
      case "gwater": return this.send("settings", { settings: { guest_water: Math.min(10, Math.max(0, this.s.bar.settings.guest_water + +v)) } });
      case "gmax": return this.send("settings", { settings: { guest_max: Math.min(20, Math.max(0, (this.s.bar.settings.guest_max || 0) + +v)) } });
      case "src": u.src = v; return this.render();
      case "spin": return this.spin();
      case "respin": this.closeSheet(); return this.spin();
      case "shuffle": this.fillWheel(true); return this.render();
      case "quick": u.wishText = t(`q${v}`); this.render(); return this.shadowRoot.getElementById("wt").focus();
      case "wishadd": { const text = form.get("text").trim(); if (!text) return this.toast(t("e_name")); const ok = await this.send("wish", { wish: { who: form.get("who").trim(), text } }); if (ok) { u.wishText = u.wishWho = ""; const w = this.shadowRoot.getElementById("wt"), n = this.shadowRoot.getElementById("ww"); if (w) w.value = ""; if (n) n.value = ""; } return; }
      case "wishdel": { const x = await this.send("remove", { what: "wishes", id: v }); if (x && x.undo) this.gone(x); return; }
      case "party": return this.startParty();
      case "partyn": { const [k, d] = v.split(":"); s[k] = Math.min(k === "per" ? 8 : 99, Math.max(1, s[k] + +d)); return this.drawSheet(); }
      case "partydel": s.ids = s.ids.filter((id) => id !== v); return this.drawSheet();
      case "partyshop": {
        const p = L.party(this.cat, this.items, s.ids.map((id) => this.recipe(id)).filter(Boolean), s.guests, s.per), list = [...p.buy.map((x) => this.buyText(x)), ...(p.ice ? [t("fest_ice", { n: p.ice })] : [])];
        if (!this.s.links.shopping) { try { await navigator.clipboard.writeText(list.join("\n")); this.toast(t("copied")); } catch { this.toast(list.join(", "), null, 12000); } return; }
        for (let i = 0; i < list.length; i += 30) if (!(await this.send("shop", { items: list.slice(i, i + 30) }))) return;
        this.closeSheet(); return this.toast(t("on_list"));
      }
      case "guests": return this.open({ type: "guests" });
      case "tvopen": return this.open({ type: "tv", url: s.url });
      case "tvcopy": try { await navigator.clipboard.writeText(s.tv); this.toast(t("copied")); } catch { this.toast(s.tv, null, 12000); } return;
      case "tasting": return this.open({ type: this.s.tasting ? "tasting" : "newtasting" });
      case "bill": return this.open({ type: "bill" });
      case "billpeople": { const b = this.billOf(s); return b && this.billSave(s, { people: Math.min(99, Math.max(1, b.people + +v)) }); }
      case "billcopy": { const text = this.billText(s); try { await navigator.clipboard.writeText(text); this.toast(t("copied")); } catch { this.toast(text, null, 12000); } return; }
      case "billshop": {
        const b = this.billOf(s), list = b ? this.billLow(b.x).map((i) => this.shopName(i)) : []; if (!list.length) return;
        if (!this.s.links.shopping) { try { await navigator.clipboard.writeText(list.join("\n")); this.toast(t("copied")); } catch { this.toast(list.join(", "), null, 12000); } return; }
        for (let i = 0; i < list.length; i += 30) if (!(await this.send("shop", { items: list.slice(i, i + 30) }))) return;
        this.toast(t("on_list")); return;
      }
      case "billdel": if (!s.sure) { s.sure = true; return this.drawSheet(); } { const x = await this.send("remove", { what: "nights", id: s.id }); if (x) { this.closeSheet(); this.gone(x); } return; }
      case "tastenew": return this.open({ type: "newtasting" });
      case "tastego": { const samples = String(form.get("list")).split("\n").map((x) => x.trim()).filter(Boolean); if (samples.length < 2) return this.toast(t("e_samples"), null, 5000); if (await this.send("tasting", { do: "start", name: form.get("name").trim(), samples, blind: !!form.get("blind") })) this.open({ type: "tasting" }); return; }
      case "tasteend": if (!s.sure) { s.sure = true; return this.drawSheet(); } s.sure = false; return this.send("tasting", { do: "stop" });
      case "tasted": return this.open({ type: "tasted" });
      case "tasteforget": if (s.show !== v) { s.show = v; return this.drawSheet(); } s.show = ""; return this.send("tasting", { do: "forget", id: v });
      case "tasteoff": this.closeSheet(); return this.send("tasting", { do: "clear" });
      case "gueston": return this.send("guest", { on: true });
      case "guestoff": return this.send("guest", { on: false });
      case "guestnew": if (!s.sure) { s.sure = true; return this.drawSheet(); } s.sure = false; return this.send("guest", { on: true, renew: true });
      case "guestlink": s.kind = v; return this.drawSheet();
      case "guestcopy": try { await navigator.clipboard.writeText(s.url); this.toast(t("copied")); } catch { this.toast(s.url, null, 12000); } return;
      case "served": { const r = await this.send("served", { ids: v.split(",") }); if (r) this.toast(t(r.kitchen_failed ? "mm_failed" : r.log ? "done_ok" : "done_only"), r.log && !r.kitchen ? r.log : null); return; }
      case "boardmake": { const ids = v.split(","), w = this.s.bar.wishes.find((x) => x.id === ids[0]); if (w?.recipe) this.startGuide({ id: w.recipe, n: Math.min(24, ids.length) }); return; }
      case "person": { const p = (this.s.bar.people || []).find((x) => x.id === v); return this.open({ type: "person", id: p?.id || "", name: p?.name || "", likes: p?.likes || "" }); }
      case "personsave": { const name = form.get("name").trim(), first = !s.id; if (!name) return this.toast(t("e_name")); const r = await this.send("person", { person: { ...(s.id ? { id: s.id } : {}), name, likes: form.get("likes").trim() } }); if (!r) return; u.here ||= new Set(); if (first || form.get("here")) u.here.add(r.id); else u.here.delete(r.id); this.closeSheet(); return this.toast(t("saved")); }
      case "persondel": if (!s.sure) { this.readPerson(s); s.sure = true; return this.drawSheet(); } { const x = await this.send("remove", { what: "people", id: s.id }); if (x) { this.closeSheet(); this.gone(x); } return; }
      case "pstar": { const [id, n] = v.split(":"), p = this.s.bar.people.find((x) => x.id === s.id); this.readPerson(s); if (await this.send("had", { id: s.id, recipe: id, stars: p?.had[id]?.stars === +n ? 0 : +n })) this.drawSheet(); return; }
      case "who": { s.who ||= []; s.who = s.who.includes(v) ? s.who.filter((x) => x !== v) : [...s.who, v]; return this.drawSheet(); }
      case "offers": { const kinds = v.split(","); u.offersDay = L.today(); u.offers = { ...u.offers, ...Object.fromEntries(kinds.map((k) => [k, null])) }; const show = () => (this.sheet?.type === "party" ? this.drawSheet() : this.render()); show(); const r = await this.send("offers", { kinds }); u.offers = { ...u.offers, ...Object.fromEntries(kinds.map((k) => [k, r ? r.offers[k] || [] : undefined])) }; return show(); }
      case "year": return this.open({ type: "year", y: v || String(new Date().getFullYear()) });
      case "yearpick": s.y = v; return this.drawSheet();
      case "stocktab": u.stockTab = v; return this.render();
      case "add": this.addTo = this.rows().find((r) => r.id === v)?.custom ? v : ""; return this.open({ type: "add", shelf: v });
      case "addcat": s.name = this.shadowRoot.getElementById("an")?.value || ""; s.cat = s.cat === v ? "" : v; return this.drawSheet();
      case "addkind": { const k = this.cat.kinds[v]; return this.editItem({ name: v === "other" ? "" : this.kind(v), kind: v, size: k.size, left: k.size }); }
      case "hit": return this.editItem({ ...s.hits[+v] });
      case "photos": if (!this.canScan()) return this.toast(t("e_no_ai"), null, 6000); return this.open({ type: "photos", one: true, pics: [], code: v === "code" ? s.item.code : "" });
      case "picone": s.one = !!v; if (s.one) s.pics = s.pics.slice(0, 3); return this.drawSheet();
      case "picdel": s.pics.splice(+v, 1); return this.drawSheet();
      case "picread": return this.readPhotos(s);
      case "typein": this.editItem({ name: "", kind: "other", size: 70, left: 70, code: s.code }); return this.shadowRoot.getElementById("in").focus();
      case "codelink": return this.open({ type: "code", link: v });
      case "about": return this.open({ type: "about", id: v });
      case "drinkswith": u.sel = [v]; u.view = "drinks"; u.tab = "all"; u.tag = u.q = ""; this.closeSheet(); return this.render();
      case "drank": { const i = this.s.bar.items.find((x) => x.id === v); if (!i) return this.closeSheet(); const whole = L.bottles(this.cat, i) - 1; if (await this.send("items", { items: [{ ...i, left: L.round(whole * i.size) }] })) { this.closeSheet(); this.toast(t("drank_ok", { n: whole }), null, 5000); } return; }
      case "istar": { const i = this.s.bar.items.find((x) => x.id === s.id); if (!i) return this.closeSheet(); return this.send("items", { items: [{ ...i, stars: i.stars === +v ? 0 : +v }] }); }
      case "moving": u.moving = !u.moving; u.lift = ""; u.sel = []; return this.render();
      case "lift": u.lift = u.lift === v ? "" : v; return this.render();
      case "putby": { const rows = this.rows(), r = rows.find((x) => x.items.some((i) => i.id === v)); return this.saveRacks(S.moveItem(rows, u.lift, r.id, v)); }
      case "putend": return this.saveRacks(S.moveItem(this.rows(), u.lift, v));
      case "rackup": return this.saveRacks(S.moveShelf(this.rows(), v, -1));
      case "rackdown": return this.saveRacks(S.moveShelf(this.rows(), v, 1));
      case "rackname": this.open({ type: "rack", id: v || "" }); return this.shadowRoot.getElementById("rn").focus();
      case "racksave": { const name = form.get("name").trim(), rows = this.rows(); if (!name) return this.toast(t("e_name")); this.closeSheet(); return this.saveRacks(s.id ? S.renameShelf(rows, s.id, name) : S.addShelf(rows, `own-${Date.now().toString(36)}`, name)); }
      case "rackdel": this.closeSheet(); return this.saveRacks(S.dropShelf(this.rows(), v));
      case "paste": this.open({ type: "paste" }); return this.shadowRoot.getElementById("pt").focus();
      case "addname": { const i = L.parseLine(this.cat, form.get("name")) || { name: form.get("name").trim(), kind: "other", size: 70, left: 70 }; return this.editItem(i); }
      case "item": { const i = this.items.find((x) => x.id === v); return i && this.editItem({ ...i }); }
      case "itemsave": return this.saveItem(s);
      case "itemdel": if (!s.sure) { this.readItem(s); s.sure = true; return this.drawSheet(); } { const x = await this.send("remove", { what: "items", id: s.item.id }); if (x) { this.closeSheet(); this.gone(x); } return; }
      case "mmhide": if (await this.send("settings", { settings: { exclude: [...this.s.bar.settings.exclude, v] } })) this.closeSheet(); return;
      case "foundsave": { const items = L.merge(this.s.bar.items, s.list.filter((x) => x.on).map(({ on, known, check, ...x }) => x)); if (await this.send("items", { items })) { this.closeSheet(); this.toast(t("added", { n: items.length })); } return; }
      case "prices": { if (u.pricing) return; if (!this.canScan()) return this.toast(t("e_no_ai")); u.pricing = true; this.render(); try { const n = await this.backend.prices(); this.toast(n ? t("priced", { n }) : t("priced0")); } catch (e) { this.fail(e); } u.pricing = false; return this.render(); }
      case "tick": return this.tick(v);
      case "one": { const [k, d] = v.split(":"), i = this.s.bar.items.find((x) => x.kind === k && x.left > 0); if (i) { await this.send("items", { items: [{ ...i, left: Math.max(0, i.left + +d) }] }); this.drawSheet(); } return; }
      case "pastego": { const list = L.merge(this.s.bar.items, this.pasted(form.get("text"))).map((x) => (this.cat.kinds[x.kind].u === "-" ? { ...x, left: 1 } : x)); if (!list.length) return; if (await this.send("items", { items: list })) { this.closeSheet(); this.toast(t("added", { n: list.length })); } return; }
      case "setsave": { const g = (k) => form.get(k), D = L.parseDays(g("days")); if (D.bad.length) return this.toast(t("e_days", { x: D.bad[0].slice(0, 40) }), null, 6000); const settings = { season: g("season"), days: D.days, ...(this.s.links.phones ? { phones: form.getAll("phones") } : {}), name: g("name"), keeper: g("keeper"), language: g("language"), low: +g("low"), todo: g("todo"), scene: g("scene"), ai: g("ai"), menumate: !!g("menumate"), voice: !!g("voice"), low_tell: !!g("low_tell"), low_shop: !!g("low_shop"), ...(this.s.links.menumate ? { pair: !!g("pair") } : {}), ...(g("unhide") ? { exclude: [] } : {}) }; if (await this.send("settings", { settings })) { this.closeSheet(); this.toast(t("saved")); } return; }
      case "copy": { const text = JSON.stringify({ barmate: 1, saved: new Date().toISOString(), bar: this.s.bar }), box = this.shadowRoot.getElementById("bk"); box.value = text; box.select(); try { await navigator.clipboard.writeText(text); } catch { document.execCommand?.("copy"); } return this.toast(t("copied")); }
      case "load": { const file = this.readBackup(this.shadowRoot.getElementById("bk").value); return file ? this.open({ type: "import", file }) : this.toast(t("e_backup")); }
      case "importadd": return this.import(s, true);
      case "importall": if (!s.sure) { s.sure = true; return this.drawSheet(); } return this.import(s, false);
      case "savefile": try { await this.backend.saveFile(); } catch (e) { this.fail(e); } return;
      case "sign": await this.send("refresh"); this.open({ type: "settings" }); return this.shadowRoot.getElementById("sn").select();
      case "keeper": { if (!this.backend.admin) return this.toast(t("e_admin")); const S = this.s.bar.settings; return this.open({ type: "keeper", name: S.keeper || "", look: { ...A.KEEPERS[0], ...S.look } }); }
      case "lookpick": s.look = { ...A.KEEPERS[+v] }; return this.drawSheet();
      case "lookset": { const [k, x] = v.split(":"); s.look = { ...s.look, [k]: x }; return this.drawSheet(); }
      case "lookrandom": s.look = Object.fromEntries(Object.entries(this.cat.looks).map(([k, list]) => [k, list[Math.floor(Math.random() * list.length)]])); if (s.look.hair === "scarf") s.look.beard = "none"; return this.drawSheet();
      case "keepersave": if (await this.send("settings", { settings: { keeper: form.get("keeper").trim(), look: s.look } })) { this.closeSheet(); this.toast(t("saved")); } return;
      case "wipe": if (s.sure !== "wipe") { s.sure = "wipe"; el.textContent = t("clear_sure"); return; } if (await this.send("clear")) this.closeSheet(); return;
    }
  }
  startGuide(d) {
    const r = this.recipe(d.id), p = L.plan(this.cat, this.items, r, d.n, d.prefer), find = (id) => this.items.find((i) => i.id === id);
    const list = steps(this.t, this.cat, r, p.lines, (x) => { const i = x.line?.items?.length && find(x.line.items[0]); return i && L.norm(i.name) !== L.norm(this.kind(i.kind)) ? i.name : ""; }, d.n);
    this.open({ type: "guide", id: d.id, n: d.n, at: 0, steps: list, used: p.used, take: true, stars: this.s.bar.ratings[r.id]?.stars || 0, left: null }); this.lock();
  }
  async lock() { try { const w = await navigator.wakeLock?.request("screen"); if (this.sheet?.type === "guide" || this.u.view === "board") { this.wake?.release?.().catch(() => {}); this.wake = w; } else w?.release(); } catch { /* skærmen må gerne slukke */ } }
  unlock() { this.wake?.release?.().catch(() => {}); this.wake = null; }
  startClock(s) { clearInterval(this.clock); s.left = s.steps[s.at].timer; const end = Date.now() + s.left * 1000; this.drawSheet(); this.clock = setInterval(() => { s.left = Math.max(0, Math.ceil((end - Date.now()) / 1000)); const b = this.$(".clock"); if (b) b.textContent = s.left || this.t("again"); if (!s.left) { clearInterval(this.clock); navigator.vibrate?.([120, 60, 120]); } }, 200); }
  async finish(s) {
    const { t } = this, old = this.s.bar.ratings[s.id] || {}, take = s.take && s.used.length;
    try {
      const photo = s.photo ? await this.backend.savePhoto(s.photo) : old.photo; if (s.photo) this.pics[photo] = s.photo;
      if (s.stars || photo) await this.backend.do("rate", { recipe: s.id, rating: { ...old, stars: s.stars, ...(photo ? { photo } : {}) } });
      const r = await this.backend.do("make", { recipe: s.id, servings: s.n, used: take ? s.used : [], ...(s.who?.length ? { who: s.who, ...(s.rated ? { stars: s.stars } : {}) } : {}) });
      this.u.sel = []; this.closeSheet(); this.toast(t(r?.kitchen_failed ? "mm_failed" : take ? "made" : "made_plain"), take && !s.used.some((x) => x.id.startsWith("mm-")) ? r.log : null);
    } catch (e) { this.fail(e); }
  }
  editItem(item) { const cl = this.cat.kinds[item.kind].u === "cl"; const lvl = cl && item.left > 0 ? L.level(item) : 1, count = cl ? L.bottles(this.cat, item) : item.left; this.open({ type: "item", item, lvl, count, was: { lvl: Math.round(lvl * 100), count, size: item.size, left: item.left } }); }
  readItem(s) {
    const f = new FormData(this.shadowRoot.querySelector("form.item")), num = L.num, i = s.item;
    i.name = f.get("name"); const k = this.cat.kinds[i.kind];
    if (k.u === "cl") { i.size = Math.min(1000, Math.max(1, num(f.get("size")) || k.size)); s.count = Math.min(99, Math.max(0, Math.round(num(f.get("count")) ?? 1))); s.lvl = (num(f.get("lvl")) ?? 100) / 100; const p = num(f.get("price")); if (p != null && p >= 0) { if (p !== i.price) delete i.est; i.price = p; } else { delete i.price; delete i.est; } i.keep = !!f.get("keep"); if (f.has("opened")) i.opened = f.get("opened"); const a = num(f.get("abv")); if (a != null && a >= 0 && a <= 96) i.abv = a; for (const x of ["from", "grape", "about", "note"]) if (f.has(x)) i[x] = f.get(x).trim(); if (f.has("year")) { const y = num(f.get("year")); i.year = y >= 1800 && y <= 2100 ? y : 0; } s.more = !!this.shadowRoot.querySelector("form.item .more")?.open; } else if (k.u === "stk") s.count = Math.min(999, Math.max(0, num(f.get("count")) ?? 1)); else s.count = f.get("there") ? 1 : 0;
  }
  async saveItem(s) {
    this.readItem(s); const i = s.item, k = this.cat.kinds[i.kind], name = i.name.trim(); if (!name) return this.toast(this.t("e_name"));
    const w = s.was, same = w && w.count === s.count && w.lvl === Math.round(s.lvl * 100) && w.size === i.size; // er mængden ikke rørt, bevares den præcist
    const out = { ...(i.id ? { id: i.id } : {}), name, kind: i.kind, size: k.u === "cl" ? i.size : 1, left: k.u === "cl" ? (same ? s.was.left : L.round(s.count ? (s.count - 1 + s.lvl) * i.size : 0)) : s.count };
    if (k.u === "cl" && i.price != null) { out.price = i.price; if (i.est) out.est = true; } if (k.u === "cl" && i.keep) out.keep = true; if (k.u === "cl" && i.opened) out.opened = i.opened; if (k.abv && i.abv != null) out.abv = i.abv; if (i.code) out.code = i.code; if (k.u === "cl") for (const x of ["from", "about", "note", "stars", ...(k.g === "wine" ? ["grape", "year"] : [])]) if (i[x]) out[x] = i[x];
    try { if (s.photo) { out.photo = await this.backend.savePhoto(s.photo); this.pics[out.photo] = s.photo; } else if (i.photo) out.photo = i.photo; } catch (e) { return this.fail(e); }
    const r = await this.send("items", { items: [out] }); if (!r) return; const id = r.ids[0];
    if (!i.id && this.addTo) await this.send("shelves", { shelves: S.moveItem(this.rows(), id, this.addTo) });
    // En ny flaske uden stregkode lærer den nu, hvis man vil. Med stregkode er man nok i gang med flere.
    if (!i.id && k.u === "cl" && (out.code || s.shot)) return this.open({ type: "saved", id, name, link: !out.code });
    this.closeSheet(); this.toast(this.t("saved"));
  }
  async tick(kind) {
    const k = this.cat.kinds[kind], mine = this.s.bar.items.filter((i) => i.kind === kind), have = mine.filter((i) => i.left > 0), old = mine[0];
    // Standardvarer fjernes helt. En vare med eget navn, pris eller foto bliver stående som tom.
    const plain = (i) => i.price == null && !i.photo && [k.da, k.en].some((n) => L.norm(n) === L.norm(i.name));
    if (have.length) {
      for (const i of have.filter(plain)) if (!(await this.send("remove", { what: "items", id: i.id }))) return;
      const keep = have.filter((i) => !plain(i)).map((i) => ({ ...i, left: 0 })); if (keep.length && !(await this.send("items", { items: keep }))) return;
    } else if (!(await this.send("items", { items: [old ? { ...old, left: k.u === "cl" ? old.size : 1 } : { name: this.kind(kind), kind, size: k.size, left: k.size }] }))) return;
    this.drawSheet();
  }
  pasted(text) { return String(text).split(/\n|;/).map((l) => L.parseLine(this.cat, l)).filter(Boolean).slice(0, 200); }
  input(e) {
    const el = e.target, { u, t } = this;
    if (el.id === "q") { u.q = el.value; return e.isComposing ? undefined : this.render(); }
    if (el.id === "kn") { this.sheet.name = el.value; this.$(".kbig").innerHTML = A.keeper("idle", el.value, {}, this.sheet.look); }
    if (el.id === "an") { const s = this.sheet, text = s.name = el.value; clearTimeout(this.finding); this.finding = setTimeout(async () => { const r = text.trim().length > 2 ? await this.backend.do("find", { text }).catch(() => null) : null; if (this.sheet !== s || s.name !== text) return; s.hits = r?.items || []; const box = this.$(".hits"); if (box) box.innerHTML = this.hits(s); }, 300); }
    if (el.id === "ww") u.wishWho = el.value; if (el.id === "wt") u.wishText = el.value;
    if (el.id === "il") { const c = this.shadowRoot.getElementById("ic"); if (+el.value && c && L.num(c.value) === 0) c.value = 1; /* er der noget i den, er den der */ this.sheet.lvl = el.value / 100; this.shadowRoot.getElementById("lvo").textContent = `${el.value} %`; const p = this.$(".item .pic"); if (p && !p.querySelector("img")) p.innerHTML = A.thing(this.cat.kinds[this.sheet.item.kind], { ...this.sheet.item, left: this.sheet.lvl * this.sheet.item.size }); }
    if (el.id === "pt") { const list = this.pasted(el.value), odd = list.filter((i) => i.kind === "other").map((i) => i.name), b = this.shadowRoot.getElementById("pb"); this.sheet.text = el.value; b.disabled = !list.length; b.textContent = t("paste_go", { n: list.length }); this.shadowRoot.getElementById("pw").textContent = odd.length ? t("paste_unsure", { x: odd.slice(0, 6).join(", ") }) : ""; }
  }
  async change(e) {
    const el = e.target, c = el.dataset?.c, { u } = this, s = this.sheet;
    if (c === "backup") { if (!el.files[0]) return; const file = this.readBackup(await el.files[0].text().catch(() => "")); el.value = ""; return file ? this.open({ type: "import", file }) : this.toast(this.t("e_backup")); }
    if (c === "sort") { u.sort = el.value; this.render(); } else if (c === "base") { u.base = el.value; this.render(); } else if (c === "take") s.take = el.checked; else if (c === "found") { s.list[+el.dataset.n].on = el.checked; this.drawSheet(); }
    else if (c === "ring") { this.readForm(s); this.drawSheet(); } else if (c === "rauto") { this.readForm(s); s.auto = el.checked; this.drawSheet(); }
    else if (c === "gmadd") { if (el.value) await this.send("settings", { settings: { guest_menu: [...(this.s.bar.settings.guest_menu || []), el.value] } }); }
    else if (["codephoto", "qrphoto"].includes(c) && el.files[0]) { const qr = c === "qrphoto", file = el.files[0]; el.value = ""; const text = await readFile(file, qr).catch(() => ""); if (this.sheet === s) return qr ? this.gotRecipe(text) : this.findCode(text); }
    else if (c === "tastepick") { const box = this.shadowRoot.getElementById("tl"); if (el.value) box.value = `${box.value.trim() ? `${box.value.trim()}\n` : ""}${el.value}`; el.value = ""; }
    else if (c === "billpick") { s.id = el.value; s.sure = false; this.drawSheet(); }
    else if (c === "billextra") { const n = el.value.trim() ? L.num(el.value) : 0; if (n == null || n < 0 || n > 1e6) return this.toast(this.t("e_amount")); this.billSave(s, { extra: n }); }
    else if (c === "partyadd") { if (el.value) { s.ids = [...s.ids, el.value]; this.drawSheet(); } }
    else if (c === "prefer") { s.prefer = { ...s.prefer, [el.dataset.k]: el.value }; this.drawSheet(); }
    else if (c === "kind") { const old = this.cat.kinds[s.item.kind]; this.readItem(s); const k = this.cat.kinds[el.value]; if (s.item.size === old.size || k.u !== old.u) s.item.size = k.size; if (k.u !== old.u) { s.count = 1; s.lvl = 1; s.item.left = 1; } delete s.item.abv; s.item.kind = el.value; this.drawSheet(); }
    else if (c === "shot" && el.files[0]) {
      const files = [...el.files].slice(0, s.one ? 1 : 6 - s.pics.length);
      try { for (const file of files) { const pic = { big: await this.fit(file, s.one ? 3 : 1), small: await this.shrink(file, 360, 0.72) }; if (this.sheet !== s) return; s.pics.push(pic); this.drawSheet(); } } catch { this.toast(this.t("e_photo")); }
    }
    else if (c === "fname") s.list[+el.dataset.n].name = el.value.trim() || s.list[+el.dataset.n].name;
    else if (c === "fkind") { const x = s.list[+el.dataset.n], old = this.cat.kinds[x.kind], k = this.cat.kinds[el.value]; if (k.u !== old.u) { x.size = k.size; x.left = k.u === "cl" ? k.size : 1; } /* 70 cl må ikke blive til 70 lime */ if (!k.abv) delete x.abv; x.kind = el.value; this.drawSheet(); }
    else if (["dphoto", "iphoto"].includes(c) && el.files[0]) {
      try {
        const small = await this.shrink(el.files[0], 360, 0.72);
        if (c === "iphoto") this.readItem(s); s.photo = small; this.drawSheet();
      } catch { this.toast(this.t("e_photo")); }
    }
  }
  // Så skarpt et foto som muligt: små bogstaver på bagsiden skal kunne læses, og beskeden må højst fylde 4 MB
  async fit(file, share) { const room = Math.min(2_600_000, 3_600_000 / share); let out; for (const [max, quality] of [[2400, 0.9], [2200, 0.82], [2000, 0.75], [1600, 0.7], [1200, 0.6]]) { out = await this.shrink(file, max, quality); if (out.length <= room) break; } return out; }
  shrink(file, max, quality) {
    return new Promise((ok, no) => { const url = URL.createObjectURL(file), img = new Image(); img.onerror = () => { URL.revokeObjectURL(url); no(new Error("photo")); }; img.onload = () => { const f = Math.min(1, max / Math.max(img.width, img.height)), c = document.createElement("canvas"); c.width = Math.max(1, Math.round(img.width * f)); c.height = Math.max(1, Math.round(img.height * f)); const x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url); ok(c.toDataURL("image/jpeg", quality)); }; img.src = url; });
  }
}

// Et lille kort til dashboardet: bartenderen, hvad der kan laves, og et forslag
class BarMateCard extends Base {
  setConfig(config) { this.config = config || {}; }
  waiting() { this.shadowRoot.innerHTML = `<ha-card style="padding:16px">${this.t("lost")}</ha-card>`; }
  static getStubConfig() { return {}; }
  getCardSize() { return 3; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }
  render() {
    if (!this.s) return; const { t } = this, ready = this.ready(), day = Math.floor(Date.now() / 864e5), hit = this.pairing()?.drinks[0] || ready[day % (ready.length || 1)];
    this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card class="bmcard"><div class="k">${this.man(ready.length ? "happy" : "idle")}</div><div class="c"><h2>${esc(this.s.bar.settings.name)}</h2><p>${ready.length === 1 ? t("can1") : ready.length ? t("can", { n: ready.length }) : t("can0")}</p><div class="picks">${hit ? `<button class="mini">${A.drink(hit)}<span>${esc(this.rn(hit))}</span></button>` : ""}</div></div></ha-card>`;
    this.shadowRoot.querySelector("ha-card").onclick = () => { history.pushState(null, "", "/barmate"); window.dispatchEvent(new CustomEvent("location-changed", { bubbles: true, composed: true })); };
  }
}
const register = () => {
  if (customElements.get("barmate-panel")) return;
  customElements.define("barmate-panel", BarMatePanel);
  customElements.define("barmate-card", BarMateCard);
};
// Home Assistant skifter sin liste over elementer ud, mens siden starter. Et kort, der melder sig
// før det, er væk igen ("Konfigurationsfejl"), så vi venter, til siden er klar.
const ready = (left) => {
  if (!customElements.get("home-assistant") && left > 0) setTimeout(ready, 40, left - 1);
  else register();
};
ready(250);
(window.customCards ||= []).push({ type: "barmate-card", name: "BarMate", description: "Your home bar / Din hjemmebar" });
export { BarMatePanel, loadCatalog, VIEWS };
