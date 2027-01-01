// Baren pynter sig selv op: kalenderen og alle tegninger til årstider og højtider. Kun SVG og CSS.
// Rækkefølgen er også rækkefølgen i indstillingerne.
export const SEASONS = ["winter", "spring", "summer", "autumn"], DAYS = ["xmas", "newyear", "valentine", "carnival", "easter", "patrick", "flag", "midsummer", "halloween", "birthday"];
const pad = (n) => String(n).padStart(2, "0"), DAY = 864e5;
// Påskedag efter den gregorianske kalender
export function easter(y) {
  const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4, g = Math.floor((8 * b + 13) / 25), h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451), n = h + l - 7 * m + 114;
  return new Date(Date.UTC(y, Math.floor(n / 31) - 1, (n % 31) + 1));
}
// Hvad er der at fejre? days er husets egne mærkedage: [{day: "05-24", name: "Anna"}]
export function season(now = new Date(), days = [], mode = "auto", special = false) {
  if (mode === "off") return { key: "", names: [] };
  if (mode !== "auto") return { key: mode, names: [] };
  const md = `${pad(now.getMonth() + 1)}-${pad(now.getDate())}`, leap = md === "02-28" && new Date(now.getFullYear(), 1, 29).getMonth() !== 1, own = days.filter((d) => d.day === md || (leap && d.day === "02-29"));
  if (own.length || special) return { key: "birthday", names: own.map((d) => d.name).filter(Boolean) };
  const from = (a, b) => md >= a && md <= b, toEaster = Math.round((Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) - easter(now.getFullYear())) / DAY);
  const key = md >= "12-30" || md === "01-01" ? "newyear" : from("12-01", "12-26") ? "xmas" : md === "02-14" ? "valentine" : toEaster >= -51 && toEaster <= -48 ? "carnival" : toEaster >= -7 && toEaster <= 1 ? "easter" : md === "03-17" ? "patrick" : md === "06-05" ? "flag" : from("06-22", "06-24") ? "midsummer" : from("10-24", "10-31") ? "halloween"
    : ["winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer", "autumn", "autumn", "autumn", "winter"][now.getMonth()];
  return { key, names: [] };
}
// Drinks, der hører til: først de nævnte, så dem med mærkerne
const TASTE = { winter: [["irish_coffee"], ["hot", "coffee"]], spring: [["southside"], ["fresh"]], summer: [["mojito", "aperol_spritz"], ["tropical", "fresh"]], autumn: [["whiskey_sour"], ["classic", "strong"]], xmas: [["irish_coffee"], ["hot", "dessert"]], newyear: [["french_75", "kir_royal", "mimosa"], ["bubbly"]], valentine: [["cosmopolitan"], ["sweet"]], carnival: [["tequila_sunrise"], ["party", "tropical"]], easter: [["mimosa"], ["fresh", "sour"]], patrick: [["irish_coffee"], ["classic"]], flag: [["gin_tonic"], ["classic"]], midsummer: [["mojito"], ["fresh", "long"]], halloween: [["bloody_mary"], ["strong", "bitter"]], birthday: [["french_75"], ["bubbly", "party"]] };
export function seasonal(key, recipes) {
  const [ids, tags] = TASTE[key] || [[], []], hit = (r) => (ids.includes(r.id) ? 10 : 0) + tags.reduce((n, g, i) => n + (r.tags.includes(g) ? 2 - i * 0.5 : 0), 0);
  return recipes.map((r) => ({ r, n: hit(r) })).filter((x) => x.n > 0).sort((a, b) => b.n - a.n || (a.r.id < b.r.id ? -1 : 1)).map((x) => x.r);
}

