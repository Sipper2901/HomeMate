/** Servicehæftet: alt, der er lavet ved en bil eller en maskine, på papir til den, der køber den. */
import { KINDS, every, say } from "./text.js";

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

/** Omtrent hvor langt bilen havde kørt den dag. null uden for de dage, der er skrevet et tal. */
export function kmOn(fuels, day) {
  const before = fuels.findLast((f) => f.day <= day), after = fuels.find((f) => f.day >= day);
  if (!before || !after) return null;
  const [a, b, x] = [before.day, after.day, day].map((d) => Date.parse(d));
  const km = b > a ? before.km + ((after.km - before.km) * (x - a)) / (b - a) : after.km;
  return before.day === after.day ? Math.round(km) : Math.round(km / 100) * 100;
}

/** Alt, der er lavet, med det nyeste først. */
export const serviced = (tasks, id) => tasks.filter((t) => id && t.thing === id).flatMap((t) => t.history.map((h) => ({ ...h, name: t.name }))).sort((a, b) => b.day.localeCompare(a.day));

export const withService = (Base) => class extends Base {
  serviceButton(id, car = "") {
    return `<button class="btn" data-act="service" data-id="${esc(id)}" data-car="${esc(car)}">📘 ${this.t("service")}</button>`;
  }

  /** Bilen og tingen hører sammen, uanset hvor man trykker. */
  serviceOf(id, car) {
    const mine = this.data.cars.find((c) => (car ? c.id === car : c.thing === id && id));
    return { car: mine, thing: this.thing(mine ? mine.thing : id) };
  }

  serviceForm(id, key) {
    const { car, thing } = this.serviceOf(id, key);
    if (!car && !thing) return;
    const rows = serviced(this.data.tasks, thing && thing.id);
    const box = (name, text, on = true) => `<label class="check"><input type="checkbox" name="${name}" ${on ? "checked" : ""}>${text}</label>`;
    const back = car && (key || !thing) ? `data-act="car" data-id="${esc(car.id)}"` : `data-act="thing" data-id="${esc(id)}"`;
    this.open(`${this.head(`📘 ${this.t("service")}`)}<p>${this.t("serviceHint")}</p>${rows.length ? `<p><b>${this.t("serviceRows", { n: rows.length })}</b></p>` : `<p class="warn">${this.t(car && !thing ? "serviceNoThing" : "serviceNone")}</p>`}<form>
      ${box("notes", `📝 ${this.t("serviceNotes")}`)}${box("costs", `💰 ${this.t("serviceCosts")}`, false)}${box("pics", `📷 ${this.t("servicePics")}`)}${thing ? box("proofs", `🧾 ${this.t("serviceProofs")}`, false) : ""}${box("ahead", `🗓️ ${this.t("serviceAhead")}`)}
      <label>${this.t("serviceNote")}<textarea name="words" rows="2" maxlength="600"></textarea></label>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">🖨️ ${this.t("insurePrint")}</button><button class="btn" type="button" ${back}>${this.t("goBack")}</button></div></form>`);
    this.onSave = (data) => this.servicePaper(car, thing, rows, data);
  }

  servicePaper(car, thing, rows, data) {
    const on = (name) => data.has(name);
    const shots = (h) => (on("pics") && h.pics) || [];
    const proofs = thing && on("proofs") ? this.proofs(thing).filter((f) => f.type !== "application/pdf") : [];
    const name = car ? car.name : thing.name;
    const number = (n) => n.toLocaleString(this._hass.language || "en", { maximumFractionDigits: 1 });
    const fact = (key, value) => (value ? `<tr><td>${this.t(key)}</td><td><b>${esc(value)}</b></td></tr>` : "");
    const until = (what) => (thing && thing.left[what] !== null && thing.left[what] >= 0 ? this.day(thing.ends[what]) : "");
    const facts = [
      fact("plate", car && car.plate), fact("brand", thing && [thing.brand, thing.model].filter(Boolean).join(" ")), fact("serial", thing && thing.serial),
      fact("bought", thing && thing.bought && [this.day(thing.bought), thing.shop].filter(Boolean).join(" · ")), fact("warranty", until("warranty")), fact("claims", until("claims")),
      fact("odometer", car && car.km !== null && `${number(car.km)} km (${this.day(car.fuels.at(-1).day)})`), fact("nextCheck", car && car.check && this.day(car.check)),
      ...(car ? this.tyreLines(car) : []).map((x) => `<tr><td>${this.t("serviceTyres")}</td><td>${esc(x)}</td></tr>`),
    ].join("");
    const ahead = on("ahead") && thing ? this.data.tasks.filter((t) => t.thing === thing.id && !t.closed) : [];
    const total = rows.reduce((sum, h) => sum + (h.cost || 0), 0);
    const words = data.get("words").trim();
    const done = (h, links) => {
      const km = car ? kmOn(car.fuels, h.day) : null;
      const pics = shots(h).filter((p) => links[p.id]).map((p) => `<figure><img src="${esc(links[p.id])}" alt="${this.t(p.when)}"><figcaption>${this.t(p.when)}</figcaption></figure>`).join("");
      return `<tr><td class="d">${esc(this.day(h.day))}${km === null ? "" : `<br><small>${this.t("serviceKm", { km: number(km) })}</small>`}</td><td><b>${esc(h.name)}</b>${on("notes") && h.note ? `<br>${esc(h.note)}` : ""}${pics ? `<div>${pics}</div>` : ""}</td>${on("costs") ? `<td class="n">${h.cost ? esc(this.money(h.cost)) : ""}</td>` : ""}</tr>`;
    };
    const style = ".d{width:32mm}figure{display:inline-block;margin:2mm 3mm 0 0}figcaption{font-size:11px;color:#444}.facts td:first-child{width:45mm;color:#444}";
    return this.paper(`${say(this.lang, "service")}: ${name}`, [...rows.flatMap(shots), ...proofs], (links) => `<h1>${car ? "🚗" : KINDS[thing.kind][0]} ${esc(name)}</h1><p>${this.t("service")} · ${esc(this.day(this.data.today))}</p>
      ${words ? `<p style="white-space:pre-line">${esc(words)}</p>` : ""}${facts ? `<table class="facts">${facts}</table>` : ""}
      <h2><span>${this.t("history")} (${rows.length})</span>${on("costs") && total ? `<span>${esc(this.money(total))}</span>` : ""}</h2>${rows.length ? `<table>${rows.map((h) => done(h, links)).join("")}</table>` : `<p>${this.t("serviceNone")}</p>`}
      ${ahead.length ? `<h2><span>${this.t("serviceAhead")}</span></h2><table>${ahead.map((t) => `<tr><td class="d">${t.due ? esc(this.day(t.due)) : ""}</td><td><b>${esc(t.name)}</b>${t.every ? ` · ${this.t("every").toLowerCase()} ${esc(every(this.lang, t.every, t.unit))}` : ""}</td></tr>`).join("")}</table>` : ""}
      ${thing && thing.parts.length ? `<h2><span>${this.t("parts")}</span></h2><p>${thing.parts.map((p) => esc([p.name, p.number].filter(Boolean).join(": "))).join("<br>")}</p>` : ""}
      ${proofs.some((f) => links[f.id]) ? `<h2><span>${this.t("proofs")}</span></h2>${proofs.filter((f) => links[f.id]).map((f) => `<img src="${esc(links[f.id])}" alt="${esc(f.name)}">`).join("")}` : ""}
      <p><small>${this.t("serviceFoot")}</small></p>`, style);
  }

  act(act, data, el) {
    if (act !== "service") return super.act(act, data, el);
    this.serviceForm(data.id, data.car);
    return true;
  }
};
