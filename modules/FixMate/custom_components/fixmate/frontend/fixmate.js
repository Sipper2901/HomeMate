import { openPlanner } from "./planner.js";
// FixMates side og kort. Al data kommer fra Home Assistant; her bliver det kun vist.
import { dress, follow, lookCss, lookTitle, openLook, wear } from "./look.js";
import { hubTitle, offerUndo, openHub } from "./hub.js";
import { byRoom, csv, worth } from "./insure.js";
import { withMoney, worthAll, worthNow } from "./money.js";
import { withGarage } from "./garage.js";
import { withPapers } from "./papers.js";
import { withService } from "./service.js";
import { qrSvg } from "./qr.js";
import { COUNTRIES, KINDS, TEXT, UNITS, complaint, every, guessKind, say, tel, when } from "./text.js";

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const CSS = `
:host { display: block; color: var(--primary-text-color); font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); --fm: #2f7d6d; --fm-soft: color-mix(in srgb, var(--fm) 14%, transparent); --line: var(--divider-color, #ddd); --card: var(--ha-card-background, var(--card-background-color, #fff)); }
* { box-sizing: border-box; }
[hidden] { display: none !important; }
button, input, select, textarea { font: inherit; color: inherit; }
button { cursor: pointer; }
:focus-visible { outline: 2px solid var(--fm); outline-offset: 2px; }
.page { min-height: 100vh; background: var(--primary-background-color, #f4f4f4); padding-bottom: 40px; }
header { position: sticky; top: 0; z-index: 2; display: flex; align-items: center; gap: 8px; padding: 10px 12px; padding-top: max(10px, env(safe-area-inset-top)); background: var(--fm); color: var(--on, #fff); }
header h1 { margin: 0; font-size: 1.2rem; flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
@media (max-width: 420px) { header { gap: 0; padding-inline: 6px; } header h1 { font-size: 1.05rem; padding-left: 4px; } }
header button { width: 44px; height: 44px; border: 0; border-radius: 12px; background: transparent; font-size: 1.3rem; }
nav { display: flex; gap: 8px; padding: 12px; max-width: 900px; margin: 0 auto; }
nav button { flex: 1; min-width: 0; overflow-wrap: anywhere; min-height: 44px; border: 1px solid var(--line); border-radius: 14px; background: var(--card); }
nav button:focus-visible, header button:focus-visible { outline: 3px solid currentColor; outline-offset: -4px; }
nav button.on { background: var(--fm); border-color: var(--fm); color: var(--on, #fff); font-weight: 600; }
main { max-width: 900px; margin: 0 auto; padding: 0 12px; }
h2 { font-size: 1rem; margin: 22px 2px 8px; }
h3 { font-size: .95rem; margin: 18px 0 6px; }
.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.stat, .row, .tile, .empty { background: var(--card); border: 1px solid var(--line); border-radius: 16px; }
.stat { padding: 12px; text-align: center; font: inherit; color: inherit; }
.months { display: grid; grid-template-columns: repeat(12, 1fr); gap: 2px; height: 120px; margin: 8px 0 14px; }
.months div { display: flex; flex-direction: column; justify-content: flex-end; min-width: 0; text-align: center; }
.months i { display: block; margin: 0 auto; width: 70%; border-radius: 4px 4px 0 0; background: var(--fm); flex: none; }
.months small { font-size: .65rem; overflow: hidden; }
.stat b { display: block; font-size: 1.4rem; }
small, .sub { color: var(--secondary-text-color); font-size: .85rem; }
.row { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; padding: 12px; margin-bottom: 8px; }
.row.late { border-color: #d9822b; }
.row .t { flex: 1 1 60%; min-width: 0; overflow-wrap: anywhere; }
.row .t b { display: block; }
.link { min-height: 44px; border: 0; background: none; padding: 0; text-align: left; }
.ico { font-size: 1.6rem; }
.btn { min-height: 44px; padding: 8px 14px; border-radius: 12px; border: 1px solid var(--line); background: var(--card); }
.btn.go { background: var(--fm); border-color: var(--fm); color: var(--on, #fff); font-weight: 600; }
.btn.bad { color: color-mix(in srgb, #b3261e 62%, var(--primary-text-color, #222)); }
a.btn { display: inline-flex; align-items: center; color: inherit; text-decoration: none; }
.btn:disabled { opacity: .5; }
.acts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; }
.tile { padding: 12px; text-align: left; overflow-wrap: anywhere; }
.tile b, .tile small { display: block; }
.tile .late { color: color-mix(in srgb, #b35c00 62%, var(--primary-text-color, #222)); font-weight: 600; }
.cover { padding: 12px; margin: 10px 0; border-radius: 14px; background: var(--fm-soft); line-height: 1.7; }
.warn { color: color-mix(in srgb, #b35c00 62%, var(--primary-text-color, #222)); font-weight: 600; }
.cover .old { opacity: .65; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0 0; }
.chips button { min-height: 40px; padding: 4px 12px; border-radius: 20px; border: 1px solid var(--line); background: var(--card); }
.chips button.on { background: var(--fm); border-color: var(--fm); color: var(--on, #fff); }
.pick { max-height: 40vh; overflow-y: auto; margin-top: 8px; padding: 0 10px; border: 1px solid var(--line); border-radius: 12px; }
.pick label.check { border-bottom: 1px solid var(--line); padding: 4px 0; }
.pick label.check:last-child { border: 0; }
.pick span { min-width: 0; overflow-wrap: anywhere; }
.pick small { display: block; }
.file { position: relative; display: inline-flex; align-items: center; margin-top: 10px; color: inherit; font-size: 1rem; }
.file input { position: absolute; inset: 0; width: 100%; height: 100%; min-height: 0; margin: 0; padding: 0; opacity: 0; cursor: pointer; }
.line { margin-top: 10px; padding: 10px 12px 12px; border: 1px solid var(--line); border-radius: 12px; }
.shots { min-width: 0; margin-top: 10px; }
.shot { position: relative; margin-top: 6px; }
.shot img { display: block; width: 100%; min-height: 60px; border-radius: 12px; background: var(--fm-soft); }
.shot .x { position: absolute; top: 4px; right: 4px; border-radius: 50%; background: #000a; color: #fff; }
.empty { padding: 24px 16px; text-align: center; }
dialog { width: min(560px, 100%); max-width: 100%; max-height: 92%; border: 0; border-radius: 20px; padding: 0; background: var(--card); color: inherit; }
dialog::backdrop { background: #0008; }
.box { padding: 18px 16px; }
.head { display: flex; align-items: center; gap: 10px; }
.head h2 { flex: 1; margin: 0; font-size: 1.15rem; overflow-wrap: anywhere; }
.x { width: 44px; height: 44px; border: 0; background: none; font-size: 1.3rem; }
label { display: block; margin-top: 10px; font-size: .85rem; color: var(--secondary-text-color); }
label > input, label > select, label > textarea, .search { display: block; width: 100%; min-height: 44px; margin-top: 4px; padding: 8px 12px; border: 1px solid var(--line); border-radius: 12px; background: var(--primary-background-color, #fff); color: var(--primary-text-color); font-size: 16px; }
label.check { display: flex; gap: 10px; align-items: center; min-height: 44px; margin: 0; color: inherit; font-size: 1rem; }
label.check input { width: 22px; min-height: 22px; margin: 0; flex: none; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.facts { margin: 10px 0; line-height: 1.6; overflow-wrap: anywhere; }
.err { min-height: 1.4em; margin: 8px 0 0; color: color-mix(in srgb, #b3261e 62%, var(--primary-text-color, #222)); }
summary { min-height: 44px; display: flex; align-items: center; cursor: pointer; margin-top: 8px; }
summary::before { content: "▸"; margin-right: 8px; }
details[open] > summary::before { content: "▾"; }
#toast { position: fixed; inset: auto; left: 50%; bottom: 88px; transform: translateX(-50%); margin: 0; padding: 12px 18px; border: 0; border-radius: 12px; background: #222; color: #fff; z-index: 9; max-width: 90vw; width: max-content; }
#toast:empty { display: none; }
ha-card { padding: 14px; }
ha-card .row { border: 0; padding: 8px 0; margin: 0; border-radius: 0; }
`;

const FILES = "image/jpeg,image/png,image/webp,application/pdf";

/** Et stort foto gøres mindre, så det er hurtigt at sende og let for en AI at læse. */
async function shrink(file) {
  if (!file.type.startsWith("image/") || file.size < 1500000) return file;
  try {
    const image = await createImageBitmap(file);
    const scale = Math.min(1, 2400 / Math.max(image.width, image.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(image.width * scale);
    canvas.height = Math.round(image.height * scale);
    canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
    const small = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.85));
    return small && small.size < file.size ? small : file;
  } catch {
    return file; // kan billedet ikke tegnes, sendes det, som det er
  }
}