// ---- tegninger ----
const heart = (c, s = 1) => `<path transform="scale(${s})" d="M0 8C-13-2-9-13 0-7 9-13 13-2 0 8z" fill="${c}"/>`;
const leaf = (c) => `<path d="M0-10C8-6 9 3 0 11-9 3-8-6 0-10z" fill="${c}"/><path d="M0-7V14" stroke="#5a2a10" stroke-width="1.4"/>`;
const flake = '<g stroke="#fff" stroke-width="1.8" stroke-linecap="round"><path d="M0-8V8M-7-4 7 4M7-4-7 4"/></g>', dot = (c, r = 4) => `<circle r="${r}" fill="${c}"/>`;
const flower = (c) => `${[0, 72, 144, 216, 288].map((a) => `<circle cx="0" cy="-5" r="4.2" fill="${c}" transform="rotate(${a})"/>`).join("")}<circle r="3" fill="#ffd23e"/>`;
const egg = (c, d) => `<path d="M0-12C8-12 10 0 10 4A10 9 0 0 1-10 4C-10 0-8-12 0-12z" fill="${c}"/><path d="M-9 1 -5-3-1 1 3-3 7 1 9.6 0" fill="none" stroke="${d}" stroke-width="2.4"/>`;
const pumpkin = (f) => `<g fill="#ff7a1a"><ellipse cx="-7" rx="8" ry="10"/><ellipse cx="7" rx="8" ry="10"/></g><ellipse rx="8" ry="11" fill="#ff9433"/><path d="M0-10c0-4 2-6 5-6" stroke="#4d7a2a" stroke-width="3.2" fill="none" stroke-linecap="round"/>${f ? '<path d="m-8-3 5 0-2.5-5zM8-3 3-3 5.5-8zM-8 2c5 5 11 5 16 0-2 7-14 7-16 0z" fill="#2a1230"/>' : ""}`;
const bat = '<path d="M0-3C3-7 5-4 5-2 9-6 14-5 17 0 12-1 10 1 9 4 6 1 3 3 0 7-3 3-6 1-9 4-10 1-12-1-17 0-14-5-9-6-5-2-5-4-3-7 0-3z" fill="#12061a"/>';
const clover = (c) => `<g fill="${c}">${[0, 120, 240].map((a) => `<path transform="rotate(${a})" d="M0 0C-9-3-8-12 0-8 8-12 9-3 0 0z"/>`).join("")}</g><path d="M0 0c1 5 2 7 4 10" stroke="${c}" stroke-width="2" fill="none"/>`;
const dane = (w, h) => `<path d="M0 0h${w}v${h}H0z" fill="#d0142c"/><path d="M${w * 0.32} 0h${h * 0.17}v${h}h-${h * 0.17}zM0 ${h * 0.41}h${w}v${h * 0.17}H0z" fill="#fff"/>`;
const pennant = (c) => `<path d="M-10-2h20L0 17z" fill="${c}"/>`;

