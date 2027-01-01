/** Hvad huset koster om året, og et skøn over, hvad tingene er værd i dag. */
import { fuelIn } from "./garage.js";
import { KINDS, say } from "./text.js";

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const cents = (n) => Math.round(n * 100) / 100;

// Omtrent hvor mange år en ting holder. Det, der sidder fast på huset, holder længst.
export const LIFE = {
  other: 10, washer: 10, dryer: 10, dishwasher: 10, fridge: 12, oven: 12, hood: 12, coffee: 7, vacuum: 6,
  ventilation: 15, heatpump: 15, heating: 20, smoke: 10, bathroom: 25, roof: 40, garden: 10, car: 15, bike: 10,
  computer: 5, printer3d: 6, tool: 12, tv: 7, light: 8, sensor: 6, phone: 4, furniture: 15,
};
const LEAST = 0.1; // noget, der stadig er i brug, er ikke helt uden værdi

// En opsparingsplan ved dagens priser. Hver ting tæller højst én gang.
export function fiveYears(things, today, monthly, service) {
  const end = Number(today.slice(0, 4)) + 5;
  const rows = [];
  let unknown = 0;
  for (const t of things) {
    if (!(t.price > 0) || !t.bought || !Number.isFinite(Date.parse(t.bought)) || t.bought > today) {
      unknown++;
      continue;
    }
    const due = Number(t.bought.slice(0, 4)) + (LIFE[t.kind] || LIFE.other);
    if (due < end || (due === end && t.bought.slice(5) <= today.slice(5))) rows.push({ name: t.name, due, price: t.price });
  }
  rows.sort((a, b) => a.due - b.due);
  const reserve = cents(rows.reduce((sum, r) => sum + r.price, 0));
  return { rows, unknown, reserve, total: cents(reserve + (monthly + service) * 60) };
}

/** Prisen, der falder lige meget hvert år. null, når prisen eller købsdatoen mangler. */
export function worthNow(thing, today) {
  if (typeof thing.price !== "number" || !thing.bought) return null;
  const age = Math.max(0, (Date.parse(today) - Date.parse(thing.bought)) / 31557600000);
  return Math.round(thing.price * Math.max(LEAST, 1 - age / (LIFE[thing.kind] || LIFE.other)));
}

/** "1.250,50", "1250.50" og "1 250" som tal. null, når det ikke er et beløb. */
export function amount(text) {
  let raw = String(text ?? "").replace(/kr\.?|\s/gi, "");
  if (/^\d{1,3}(,\d{3})+(\.\d+)?$/.test(raw)) raw = raw.replaceAll(",", "");
  else if (raw.includes(",") || /^\d{1,3}(\.\d{3})+$/.test(raw)) raw = raw.replaceAll(".", "").replace(",", ".");
  return /^\d+(\.\d+)?$/.test(raw) ? Number(raw) : null;
}

/** Prisen pr. år for at reparere og for at købe ny. En gammel ting får lidt ekstra tid af reparationen. */
export function repairOrNew(kind, bought, today, repair, fresh) {
  const life = LIFE[kind] || LIFE.other;
  const age = bought ? Math.max(0, (Date.parse(today) - Date.parse(bought)) / 31557600000) : life / 2;
  const left = Math.max(life / 5, life - age);
  return { left: Math.round(left * 10) / 10, life, repair: repair / left, buy: fresh / life, fix: repair / left <= fresh / life };
}

/** Værdien af alle dem, der kan regnes ud. */
export const worthAll = (things, today) => things.reduce((sum, t) => sum + (worthNow(t, today) || 0), 0);

/** Et år: service for hver måned, det dyreste øverst, og det, der blev købt. */
export function yearOf(year, tasks, things) {
  const months = Array(12).fill(0);
  const by = new Map();
  for (const task of tasks) for (const h of task.history) {
    if (!h.cost || !h.day.startsWith(`${year}-`)) continue;
    months[Number(h.day.slice(5, 7)) - 1] += h.cost;
    by.set(task.thing || "", (by.get(task.thing || "") || 0) + h.cost);
  }
  const bought = things.filter((t) => t.price && (t.bought || "").startsWith(`${year}-`)).sort((a, b) => b.price - a.price);
  return {
    months: months.map(cents),
    service: cents(months.reduce((a, b) => a + b, 0)),
    top: [...by].map(([id, cost]) => [id, cents(cost)]).sort((a, b) => b[1] - a[1]),
    bought,
    buys: cents(bought.reduce((sum, t) => sum + t.price, 0)),
  };
}

/** Service pr. måned i snit over det seneste år. */
export function perMonth(tasks, today) {
  const start = `${Number(today.slice(0, 4)) - 1}${today.slice(4)}`;
  const rows = tasks.flatMap((t) => t.history).filter((h) => h.cost && h.day > start && h.day <= today);
  return cents(rows.reduce((sum, h) => sum + h.cost, 0) / 12);
}

/** Det første år, der er noget at vise fra. */
export function firstYear(tasks, things, today) {
  const days = [...tasks.flatMap((t) => t.history.filter((h) => h.cost).map((h) => h.day)), ...things.filter((t) => t.price && t.bought).map((t) => t.bought), today];
  return Math.min(...days.map((d) => Number(d.slice(0, 4))));
}

