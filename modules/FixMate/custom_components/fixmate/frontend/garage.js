/** Bilen med syn, kilometer og tankninger, og malingen på væggene. */
import { say, when } from "./text.js";

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const THIN = { summer: 3, winter: 4 }; // mm mønster. Under det er det ved at være tid til nye
const TYRES = [["summer", "tyres_summer"], ["winter", "tyres_winter"]];
const FUELS = ["petrol", "diesel", "electric", "other"];

/** Brændstof og strøm til bilerne et bestemt år. */
export const fuelIn = (cars, year) => Math.round(cars.reduce((sum, c) => sum + c.fuels.reduce((a, f) => a + (f.day.startsWith(`${year}-`) ? f.cost || 0 : 0), 0), 0) * 100) / 100;

export const withGarage = (Base) => class extends Base {
  garageButtons() {
    return `<button class="btn" data-act="cars">🚗 ${this.t("cars")}</button><button class="btn" data-act="paints">🎨 ${this.t("paints")}</button>`;
  }

  count(n, digits = 1) {
    return n.toLocaleString(this._hass.language || "en", { maximumFractionDigits: digits });
  }

  /** På forsiden: biler, der snart skal synes. */
  carRows() {
    const soon = this.data.cars.filter((c) => c.swap || (c.days !== null && c.days <= 30));
    return soon.length ? `<h2>${this.t("checkSoon")}</h2>${soon.map((c) => this.carRow(c)).join("")}` : "";
  }

  other(c) {
    return c.tyres === "winter" ? "summer" : "winter";
  }

  /** Hjulene på bilen, hvor de andre ligger, og om mønsteret er ved at være slidt. */
  tyreLines(c) {
    if (!c.tyres) return [];
    const off = this.other(c);
    const mm = (k) => (c.tread[k] === null ? "" : ` · ${this.count(c.tread[k])} mm${c.tread[k] < THIN[k] ? ` · ${say(this.lang, "tyreThin")}` : ""}`);
    return [
      `${say(this.lang, c.tyres === "winter" ? "on_winter" : "on_summer")}${c.swapped ? ` · ${this.day(c.swapped)}` : ""}${mm(c.tyres)}`,
      `${say(this.lang, off === "winter" ? "tyres_winter" : "tyres_summer")}: ${c.store || say(this.lang, "tyreWhere")}${mm(off)}`,
    ];
  }

  // --- bilen ---

  carRow(c) {
    const check = c.check ? `${this.t(c.days < 0 ? "checkLate" : "checkBy", { day: this.day(c.check) })} · ${esc(when(this.lang, c.days))}` : "";
    const facts = [c.plate, c.km === null ? "" : `${this.count(c.km, 0)} km`].filter(Boolean).join(" · ");
    return `<div class="row"><span class="ico" aria-hidden="true">🚗</span><button class="link t" data-act="car" data-id="${esc(c.id)}"><b>${esc(c.name)}</b><small>${esc(facts)}</small>${check ? `<br><small${c.days < 0 ? ' class="warn"' : ""}>${check}</small>` : ""}${c.swap ? `<br><small>🔄 ${this.t("tyreTime")}</small>` : ""}</button><button class="btn" data-act="fuel" data-id="${esc(c.id)}">⛽ ${this.t("addFuel")}</button>${c.days !== null && c.days <= 30 ? `<button class="btn" data-act="checked" data-id="${esc(c.id)}">✓ ${this.t("checked")}</button>` : ""}${c.swap ? `<button class="btn" data-act="swap" data-id="${esc(c.id)}">🔄 ${this.t("tyreSwap")}</button>` : ""}</div>`;
  }

  cars() {
    const { cars } = this.data;
    this.open(`${this.head(`🚗 ${this.t("cars")}`)}${cars.length ? "" : `<p>${this.t("noCars")}</p>`}${cars.map((c) => this.carRow(c)).join("")}
      <div class="acts"><button class="btn go" data-act="edit-car">＋ ${this.t("addCar")}</button></div>`, () => this.cars());
  }

  car(id) {
    const c = this.data.cars.find((x) => x.id === id);
    if (!c) return this.cars();
    const unit = c.fuel === "electric" ? "kWh" : "l";
    const thing = this.thing(c.thing);
    const line = (icon, text) => (text ? `<div>${icon} ${text}</div>` : "");
    const row = (f) => `<div class="row"><span class="t"><b>${esc(this.count(f.km, 0))} km</b><small>${esc([this.day(f.day), f.amount === null ? "" : `${this.count(f.amount, 2)} ${unit}`, f.cost === null ? "" : this.money(f.cost)].filter(Boolean).join(" · "))}</small></span><button class="btn bad" data-act="remove_fuel" data-id="${esc(f.id)}" data-car="${esc(c.id)}">${this.t("remove")}</button></div>`;
    this.open(`${this.head(`🚗 ${esc(c.name)}`)}<div class="facts">
      ${line("🔢", esc(c.plate))}${line("📅", c.check ? `${this.t(c.days < 0 ? "checkLate" : "checkBy", { day: this.day(c.check) })} · ${esc(when(this.lang, c.days))}` : "")}
      ${line("🛣️", c.km === null ? "" : `${esc(this.count(c.km, 0))} km`)}${line("💰", c.per_km === null ? "" : this.t("perKm", { cost: this.money(c.per_km), km: this.count(c.driven, 0) }))}
      ${line("⛽", c.per_100 === null ? "" : this.t("per100", { n: this.count(c.per_100), unit }))}${this.tyreLines(c).map((x) => line("🛞", esc(x))).join("")}${line("📝", esc(c.note))}</div>
      ${c.per_km === null ? `<p><small>${this.t("carHint")}</small></p>` : ""}
      <div class="acts"><button class="btn go" data-act="fuel" data-id="${esc(c.id)}">⛽ ${this.t("addFuel")}</button><button class="btn" data-act="checked" data-id="${esc(c.id)}">✓ ${this.t("checked")}</button>${c.tyres ? `<button class="btn" data-act="swap" data-id="${esc(c.id)}">🔄 ${this.t("tyreSwap")}</button>` : ""}${thing ? `<button class="btn" data-act="thing" data-id="${esc(thing.id)}">🔧 ${this.t("carThing")}</button>` : ""}<button class="btn" data-act="edit-car" data-id="${esc(c.id)}">✏️ ${this.t("editCar")}</button>${this.serviceButton("", c.id)}</div>
      ${c.fuels.length ? `<h3>${this.t("fuels")}</h3>${[...c.fuels].reverse().slice(0, 50).map(row).join("")}` : ""}`, () => this.car(id));
    return undefined;
  }

  carForm(id) {
    const c = this.data.cars.find((x) => x.id === id) || {};
    const things = [...this.data.things].sort((a, b) => (b.kind === "car") - (a.kind === "car"));
    const mine = c.id ? c.thing : (things.find((t) => t.kind === "car") || {}).id;
    this.open(`${this.head(this.t(c.id ? "editCar" : "addCar"))}<form>
      <label>${this.t("name")}<input name="name" maxlength="80" required value="${esc(c.name)}"></label>
      <label>${this.t("plate")}<input name="plate" maxlength="12" autocomplete="off" autocapitalize="characters" value="${esc(c.plate)}"></label>
      <label>${this.t("fuelKind")}<select name="fuel">${this.options(FUELS.map((k) => [k, say(this.lang, `fuel_${k}`)]), c.fuel || "petrol")}</select></label>
      <label>${this.t("nextCheck")}<input type="date" name="check" value="${esc(c.check)}"></label><small>${this.t("nextCheckHint")}</small>
      <label>${this.t("checkEvery")}<input name="every" inputmode="numeric" value="${esc(c.every || 24)}"></label>
      <label>${this.t("tyresNow")}<select name="tyres">${this.options([["", say(this.lang, "tyresSame")], ...TYRES.map(([k, on]) => [k, say(this.lang, on)])], c.tyres || "")}</select></label><small>${this.t("tyresHint")}</small>
      <label>${this.t("tyreStore")}<input name="store" maxlength="80" placeholder="${this.t("tyreStoreEx")}" value="${esc(c.store)}"></label>
      ${things.length ? `<label>${this.t("carThing")}<select name="thing">${this.options([["", say(this.lang, "noThing")], ...things.map((t) => [t.id, t.name])], mine || "")}</select></label><small>${this.t("carThingHint")}</small>` : ""}
      <label>${this.t("note")}<input name="note" maxlength="300" value="${esc(c.note)}"></label>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="${c.id ? "car" : "cars"}" data-id="${esc(c.id)}">${this.t("cancel")}</button>${c.id ? `<button class="btn bad" type="button" data-act="remove_car" data-id="${esc(c.id)}">${this.t("remove")}</button>` : ""}</div></form>`);
    this.onSave = async (data) => {
      const ok = await this.do("car", { car: { ...Object.fromEntries(data), id: c.id || "" } });
      if (ok) this.car(c.id || ok.id);
    };
  }

  swapForm(id) {
    const c = this.data.cars.find((x) => x.id === id);
    if (!c) return;
    this.open(`${this.head(`🔄 ${esc(c.name)}`)}<p>${this.t(c.tyres === "winter" ? "swap_summer" : "swap_winter")}</p>${c.store ? `<p>📍 ${this.t("tyreAt", { place: c.store })}</p>` : ""}<form>
      <label>${this.t("tyreOff")}<input name="store" maxlength="80" placeholder="${this.t("tyreStoreEx")}" value="${esc(c.store)}"></label>
      <label>${this.t("tyreTread")}<input name="tread" inputmode="decimal"></label><small>${this.t("tyreTreadHint")}</small>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">✓ ${this.t("tyreDone")}</button><button class="btn" type="button" data-act="car" data-id="${esc(id)}">${this.t("cancel")}</button></div></form>`);
    this.onSave = async (data) => {
      if (await this.do("swap", { id, swap: Object.fromEntries(data) })) this.car(id);
    };
  }

  fuelForm(id) {
    const c = this.data.cars.find((x) => x.id === id);
    if (!c) return;
    this.open(`${this.head(`⛽ ${esc(c.name)}`)}<form>
      <label>${this.t("odometer")}<input name="km" inputmode="decimal" required placeholder="${c.km === null ? "" : esc(this.count(c.km, 0))}"></label>
      <label>${this.t(c.fuel === "electric" ? "kwhIn" : "litresIn")}<input name="amount" inputmode="decimal"></label>
      <label>${this.t("price")}<input name="cost" inputmode="decimal"></label>
      <label>${this.t("fuelDay")}<input type="date" name="day" required max="${esc(this.data.today)}" value="${esc(this.data.today)}"></label><small>${this.t("fuelHint")}</small>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="car" data-id="${esc(id)}">${this.t("cancel")}</button></div></form>`);
    this.onSave = async (data) => {
      if (await this.do("fuel", { car: id, fuel: Object.fromEntries(data) })) this.car(id);
    };
  }

  // --- maling ---

  paintRow(p) {
    const what = [p.brand, p.name, p.code, p.gloss].filter(Boolean).join(" · ");
    const more = [p.shop, p.left ? `${this.count(p.left)} l` : "", p.day ? this.day(p.day) : ""].filter(Boolean).join(" · ");
    return `<div class="row"><span aria-hidden="true" style="flex:none;width:36px;height:36px;border-radius:10px;border:1px solid var(--line);background:${esc(p.color || "transparent")}"></span><button class="link t" data-act="paint" data-id="${esc(p.id)}"><b>${esc(p.room)}</b><small>${esc(what)}</small>${more ? `<br><small>${esc(more)}</small>` : ""}${p.note ? `<br><small>${esc(p.note)}</small>` : ""}</button>${this.data.can_shop ? `<button class="btn" data-act="shop_paint" data-id="${esc(p.id)}" aria-label="${this.t("onTheList")}: ${esc(p.room)}">🛒</button>` : ""}</div>`;
  }

  paints() {
    const { paints } = this.data;
    this.open(`${this.head(`🎨 ${this.t("paints")}`)}${paints.length ? "" : `<p>${this.t("noPaints")}</p>`}${paints.map((p) => this.paintRow(p)).join("")}
      <div class="acts"><button class="btn go" data-act="paint">＋ ${this.t("addPaint")}</button></div>`, () => this.paints());
  }

  paintForm(id) {
    const p = this.data.paints.find((x) => x.id === id) || {};
    const field = (name, label, more = "") => `<label>${label}<input name="${name}" maxlength="80" value="${esc(p[name])}" ${more}></label>`;
    this.open(`${this.head(this.t(p.id ? "editPaint" : "addPaint"))}<form>
      ${field("room", this.t("paintRoom"), `required placeholder="${this.t("paintRoomEx")}"`)}${field("brand", this.t("paintBrand"))}${field("name", this.t("paintName"))}
      ${field("code", this.t("paintCode"), `placeholder="${this.t("paintCodeEx")}" autocomplete="off"`)}${field("gloss", this.t("paintGloss"))}${field("shop", this.t("shop"))}
      <label class="check"><input type="checkbox" name="has" ${p.color ? "checked" : ""}>${this.t("paintColor")}<input type="color" name="color" value="${esc(p.color || "#ffffff")}" aria-label="${this.t("paintColor")}" style="width:60px;min-height:36px;margin:0 0 0 auto;padding:2px"></label>
      <label>${this.t("paintLeft")}<input name="left" inputmode="decimal" value="${esc(p.left)}"></label>
      <label>${this.t("paintDay")}<input type="date" name="day" value="${esc(p.day)}"></label>
      <label>${this.t("note")}<input name="note" maxlength="300" value="${esc(p.note)}"></label>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="paints">${this.t("cancel")}</button>${p.id ? `<button class="btn bad" type="button" data-act="remove_paint" data-id="${esc(p.id)}">${this.t("remove")}</button>` : ""}</div></form>`);
    const f = this.dialog.querySelector("form").elements;
    f.color.addEventListener("input", () => (f.has.checked = true));
    this.onSave = async (data) => {
      const { has, color, ...paint } = Object.fromEntries(data);
      if (await this.do("paint", { paint: { ...paint, color: has ? color : "", id: p.id || "" } })) this.paints();
    };
  }

  act(act, data, el) {
    const { id } = data;
    if (act === "cars") this.cars();
    else if (act === "car") this.car(id);
    else if (act === "edit-car") this.carForm(id);
    else if (act === "fuel") this.fuelForm(id);
    else if (act === "swap") this.swapForm(id);
    else if (act === "checked") this.armed(el) && this.do(act, { id }).then((ok) => ok && this.toast(say(this.lang, "checkMoved")));
    else if (act === "remove_car") this.armed(el) && this.do(act, { id }).then((ok) => ok && this.cars());
    else if (act === "remove_fuel") this.armed(el) && this.do(act, { id, car: data.car });
    else if (act === "paints") this.paints();
    else if (act === "paint") this.paintForm(id);
    else if (act === "remove_paint") this.armed(el) && this.do(act, { id }).then((ok) => ok && this.paints());
    else if (act === "shop_paint") this.do(act, { id }).then((ok) => ok && this.toast(say(this.lang, "shopped")));
    else return super.act(act, data, el);
    return true;
  }
};