// Guirlanden: en snor på 240 x 40, der gentages. Pynten hænger i de fem punkter.
const SPOTS = [[24, 13], [72, 20], [120, 22], [168, 20], [216, 13]];
const FEST = ["#ff5f9e", "#ffb52e", "#3fb8a6", "#6a8cff", "#ff7a1a"];
const HANG = {
  xmas: { rope: "#2f7d46", w: 7, items: ["#ff4a4a", "#ffd23e", "#5cd68a", "#5ab4ff", "#ff8ad0"].map((c) => `<g class="b">${dot(c, 5.5)}<circle r="10" fill="${c}" opacity=".25"/></g>`) },
  newyear: { rope: "#c9a24a", items: ["#ffe08a", "#fff", "#ffe08a", "#fff", "#ffe08a"].map((c) => `<path d="M0-9 2.6-2.8 9-2.6 4 1.6 5.6 8 0 4.4-5.6 8-4 1.6-9-2.6-2.6-2.8z" fill="${c}"/>`) },
  valentine: { rope: "#ffd0dd", items: ["#ff4f7b", "#ff9ab5", "#ff4f7b", "#ff9ab5", "#ff4f7b"].map((c) => heart(c)) },
  carnival: { rope: "#fff4e2", items: FEST.map(pennant) }, birthday: { rope: "#fff4e2", items: Array(5).fill(`<g transform="translate(-10 -2)">${dane(20, 15)}</g>`) }, flag: { rope: "#fff4e2", items: Array(5).fill(`<g transform="translate(-10 -2)">${dane(20, 15)}</g>`) },
  easter: { rope: "#8fc76a", items: [["#ffd84a", "#fff"], ["#9ad7ff", "#fff"], ["#ffb0d0", "#fff"], ["#b9e58a", "#fff"], ["#d7b8ff", "#fff"]].map(([a, b]) => `<g transform="translate(0 6) scale(.9)">${egg(a, b)}</g>`) },
  patrick: { rope: "#2f9e57", items: Array(5).fill(clover("#3fc06d")) }, halloween: { rope: "#3a1a45", items: [pumpkin(1), bat, pumpkin(1), bat, pumpkin(1)].map((x) => `<g transform="translate(0 5) scale(.85)">${x}</g>`) },
  midsummer: { rope: "#5fa84a", w: 5, items: ["#fff", "#ff9ab5", "#ffd84a", "#ff9ab5", "#fff"].map(flower) }, spring: { rope: "#7cb85a", items: ["#ffb7d2", "#fff", "#ffb7d2", "#fff", "#ffb7d2"].map(flower) },
  summer: { rope: "#fff4e2", items: Array(5).fill(`<g class="b">${dot("#ffe08a", 6)}<circle r="11" fill="#ffe08a" opacity=".22"/></g>`) }, autumn: { rope: "#8a5a2a", items: ["#e2632a", "#ffb52e", "#c23b2a", "#ffb52e", "#e2632a"].map(leaf) }, winter: { rope: "#bcd6ef", items: Array(5).fill(flake) },
};
const uri = (svg) => `url("data:image/svg+xml,${encodeURIComponent(svg)}")`;
export function garland(key) {
  const g = HANG[key]; if (!g) return "";
  return uri(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 44" width="240" height="44"><path d="M0 0C60 22 180 22 240 0" fill="none" stroke="${g.rope}" stroke-width="${g.w || 2.5}"/>${SPOTS.map(([x, y], i) => `<g transform="translate(${x} ${y})">${g.items[i]}</g>`).join("")}</svg>`);
}
const FALL = { winter: [flake, dot("#fff", 3)], xmas: [flake, dot("#fff", 3.5), dot("#fff", 2.5)], spring: [`<path d="M0-6C6-4 6 3 0 6-5 3-5-4 0-6z" fill="#ffc4da"/>`], autumn: [leaf("#e2632a"), leaf("#ffb52e"), leaf("#b8402a")], valentine: [heart("#ff6f93", 0.9), heart("#ffb3c6", 0.7)], halloween: [bat], patrick: [clover("#4fcf7d")], easter: [flower("#fff"), flower("#ffd1e2")], newyear: FEST.map((c) => `<rect x="-3" y="-5" width="6" height="10" fill="${c}"/>`), carnival: FEST.map((c) => dot(c)), birthday: FEST.map((c) => `<rect x="-3" y="-5" width="6" height="10" fill="${c}"/>`) };
// Faste pladser i stedet for tilfældige, så intet hopper, når skærmen tegnes igen
export function falling(key, many = 16) {
  const kinds = FALL[key]; if (!kinds) return "";
  return Array.from({ length: many }, (_, i) => `<i style="left:${(i * 61.8 + 4) % 100}%;animation-duration:${11 + ((i * 7) % 9)}s;animation-delay:-${(i * 3.7) % 18}s"><svg viewBox="-18 -18 36 36" width="${20 + ((i * 5) % 12)}">${kinds[i % kinds.length]}</svg></i>`).join("");
}
// Pynten på hyldernes kant, 44 x 48 med bunden i y = 48
const STAND = {
  xmas: '<path d="M22 4 34 20h-6l9 12h-7l9 12H5l9-12H7l9-12h-6z" fill="#2f8a4c"/><path d="M19 43h6v5h-6z" fill="#7a4a24"/><g fill="#ffd23e"><circle cx="22" cy="5" r="4"/><circle cx="16" cy="28" r="2.4"/><circle cx="29" cy="38" r="2.4"/></g><g fill="#ff5a5a"><circle cx="26" cy="20" r="2.4"/><circle cx="14" cy="39" r="2.4"/><circle cx="27" cy="30" r="2.4"/></g>',
  newyear: '<path d="M7 24h30l-4 24H11z" fill="#c8d2dc"/><path d="M7 24h30l-1 6H8z" fill="#e9eef3"/><path d="M20 24 24 8l5-6 5 3-2 8-5 13z" fill="#2f6b3f"/><path d="m28 3 6 3-2 6-6-3z" fill="#e8c258"/>',
  halloween: `<g transform="translate(22 33) scale(1.4)">${pumpkin(1)}</g>`, easter: '<path d="M7 34h30c0 9-6 14-15 14S7 43 7 34z" fill="#fff4e2"/><circle cx="22" cy="24" r="11" fill="#ffd84a"/><circle cx="18" cy="21" r="1.8"/><circle cx="26" cy="21" r="1.8"/><path d="m22 23-3 3h6z" fill="#ff7a1a"/><path d="m7 35 5-4 5 4 5-4 5 4 5-4 5 4" fill="none" stroke="#e3cfae" stroke-width="2.5"/>',
  valentine: `<g transform="translate(22 32) scale(1.8)">${heart("#ff4f7b")}</g>`, spring: '<path d="M14 34h16l-2 14H16z" fill="#d9773f"/><path d="M22 36V18" stroke="#3f9a4d" stroke-width="3"/><path d="M22 32c-8 0-9-6-9-10 6 1 9 4 9 10zm0-2c7 0 9-5 9-9-6 1-9 4-9 9z" fill="#4fb35f"/><path d="M14 6c3 3 5 0 8-4 3 4 5 7 8 4 1 8-2 14-8 14S13 14 14 6z" fill="#ff6f93"/>',
  summer: '<path d="M22 12v36" stroke="#fff4e2" stroke-width="3"/><path d="M2 20C5 8 14 3 22 3s17 5 20 17c-4-3-8-3-10 0-3-3-7-3-10 0-3-3-7-3-10 0-2-3-6-3-10 0z" fill="#ff5f6e"/><path d="M12 20c1-9 5-15 10-17 5 2 9 8 10 17-3-3-7-3-10 0-3-3-7-3-10 0z" fill="#fff4e2"/>',
  autumn: `<g transform="translate(24 35) scale(1.1)">${pumpkin(0)}</g><g transform="translate(9 38) rotate(-30)">${leaf("#ffb52e")}</g>`, winter: '<circle cx="22" cy="37" r="11" fill="#fff"/><circle cx="22" cy="19" r="8.5" fill="#fff"/><path d="M14 11h16v3H14zM17 2h10v10H17z" fill="#3a2a55"/><path d="m22 20 9 2-9 2z" fill="#ff8a1f"/><circle cx="19" cy="17" r="1.4"/><circle cx="25" cy="17" r="1.4"/><path d="M14 26h16v4H14z" fill="#e2453c"/>',
  patrick: `<g transform="translate(22 28) scale(1.9)">${clover("#3fc06d")}</g>`, flag: `<path d="M10 2v46" stroke="#fff4e2" stroke-width="3"/><g transform="translate(11 4)">${dane(30, 22)}</g>`, birthday: '<path d="M4 32h36v16H4z" fill="#ffb0d0"/><path d="M4 32h36v6c-3 4-6 4-9 0-3 4-6 4-9 0-3 4-6 4-9 0-3 4-6 4-9 0z" fill="#fff"/><g stroke-width="3.4"><path d="M12 32V20" stroke="#6a8cff"/><path d="M22 32V18" stroke="#3fb8a6"/><path d="M32 32V20" stroke="#ff7a1a"/></g><g fill="#ffd23e"><path d="M12 19c-4-4 0-6 0-9 0 3 4 5 0 9zM22 17c-4-4 0-6 0-9 0 3 4 5 0 9zM32 19c-4-4 0-6 0-9 0 3 4 5 0 9z"/></g>',
  carnival: '<path d="M8 12c8-4 20-4 28 0v32c-8 5-20 5-28 0z" fill="#c98a4b"/><path d="M8 20c8 4 20 4 28 0M8 36c8 4 20 4 28 0" stroke="#6d3a1d" stroke-width="3" fill="none"/><path d="M16 28c0-5 2-8 2-8l3 3h3l3-3s2 3 2 8-13 5-13 0z" fill="#1c0a24"/><circle cx="19.5" cy="27" r="1.2" fill="#ffd23e"/><circle cx="25.5" cy="27" r="1.2" fill="#ffd23e"/>',
  midsummer: '<path d="m6 46 32-8M38 46 6 38" stroke="#7a4a24" stroke-width="5" stroke-linecap="round"/><path class="puff" d="M22 6c2 8 13 12 11 23-1 8-7 11-11 11s-11-3-11-11c0-6 5-8 5-14 3 2 5 1 6-9z" fill="#ff7a1a"/><path class="puff" d="M22 20c1 5 6 7 5 12-1 4-3 6-5 6s-5-2-5-6c0-4 4-6 5-12z" fill="#ffd23e"/>',
};
export const stand = (key) => (STAND[key] ? `<svg class="stand" viewBox="0 0 44 48" aria-hidden="true">${STAND[key]}</svg>` : "");
// Bartenderens hue: [hue, kant, striber, kvast] og eventuelt noget ovenpå. Tegnet i hans egen ramme på 200 x 290.
const HAIR = '<path d="M48 92C46 44 72 32 100 32s54 12 52 60c-10-16-18-24-26-28-18 6-34 6-52 0-8 4-16 12-26 28z" fill="#c8552b"/>';
const party = (a, b) => `${HAIR}<path d="M62 74 100-14l38 88c-24-8-52-8-76 0z" fill="${a}"/><path d="M80 34c12 6 28 6 40 0l7 16c-16 8-38 8-54 0z" fill="${b}"/><circle cx="100" cy="-12" r="11" fill="#fff4e2"/>`;
export const HATS = {
  xmas: { cap: ["#d8202f", "#fff", "#e6e6ee", "#fff"] }, winter: { cap: ["#3f78c9", "#2c5da6", "#234c8a", "#fff"] }, patrick: { cap: ["#2f9e57", "#23804a", "#1b6a3b", "#fff4e2"] }, flag: { cap: ["#d0142c", "#fff", "#e6e6ee", "#fff"] }, valentine: { cap: ["#ff6f93", "#e84a75", "#c93663", "#fff4e2"], over: `<g transform="translate(100 14) scale(1.9)">${heart("#fff4e2")}</g>` },
  easter: { cap: ["#ffd84a", "#f2b92e", "#d99c14", "#fff"], under: '<g fill="#fff4e2"><path d="M74 40C54 6 60-26 70-24s22 26 18 58zM126 40c20-34 14-66 4-64s-22 26-18 58z"/></g><g fill="#ffb0d0"><path d="M76 32C64 8 66-12 71-12s13 20 11 42zM124 32c12-24 10-44 5-44s-13 20-11 42z"/></g>' },
  newyear: { instead: party("#2c2f6e", "#e8c258") }, birthday: { instead: party("#d0142c", "#fff4e2") },
  carnival: { instead: '<path d="M48 78 42 24l28 24L100 8l30 40 28-24-6 54c-30-12-74-12-104 0z" fill="#ffc93c" stroke="#d99c14" stroke-width="3"/><g><circle cx="42" cy="22" r="7" fill="#ff5f9e"/><circle cx="100" cy="6" r="8" fill="#3fb8a6"/><circle cx="158" cy="22" r="7" fill="#ff5f9e"/><circle cx="100" cy="58" r="7" fill="#e2453c"/></g>' },
  halloween: { instead: '<path d="M12 82c22-24 154-24 176 0 4 12-46 7-88 7s-92 5-88-7z" fill="#6b3a8c"/><path d="M48 76C62 50 76 14 122-14c-8 18 10 40 30 90-26-10-78-10-104 0z" fill="#8a4fb0"/><path d="M51 68c28-9 70-9 98 0l4 11c-30-9-76-9-106 0z" fill="#ff7a1a"/><path d="M92 62h16v14H92z" fill="none" stroke="#ffd23e" stroke-width="4"/>' },
  summer: { instead: '<path d="M14 84c14-22 158-22 172 0 4 12-40 5-86 5s-90 7-86-5z" fill="#e8c27a"/><path d="M56 76c0-36 14-54 44-54s44 18 44 54c-28-8-60-8-88 0z" fill="#f2d492"/><path d="M56 64c28-9 60-9 88 0v11c-28-8-60-8-88 0z" fill="#e2453c"/>' },
  midsummer: { instead: `<path d="M48 82c26-18 78-18 104 0" fill="none" stroke="#4f9a45" stroke-width="13" stroke-linecap="round"/><path d="M54 74C58 44 76 34 100 34s42 10 46 40c-28-12-64-12-92 0z" fill="#c8552b"/>${[[52, 80, "#fff"], [76, 70, "#ff9ab5"], [100, 67, "#ffd84a"], [124, 70, "#ff9ab5"], [148, 80, "#fff"]].map(([x, y, c]) => `<g transform="translate(${x} ${y}) scale(1.7)">${flower(c)}</g>`).join("")}` },
  autumn: { over: `<g transform="translate(136 62) rotate(35) scale(1.7)">${leaf("#c23b2a")}</g>` }, spring: { over: `<g transform="translate(136 66) scale(1.9)">${flower("#ffb7d2")}</g>` },
};
// Samme regler i baren og på gæstesiden
export const SEASON_CSS = `.decor{position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:0}.decor i{position:absolute;top:-40px;opacity:.55;animation:fall linear infinite}.decor svg{display:block;animation:sway 4s ease-in-out infinite alternate}.garland{position:absolute;inset:0 0 auto;height:44px;pointer-events:none;background-repeat:repeat-x;background-position:50% 0;z-index:0}
@keyframes fall{to{transform:translateY(calc(100vh + 80px))}}@keyframes sway{from{transform:translateX(-14px) rotate(-25deg)}to{transform:translateX(14px) rotate(35deg)}}@media(prefers-reduced-motion:reduce){.decor{display:none}}`;
