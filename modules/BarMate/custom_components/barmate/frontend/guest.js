// Gæstens side: se, hvad der kan laves, og bestil. Ingen adgang til resten af Home Assistant.
import { drink, esc } from "./art.js";
import { season, garland, falling, SEASON_CSS } from "./season.js";
const $ = (id) => document.getElementById(id), URL_ = `${location.pathname.replace(/\/$/, "")}/menu`, KEY = "barmate-guest";
const T = {
  da: { taste: "Smagning", taste_how: "Giv hver af dem stjerner. Du kan ændre dem, til smagningen er slut.", taste_end: "Smagningen er slut", winner: "Vinderen er {x}!", nobody: "Ingen gav stjerner.", glass: "Glas {x}", star: "{x} af 5 stjerner", hello: "Hvad har du lyst til?", hello2: "{x} blander. Hvad har du lyst til?", shut: "Baren er lukket lige nu. Siden åbner af sig selv, når der er skål.", gone: "Den her kode virker ikke længere. Bed om en ny i baren.", lost: "Ingen forbindelse. Prøver igen…", none: "Hylden er tom lige nu.", you: "Dit navn", all: "Alle", strong: "Med alkohol", zero: "Uden alkohol", own: "Eller skriv, hvad du har lyst til", own_ex: "Fx noget friskt og ikke for sødt", go: "Bestil {x}", go0: "Vælg en drink", wish: "dit ønske", wait: "{x} er på vej", ok: "{x} er klar. Hent den i baren!", who: "Skriv dit navn først.", busy: "Der er travlt i baren. Prøv igen om et øjeblik.", recipe: "Den kan ikke laves mere. Vælg en anden.", closed: "Baren er lige blevet lukket.", limit: "Du har fået dem, der er til dig i aften. Drinks uden alkohol er stadig fri.", max: "Højst {x} med alkohol til hver i aften.", other: "Det gik ikke. Prøv igen.", water: "Tid til et glas vand? Så holder du længere i aften.", water_yes: "Ja tak, vand", water_no: "Ikke nu", water_name: "Et glas vand" },
  en: { taste: "Tasting", taste_how: "Give each one stars. You can change them until the tasting ends.", taste_end: "The tasting is over", winner: "The winner is {x}!", nobody: "Nobody gave stars.", glass: "Glass {x}", star: "{x} out of 5 stars", hello: "What do you feel like?", hello2: "{x} is mixing. What do you feel like?", shut: "The bar is closed right now. This page opens by itself when it's time.", gone: "This code no longer works. Ask for a new one at the bar.", lost: "No connection. Retrying…", none: "The shelf is empty right now.", you: "Your name", all: "All", strong: "With alcohol", zero: "Alcohol-free", own: "Or write what you feel like", own_ex: "E.g. something fresh and not too sweet", go: "Order {x}", go0: "Choose a drink", wish: "your wish", wait: "{x} is on its way", ok: "{x} is ready. Pick it up at the bar!", who: "Enter your name first.", busy: "It's busy at the bar. Try again in a moment.", recipe: "That one can't be made any more. Choose another.", closed: "The bar has just closed.", limit: "You've had yours for tonight. Alcohol-free drinks are still open.", max: "At most {x} with alcohol each tonight.", other: "That didn't work. Try again.", water: "Time for a glass of water? It makes the night last longer.", water_yes: "Yes, water please", water_no: "Not now", water_name: "A glass of water" },
};
let menu = null, pick = "", tab = "all", text = "", error = "", busy = false, drawn = "", me = { who: "", orders: [] };
try { const old = JSON.parse(localStorage.getItem(KEY)); if (old && typeof old.who === "string" && Array.isArray(old.orders)) me = old; } catch { /* privat vindue: siden virker stadig */ }
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(me)); } catch { /* fuldt eller lukket lager */ } };
// Er baren sat til et sprog, gælder det. Ellers gæstens eget.
const lang = () => { const own = menu?.language; return own === "da" || own === "en" ? own : /^(da|nb|nn|no|sv)/i.test(navigator.language || "") ? "da" : "en"; };
const t = (k, x = "") => T[lang()][k].replace("{x}", () => x), title = (r) => (lang() === "da" ? r.name : r.en || r.name);
const things = (r) => Object.values(r.has).map((n) => n[lang() === "da" ? 0 : 1]).join(", ");
document.head.append(Object.assign(document.createElement("style"), { textContent: SEASON_CSS }));
let dressed = "";
function dress() { const { key } = season(new Date(), [], menu.season || "off", menu.special); if (key === dressed) return; dressed = key; $("decor").innerHTML = falling(key, 9); $("garland").style.backgroundImage = garland(key) || "none"; }
// Smagningen: hver telefon har sin egen tilfældige nøgle, så den kun tæller én gang
const mark = () => { if (!/^[a-z0-9]{8,40}$/.test(me.key || "")) { me.key = [...crypto.getRandomValues(new Uint8Array(12))].map((n) => n.toString(16).padStart(2, "0")).join(""); keep(); } return me.key; };
function tasting() {
  const x = menu.tasting; if (!x) return ""; if (me.taste !== x.id) { me.taste = x.id; me.stars = {}; keep(); }
  const name = (s) => esc(s.name || t("glass", s.n)), won = x.samples.filter((s) => s.won), mine = me.stars || {};
  if (x.done) return `<section class="taste"><h2>${esc(x.name || t("taste"))}</h2><p>${t("taste_end")}. ${won.length ? t("winner", won.map(name).join(" & ")) : t("nobody")}</p>${x.samples.filter((s) => s.votes).map((s) => `<div><b>${s.won ? "🏆 " : ""}${name(s)}</b><span>★ ${s.stars.toLocaleString(lang(), { maximumFractionDigits: 1 })}</span></div>`).join("")}</section>`;
  return `<section class="taste"><h2>${esc(x.name || t("taste"))}</h2><p>${t("taste_how")}</p>${x.samples.map((s) => `<div><b>${name(s)}</b><span class="rate">${[1, 2, 3, 4, 5].map((n) => `<button type="button" data-star="${esc(s.id)}:${n}" aria-pressed="${mine[s.id] >= n}" aria-label="${name(s)}: ${t("star", n)}">★</button>`).join("")}</span></div>`).join("")}</section>`;
}
async function vote(sample, n) {
  const old = me.stars[sample]; me.stars[sample] = n; error = ""; keep(); draw();
  try { const res = await fetch(URL_, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ vote: sample, stars: n, key: mark() }) }); if (!res.ok) throw new Error((await res.json().catch(() => ({}))).message); }
  catch (e) { if (me.stars[sample] === n) { if (old) me.stars[sample] = old; else delete me.stars[sample]; keep(); } error = t(e.message === "busy" ? "busy" : "other"); if (menu) draw(); load(); }
}
const wait = (key) => { drawn = ""; $("main").innerHTML = `<p class="wait">${t(key)}</p>`; $("foot").hidden = true; };
function draw() {
  dress();
  document.documentElement.lang = lang(); document.title = menu.name; $("name").textContent = menu.name; $("name").hidden = false;
  $("hello").textContent = !menu.open ? "" : menu.keeper ? t("hello2", menu.keeper) : t("hello");
  // Klar vises i 20 minutter. En bestilling, baren har slettet, forsvinder bare.
  me.orders = me.orders.filter((o) => { if (menu.done.includes(o.id)) o.done ||= Date.now(); return menu.waiting.includes(o.id) || (o.done && Date.now() - o.done < 12e5); }); keep();
  const mine = me.orders.map((o) => `<p class="${o.done ? "ok" : ""}">${esc(t(o.done ? "ok" : "wait", o.name))}</p>`).join("");
  if (!menu.open) { delete me.water; keep(); const more = `${mine ? `<div class="mine" role="status">${mine}</div>` : ""}${tasting()}${error ? `<p class="err" role="alert">${esc(error)}</p>` : ""}`; wait("shut"); if (menu.tasting) $("main").innerHTML = ""; if (more) $("main").insertAdjacentHTML("afterbegin", more); return; }
  if (!menu.drinks.some((r) => r.id === pick)) pick = "";
  const list = menu.drinks.filter((r) => tab === "all" || r.strong === (tab === "strong")).sort((a, b) => title(a).localeCompare(title(b), lang())), active = document.activeElement?.id, at = document.activeElement?.selectionStart;
  const html = `<div class="mine" role="status">${mine}${me.water ? `<div class="water"><p>💧 ${t("water")}</p><button type="button" data-water="1">${t("water_yes")}</button><button type="button" data-water="">${t("water_no")}</button></div>` : ""}</div>${tasting()}<label>${t("you")}<input id="who" maxlength="30" autocomplete="given-name" value="${esc(me.who)}"></label>${menu.max ? `<small class="max">${t("max", menu.max)}</small>` : ""}
    <div class="chips">${["all", "strong", "zero"].map((k) => `<button type="button" data-tab="${k}" aria-pressed="${tab === k}">${t(k)}</button>`).join("")}</div>
    <div class="list">${list.map((r) => `<button type="button" data-id="${esc(r.id)}" aria-pressed="${pick === r.id}">${drink(r)}<span><strong>${esc(title(r))}</strong><small>${esc(things(r))}</small></span></button>`).join("") || `<p>${t("none")}</p>`}</div>
    <label class="own">${t("own")}<input id="text" maxlength="140" autocomplete="off" placeholder="${t("own_ex")}" value="${esc(text)}"></label>`;
  // drink() giver hver tegning sit eget nummer, så det må ikke tælle som en ændring
  const same = html.replace(/\bg\d+\b/g, ""); if (same !== drawn) { drawn = same; $("main").innerHTML = html; const e = active && $(active); if (e && e.tagName === "INPUT") { e.focus({ preventScroll: true }); try { e.setSelectionRange(at, at); } catch { /* ikke tekst */ } } }
  foot();
}
function foot() {
  const r = menu.drinks.find((x) => x.id === pick), ready = r || text.trim(); $("foot").hidden = false; $("go").disabled = busy || !ready;
  $("go").textContent = ready ? t("go", r ? title(r) : t("wish")) : t("go0");
  let e = document.querySelector(".err"); if (error && !e) { e = document.createElement("p"); e.className = "err"; e.setAttribute("role", "alert"); $("go").before(e); } if (e) { e.textContent = error; e.hidden = !error; }
}
let asked = 0;
async function load() {
  const mine = ++asked;
  try {
    const res = await fetch(URL_, { cache: "no-store" }); if (mine !== asked) return; // et nyere svar er på vej
    if (res.status === 404) { menu = null; $("name").hidden = true; $("hello").textContent = ""; return wait("gone"); }
    if (!res.ok) throw new Error(); const next = await res.json(); if (mine !== asked) return; menu = next; draw();
  } catch { if (mine === asked && !menu) wait("lost"); }
}
async function order(water = false) {
  if (busy) return; const r = !water && menu.drinks.find((x) => x.id === pick), said = text; me.who = me.who.trim();
  if (!me.who) { error = t("who"); foot(); $("who").focus(); return; }
  busy = true; error = ""; foot();
  try {
    const res = await fetch(URL_, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(water ? { who: me.who, water: true } : r ? { who: me.who, recipe: r.id } : { who: me.who, text: text.trim() }) }), data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message);
    me.orders = [...me.orders, { id: data.id, name: water ? t("water_name") : r ? title(r) : text.trim().replace(/^./u, (x) => x.toUpperCase()) }].slice(-5); menu.waiting.push(data.id); if (water) delete me.water; else { if (data.water) me.water = true; if (r && pick === r.id) pick = ""; if (text === said) text = ""; /* har man valgt den næste imens, bliver den */ } keep(); scrollTo({ top: 0, behavior: "smooth" });
  } catch (e) { error = t(["who", "busy", "recipe", "closed", "limit"].includes(e.message) ? e.message : "other"); }
  busy = false; if (menu) draw(); load(); // linket kan være skiftet imens
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b || !menu) return;
  if (b.id === "go") return order();
  if (b.dataset.water) return order(true);
  if (b.dataset.water === "") { delete me.water; keep(); return draw(); }
  if (b.dataset.star) { const [sample, n] = b.dataset.star.split(":"); return vote(sample, +n); }
  error = ""; if (b.dataset.tab) tab = b.dataset.tab; if (b.dataset.id) { pick = pick === b.dataset.id ? "" : b.dataset.id; if (pick) text = ""; } draw();
});
document.addEventListener("input", (e) => { if (e.target.id === "who") { me.who = e.target.value; keep(); } if (e.target.id === "text") { text = e.target.value; if (text && pick) { pick = ""; document.querySelector('.list [aria-pressed="true"]')?.setAttribute("aria-pressed", "false"); } } error = ""; if (menu) foot(); });
document.addEventListener("visibilitychange", () => { if (!document.hidden) load(); });
load(); setInterval(() => { if (!document.hidden) load(); }, 10000);