export const withMoney = (Base) => class extends Base {
  moneyButton() {
    return `<button class="btn" data-act="costs">💰 ${this.t("costs")}</button>`;
  }

  costs(year = Number(this.data.today.slice(0, 4))) {
    const { tasks, things, today, monthly, cars } = this.data;
    const fuel = fuelIn(cars, year);
    const now = Number(today.slice(0, 4));
    const y = yearOf(year, tasks, things);
    const service = perMonth(tasks, today);
    const forecast = fiveYears(things, today, monthly, service);
    const most = Math.max(...y.months, 1);
    const month = (n) => new Date(2026, n, 15).toLocaleDateString(this.lang ? "en-GB" : "da-DK", { month: "short" });
    const name = (id) => {
      const t = this.thing(id);
      return t ? `<button class="link t" data-act="thing" data-id="${esc(id)}"><b>${KINDS[t.kind][0]} ${esc(t.name)}</b></button>` : `<span class="t"><b>🏠 ${this.t("noThing")}</b></span>`;
    };
    const nav = (to, sign, label) => `<button class="btn" data-act="costs" data-id="${to}" aria-label="${this.t(label)}"${to < firstYear(tasks, things, today) || to > now ? " disabled" : ""}>${sign}</button>`;
    this.open(`${this.head(`💰 ${this.t("costs")}`)}
      <p><b>${this.t("costsMonth", { cost: this.money(cents(monthly + service)), year: this.money(Math.round((monthly + service) * 12)) })}</b><br><small>${this.t("costsParts", { subs: this.money(monthly), service: this.money(service) })}</small></p>
      <details><summary>${this.t("fiveTitle", { total: this.money(forecast.total) })}</summary>
        <p>${this.t("fiveParts", { reserve: this.money(forecast.reserve), month: this.money(forecast.reserve / 60) })}</p>
        ${forecast.rows.map((r) => `<div class="row"><span class="t">${esc(r.name)} · ${r.due <= now ? this.t("fiveNow") : r.due}</span><b>${esc(this.money(r.price))}</b></div>`).join("")}
        <small>${this.t("fiveHint", { n: forecast.unknown })}</small></details>
      <div class="acts" style="align-items:center;justify-content:space-between">${nav(year - 1, "‹", "yearBack")}<h3 style="margin:0">${year}</h3>${nav(year + 1, "›", "yearNext")}</div>
      <h3>🔧 ${this.t("costsService")}: ${esc(this.money(y.service))}</h3>
      ${y.service ? `<div class="months">${y.months.map((n, i) => `<div title="${esc(`${month(i)}: ${this.money(n)}`)}" role="img" aria-label="${esc(`${month(i)}: ${this.money(n)}`)}"><i style="height:calc((100% - 18px) * ${(n / most).toFixed(3)})"></i><small>${esc(month(i).slice(0, 3))}</small></div>`).join("")}</div>
      ${y.top.map(([id, cost]) => `<div class="row">${name(id)}<b>${esc(this.money(cost))}</b></div>`).join("")}` : `<p>${this.t("costsNone", { year })}</p>`}
      ${fuel ? `<div class="row"><span class="t"><b>⛽ ${this.t("costsFuel")}</b></span><b>${esc(this.money(fuel))}</b></div>` : ""}
      ${y.bought.length ? `<h3>🛒 ${this.t("costsBought")}: ${esc(this.money(y.buys))}</h3>${y.bought.map((t) => `<div class="row">${name(t.id)}<b>${esc(this.money(t.price))}</b></div>`).join("")}` : ""}
      <div class="acts"><button class="btn" data-act="contracts">📑 ${this.t("contracts")}</button><button class="btn" data-act="close">${this.t("close")}</button></div>`, () => this.costs(year));
  }

  /** Under tingen: hvad den nok er værd nu. */
  worthLine(thing) {
    const now = worthNow(thing, this.data.today);
    return now === null || !thing.price ? "" : `<div>🏷️ ${this.t("worthNow", { now: this.money(now) })} <small>(${this.t("isGuess")})</small></div>`;
  }

  /** Kan det betale sig at reparere? Regnes ud her på skærmen, og intet bliver gemt. */
  repairForm(id) {
    const thing = this.thing(id);
    if (!thing) return;
    this.open(`${this.head(`🔧 ${this.t("payOff")}`)}${this.covered({ thing: id }) ? `<p class="warn">⚖️ ${this.t("payCovered")}</p>` : ""}<form>
      <label>${this.t("payRepair")}<input name="repair" inputmode="decimal" required></label>
      <label>${this.t("payNew")}<input name="fresh" inputmode="decimal" required value="${esc(thing.price)}"></label>
      <div role="status" id="answer"></div>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("payCount")}</button><button class="btn" type="button" data-act="thing" data-id="${esc(id)}">${this.t("cancel")}</button></div></form>`);
    this.onSave = async (data) => {
      const [repair, fresh] = [amount(data.get("repair")), amount(data.get("fresh"))];
      const bad = repair === null || !fresh;
      this.dialog.querySelector(".err").textContent = bad ? say(this.lang, "e_number") : "";
      const a = bad ? null : repairOrNew(thing.kind, thing.bought, this.data.today, repair, fresh);
      this.dialog.querySelector("#answer").innerHTML = a ? `<h3>${this.t(a.fix ? "payFix" : "payBuy")}</h3><p>${this.t("paySum", { repair: this.money(cents(a.repair)), buy: this.money(cents(a.buy)) })}<br><small>${this.t("payGuess", { left: a.left.toLocaleString(this._hass.language || "en"), life: a.life })}</small></p>` : "";
    };
  }

  act(act, data, el) {
    if (act === "pay-off") {
      this.repairForm(data.id);
      return true;
    }
    if (act !== "costs") return super.act(act, data, el);
    this.costs(Number(data.id) || undefined);
    return true;
  }
};