/** Fælles for siden og kortet: forbindelsen, teksterne og knapperne. */
class Base extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<style>${CSS}${lookCss("--fm")}</style><div id="main"></div><dialog></dialog><div id="toast" role="status" popover="manual"></div>`;
    this.main = this.shadowRoot.getElementById("main");
    this.dialog = this.shadowRoot.querySelector("dialog");
    this.shadowRoot.addEventListener("click", (e) => {
      const el = e.target.closest("[data-act]");
      if (el) this.act(el.dataset.act, el.dataset, el);
    });
    this.shadowRoot.addEventListener("submit", (e) => {
      e.preventDefault();
      if (this.onSave) this.onSave(new FormData(e.target), e.target);
    });
    this.dialog.addEventListener("close", () => {
      this.view = null;
      this.onSave = null;
    });
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this.connect();
  }

  get hass() {
    return this._hass;
  }

  connectedCallback() {
    this.connect();
  }

  disconnectedCallback() {
    if (this.link) this.link.removeEventListener("ready", this.reopen);
    this.link = null;
    this.hangUp();
  }

  hangUp() {
    clearTimeout(this.retry);
    if (this.stop) this.stop.then((stop) => stop()).catch(() => {});
    this.stop = null;
  }

  /** Efter en genstart er Home Assistant klar, før FixMate er det. Derfor åbner siden selv igen. */
  reopen = () => {
    this.hangUp();
    this.connect();
  };

  connect() {
    if (!this._hass || !this.isConnected || this.stop) return;
    wear(this, "fixmate", this._hass, (look) => dress(this, look, "--fm"));
    this.draw();
    if (!this.link) {
      this.link = this._hass.connection;
      this.link.addEventListener("ready", this.reopen);
    }
    const stop = (this.stop = follow(this.link, (data) => {
      this.data = data;
      this.draw();
      if (this.view) this.view();
    }, { type: "fixmate/subscribe" }));
    stop.catch(() => {
      if (this.stop !== stop) return; // en nyere er i gang
      // Home Assistant er måske ved at starte
      this.stop = null;
      this.failed = true;
      this.draw();
      this.retry = setTimeout(() => this.connect(), 5000);
    });
  }

  get lang() {
    return (this._hass.language || "en").startsWith("da") ? 0 : 1;
  }

  t(key, values) {
    return esc(say(this.lang, key, values));
  }

  day(iso) {
    return new Date(`${iso}T12:00`).toLocaleDateString(this._hass.language || "en", { day: "numeric", month: "short", year: "numeric" });
  }

  money(n) {
    const currency = (this._hass.config && this._hass.config.currency) || "DKK";
    return n.toLocaleString(this._hass.language || "en", { style: "currency", currency, maximumFractionDigits: n % 1 ? 2 : 0 });
  }

  toast(text) {
    const el = this.shadowRoot.getElementById("toast");
    if (el.showPopover && this.isConnected) {
      // Øverst, også over et åbent vindue
      if (el.matches(":popover-open")) el.hidePopover();
      el.showPopover();
    }
    el.textContent = text;
    clearTimeout(this.toasting);
    this.toasting = setTimeout(() => {
      el.textContent = "";
      if (el.hidePopover && el.matches(":popover-open")) el.hidePopover();
    }, 3500);
  }

  problem(err) {
    const code = `e_${(err && err.code) || "failed"}`;
    return say(this.lang, TEXT[code] ? code : "e_failed");
  }

  async do(action, data = {}) {
    try {
      const answer = (await this._hass.connection.sendMessagePromise({ type: "fixmate/do", action, data })) || {};
      if (answer.undo) offerUndo(this._hass, "fixmate", answer.undo, action === "spend" ? say(this.lang, "spentOk") : "");
      return answer;
    } catch (err) {
      const text = this.problem(err);
      const place = this.dialog.open && this.dialog.querySelector(".err");
      if (place) place.textContent = text;
      else this.toast(text);
      return null;
    }
  }

  open(html, view = null) {
    this.dialog.innerHTML = `<div class="box">${html}</div>`;
    this.view = view;
    this.onSave = null;
    if (!this.dialog.open && this.isConnected) this.dialog.showModal(); // siden kan være forladt imens
  }

  head(title) {
    return `<div class="head"><h2>${title}</h2><button class="x" type="button" data-act="close" aria-label="${this.t("close")}">✕</button></div>`;
  }

  /** "2 år" eller "30 måneder" */
  span(n) {
    if (!n) return say(this.lang, "none");
    if (n % 12) return say(this.lang, "months", { n });
    return n === 12 ? say(this.lang, "year1") : say(this.lang, "years", { n: n / 12 });
  }

  /** Slet kræver to tryk på den samme knap. */
  armed(el) {
    if (el.dataset.armed) return true;
    el.dataset.armed = "1";
    const text = el.textContent;
    el.textContent = say(this.lang, "sure");
    setTimeout(() => {
      delete el.dataset.armed;
      el.textContent = text;
    }, 4000);
    return false;
  }

  task(id) {
    return this.data.tasks.find((t) => t.id === id);
  }

  thing(id) {
    return this.data.things.find((t) => t.id === id);
  }

  icon(task) {
    const thing = this.thing(task.thing);
    return KINDS[thing ? thing.kind : "other"][0];
  }

  /** Ring til den håndværker, der står på opgaven. */
  call(craft) {
    if (!craft) return "";
    const name = `${craft.name}${craft.trade ? ` (${craft.trade})` : ""}`;
    return craft.phone ? `<a class="btn" href="${esc(tel(craft.phone))}" aria-label="${this.t("callUp")}: ${esc(name)}">📞 ${this.t("callUp")}</a>` : `<a class="btn" href="mailto:${esc(craft.mail)}" aria-label="${this.t("write")}: ${esc(name)}">✉️ ${this.t("write")}</a>`;
  }

  craft(id) {
    return this.data.crafts.find((c) => c.id === id);
  }

  row(task) {
    const late = task.days !== null && task.days < 0;
    const sub = task.days === null ? this.t("bySensor") : `${esc(when(this.lang, task.days))} · ${esc(this.day(task.due))}`;
    return `<div class="row ${late ? "late" : ""}"><span class="ico" aria-hidden="true">${this.icon(task)}</span>
      <button class="link t" data-act="${task.thing ? "thing" : "edit-task"}" data-id="${esc(task.thing || task.id)}"><b>${esc(task.title)}</b><small>${sub}</small></button>${this.call(this.craft(task.craft))}
      ${task.days !== null && task.days <= 0 ? `<button class="btn" data-act="later" data-id="${esc(task.id)}">${this.t("later")}</button>` : ""}
      <button class="btn go" data-act="done" data-id="${esc(task.id)}">${this.t("done")}</button></div>`;
  }

  act(act, { id }, el) {
    if (act === "close") this.dialog.close();
    else if (act === "done") this.doneForm(id);
    else if (act === "later") this.do("later", { id });
    else if (act === "remove_pic") this.do(act, { id, task: el.dataset.task }).then((ok) => ok && this.drawPics(el.dataset.task));
    else return false;
    return el !== null;
  }

  /** Har tingen garanti eller reklamationsret lige nu? */
  covered(task) {
    const thing = this.thing(task.thing);
    return !!thing && Math.max(thing.left.claims ?? -1, thing.left.warranty ?? -1) >= 0;
  }

  note(key, values) {
    const place = this.dialog.querySelector(".err");
    if (place) place.textContent = key ? say(this.lang, key, values) : "";
  }

  /** Send en fil. Svarer med dens id, eller null når det gik galt og er sagt. */
  async send(where, file, extra = "") {
    if (!file) return null;
    const small = await shrink(file);
    if (small.size > 10 * 1024 * 1024) {
      this.note("e_size");
      return null;
    }
    this.note("uploading");
    try {
      const answer = await this._hass.fetchWithAuth(`/api/fixmate/upload/${where}?name=${encodeURIComponent(file.name)}${extra}`, { method: "POST", body: small });
      const body = await answer.json().catch(() => ({}));
      this.note(answer.ok ? "" : TEXT[`e_${body.message}`] ? `e_${body.message}` : "e_failed");
      return answer.ok ? body.id : null;
    } catch {
      this.note("e_failed");
      return null;
    }
  }

  /** Billederne får et link med underskrift, der kun virker kort. */
  async showPics() {
    for (const img of this.dialog.querySelectorAll("img[data-pic]:not([src])")) {
      try {
        const { path } = await this._hass.callWS({ type: "auth/sign_path", path: `/api/fixmate/file/${img.dataset.pic}`, expires: 60 });
        img.src = this._hass.hassUrl ? this._hass.hassUrl(path) : path;
      } catch {
        img.hidden = true;
      }
    }
  }

  /** Før og efter ved siden af hinanden. */
  pics(rows, edit = "") {
    return `<div class="two">${["before", "after"].map((when) => {
      const mine = rows.filter((p) => p.when === when);
      return `<div class="shots"><b>${this.t(when)}</b>${mine.map((p) => `<div class="shot"><img data-pic="${esc(p.id)}" alt="${this.t(when)}">${edit ? `<button class="x" type="button" data-act="remove_pic" data-id="${esc(p.id)}" data-task="${esc(edit)}" aria-label="${this.t("remove")}">✕</button>` : ""}</div>`).join("")}${edit ? `<label class="btn file">📷 ${this.t("takePic")}<input type="file" accept="image/jpeg,image/png,image/webp" data-when="${when}"></label>` : mine.length ? "" : `<small>${this.t("noPic")}</small>`}</div>`;
    }).join("")}</div>`;
  }

  drawPics(id) {
    const place = this.dialog.querySelector("#pics"), task = this.task(id);
    if (!place || !task) return;
    place.innerHTML = this.pics(task.pics, id);
    this.showPics();
    for (const input of place.querySelectorAll("input[type=file]")) input.addEventListener("change", async () => {
      const file = input.files[0];
      input.disabled = true;
      await this.send(id, file, `&when=${input.dataset.when}`);
      if (place.isConnected) this.drawPics(id);
    });
  }

  doneForm(id) {
    const task = this.task(id);
    if (!task) return;
    const today = this.data.today;
    this.open(`${this.head(esc(task.title))}<form>
      <label>${this.t("doneTitle")}<input type="date" name="day" value="${today}" max="${today}" required></label>
      <label>${this.t("cost")}<input name="cost" inputmode="decimal"></label>
      <label>${this.t("who")}<input name="note" maxlength="300" value="${esc((this.craft(task.craft) || {}).name)}"></label>
      ${this.covered(task) ? `<label>🛡️ ${this.t("savedCost")}<input name="saved" inputmode="decimal"></label>` : ""}
      <div id="pics"></div><small>${this.t("picHint")}</small>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("done")}</button></div></form>`, () => this.drawPics(id));
    this.drawPics(id);
    this.onSave = async (form) => {
      if (await this.do("done", { id, ...Object.fromEntries(form) })) this.dialog.close();
    };
  }
}

const Panel = withService(withMoney(withGarage(withPapers(Base))));

class FixMatePanel extends Panel {
  tab = "overview";
  filter = "all";

  set narrow(value) {
    this._narrow = value;
    if (this._hass) this.draw();
  }

  /** Et link som /fixmate?thing=… åbner tingen, fx fra RoomMate. */
  follow() {
    const ask = this.data && location.pathname.startsWith("/fixmate") && new URLSearchParams(location.search);
    if (!ask || !["thing", "new", "receipt", "crafts", "contracts", "cards", "costs", "cars", "paints"].some((x) => ask.has(x))) return;
    history.replaceState(history.state, "", location.pathname);
    const id = ask.get("thing");
    if (ask.get("receipt")) setTimeout(() => this.readReceipt(ask.get("receipt")));
    else if (ask.has("crafts")) setTimeout(() => this.crafts());
    else if (ask.has("contracts")) setTimeout(() => this.contracts());
    else if (ask.has("cards")) setTimeout(() => this.cards());
    else if (ask.has("cars")) setTimeout(() => this.cars());
    else if (ask.has("paints")) setTimeout(() => this.paints());
    else if (ask.has("costs")) setTimeout(() => this.costs());
    else if (id) this.thing(id) && setTimeout(() => this.sheet(id));
    else {
      // En pakke fra PostMate er en ny ting
      const get = (key) => (ask.get(key) || "").slice(0, 80);
      const name = get("new");
      setTimeout(() => this.thingForm({ name, kind: guessKind(name, get("model")), shop: get("shop"), brand: get("brand"), model: get("model"), serial: get("serial"), bought: "" }));
    }
  }

  draw() {
    if (!this._hass) return;
    this.follow();
    // Bliver der skrevet i søgefeltet, må det ikke forsvinde under fingrene
    const search = this.shadowRoot.activeElement && this.shadowRoot.activeElement.classList.contains("search");
    const body = !this.data ? `<div class="empty">${this.t(this.failed ? "off" : "loading")}</div>` : this.tab === "overview" ? this.overview() : this.list();
    this.main.innerHTML = `<div class="page"><header>
        <button data-act="menu" aria-label="${this.t("menu")}">☰</button><h1>🔧 FixMate</h1>
        <button data-act="planner" ${this.data ? "" : "disabled"} aria-label="${this.lang ? "Workshop" : "Værksted"}" title="${this.lang ? "Workshop" : "Værksted"}">📋</button>
        <button data-act="hub" aria-label="${esc(hubTitle(this._hass))}" title="${esc(hubTitle(this._hass))}">✨</button>
        <button data-act="look" aria-label="${esc(lookTitle(this._hass))}" title="${esc(lookTitle(this._hass))}">🎨</button>
        ${this.data ? `<button data-act="settings" aria-label="${this.t("settings")}">⚙️</button>` : ""}</header>
      <nav>${["overview", "things"].map((k) => `<button class="${this.tab === k ? "on" : ""}" data-act="tab" data-id="${k}" aria-pressed="${this.tab === k}">${this.t(k)}</button>`).join("")}</nav>
      <main>${body}</main></div>`;
    if (search) {
      const field = this.main.querySelector(".search");
      if (field) {
        field.focus();
        field.setSelectionRange(field.value.length, field.value.length);
      }
    }
    const field = this.main.querySelector(".search");
    if (field) field.addEventListener("input", () => {
      this.query = field.value;
      this.main.querySelector("#list").innerHTML = this.tiles();
    });
  }

  overview() {
    const { tasks, things, spent } = this.data;
    const add = `<div class="acts" style="justify-content:center"><button class="btn go" data-act="new-thing">＋ ${this.t("addThing")}</button><button class="btn" data-act="devices">${this.t("fromHa")}</button>${this.paperButtons()}${this.garageButtons()}</div>`;
    if (!things.length && !tasks.length && !["contracts", "cards", "cars", "paints"].some((k) => this.data[k].length)) return `<div class="empty"><div class="ico">🧰</div><p>${this.t("empty")}</p>${add}</div>`;
    const open = tasks.filter((t) => t.days !== null);
    const now = open.filter((t) => t.days <= 0);
    const soon = open.filter((t) => t.days > 0 && t.days <= 30);
    const ending = things.flatMap((t) => ["claims", "warranty", "back"].map((what) => ({ t, what, left: t.left[what], day: t.ends[what] })))
      .filter((x) => x.left !== null && x.left >= 0 && x.left <= (x.what === "back" ? 14 : 90)).sort((a, b) => a.left - b.left);
    const lent = things.filter((t) => t.lent).sort((a, b) => (a.lent.back || "9999").localeCompare(b.lent.back || "9999"));
    return `<div class="stats"><div class="stat"><b>${things.length}</b><small>${this.t("count")}</small></div><div class="stat"><b>${now.length}</b><small>${this.t("waiting")}</small></div><button class="stat" data-act="costs"><b>${esc(this.money(spent))}</b><small>${this.t("spent")}</small></button></div>
      <h2>${this.t("now")}</h2>${now.map((t) => this.row(t)).join("") || `<div class="empty">✅ ${this.t("allGood")}</div>`}
      ${this.carRows()}${this.paperRows()}${soon.length ? `<h2>${this.t("soon")}</h2>${soon.map((t) => this.row(t)).join("")}` : ""}
      ${lent.length ? `<h2>${this.t("lentOut")}</h2>${lent.map((t) => this.lentRow(t, true)).join("")}` : ""}
      ${ending.length ? `<h2>${this.t("warranties")}</h2>${ending.map((x) => `<div class="row"><span class="ico">${{ claims: "⚖️", back: "↩️" }[x.what] || "🛡️"}</span><button class="link t" data-act="thing" data-id="${esc(x.t.id)}"><b>${esc(x.t.name)}</b><small>${this.t(x.what)} · ${esc(when(this.lang, x.left))} · ${esc(this.day(x.day))}</small></button></div>`).join("")}` : ""}
      <div class="acts"><button class="btn go" data-act="new-thing">＋ ${this.t("addThing")}</button><button class="btn" data-act="receipt">🧾 ${this.t("receipt")}</button><button class="btn" data-act="devices">${this.t("fromHa")}</button><button class="btn" data-act="crafts">👷 ${this.t("crafts")}</button>${this.paperButtons()}${this.garageButtons()}${this.moneyButton()}<button class="btn" data-act="new-task">＋ ${this.t("addTask")}</button></div>`;
  }

  area(id) {
    const area = (this._hass.areas || {})[id];
    return area ? area.name : "";
  }

  list() {
    return `<input class="search" type="search" placeholder="${this.t("search")}" aria-label="${this.t("search")}" value="${esc(this.query || "")}">
      <div class="chips">${["all", "nodate", "nofile", "covered", "lent"].map((k) => `<button class="${this.filter === k ? "on" : ""}" data-act="filter" data-id="${k}" aria-pressed="${this.filter === k}">${this.t(`f_${k}`)}</button>`).join("")}</div>
      <div id="list">${this.tiles()}</div>
      <div class="acts"><button class="btn go" data-act="new-thing">＋ ${this.t("addThing")}</button><button class="btn" data-act="receipt">🧾 ${this.t("receipt")}</button><button class="btn" data-act="devices">${this.t("fromHa")}</button><button class="btn" data-act="crafts">👷 ${this.t("crafts")}</button>${this.paperButtons()}${this.garageButtons()}${this.moneyButton()}${this.data.things.length ? `<button class="btn" data-act="labels">🏷️ ${this.t("printAll")}</button><button class="btn" data-act="insure">📋 ${this.t("insure")}</button>` : ""}</div>`;
  }

  tiles() {
    const words = (this.query || "").toLowerCase().split(/\s+/).filter(Boolean);
    const keep = { all: () => true, nodate: (t) => !t.bought, nofile: (t) => !t.files.length, covered: (t) => Math.max(t.left.claims ?? -1, t.left.warranty ?? -1) >= 0, lent: (t) => !!t.lent }[this.filter];
    const rows = this.data.things.filter(keep).filter((t) => {
      const text = [t.name, t.brand, t.model, t.serial, t.shop, t.note, t.lent ? t.lent.to : "", this.area(t.area), KINDS[t.kind][1 + this.lang]].join(" ").toLowerCase();
      return words.every((w) => text.includes(w));
    });
    this.shown = rows.map((t) => t.id);
    if (!rows.length) return `<p class="sub">${this.t("nothing")}</p>`;
    const rooms = new Map();
    for (const t of rows) {
      const room = this.area(t.area) || say(this.lang, "noRoom");
      rooms.set(room, [...(rooms.get(room) || []), t]);
    }
    return [...rooms].sort(([a], [b]) => a.localeCompare(b)).map(([room, list]) => `<h2>${esc(room)}</h2><div class="tiles">${list.map((t) => {
      const next = this.data.tasks.find((x) => x.thing === t.id && x.days !== null);
      return `<button class="tile" data-act="thing" data-id="${esc(t.id)}"><span class="ico">${KINDS[t.kind][0]}</span><b>${esc(t.name)}</b><small>${esc([t.brand, t.model].filter(Boolean).join(" "))}</small>${this.badge(t)}${t.lent ? `<small class="${t.lent.left !== null && t.lent.left <= 0 ? "late" : ""}">🤝 ${esc(t.lent.to)}${t.lent.back ? ` · ${esc(when(this.lang, t.lent.left))}` : ""}</small>` : ""}${next ? `<small class="${next.days <= 0 ? "late" : ""}">${esc(next.name)}: ${esc(when(this.lang, next.days))}</small>` : ""}</button>`;
    }).join("")}</div>`).join("");
  }

  /** Kort på flisen: hvornår den er købt, og hvor længe den er dækket. */
  badge(t) {
    if (!t.bought) return "";
    const last = ["claims", "warranty"].filter((k) => t.ends[k]).sort((a, b) => t.ends[b].localeCompare(t.ends[a]))[0];
    const cover = last && (t.left[last] < 0 ? say(this.lang, "claimsOver") : say(this.lang, `${last}To`, { day: this.day(t.ends[last]) }));
    return `<small>🧾 ${esc(this.day(t.bought))}</small>${cover ? `<small>${last === "claims" ? "⚖️" : "🛡️"} ${esc(last === "warranty" && t.left[last] < 0 ? say(this.lang, "warrantyOver") : cover)}</small>` : ""}`;
  }

  act(act, data, el) {
    if (super.act(act, data, el)) return true;
    const { id } = data;
    if (act === "menu") this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
    else if (act === "tab") {
      this.tab = id;
      this.draw();
      this.main.querySelector('nav button[aria-pressed="true"]')?.focus({preventScroll:true});
    } else if (act === "settings") this.settings();
    else if (act === "look") openLook(this._hass, "fixmate", { accent: "#2f7d6d" });
    else if (act === "planner") openPlanner(this);
    else if (act === "hub") openHub(this._hass);
    else if (act === "ask") this.askForm(id);
    else if (act === "label") this.label(id);
    else if (act === "labels") this.print(this.data.things.filter((x) => this.shown.includes(x.id)));
    else if (act === "print") this.print([this.thing(id)].filter(Boolean));
    else if (act === "insure") this.insure();
    else if (act === "new-thing") this.thingForm({});
    else if (act === "edit-thing") this.thingForm(this.thing(id));
    else if (act === "thing") this.sheet(id);
    else if (act === "devices") this.devices();
    else if (act === "filter") {
      this.filter = id;
      this.draw();
    } else if (act === "receipt") this.receipt(id);
    else if (act === "crafts") this.crafts();
    else if (act === "craft") this.craftForm(id);
    else if (act === "remove_craft" && this.armed(el)) this.do(act, { id }).then((ok) => ok && this.crafts());
    else if (act === "lend") this.lendForm(id);
    else if (act === "home") this.do(act, { id });
    else if (act === "complain") this.complain(id);
    else if (act === "pick-all") this.dialog.querySelectorAll(".pick label:not([hidden]) input").forEach((box) => (box.checked = true));
    else if (act === "open-device") {
      this.dialog.close();
      history.pushState(null, "", `/config/devices/device/${id}`);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    } else if (act === "new-task") this.taskForm({ thing: id || "" });
    else if (act === "edit-task") this.taskForm(this.task(id));
    else if (act === "undo") this.do("undo", { id });
    else if (act === "file") this.showFile(id);
    else if (act === "shots") this.shots(id, Number(data.n));
    else if (act === "download") this.download(`/api/fixmate/file/${id}?download=1`);
    else if (act === "read") this.readFile(id, data.thing, el);
    else if (act === "backup") this.backup();
    else if (act === "export") this.download("/api/fixmate/backup");
    else if (act === "import" && (id === "add" || this.armed(el))) this.useBackup(id, el);
    else if (act === "shop") this.do("shop", { id }).then((ok) => ok && this.toast(say(this.lang, "shopped")));
    else if (act === "test") this.test(el);
    else if (act === "part") this.partForm(data.thing, id);
    else if (act === "shop_part") this.do(act, { id, thing: data.thing }).then((ok) => ok && this.toast(say(this.lang, "shopped")));
    else if (act === "remove_part" && this.armed(el)) this.do(act, { id, thing: data.thing }).then((ok) => ok && this.sheet(data.thing));
    else if (["remove_thing", "remove_task", "remove_file"].includes(act) && this.armed(el)) {
      this.do(act, { id, thing: data.thing }).then((ok) => ok && act !== "remove_file" && this.dialog.close());
    }
    return true;
  }

  // --- en ting ---

  sheet(id) {
    const thing = this.thing(id);
    if (!thing) return this.dialog.close();
    const top = this.dialog.scrollTop;
    const tasks = this.data.tasks.filter((t) => t.thing === id);
    const facts = [[thing.brand, thing.model].filter(Boolean).join(" "), thing.serial && `${say(this.lang, "serial")}: ${thing.serial}`, this.area(thing.area), thing.note].filter(Boolean);
    const past = tasks.flatMap((t) => t.history.map((h, n) => ({ ...h, n, task: t.id, name: t.name }))).sort((a, b) => b.day.localeCompare(a.day));
    this.open(`${this.head(`${KINDS[thing.kind][0]} ${esc(thing.name)}`)}
      <div class="facts">${facts.map((f) => `<div>${esc(f)}</div>`).join("")}</div>${thing.lent ? this.lentRow(thing) : ""}${this.cover(thing)}
      <div class="acts">${this.data.settings.ai ? `<button class="btn" data-act="ask" data-id="${esc(id)}">💬 ${this.t("askManual")}</button>` : ""}<button class="btn" data-act="label" data-id="${esc(id)}">🏷️ ${this.t("label")}</button><button class="btn" data-act="lend" data-id="${esc(id)}">🤝 ${this.t(thing.lent ? "lendEdit" : "lend")}</button><button class="btn" data-act="complain" data-id="${esc(id)}">✍️ ${this.t("complain")}</button><button class="btn" data-act="pay-off" data-id="${esc(id)}">🔧 ${this.t("payOff")}</button>${this.serviceButton(id)}</div>
      <h3>${this.t("tasks")}</h3>${tasks.map((t) => this.taskRow(t)).join("")}
      <div class="acts"><button class="btn" data-act="new-task" data-id="${esc(id)}">＋ ${this.t("addTask")}</button></div>
      <h3>${this.t("parts")}</h3>${thing.parts.map((p) => `<div class="row"><button class="link t" data-act="part" data-id="${esc(p.id)}" data-thing="${esc(id)}"><b>🔩 ${esc(p.name)}</b>${p.number ? `<small>${esc(p.number)}</small>` : ""}</button>${p.url ? `<a class="btn" href="${esc(p.url)}" target="_blank" rel="noreferrer noopener" aria-label="${this.t("partOpen")}: ${esc(p.name)}">🔗</a>` : ""}${this.data.can_shop ? `<button class="btn" data-act="shop_part" data-id="${esc(p.id)}" data-thing="${esc(id)}" aria-label="${this.t("shopAdd")}: ${esc(p.name)}">🛒</button>` : ""}</div>`).join("")}
      <div class="acts"><button class="btn" data-act="part" data-thing="${esc(id)}">＋ ${this.t("addPart")}</button></div>
      <h3>${this.t("files")}</h3>${thing.files.map((f) => `<div class="row"><button class="link t" data-act="file" data-id="${esc(f.id)}">${f.type === "application/pdf" ? "📄" : "🖼️"} ${esc(f.name)}</button>${this.data.settings.ai ? `<button class="btn" data-act="read" data-id="${esc(f.id)}" data-thing="${esc(id)}">✨ ${this.t("readFile")}</button>` : ""}<button class="btn" data-act="download" data-id="${esc(f.id)}" aria-label="${this.t("download")}: ${esc(f.name)}">⬇️ ${this.t("download")}</button><button class="btn bad" data-act="remove_file" data-id="${esc(f.id)}" data-thing="${esc(id)}">${this.t("remove")}</button></div>`).join("")}
      <div class="acts"><button class="btn go" data-act="receipt" data-id="${esc(id)}">🧾 ${this.t("receipt")}</button><label class="btn file" style="margin:0">${this.t("addManual")}<input type="file" accept="${FILES}"></label></div>
      ${past.length ? `<h3>${this.t("history")}</h3>${past.slice(0, 30).map((h) => `<div class="facts" style="margin:4px 0">${esc(this.day(h.day))} · ${esc(h.name)}${h.cost ? ` · ${esc(this.money(h.cost))}` : ""}${h.pics ? ` <button class="btn" data-act="shots" data-id="${esc(h.task)}" data-n="${h.n}">📷 ${this.t("beforeAfter")}</button>` : ""}${h.note ? `<br><small>${esc(h.note)}</small>` : ""}</div>`).join("")}` : ""}
      <p class="err" role="alert"></p>
      <div class="acts"><button class="btn" data-act="edit-thing" data-id="${esc(id)}">${this.t("editThing")}</button>${thing.device && (this._hass.devices || {})[thing.device] && this._hass.user && this._hass.user.is_admin ? `<button class="btn" data-act="open-device" data-id="${esc(thing.device)}">${this.t("openDevice")}</button>` : ""}<button class="btn bad" data-act="remove_thing" data-id="${esc(id)}">${this.t("remove")}</button></div>`, () => this.sheet(id));
    this.dialog.scrollTop = top;
    this.dialog.querySelector("input[type=file]").addEventListener("change", (e) => {
      const file = e.target.files[0];
      e.target.value = ""; // samme fil kan vælges igen, hvis det gik galt
      if (file) this.send(id, file);
    });
    return undefined;
  }

  // --- udlån, håndværkere og brevet til butikken ---

  lentRow(thing, link = false) {
    const { to, since, back, left } = thing.lent;
    const text = `${this.t("lentOutTo", { to, day: this.day(since) })}${back ? ` · ${this.t("dueBack", { when: when(this.lang, left) })}` : ""}`;
    const id = esc(thing.id);
    return `<div class="row ${left !== null && left < 0 ? "late" : ""}"><span class="ico" aria-hidden="true">🤝</span>${link ? `<button class="link t" data-act="thing" data-id="${id}"><b>${esc(thing.name)}</b><small>${text}</small></button>` : `<span class="t">${text}</span>`}
      <button class="btn" data-act="home" data-id="${id}">${this.t("isHome")}</button></div>`;
  }

  lendForm(id) {
    const thing = this.thing(id);
    if (!thing) return;
    const lent = thing.lent || {};
    const names = [...new Set([...Object.values(this._hass.states).filter((s) => s.entity_id.startsWith("person.")).map((s) => s.attributes.friendly_name), ...this.data.things.map((t) => t.lent && t.lent.to)].filter(Boolean))];
    this.open(`${this.head(`🤝 ${esc(thing.name)}`)}<form><label>${this.t("lentTo")}<input name="to" maxlength="80" required list="names" autocomplete="off" value="${esc(lent.to)}"></label><datalist id="names">${names.map((n) => `<option value="${esc(n)}"></option>`).join("")}</datalist>
      <label>${this.t("lentBack")}<input type="date" name="back" min="${esc(lent.since || this.data.today)}" value="${esc(lent.back)}"></label><small>${this.t("lendHint")}</small>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="thing" data-id="${esc(id)}">${this.t("cancel")}</button></div></form>`);
    this.onSave = async (data) => {
      if (await this.do("lend", { id, ...Object.fromEntries(data) })) this.sheet(id);
    };
  }

  crafts() {
    const rows = this.data.crafts;
    this.open(`${this.head(`👷 ${this.t("crafts")}`)}${rows.length ? "" : `<p>${this.t("noCrafts")}</p>`}<div class="acts" style="margin-bottom:12px"><button class="btn go" data-act="craft">＋ ${this.t("addCraft")}</button></div>
      ${rows.map((c) => `<div class="row"><button class="link t" data-act="craft" data-id="${esc(c.id)}"><b>${esc(c.name)}</b><small>${esc([c.trade, c.phone || c.mail].filter(Boolean).join(" · "))}</small>${c.note ? `<br><small>${esc(c.note)}</small>` : ""}</button>${this.call(c)}</div>`).join("")}`, () => this.crafts());
  }

  craftForm(id) {
    const craft = this.craft(id) || {};
    this.open(`${this.head(this.t(craft.id ? "editCraft" : "addCraft"))}<form>
      <label>${this.t("craftName")}<input name="name" maxlength="80" required value="${esc(craft.name)}"></label>
      <label>${this.t("trade")}<input name="trade" maxlength="80" list="trades" value="${esc(craft.trade)}"></label><datalist id="trades">${say(this.lang, "trades").split(",").map((x) => `<option value="${esc(x)}"></option>`).join("")}</datalist>
      <label>${this.t("phone")}<input name="phone" type="tel" maxlength="30" value="${esc(craft.phone)}"></label>
      <label>${this.t("mail")}<input name="mail" type="email" maxlength="120" value="${esc(craft.mail)}"></label>
      <label>${this.t("note")}<input name="note" maxlength="300" value="${esc(craft.note)}"></label>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="crafts">${this.t("cancel")}</button>${craft.id ? `<button class="btn bad" type="button" data-act="remove_craft" data-id="${esc(craft.id)}">${this.t("remove")}</button>` : ""}</div></form>`);
    this.onSave = async (data) => {
      if (await this.do("craft", { craft: { ...Object.fromEntries(data), id: craft.id || "" } })) this.crafts();
    };
  }

  /** Et udkast til butikken. Det bliver kun skrevet, aldrig sendt. */
  complain(id) {
    const thing = this.thing(id);
    if (!thing) return;
    const home = ["DK", "PRIVATE", "XX"].includes(thing.guess.country) ? String(this.lang) : "1";
    const wants = ["repair", "swap", "money", "ask"].map((w) => [w, say(this.lang, `w_${w}`)]);
    this.open(`${this.head(`✍️ ${this.t("complain")}`)}<form><label>${this.t("fault")}<textarea name="fault" rows="2" maxlength="600"></textarea></label>
      <div class="two"><label>${this.t("found")}<input type="date" name="found" max="${this.data.today}" value="${this.data.today}"></label><label>${this.t("want")}<select name="want">${this.options(wants, "repair")}</select></label></div>
      <label>${this.t("letterIn")}<select name="lang">${this.options([["0", "Dansk"], ["1", "English"]], home)}</select></label>
      <label>${this.t("letter")}<textarea id="letter" rows="12"></textarea></label><small>${this.t("complainHint")}</small>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go" type="button" id="copy">📋 ${this.t("copyText")}</button><button class="btn" type="button" id="mail">✉️ ${this.t("sendMail")}</button><button class="btn" type="button" id="follow">🔔 ${this.t("follow")}</button><button class="btn" type="button" data-act="thing" data-id="${esc(id)}">${this.t("goBack")}</button></div></form>`);
    const form = this.dialog.querySelector("form"), letter = form.querySelector("#letter");
    let subject = "";
    const write = () => {
      const lang = Number(form.elements.lang.value);
      const day = (iso) => iso && new Date(`${iso}T12:00`).toLocaleDateString(lang ? "en-GB" : "da-DK", { day: "numeric", month: "long", year: "numeric" });
      const draft = complaint(lang, thing, { fault: form.elements.fault.value.trim(), found: day(form.elements.found.value), day: day(thing.bought), want: form.elements.want.value, user: (this._hass.user || {}).name });
      ({ subject } = draft);
      letter.value = draft.body;
    };
    form.addEventListener("input", (e) => e.target !== letter && write());
    write();
    form.querySelector("#copy").addEventListener("click", async () => {
      let ok = true;
      try {
        await navigator.clipboard.writeText(letter.value);
      } catch { // uden https er der ingen udklipsholder
        letter.select();
        ok = document.execCommand("copy");
      }
      this.toast(say(this.lang, ok ? "copied" : "noCopy"));
    });
    form.querySelector("#mail").addEventListener("click", () => window.open(`mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(letter.value.replace(/\n/g, "\r\n"))}`, "_self"));
    form.querySelector("#follow").addEventListener("click", async (e) => {
      const button = e.currentTarget, next = new Date(`${this.data.today}T12:00Z`);
      button.disabled = true;
      next.setUTCDate(next.getUTCDate() + 14);
      const name = say(this.lang, "followTask", { shop: thing.shop || say(this.lang, "theShop") }).slice(0, 80);
      if (await this.do("task", { task: { name, thing: id, next: next.toISOString().slice(0, 10), note: form.elements.fault.value.trim() } })) this.toast(say(this.lang, "followed"));
      else button.disabled = false;
    });
  }

  /** Billederne fra en gang, opgaven blev lavet. */
  shots(id, n) {
    const task = this.task(id), row = task && task.history[n];
    if (!row || !row.pics) return;
    this.open(`${this.head(esc(task.title))}<p>${esc(this.day(row.day))}${row.note ? ` · ${esc(row.note)}` : ""}</p>${this.pics(row.pics)}
      <div class="acts">${task.thing ? `<button class="btn" data-act="thing" data-id="${esc(task.thing)}">${this.t("goBack")}</button>` : ""}</div>`);
    this.showPics();
  }

  // --- mærke på tingen ---

  /** Teksten i mærket. Linket åbner Home Assistants app, også når man er ude. */
  tagUrl(id) {
    return `https://www.home-assistant.io/tag/fixmate-${id}`;
  }

  label(id) {
    const thing = this.thing(id);
    if (!thing) return;
    const tags = Object.values(this._hass.states).filter((s) => s.entity_id.startsWith("tag.") && s.attributes.tag_id && !String(s.attributes.tag_id).startsWith("fixmate-")).map((s) => [s.attributes.tag_id, s.attributes.friendly_name || s.entity_id]);
    if (thing.tag && !tags.some(([x]) => x === thing.tag)) tags.push([thing.tag, thing.tag]);
    this.open(`${this.head(`🏷️ ${esc(thing.name)}`)}<p>${this.t("labelHint")}</p>
      <div style="max-width:220px;margin:0 auto">${qrSvg(this.tagUrl(id), this.t("label"))}</div>
      <div class="acts" style="justify-content:center"><button class="btn go" data-act="print" data-id="${esc(id)}">🖨️ ${this.t("print")}</button></div>
      <h3>NFC</h3><p>${this.t("nfcHint")}</p><p style="overflow-wrap:anywhere"><code>${esc(this.tagUrl(id))}</code></p>
      ${tags.length ? `<label>${this.t("nfcOwn")}<select name="tag">${this.options([["", say(this.lang, "none")], ...tags], thing.tag)}</select></label>` : ""}<p class="err" role="alert"></p>`);
    const pick = this.dialog.querySelector("select");
    if (pick) pick.addEventListener("change", () => this.do("tag", { id, tag: pick.value }));
  }

  /** Mærkerne på et ark, klar til at printe og klippe ud. */
  print(things) {
    if (!things.length) return;
    const page = window.open("", "_blank");
    if (!page) {
      this.toast(say(this.lang, "noPrint"));
      return;
    }
    page.document.write(`<!doctype html><meta charset="utf-8"><title>FixMate</title><style>body{font:14px system-ui;margin:10mm;display:flex;flex-wrap:wrap;gap:4mm}div{width:36mm;padding:2mm;border:1px dashed #999;text-align:center;break-inside:avoid}svg{width:32mm;height:32mm;display:block;margin:auto}b{display:block;overflow-wrap:anywhere}</style>${things.map((t) => `<div>${qrSvg(this.tagUrl(t.id))}<b>${esc(t.name)}</b></div>`).join("")}`);
    page.document.close();
    setTimeout(() => page.print(), 300);
  }

  // --- til forsikringen ---

  /** Kun kvitteringer og billeder af tingen. Manualer skal forsikringen ikke have. */
  proofs(thing) {
    const papers = thing.files.filter((f) => f.receipt || f.type !== "application/pdf");
    return papers.sort((a, b) => !!b.receipt - !!a.receipt);
  }

  insure() {
    const all = this.data.things;
    const missing = all.filter((t) => t.price === null || !this.proofs(t).length).sort((a, b) => a.name.localeCompare(b.name));
    const rooms = byRoom(all, (t) => this.area(t.area), say(this.lang, "noRoom"));
    this.open(`${this.head(`📋 ${this.t("insure")}`)}<p>${this.t("insureHint")}</p><form>
      <h3>${this.t("insureRooms")}</h3>${rooms.map(([name, rows, sum], n) => `<label class="check"><input type="checkbox" name="room" value="${n}" checked>${esc(name)} (${rows.length})${sum ? ` · ${esc(this.money(sum))}` : ""}</label>`).join("")}
      <label class="check"><input type="checkbox" name="pics" checked>🧾 ${this.t("insurePics")}</label>
      <p><b>${this.t("insureSum")}: <span id="sum"></span></b><br>${this.t("insureNow")}: <span id="now"></span></p>
      <div class="acts"><button class="btn go">🖨️ ${this.t("insurePrint")}</button><button class="btn" type="button" id="csv">⬇️ ${this.t("insureCsv")}</button><button class="btn" type="button" data-act="close">${this.t("close")}</button></div></form>
      ${missing.length ? `<h3>${this.t("insureMissing", { n: missing.length })}</h3>${missing.slice(0, 50).map((t) => `<div class="row"><button class="link t" data-act="edit-thing" data-id="${esc(t.id)}"><b>${KINDS[t.kind][0]} ${esc(t.name)}</b><small>${[t.price === null && this.t("noPrice"), !this.proofs(t).length && this.t("noProof")].filter(Boolean).join(" · ")}</small></button></div>`).join("")}` : ""}`);
    const form = this.dialog.querySelector("form");
    const chosen = () => rooms.filter((_, n) => form.querySelector(`[name=room][value="${n}"]`).checked);
    const sum = () => {
      const things = chosen().flatMap(([, rows]) => rows);
      form.querySelector("#sum").textContent = this.money(worth(things));
      form.querySelector("#now").textContent = this.money(worthAll(things, this.data.today));
    };
    form.addEventListener("input", sum);
    sum();
    form.querySelector("#csv").addEventListener("click", () => this.insureFile(chosen()));
    this.onSave = async (data) => this.insurePaper(chosen(), data.has("pics"));
  }

  insureFile(rooms) {
    const head = ["room", "name", "brand", "model", "serial", "bought", "shop", "price", "insureNow", "proofs"].map((k) => say(this.lang, k));
    const rows = rooms.flatMap(([room, things]) => things.map((t) => [room, t.name, t.brand, t.model, t.serial, t.bought || "", t.shop, t.price ?? "", worthNow(t, this.data.today) ?? "", this.proofs(t).map((f) => f.name).join(", ")]));
    const url = URL.createObjectURL(new Blob([csv([head, ...rows], !this.lang)], { type: "text/csv" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `FixMate ${this.data.today}.csv`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }

  /** Et ark i et nyt vindue, klar til at printe eller gemme som PDF. files er billederne på det. */
  async paper(title, files, body, style = "") {
    const page = window.open("", "_blank"); // med det samme, ellers stopper browseren det
    if (!page) {
      this.toast(say(this.lang, "noPrint"));
      return;
    }
    const links = {};
    await Promise.all(files.map(async ({ id }) => {
      const signed = await this._hass.callWS({ type: "auth/sign_path", path: `/api/fixmate/file/${id}`, expires: 300 }).catch(() => null);
      if (signed) links[id] = this._hass.hassUrl ? this._hass.hassUrl(signed.path) : signed.path;
    }));
    if (page.closed) return;
    page.document.write(`<!doctype html><html lang="${this.lang ? "en" : "da"}"><meta charset="utf-8"><title>${esc(title)}</title><style>body{font:13px system-ui;margin:12mm;color:#111;background:#fff}table{width:100%;border-collapse:collapse}td{padding:2mm 0;border-bottom:1px solid #ccc;vertical-align:top;overflow-wrap:anywhere}tr{break-inside:avoid}.n{text-align:right;white-space:nowrap;padding-left:4mm}h2{font-size:15px;margin:6mm 0 1mm;display:flex;justify-content:space-between;break-after:avoid}img{max-width:60mm;max-height:80mm;margin:2mm 2mm 0 0}small{color:#444}${style}</style>${body(links)}`);
    page.document.close();
    // Vent på billederne, men ikke for evigt
    const loaded = Promise.all([...page.document.images].map((img) => img.complete || new Promise((done) => {
      img.onload = img.onerror = done;
    })));
    await Promise.race([loaded, new Promise((done) => setTimeout(done, 20000))]);
    setTimeout(() => page.closed || page.print(), 300);
  }

  async insurePaper(rooms, pics) {
    if (!rooms.length) return;
    const things = rooms.flatMap(([, rows]) => rows);
    const files = pics ? things.flatMap((t) => this.proofs(t)).filter((f) => f.type !== "application/pdf") : [];
    const facts = (t) => [[t.brand, t.model].filter(Boolean).join(" "), t.serial && `${say(this.lang, "serial")}: ${t.serial}`, t.bought && `${say(this.lang, "bought")} ${this.day(t.bought)}`, t.shop].filter(Boolean).join(" · ");
    const row = (t, links) => `<tr><td><b>${esc(t.name)}</b><br><small>${esc(facts(t))}</small>${this.proofs(t).some((f) => !links[f.id]) ? `<br><small>📎 ${esc(this.proofs(t).filter((f) => !links[f.id]).map((f) => f.name).join(", "))}</small>` : ""}${this.proofs(t).some((f) => links[f.id]) ? `<div>${this.proofs(t).filter((f) => links[f.id]).map((f) => `<img src="${esc(links[f.id])}" alt="${esc(f.name)}">`).join("")}</div>` : ""}</td><td class="n">${t.price === null ? "–" : esc(this.money(t.price))}${worthNow(t, this.data.today) === null ? "" : `<br><small>${this.t("paperNow", { now: this.money(worthNow(t, this.data.today)) })}</small>`}</td></tr>`;
    await this.paper(say(this.lang, "insureTitle"), files, (links) => `<h1>${this.t("insureTitle")}</h1><p>${esc(this.day(this.data.today))} · ${this.t("insureCount", { n: things.length })} · <b>${this.t("insureSum")}: ${esc(this.money(worth(things)))}</b> · ${this.t("insureNow")}: ${esc(this.money(worthAll(things, this.data.today)))}<br><small>${this.t("insureNote")}</small></p>
      ${rooms.map(([name, rows, sum]) => `<h2><span>${esc(name)}</span><span>${esc(this.money(sum))}</span></h2><table>${rows.map((t) => row(t, links)).join("")}</table>`).join("")}`);
  }

  // --- spørg manualen ---

  askForm(id) {
    const thing = this.thing(id);
    if (!thing) return;
    this.open(`${this.head(`💬 ${esc(thing.name)}`)}<form><label>${this.t("question")}<input name="question" maxlength="300" required placeholder="${this.t("questionFor")}"></label>
      <small>${this.t("askHint")}</small><p class="answer" role="status" style="white-space:pre-line;overflow-wrap:anywhere"></p><p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("askNow")}</button><button class="btn" type="button" data-act="thing" data-id="${esc(id)}">${this.t("goBack")}</button></div></form>`);
    const place = this.dialog.querySelector(".answer");
    this.dialog.querySelector("input").focus();
    this.onSave = async (data) => {
      place.textContent = say(this.lang, "thinking");
      const found = await this.do("ask", { id, question: data.get("question") });
      if (!place.isConnected) return;
      place.textContent = found ? `${found.text}${found.files.length ? `\n\n📄 ${found.files.join(", ")}` : ""}` : "";
    };
  }

  /** Hvad opgaven venter på: en føler, eller hvor langt tælleren er. */
  waits(t) {
    if (!t.count) return say(this.lang, "bySensor");
    const unit = say(this.lang, t.count.endsWith(":hours") ? "unitHours" : "unitRuns");
    return `${say(this.lang, "used", { used: Math.floor(t.used || 0), per: t.per, unit })}${this.data.counters.some((c) => c.id === t.count) ? "" : ` (${say(this.lang, "counterAway")})`}`;
  }

  taskRow(t) {
    const status = t.closed ? say(this.lang, "finished") : t.days === null ? this.waits(t) : when(this.lang, t.days);
    const how = t.every ? `${say(this.lang, "every")} ${every(this.lang, t.every, t.unit)}` : "";
    return `<div class="row ${t.days !== null && t.days < 0 ? "late" : ""}"><button class="link t" data-act="edit-task" data-id="${esc(t.id)}"><b>${esc(t.name)}</b><small>${esc([status, how].filter(Boolean).join(" · "))}</small>${t.note ? `<br><small>${esc(t.note)}</small>` : ""}</button>
      ${t.closed ? "" : this.call(this.craft(t.craft))}${t.needs && this.data.can_shop ? `<button class="btn" data-act="shop" data-id="${esc(t.id)}" aria-label="${this.t("shopAdd")}: ${esc(t.needs)}">🛒 ${esc(t.needs)}</button>` : t.needs ? `<small>🛒 ${esc(t.needs)}</small>` : ""}
      ${t.history.length ? `<button class="btn" data-act="undo" data-id="${esc(t.id)}">${this.t("undo")}</button>` : ""}
      ${t.closed ? "" : `<button class="btn go" data-act="done" data-id="${esc(t.id)}">${this.t("done")}</button>`}</div>`;
  }

  /** Det, tingen har kostet i alt, og pr. år, når den er mere end et år gammel. */
  lifetime(thing) {
    if (!thing.upkeep) return "";
    const total = (thing.price || 0) + thing.upkeep;
    const age = thing.bought ? (new Date(this.data.today) - new Date(thing.bought)) / 31557600000 : 0;
    return `<div>💰 ${this.t(thing.price ? "lifetime" : "upkeep", { all: this.money(total), fix: this.money(thing.upkeep) })}${age >= 1 && thing.price ? ` · ${this.t("perYear", { n: this.money(total / age) })}` : ""}</div>
      `;
  }

  /** Købsdato, reklamation og garanti samlet, så det kan ses med ét blik. */
  cover(thing) {
    const { guess, ends, left, bought, shop, price } = thing;
    if (!bought) return `<div class="cover"><div class="warn">🧾 ${this.t("noDate")}</div>${this.lifetime(thing)}</div>`;
    const line = (what, icon, none, over) => {
      const auto = thing[what] === null ? ` <small>(${this.t("isGuess")})</small>` : "";
      if (!ends[what]) return `<div class="old">${icon} ${this.t(none)}</div>`;
      if (left[what] < 0) return `<div class="old">${icon} ${this.t(over)} (${esc(this.day(ends[what]))})${auto}</div>`;
      return `<div class="${left[what] <= 30 ? "warn" : ""}">${icon} ${this.t(`${what}To`, { day: this.day(ends[what]) })} · ${esc(when(this.lang, left[what]))}${auto}</div>`;
    };
    const buy = [say(this.lang, "boughtOn", { day: this.day(bought) }), shop && say(this.lang, "at", { shop })].filter(Boolean).join(" ");
    return `<div class="cover"><div>🧾 <b>${esc(buy)}</b>${price ? ` · ${esc(this.money(price))}` : ""}</div>
      ${this.lifetime(thing)}${this.worthLine(thing)}${line("claims", "⚖️", "noClaims", "claimsOver")}${line("warranty", "🛡️", "noWarranty", "warrantyOver")}
      ${left.back !== null && left.back >= 0 ? `<div class="${left.back <= 3 ? "warn" : ""}">↩️ ${this.t("backTo", { day: this.day(ends.back) })} · ${esc(when(this.lang, left.back))}</div>` : ""}
      <small>${this.reason(guess, thing.claims === null)}</small></div>`;
  }

  land(code) {
    if (code === "PRIVATE") return say(this.lang, "private");
    try {
      return new Intl.DisplayNames([this._hass.language || "en"], { type: "region" }).of(code);
    } catch {
      return code;
    }
  }

  /** Hvorfor skønnet er, som det er. */
  reason(guess, claims = true) {
    const rows = [];
    if (claims) rows.push(say(this.lang, `why_${guess.why}`, { land: this.land(guess.country) }));
    if (claims && guess.how === "guess") rows.push(say(this.lang, "how_guess"));
    if (guess.gives) rows.push(say(this.lang, `gives_${guess.gives}`));
    return esc(rows.join(" "));
  }

  // --- en kvittering til en eller flere ting ---

  receipt(thing) {
    this.open(`${this.head(`🧾 ${this.t("receipt")}`)}<p>${this.t("receiptHint")}</p>
      <label class="btn go file">${this.t("pickFile")}<input type="file" accept="${FILES}"></label><p class="err" role="status"></p>`);
    this.dialog.querySelector("input[type=file]").addEventListener("change", async (e) => {
      const input = e.target;
      input.disabled = true;
      const box = input.closest(".box");
      const file = await this.send("receipt", input.files[0]);
      if (!file) {
        input.disabled = false;
        input.value = "";
        return;
      }
      let found = null;
      if (this.data.settings.ai && box.isConnected) {
        this.note("reading");
        found = await this.do("read", { id: file });
      }
      // Er vinduet lukket imens, skal kvitteringen ikke blive liggende
      if (!box.isConnected || !this.dialog.open) this.do("drop", { id: file });
      else this.receiptForm(file, found, thing, found ? "" : box.querySelector(".err").textContent);
    });
  }

  /** En kvittering, der allerede er taget et billede af i scanneren. */
  async readReceipt(file) {
    this.open(`${this.head(`🧾 ${this.t("receipt")}`)}<p>${this.t("reading")}</p><p class="err" role="status"></p>`);
    const box = this.dialog.querySelector(".box");
    const found = this.data.settings.ai ? await this.do("read", { id: file }) : null;
    if (!box.isConnected || !this.dialog.open) this.do("drop", { id: file });
    else this.receiptForm(file, found, "", found ? "" : box.querySelector(".err").textContent);
  }

  /** En vare på kvitteringen: hvilken ting er det, og hvad står der om den? */
  line(i, n, target) {
    const known = this.thing(target);
    const things = this.data.things.map((t) => [t.id, `${KINDS[t.kind][0]} ${t.name}`]);
    // Det, der allerede står på tingen, bliver, til man selv retter det
    const value = (key) => (known && known[key]) || i[key] || "";
    return `<div class="line" data-n="${n}"><b>${KINDS[guessKind(i.name, i.model)][0]} ${esc(i.name)}</b>${i.price ? ` <small>${esc(this.money(i.price))}</small>` : ""}
      <label>${this.t("putOn")}<select name="target">${this.options([["skip", say(this.lang, "skip")], ["new", say(this.lang, "asNew")], ...things], target || "skip")}</select></label>
      <div class="two"><label>${this.t("model")}<input name="line_model" maxlength="80" value="${esc(value("model"))}"></label><label>${this.t("serial")}<input name="line_serial" maxlength="80" value="${esc(value("serial"))}"></label></div></div>`;
  }

  receiptForm(file, found, thing, problem) {
    const items = (found && found.items) || [];
    const word = (s) => String(s || "").toLowerCase();
    // En ting passer, når serienummer, model eller hele navnet står i linjen på kvitteringen
    const has = (text, part) => part && part.length > 2 && word(text).includes(word(part));
    const hit = (i, t) => (i.serial && word(i.serial) === word(t.serial)) || has(`${i.name} ${i.model}`, t.model) || has(i.name, t.name);
    const free = new Set(this.data.things.map((t) => t.id));
    const targets = items.map((i) => {
      const t = this.data.things.find((x) => free.has(x.id) && hit(i, x)) || (items.length === 1 && this.thing(thing));
      if (t) free.delete(t.id);
      return t ? t.id : "";
    });
    const taken = new Set(targets);
    const things = this.data.things.filter((t) => !taken.has(t.id)).map((t) => ({ t, on: t.id === thing })).sort((a, b) => b.on - a.on);
    this.open(`${this.head(`🧾 ${this.t("receipt")}`)}${found ? `<p>✨ ${this.t("readOk")}</p>` : ""}<form>
      <div class="two">${this.field("bought", (found && found.bought) || "", `type="date" max="${this.data.today}"`)}${this.field("shop", (found && found.shop) || "", 'maxlength="80"')}</div>
      <label>${this.t("country")}<select name="country">${this.lands((found && found.country) || "")}</select></label><small id="why"></small>
      ${items.length ? `<h3>${this.t("onReceipt")}</h3><small>${this.t("lineHint")}</small>${items.map((i, n) => this.line(i, n, targets[n])).join("")}` : ""}
      ${things.length ? `<h3>${this.t(items.length ? "alsoOn" : "belongs")}</h3><input class="search" type="search" placeholder="${this.t("search")}" aria-label="${this.t("search")}">
      <div class="pick">${things.map(({ t, on }) => `<label class="check"><input type="checkbox" name="thing" value="${esc(t.id)}" ${on ? "checked" : ""}><span>${KINDS[t.kind][0]} ${esc(t.name)}<small>${esc([t.brand, t.model, this.area(t.area)].filter(Boolean).join(" · "))}</small></span></label>`).join("")}</div>` : ""}
      <p class="err" role="alert">${esc(problem || "")}</p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="close">${this.t("cancel")}</button></div></form>`);
    this.sift();
    const form = this.dialog.querySelector("form");
    this.guessing(form, (guess) => (this.dialog.querySelector("#why").innerHTML = this.reason(guess)));
    form.addEventListener("change", (e) => {
      if (e.target.name !== "target") return;
      const row = e.target.closest(".line");
      const n = Number(row.dataset.n);
      row.outerHTML = this.line(items[n], n, e.target.value);
      form.querySelector(`.line[data-n="${n}"] select`).focus();
    });
    let used = false;
    this.dialog.addEventListener("close", () => used || this.do("drop", { id: file }), { once: true });
    this.onSave = async (data) => {
      const picked = data.getAll("thing");
      const [target, model, serial] = ["target", "line_model", "line_serial"].map((name) => data.getAll(name));
      const lines = items.map((i, n) => ({ ...i, model: model[n], serial: serial[n], kind: guessKind(i.name, i.model), thing: target[n] === "new" ? "" : target[n] })).filter((i) => i.thing !== "skip");
      const saved = await this.do("receipt", { file, shop: data.get("shop"), bought: data.get("bought"), country: data.get("country"), things: picked, lines });
      if (!saved) return;
      used = true;
      if (thing && saved.ids.includes(thing)) this.sheet(thing);
      else this.dialog.close();
      this.toast(say(this.lang, "receiptDone", { n: saved.ids.length }));
    };
  }

  /** Søgefeltet over en liste med hak skjuler det, der ikke passer. */
  sift() {
    const field = this.dialog.querySelector(".search");
    if (field) field.addEventListener("input", () => {
      const words = field.value.toLowerCase().split(/\s+/).filter(Boolean);
      for (const row of field.parentElement.querySelector(".pick").children) {
        const text = row.textContent.toLowerCase();
        row.hidden = !words.every((w) => text.includes(w));
      }
    });
  }

  lands(chosen) {
    const rows = COUNTRIES.map((c) => [c, this.land(c)]).sort((a, b) => a[1].localeCompare(b[1]));
    return this.options([["", say(this.lang, "byShop")], ...rows, ["XX", say(this.lang, "outside")], ["PRIVATE", say(this.lang, "private")]], chosen || "");
  }

  /** Hent et nyt skøn, når butik, land, mærke eller slags bliver ændret. */
  guessing(form, show) {
    let timer;
    let turn = 0;
    const ask = async () => {
      const mine = ++turn;
      const value = (name) => (form.elements[name] ? form.elements[name].value : "");
      const guess = await this.do("estimate", { shop: value("shop"), country: value("country"), brand: value("brand"), kind: value("kind") });
      if (guess && mine === turn && form.isConnected) show(guess);
    };
    form.addEventListener("input", (e) => {
      if (!["shop", "country", "brand", "kind"].includes(e.target.name)) return;
      clearTimeout(timer);
      timer = setTimeout(ask, 350);
    });
    ask();
  }

  periods(value) {
    const months = [3, 6, 12, 24, 36, 48, 60, 72, 84, 120, 180, 240, 300];
    if (value && !months.includes(value)) months.push(value);
    return this.options([["", say(this.lang, "estimate", { what: "…" })], ["0", say(this.lang, "none")], ...months.sort((a, b) => a - b).map((n) => [String(n), this.span(n)])], value === null || value === undefined ? "" : String(value));
  }

  async showFile(id) {
    // Vinduet åbnes med det samme, ellers stopper telefonen det som en reklame
    const page = window.open("", "_blank");
    try {
      const { path } = await this._hass.callWS({ type: "auth/sign_path", path: `/api/fixmate/file/${id}`, expires: 60 });
      const url = this._hass.hassUrl ? this._hass.hassUrl(path) : path;
      if (page) {
        page.opener = null;
        page.location = url;
      } else window.location.assign(url);
    } catch (err) {
      if (page) page.close();
      this.toast(this.problem(err));
    }
  }

  /** Et link med underskrift, der kun virker kort, så filen kan hentes uden at logge ind igen. */
  async download(path) {
    try {
      const signed = await this._hass.callWS({ type: "auth/sign_path", path, expires: 60 });
      const link = document.createElement("a");
      link.href = this._hass.hassUrl ? this._hass.hassUrl(signed.path) : signed.path;
      link.download = "";
      link.rel = "noopener";
      document.body.append(link);
      link.click();
      link.remove();
    } catch (err) {
      this.toast(this.problem(err));
    }
  }

  /** Læs en kvittering, der allerede ligger på en ting, og udfyld det, der mangler. */
  async readFile(file, thing, el) {
    el.disabled = true;
    this.note("reading");
    const box = el.closest(".box");
    this.view = null; // arket må ikke blive tegnet om, mens der læses
    const found = await this.do("read", { id: file });
    if (!box.isConnected || !this.dialog.open) return;
    if (found) this.receiptForm(file, found, thing);
    else {
      const problem = box.querySelector(".err").textContent;
      this.sheet(thing);
      this.dialog.querySelector(".err").textContent = problem;
    }
  }

  // --- backup ---

  backup() {
    this.open(`${this.head(`💾 ${this.t("backup")}`)}<p>${this.t("backupHint")}</p>
      <div class="acts"><button class="btn go" data-act="export">⬇️ ${this.t("export")}</button><label class="btn file" style="margin:0">⬆️ ${this.t("import")}<input type="file" accept=".zip,application/zip"></label></div>
      <p class="err" role="status"></p>`);
    this.dialog.querySelector("input[type=file]").addEventListener("change", async (e) => {
      const input = e.target;
      const box = input.closest(".box");
      input.disabled = true;
      this.note("uploading");
      let answer = null;
      let found = {};
      try {
        answer = await this._hass.fetchWithAuth("/api/fixmate/backup", { method: "POST", body: input.files[0] });
        found = await answer.json().catch(() => ({}));
      } catch {
        // siges herunder
      }
      if (!box.isConnected) return;
      input.disabled = false;
      input.value = "";
      if (!answer || !answer.ok) return this.note(TEXT[`e_${found.message}`] ? `e_${found.message}` : "e_failed");
      return this.chooseBackup(found);
    });
  }

  chooseBackup(found) {
    const day = this.day(found.made.slice(0, 10));
    this.open(`${this.head(`💾 ${this.t("backup")}`)}<div class="cover"><b>${this.t("backupFrom", { day })}</b><br>${this.t("backupHas", { things: found.things, tasks: found.tasks, files: found.files })}${found.missing ? `<div class="warn">${this.t("backupMissing", { n: found.missing })}</div>` : ""}</div>
      <p>${this.t("backupNow", { things: this.data.things.length, tasks: this.data.tasks.length })}</p>
      <div class="acts"><button class="btn go" data-act="import" data-id="add">${this.t("importAdd")}</button><button class="btn bad" data-act="import" data-id="replace">${this.t("importReplace")}</button></div>
      <small>${this.t("importHint")}</small><p class="err" role="status"></p>`);
  }

  async useBackup(how, el) {
    el.disabled = true;
    if (await this.do("import", { how })) {
      this.dialog.close();
      this.toast(say(this.lang, "imported"));
    } else el.disabled = false;
  }

  options(rows, chosen) {
    return rows.map(([v, name]) => `<option value="${esc(v)}" ${v === chosen ? "selected" : ""}>${esc(name)}</option>`).join("");
  }

  rooms(chosen) {
    const areas = Object.values(this._hass.areas || {}).map((a) => [a.area_id, a.name]).sort((a, b) => a[1].localeCompare(b[1]));
    return this.options([["", say(this.lang, "noRoom")], ...areas], chosen || "");
  }

  field(name, value, extra = "") {
    return `<label>${this.t(name)}<input name="${name}" value="${esc(value)}" ${extra}></label>`;
  }

  thingForm(thing) {
    if (!thing) return;
    const kinds = Object.entries(KINDS).map(([k, v]) => [k, `${v[0]} ${v[1 + this.lang]}`]);
    const isNew = !thing.id;
    this.open(`${this.head(this.t(isNew ? "addThing" : "editThing"))}<form>
      <label>${this.t("kind")}<select name="kind">${this.options(kinds, thing.kind || "other")}</select></label>
      ${this.field("name", thing.name, 'maxlength="80" required')}
      <label>${this.t("room")}<select name="area">${this.rooms(thing.area)}</select></label>
      <label>${this.t("device")}<select name="device">${this.deviceOptions(thing.device)}</select></label><small>${this.t("deviceHint")}</small>
      ${isNew ? `<div id="ideas"></div>` : ""}
      <details ${isNew && !thing.brand ? "" : "open"}><summary>${this.t("purchase")}</summary>
        <div class="two">${this.field("bought", thing.bought, 'type="date"')}${this.field("shop", thing.shop, 'maxlength="80"')}${this.field("price", thing.price, 'inputmode="decimal"')}<label>${this.t("country")}<select name="country">${this.lands(thing.country)}</select></label>
          <label>⚖️ ${this.t("claims")}<select name="claims">${this.periods(thing.claims)}</select></label><label>🛡️ ${this.t("warranty")}<select name="warranty">${this.periods(thing.warranty)}</select></label>${this.field("back", thing.back, 'type="date"')}</div><small>↩️ ${this.t("backHint")}</small><br>
        <small id="why"></small> <small>${this.t("coverHint")}</small>
        <div class="two">${this.field("brand", thing.brand, 'maxlength="80"')}${this.field("model", thing.model, 'maxlength="80"')}</div>
        ${this.field("serial", thing.serial, 'maxlength="80"')}
        <label>${this.t("note")}<textarea name="note" rows="2" maxlength="1000">${esc(thing.note)}</textarea></label></details>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="close">${this.t("cancel")}</button></div></form>`);
    const form = this.dialog.querySelector("form");
    this.guessing(form, (guess) => {
      for (const what of ["claims", "warranty"]) form.elements[what].options[0].textContent = say(this.lang, "estimate", { what: guess[what] ? this.span(guess[what]) : say(this.lang, "unknown") });
      this.dialog.querySelector("#why").innerHTML = this.reason(guess);
    });
    if (isNew) {
      let written = !!thing.name;
      form.elements.name.addEventListener("input", () => (written = !!form.elements.name.value));
      const ideas = () => {
        const [, da, en, tasks] = KINDS[form.elements.kind.value];
        if (!written && form.elements.kind.value !== "other") form.elements.name.value = this.lang ? en : da;
        this.dialog.querySelector("#ideas").innerHTML = tasks.length ? `<h3>${this.t("suggested")}</h3>${tasks.map((x, i) => `<label class="check"><input type="checkbox" name="idea" value="${i}" checked>${esc(x[this.lang])} <small>${this.t("every").toLowerCase()} ${esc(every(this.lang, x[2], x[3]))}</small></label>`).join("")}<small>${this.t("hint")}</small>` : "";
      };
      form.elements.kind.addEventListener("change", ideas);
      ideas();
    }
    this.onSave = async (data) => {
      const row = Object.fromEntries(data);
      const tasks = data.getAll("idea").map((i) => KINDS[row.kind][3][i]).map((x) => ({ name: x[this.lang], every: x[2], unit: x[3], needs: x[4 + this.lang] || "" }));
      const saved = await this.do("thing", { thing: { ...row, id: thing.id || "" }, tasks });
      if (saved) this.sheetSoon(saved.id);
    };
  }

  /** Data kommer lige efter svaret, så arket venter på den nye ting. */
  sheetSoon(id, tries = 20) {
    if (this.thing(id)) this.sheet(id);
    else if (tries) setTimeout(() => this.sheetSoon(id, tries - 1), 100);
    else this.dialog.close();
  }

  deviceOptions(chosen) {
    const rows = Object.values(this._hass.devices || {}).filter((d) => d.entry_type !== "service" || d.id === chosen).map((d) => [d.id, [d.name_by_user || d.name || d.model || d.id, this.area(d.area_id)].filter(Boolean).join(" · ")]).sort((a, b) => a[1].localeCompare(b[1]));
    if (chosen && !rows.some(([id]) => id === chosen)) rows.unshift([chosen, say(this.lang, "deviceGone")]);
    return this.options([["", say(this.lang, "noDevice")], ...rows], chosen || "");
  }

  devices() {
    const taken = new Set(this.data.things.map((t) => t.device).filter(Boolean));
    const rows = Object.values(this._hass.devices || {})
      .filter((d) => d.manufacturer && d.entry_type !== "service" && !d.disabled_by && !taken.has(d.id))
      .sort((a, b) => String(a.name_by_user || a.name).localeCompare(String(b.name_by_user || b.name)));
    if (!rows.length) return this.open(`${this.head(this.t("fromHa"))}<p>${this.t("noDevices")}</p>`);
    const name = (d) => d.name_by_user || d.name || d.model || d.manufacturer;
    this.open(`${this.head(this.t("fromHa"))}<p>${this.t("bulkHint")}</p><form>
      <input class="search" type="search" placeholder="${this.t("search")}" aria-label="${this.t("search")}">
      <div class="acts"><button class="btn" type="button" data-act="pick-all">${this.t("pickAll")}</button></div>
      <div class="pick">${rows.map((d) => `<label class="check"><input type="checkbox" name="device" value="${esc(d.id)}"><span>${KINDS[guessKind(name(d), d.model, d.manufacturer)][0]} ${esc(name(d))}<small>${esc([d.manufacturer, d.model, this.area(d.area_id)].filter(Boolean).join(" · "))}</small></span></label>`).join("")}</div>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("addN", { n: 0 })}</button></div></form>`);
    this.sift();
    const form = this.dialog.querySelector("form");
    const count = () => (form.querySelector(".btn.go").textContent = say(this.lang, "addN", { n: new FormData(form).getAll("device").length }));
    form.addEventListener("change", count);
    form.querySelector("[data-act=pick-all]").addEventListener("click", () => setTimeout(count));
    this.onSave = async (data) => {
      const chosen = data.getAll("device").map((id) => this._hass.devices[id]).filter(Boolean);
      const things = chosen.map((d) => ({ device: d.id, name: name(d), kind: guessKind(name(d), d.model, d.manufacturer), brand: d.manufacturer, model: d.model, serial: d.serial_number, area: d.area_id }));
      if (await this.do("things", { things })) this.dialog.close();
    };
    return undefined;
  }

  // --- en opgave ---

  partForm(key, id) {
    const thing = this.thing(key);
    if (!thing) return;
    const part = thing.parts.find((p) => p.id === id) || {};
    this.open(`${this.head(this.t(part.id ? "editPart" : "addPart"))}<form>
      <label>${this.t("partName")}<input name="name" value="${esc(part.name)}" maxlength="80" required></label>
      <label>${this.t("partNumber")}<input name="number" value="${esc(part.number)}" maxlength="80" autocomplete="off"></label>
      <label>${this.t("partUrl")}<input name="url" type="url" value="${esc(part.url)}" maxlength="500" placeholder="https://"></label><small>${this.t("partHint")}</small>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="thing" data-id="${esc(key)}">${this.t("cancel")}</button>${part.id ? `<button class="btn bad" type="button" data-act="remove_part" data-id="${esc(part.id)}" data-thing="${esc(key)}">${this.t("remove")}</button>` : ""}</div></form>`);
    this.onSave = async (data) => {
      const saved = await this.do("part", { thing: key, part: { ...Object.fromEntries(data), id: part.id || "" } });
      if (saved) this.sheetSoon(key);
    };
  }

  taskForm(task) {
    if (!task) return;
    const back = task.thing;
    const things = [["", say(this.lang, "noThing")], ...this.data.things.map((t) => [t.id, t.name])];
    const sensors = Object.values(this._hass.states).filter((s) => /^(sensor|number|input_number|counter)\./.test(s.entity_id) && (s.entity_id === task.entity || (s.state !== "" && Number.isFinite(Number(s.state)))))
      .map((s) => [s.entity_id, `${s.attributes.friendly_name || s.entity_id} (${s.state}${s.attributes.unit_of_measurement ? ` ${s.attributes.unit_of_measurement}` : ""})`]).sort((a, b) => a[1].localeCompare(b[1]));
    if (task.entity && !sensors.some(([id]) => id === task.entity)) sensors.unshift([task.entity, task.entity]);
    // Tællere vises kun, når en app, der kan tælle, er her
    const counters = this.data.counters.map((c) => [c.id, `${c.name}: ${say(this.lang, c.unit === "hours" ? "unitHours" : "unitRuns")} (${Math.round(c.value)})`]);
    if (task.count && !counters.some(([id]) => id === task.count)) counters.unshift([task.count, `${task.count_name || task.count} (${say(this.lang, "counterAway")})`]);
    const units = Object.entries(UNITS).map(([k, v]) => [k, v[this.lang]]);
    this.open(`${this.head(this.t(task.id ? "editTask" : "addTask"))}<form>
      ${this.field("name", task.name, 'maxlength="80" required')}
      <label>${this.t("thing")}<select name="thing">${this.options(things, task.thing || "")}</select></label>
      <div class="two"><label>${this.t("every")}<input name="every" inputmode="numeric" value="${esc(task.every)}" placeholder="${this.t("once")}"></label><label>${this.t("repeat")}<select name="unit">${this.options(units, task.unit || "months")}</select></label></div>
      ${this.field("next", task.next, 'type="date"')}
      ${this.field("needs", task.needs, 'maxlength="120" list="parts"')}<datalist id="parts">${this.data.things.flatMap((t) => (t.id === task.thing || !task.thing ? t.parts : [])).map((p) => `<option value="${esc(p.name)}">${esc(p.number)}</option>`).join("")}</datalist>
      <label>${this.t("note")}<textarea name="note" rows="2" maxlength="1000">${esc(task.note)}</textarea></label>
      ${this.data.crafts.length ? `<label>👷 ${this.t("craft")}<select name="craft">${this.options([["", say(this.lang, "noCraft")], ...this.data.crafts.map((c) => [c.id, [c.name, c.trade].filter(Boolean).join(" · ")])], task.craft || "")}</select></label>` : ""}
      ${counters.length ? `<details ${task.count ? "open" : ""}><summary>${this.t("counter")}</summary>
        <label>${this.t("counts")}<select name="count">${this.options([["", say(this.lang, "noCounter")], ...counters], task.count || "")}</select></label>
        ${this.field("per", task.per, 'inputmode="numeric"')}<small>${this.t("counterHint")}</small></details>` : ""}
      <details ${task.entity ? "open" : ""}><summary>${this.t("sensor")}</summary>
        <label>${this.t("sensor")}<select name="entity">${this.options([["", say(this.lang, "noSensor")], ...sensors], task.entity || "")}</select></label>
        <div class="two"><label>&nbsp;<select name="above">${this.options([["", say(this.lang, "below")], ["1", say(this.lang, "above")]], task.above ? "1" : "")}</select></label>${this.field("limit", task.limit, 'inputmode="decimal"')}</div></details>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="close">${this.t("cancel")}</button>${task.id ? `<button class="btn bad" type="button" data-act="remove_task" data-id="${esc(task.id)}">${this.t("remove")}</button>` : ""}</div></form>`);
    this.onSave = async (data) => {
      const row = Object.fromEntries(data);
      const counted = row.count === task.count ? task.count_name : (this.data.counters.find((c) => c.id === row.count) || {}).name;
      const saved = await this.do("task", { task: { ...row, above: !!row.above, count_name: counted || "", id: task.id || "" } });
      if (saved && back && row.thing === back) this.sheetSoon(back);
      else if (saved) this.dialog.close();
    };
  }

  // --- indstillinger ---

  settings() {
    const s = this.data.settings;
    const phones = Object.keys((this._hass.services || {}).notify || {}).filter((n) => n.startsWith("mobile_app_"));
    for (const p of s.phones) if (!phones.includes(p)) phones.push(p);
    const lists = Object.values(this._hass.states).filter((x) => x.entity_id.startsWith("todo.")).map((x) => [x.entity_id, x.attributes.friendly_name || x.entity_id]);
    const ais = Object.values(this._hass.states).filter((x) => x.entity_id.startsWith("ai_task.")).map((x) => [x.entity_id, x.attributes.friendly_name || x.entity_id]);
    if (s.ai && !ais.some(([id]) => id === s.ai)) ais.unshift([s.ai, s.ai]);
    if (s.list && !lists.some(([id]) => id === s.list)) lists.unshift([s.list, s.list]);
    this.open(`${this.head(this.t("settings"))}<form><h3>${this.t("phones")}</h3>
      ${phones.map((p) => `<label class="check"><input type="checkbox" name="phone" value="${esc(p)}" ${s.phones.includes(p) ? "checked" : ""}>${esc(p.replace("mobile_app_", "").replaceAll("_", " "))}</label>`).join("") || `<p class="sub">${this.t("noPhones")}</p>`}
      <small>${this.t("remindHint")}</small>
      <label>${this.t("hour")}<select name="hour">${this.options(Array.from({ length: 24 }, (_, h) => [String(h), `${String(h).padStart(2, "0")}:00`]), String(s.hour))}</select></label>
      <label>${this.t("list")}<select name="list">${this.options([["", say(this.lang, this.data.mates.menumate ? "menuList" : "noList")], ...lists], s.list)}</select></label>
      <label class="check"><input type="checkbox" name="auto_shop" ${s.auto_shop ? "checked" : ""}>${this.t("autoShop")}</label>
      <label>${this.t("ai")}<select name="ai">${this.options([["", say(this.lang, "noAi")], ...ais], s.ai)}</select></label><small>${this.t("aiHint")}</small>
      <label class="check"><input type="checkbox" name="voice" ${s.voice ? "checked" : ""}>🎙️ ${this.t("voice")}</label><small>${this.t("voiceHint")}</small>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="test">${this.t("test")}</button></div></form>
      ${this._hass.user && this._hass.user.is_admin ? `<h3>${this.t("backup")}</h3><button class="btn" data-act="backup">💾 ${this.t("backupOpen")}</button>` : ""}`);
    this.onSave = async (data) => {
      if (await this.saveSettings(data)) this.dialog.close();
    };
  }

  saveSettings(data) {
    return this.do("settings", { settings: { phones: data.getAll("phone"), hour: data.get("hour"), list: data.get("list"), auto_shop: data.has("auto_shop"), voice: data.has("voice"), ai: data.get("ai") } });
  }

  /** Testen gemmer først, så den går til de telefoner, der er sat hak ved. */
  async test(el) {
    if (!(await this.saveSettings(new FormData(el.closest("form"))))) return;
    const answer = await this.do("test");
    const place = this.dialog.querySelector(".err");
    if (answer && place) place.textContent = say(this.lang, "sent", { n: answer.sent });
  }
}

class FixMateCard extends Base {
  setConfig(config) {
    this.config = config || {};
    if (this._hass) this.draw();
  }

  static getStubConfig() {
    return {};
  }

  static getConfigForm() {
    const lang = ((document.querySelector("home-assistant") || {}).hass || {}).language || "en";
    const n = lang.startsWith("da") ? 0 : 1;
    return {
      schema: [{ name: "title", selector: { text: {} } }, { name: "days", default: 7, selector: { number: { min: 0, max: 90, mode: "box" } } }],
      computeLabel: (field) => TEXT[field.name === "title" ? "cardTitle" : "cardDays"][n],
    };
  }

  getCardSize() {
    return 3;
  }

  draw() {
    if (!this._hass) return;
    const days = Number(this.config && this.config.days) >= 0 ? Number((this.config || {}).days) : 7;
    const rows = this.data ? this.data.tasks.filter((t) => t.days !== null && t.days <= days).slice(0, 8) : [];
    this.main.innerHTML = `<ha-card><h2 style="margin:0 0 6px"><button class="link" data-act="page">🔧 ${esc((this.config || {}).title || "FixMate")}</button></h2>
      ${!this.data ? this.t(this.failed ? "off" : "loading") : rows.map((t) => this.row(t)).join("") || `✅ ${this.t("allGood")}`}</ha-card>`;
  }

  act(act, data, el) {
    if (super.act(act, data, el)) return true;
    history.pushState(null, "", act === "thing" ? `/fixmate?thing=${encodeURIComponent(data.id)}` : "/fixmate");
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    return true;
  }
}

const register = () => {
  if (customElements.get("fixmate-panel")) return;
  customElements.define("fixmate-panel", FixMatePanel);
  customElements.define("fixmate-card", FixMateCard);
};
// Home Assistant skifter sin liste over elementer ud, mens siden starter. Et kort, der melder sig
// før det, er væk igen ("Konfigurationsfejl"), så vi venter, til siden er klar.
const ready = (left) => {
  if (!customElements.get("home-assistant") && left > 0) setTimeout(ready, 40, left - 1);
  else register();
};
ready(250);
window.customCards = window.customCards || [];
window.customCards.push({ type: "fixmate-card", name: "FixMate", description: "Det, der skal laves i hjemmet / Tasks due in your home", preview: true });
