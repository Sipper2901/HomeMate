// Festskærmen til et TV: hvis drink er klar, hvem der venter, dagens kort og smagningen.
import { drink, esc } from "./art.js";
import { qrSvg } from "./qr.js";
import { season, garland, falling, SEASON_CSS } from "./season.js";
const $ = (id) => document.getElementById(id), HERE = location.pathname.replace(/\/$/, ""), GUEST = location.origin + HERE.replace(/\/screen$/, "");
export const T = {
  da: { ready: "Klar i baren", queue: "På vej", menu: "Lige nu kan I få", scan: "Scan og bestil fra din telefon", vote: "Scan og giv stjerner", shut: "Baren er lukket lige nu", gone: "Linket virker ikke længere. Åbn festskærmen igen fra BarMate.", lost: "Ingen forbindelse. Prøver igen…", tasting: "Smagning", glass: "Glas {x}", votes: "{x} har givet stjerner", votes1: "1 har givet stjerner", votes0: "Hvem giver de første stjerner?", winner: "Aftenens vinder", winners: "De deler sejren", nobody: "Ingen gav stjerner", more: "og {x} mere" },
  en: { ready: "Ready at the bar", queue: "On its way", menu: "Right now you can have", scan: "Scan and order from your phone", vote: "Scan and give stars", shut: "The bar is closed right now", gone: "This link no longer works. Open the party screen from BarMate again.", lost: "No connection. Retrying…", tasting: "Tasting", glass: "Glass {x}", votes: "{x} have given stars", votes1: "1 has given stars", votes0: "Who gives the first stars?", winner: "Winner of the night", winners: "They share the win", nobody: "Nobody gave stars", more: "and {x} more" },
};
let data = null, drawn = "", dressed = "", heard = null, sound = null, page = 0;
const lang = () => { const own = data?.language; return own === "da" || own === "en" ? own : /^(da|nb|nn|no|sv)/i.test(navigator.language || "") ? "da" : "en"; };
const t = (k, x = "") => T[lang()][k].replace("{x}", () => x), title = (r) => (lang() === "da" ? r.name : r.en || r.name);
document.head.append(Object.assign(document.createElement("style"), { textContent: SEASON_CSS }));
const wait = (k) => { drawn = ""; $("main").className = "wait"; $("main").innerHTML = `<p>${t(k)}</p>`; };
const stars = (n) => `<span class="stars" aria-hidden="true">${"★".repeat(Math.round(n))}${"☆".repeat(5 - Math.round(n))}</span> ${n.toLocaleString(lang(), { maximumFractionDigits: 1 })}`;
function tasting(x) {
  if (!x) return "";
  const name = (s) => esc(s.name || t("glass", s.n)), won = x.samples.filter((s) => s.won), head = x.done ? (won.length ? t(won.length > 1 ? "winners" : "winner") : t("nobody")) : x.voters ? (x.voters === 1 ? t("votes1") : t("votes", x.voters)) : t("votes0");
  return `<section><h2>${esc(x.name || t("tasting"))} · ${head}</h2><ol>${x.samples.map((s, n) => `<li class="${s.won ? "won" : ""}"><i>${x.done ? (s.won ? "🏆" : n + 1) : s.n}</i><strong>${name(s)}</strong>${x.done && s.votes ? `<small>${stars(s.stars)}</small>` : ""}</li>`).join("")}</ol></section>`;
}
// Er der flere drinks, end der er plads til, skifter kortet hvert 15. sekund
function menu(list, room) {
  if (!list.length) return ""; const all = [...list].sort((a, b) => title(a).localeCompare(title(b), lang())), pages = Math.ceil(all.length / room), at = (page % pages) * room;
  return `<section><h2>${t("menu")}</h2><div class="menu">${all.slice(at, at + room).map((r) => `<div>${drink(r)}<span>${esc(title(r))}</span></div>`).join("")}</div></section>`;
}
function draw() {
  const { key } = season(new Date(), [], data.season || "off", data.special); if (key !== dressed) { dressed = key; $("decor").innerHTML = falling(key, 16); $("garland").style.backgroundImage = garland(key) || "none"; }
  document.documentElement.lang = lang(); document.title = data.name; $("name").textContent = data.name; $("name").hidden = false;
  if (!data.open && !data.tasting && !data.ready.length) return wait("shut");
  const Q = data.queue, parts = [data.ready.length, Q.length, data.tasting].filter(Boolean).length, most = parts > 2 ? 3 : 6;
  const html = `<div class="left">${data.ready.length ? `<section><h2>${t("ready")}</h2><div class="calls" role="status">${data.ready.slice(0, parts > 1 ? 2 : 4).map((c) => `<div class="call${c.new ? " new" : ""}"><b>${esc(c.who)}</b><span>${esc(c.text)}</span></div>`).join("")}</div></section>` : ""}${tasting(data.tasting)}${Q.length ? `<section><h2>${t("queue")}</h2><ol>${Q.slice(0, most).map((w, n) => `<li><i>${n + 1}</i><strong>${esc(w.who)}</strong><small>${esc(w.text)}</small></li>`).join("")}</ol>${Q.length > most ? `<p>${t("more", Q.length - most)}</p>` : ""}</section>` : ""}${data.open && parts < 2 ? menu(data.drinks, parts ? 6 : 12) : ""}</div><aside>${qrSvg(GUEST, "QR")}${t(data.tasting && !data.tasting.done && !data.open ? "vote" : "scan")}</aside>`;
  // drink() giver hver tegning sit eget nummer, så det må ikke tælle som en ændring
  const same = html.replace(/\bg\d+\b/g, ""); if (same !== drawn) { drawn = same; $("main").className = ""; $("main").innerHTML = html; }
}
// En lille klokke, når en drink er klar. Nogle TV'er tillader først lyd efter et tryk på fjernbetjeningen.
function ding() {
  try {
    sound ||= new (window.AudioContext || window.webkitAudioContext)(); sound.resume?.();
    [880, 1318].forEach((f, n) => { const o = sound.createOscillator(), g = sound.createGain(), at = sound.currentTime + n * 0.18; o.frequency.value = f; g.gain.setValueAtTime(0.25, at); g.gain.exponentialRampToValueAtTime(0.001, at + 0.7); o.connect(g).connect(sound.destination); o.start(at); o.stop(at + 0.7); });
  } catch { /* uden lyd blinker navnet stadig */ }
}
async function load() {
  try {
    const res = await fetch(`${HERE}/data`, { cache: "no-store" }); if (res.status === 404) { data = null; $("name").hidden = true; return wait("gone"); }
    if (!res.ok) throw new Error(); data = await res.json(); const ids = data.ready.map((c) => c.id); if (heard && ids.some((id) => !heard.has(id))) ding(); heard = new Set(ids); draw();
  } catch { if (!data) wait("lost"); }
}
const clock = () => { $("clock").textContent = new Date().toLocaleTimeString(lang() === "da" ? "da-DK" : "en-GB", { hour: "2-digit", minute: "2-digit" }); };
const awake = () => { if (!document.hidden) navigator.wakeLock?.request("screen").catch(() => {}); };
document.addEventListener("click", () => { sound ||= new (window.AudioContext || window.webkitAudioContext)(); sound.resume?.(); if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {}); });
document.addEventListener("visibilitychange", awake); awake(); clock(); setInterval(clock, 5000); setInterval(() => { page++; if (data) draw(); }, 15000);
const again = async () => { await load(); setTimeout(again, 4000); }; again();
