// Al beregning uden skærm: gæt en flaske, find drinks, træk fra lageret, smag på en blanding og forstå et ønske.
// Filen har ingen afhængigheder, så den kan testes direkte med Node. bar.py regner på samme måde.
export const norm = (s) => String(s || "").toLowerCase().normalize("NFC").replace(/[’´`]/g, "'").replace(/\s+/g, " ").trim();
const LETTER = /[\p{L}\p{N}]/u;
const NOT_REQUIRED = ["gar", "opt"];
export const required = (ing) => !NOT_REQUIRED.includes(ing[2]) && ing[0] !== "water";

// Længste ord fra kataloget, der står som et helt ord (eller starten af et) i navnet. Spiritus vinder over frugt og juice.
export function guess(cat, name) {
  const text = norm(name);
  let best = null, size = 0;
  // "win" slår alt, "maybe" er mærker, der laver flere slags, og "*sirup" må stå sidst i et ord. Som i bar.py
  for (const [key, kind] of Object.entries(cat.kinds)) for (const [full, more] of [...kind.syn.map((w) => [w, ["spirit", "liqueur", "wine"].includes(kind.g) ? 100 : kind.g === "fresh" ? 0 : 50]), ...(kind.win || []).map((w) => [w, 200]), ...(kind.maybe || []).map((w) => [w, 25])]) {
    const word = full.replace(/^\*/, ""), weight = word.length + more; if (weight <= size) continue;
    for (let at = text.indexOf(word); at >= 0; at = text.indexOf(word, at + 1)) {
      const before = at ? text[at - 1] : " ", after = text[at + word.length] || " ";
      if ((word === full && LETTER.test(before)) || (word.length < 5 && LETTER.test(after))) continue;
      best = key; size = weight; break;
    }
  }
  return best;
}

// "1.299,95" er tusind på dansk, "0.7" er et komma. Punktum efterfulgt af præcis tre cifre er tusinder.
export const num = (s) => { const x = String(s ?? "").trim().replace(/\s/g, ""), n = parseFloat((/^\d{1,3}(\.\d{3})+(,\d+)?$/.test(x) ? x.replace(/\./g, "") : x).replace(",", ".")); return Number.isFinite(n) ? n : null; };
const PARTS = { "½": 0.5, "¼": 0.25, "¾": 0.75 };
// "3 x Aperol 70 cl, ½ tilbage, 129 kr" bliver til en flaske på hylden
export function parseLine(cat, line) {
  let text = line.replace(/^[\s•*-]+/, "").trim(), count = 1, open = 1, size = null, price = null, abv = null;
  if (!text) return null;
  const take = (re, fn) => { text = text.replace(re, (...m) => { fn(m); return " "; }); };
  take(/^(\d{1,2})\s*(?:x|×|stk\.?|flasker?|bottles?|dåser?|cans?)\s+/i, (m) => { count = +m[1]; });
  take(/\s(?:x|×)\s*(\d{1,2})$/i, (m) => { count = +m[1]; });
  take(/[,;]?\s*(½|¼|¾|1\/2|1\/4|3\/4|\d{1,3}\s*%)\s*(?:tilbage|left|fuld|full)/i, (m) => {
    open = PARTS[m[1]] ?? ({ "1/2": 0.5, "1/4": 0.25, "3/4": 0.75 })[m[1]] ?? Math.min(100, parseInt(m[1], 10)) / 100;
  });
  take(/[,;]?\s*(?<![\d.,])((?:\d{1,3}(?:\.\d{3})+|\d{1,6})(?:,\d{1,2}|\.\d{1,2}(?!\d))?)\s*(?:,-\s*)?(?:kr\.?|dkk|,-)(?![\p{L}])/iu, (m) => { price = num(m[1]); });
  take(/[,;]?\s*(\d{1,2}(?:[.,]\d)?)\s*%/, (m) => { abv = num(m[1]); });
  take(/[,;]?\s*(\d{1,4}(?:[.,]\d{1,2})?)\s*(cl|ml|l|liter|litre)(?![\p{L}])/iu, (m) => {
    const u = m[2].toLowerCase(); size = num(m[1]) * (u === "ml" ? 0.1 : u === "cl" ? 1 : 100);
  });
  let name = text.replace(/\s+/g, " ").replace(/^[\s,;.]+|[\s,;.]+$/g, "");
  name = name.charAt(0).toUpperCase() + name.slice(1);
  if (!/\p{L}/u.test(name)) return null;
  const kind = guess(cat, name) || "other", k = cat.kinds[kind];
  if (k.u !== "cl") size = 1;
  size = Math.min(1000, Math.max(1, size || k.size));
  count = Math.max(1, Math.min(99, count));
  const item = { name, kind, size, left: round(k.u === "-" ? 1 : (count - 1 + open) * size) };
  if (price != null) item.price = price;
  if (abv != null && abv <= 96 && k.abv) item.abv = abv; // mere findes ikke, så det er en tastefejl
  return item;
}

export const round = (n) => Math.round(n * 100) / 100;
export const bottles = (cat, it) => cat.kinds[it.kind]?.u === "cl" ? Math.ceil(round(it.left / it.size)) : it.left > 0 ? 1 : 0;
// Hvor fuld den åbne flaske er, fra 0 til 1
export const level = (it) => { if (it.left <= 0) return 0; const f = round(it.left / it.size) % 1; return f < 0.005 ? 1 : f; };
// En liste lægges oven i det, der står på hylden, i stedet for at blive til dubletter
export function merge(items, list) {
  const out = [], same = (a, b) => a.kind === b.kind && a.size === b.size && norm(a.name) === norm(b.name);
  for (const x of list) {
    const at = out.findIndex((o) => same(o, x)), old = at >= 0 ? out[at] : items.find((o) => same(o, x) && !o.id.startsWith("mm-"));
    if (!old) { out.push({ ...x }); continue; }
    const row = { ...old, ...x, left: round(old.left + x.left) }; if (old.id) row.id = old.id;
    if (x.price != null && !x.est) delete row.est; else if (old.price != null && !old.est) { row.price = old.price; delete row.est; } // egen pris vinder over et skøn
    if (at >= 0) out[at] = row; else out.push(row);
  }
  return out;
}
export const isLow = (cat, it, limit = 25) => cat.kinds[it.kind]?.u === "cl" ? it.left <= (it.size * limit) / 100 : it.left <= 0;

// Fordel én ingrediens på det, der står på hylden. Åbne flasker bruges først.
function take(cat, pool, kind, need) {
  if (cat.kinds[kind].u === "-") { const it = pool.find((i) => i.kind === kind && i.left > 0); return it ? [{ id: it.id, amt: 0 }] : null; }
  const mine = pool.filter((i) => i.kind === kind && i.left > 0.001).sort((a, b) => a.left / a.size - b.left / b.size || (a.price || 0) - (b.price || 0) || (a.id < b.id ? -1 : 1));
  if (round(mine.reduce((s, i) => s + i.left, 0)) + 0.001 < need) return null;
  const used = [];
  for (const it of mine) { const amt = round(Math.min(need, it.left)); if (amt <= 0) break; it.left = round(it.left - amt); need = round(need - amt); used.push({ id: it.id, amt }); if (need <= 0.001) break; }
  return used;
}
const ways = (cat, kind) => {
  const k = cat.kinds[kind], out = [[kind, 1]];
  if (k.from) out.push([k.from[0], k.from[1] ? 1 / k.from[1] : 0]);
  for (const a of k.alt || []) { out.push([a, 1]); const f = cat.kinds[a].from; if (f) out.push([f[0], f[1] ? 1 / f[1] : 0]); }
  return out;
};
// Kan drinken laves? Giver også, hvad der mangler, hvad der erstattes, og hvad der skal trækkes fra.
export function plan(cat, items, recipe, servings = 1, prefer = {}) {
  const pool = items.filter((i) => i.left > 0 && !i.keep && cat.kinds[i.kind]).map((i) => ({ ...i }));
  const missing = [], swaps = [], used = [], lines = [];
  for (const ing of recipe.ing) {
    const [kind, amount] = ing;
    if (kind === "water") { lines.push({ ing }); continue; }
    let got = null, via = kind;
    const wish = prefer[kind] && pool.find((i) => i.id === prefer[kind]);
    if (wish && cat.kinds[wish.kind].u === "cl" && wish.left + 0.001 >= amount * servings) {
      const amt = round(amount * servings); wish.left = round(wish.left - amt); got = [{ id: wish.id, amt }]; via = wish.kind;
    }
    for (const [other, factor] of got ? [] : ways(cat, kind)) {
      got = take(cat, pool, other, round(amount * servings * factor));
      if (got) { via = other; break; }
    }
    if (got) {
      used.push(...got.filter((u) => u.amt > 0));
      if (via !== kind && cat.kinds[kind].alt?.some((a) => a === via || cat.kinds[a].from?.[0] === via)) swaps.push([kind, via]);
    } else if (required(ing)) missing.push(kind);
    lines.push({ ing, via: got ? via : null, items: got ? got.map((g) => g.id) : [] });
  }
  return { ok: !missing.length, missing: [...new Set(missing)], swaps, used, lines };
}

// Danske genstande: 12 g ren alkohol
export function units(cat, recipe, lines = null, items = []) {
  let g = 0;
  recipe.ing.forEach((ing, i) => {
    const line = lines?.[i], kind = line?.via || ing[0];
    if (ing[0] === "water" || ing[2] === "gar") return;
    const own = line?.items?.length ? items.find((x) => x.id === line.items[0])?.abv : null;
    g += ing[1] * 10 * ((own ?? cat.kinds[kind]?.abv ?? 0) / 100) * 0.789 * (cat.kinds[ing[0]].u === "cl" ? 1 : 0);
  });
  return Math.round((g / 12) * 10) / 10;
}

// Hvilken ene ting giver flest nye drinks?
export function buyNext(cat, items, recipes, max = 3) {
  const gain = {};
  for (const r of recipes) { const p = plan(cat, items, r); if (p.missing.length === 1) (gain[p.missing[0]] ||= []).push(r.id); }
  return Object.entries(gain).map(([kind, ids]) => ({ kind, ids })).sort((a, b) => b.ids.length - a.ids.length || (a.kind < b.kind ? -1 : 1)).slice(0, max);
}

// ---- Drik først ----
const DAY = 864e5, dayNumber = (s) => Date.parse(`${s}T00:00:00Z`) / DAY;
export const today = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
// Åbne flasker, den mest presserende først. late: 1 er dagen, hvor smagen typisk begynder at falde. bar.py svarer det samme.
export function drinkFirst(cat, items, recipes, now, max = 4) {
  return items.filter((i) => i.opened && i.left > 0 && !i.keep).map((item) => { const days = Math.max(0, dayNumber(now) - dayNumber(item.opened)); return { item, days, late: days / (cat.kinds[item.kind].life || 365) }; })
    .sort((a, b) => b.late - a.late || (a.item.id < b.item.id ? -1 : 1)).slice(0, max)
    .map((x) => ({ ...x, drinks: recipes.filter((r) => { const p = plan(cat, items, r); return p.ok && p.used.some((u) => u.id === x.item.id); }).slice(0, 3) }));
}
// ---- Festen ----
const ICE_KG = 0.2; // pr. drink, til glasset og shakeren
// Fordel drinks på gæsterne, brug det, der er, og læg resten på en indkøbsliste
export function party(cat, items, recipes, guests, per) {
  const total = guests * per, n = recipes.length, servings = recipes.map((r, i) => ({ r, n: Math.floor(total / n) + (i < total % n ? 1 : 0) })).filter((x) => x.n);
  const pool = items.filter((i) => i.left > 0 && !i.keep && cat.kinds[i.kind]).map((i) => ({ ...i })), need = {}, buy = {};
  for (const { r, n: many } of servings) for (const ing of r.ing) if (ing[0] !== "water" && ing[2] !== "opt") need[ing[0]] = (need[ing[0]] || 0) + ing[1] * many;
  for (const [kind, amount] of Object.entries(need)) {
    if (kind === "ice") continue;
    if (cat.kinds[kind].u === "-") { if (!pool.some((i) => i.kind === kind)) buy[kind] = 1; continue; }
    let rest = amount;
    for (const [other, factor] of ways(cat, kind)) for (const it of pool.filter((i) => i.kind === other)) {
      if (rest <= 0.001) break;
      if (!factor) { rest = 0; break; } // sukker kan altid blive til sirup
      const use = Math.min(it.left, rest * factor); it.left -= use; rest -= use / factor;
    }
    if (rest <= 0.001) continue;
    const from = cat.kinds[kind].from; // hel frugt frem for færdig limesaft
    if (from?.[1] && kind !== "orange_juice") buy[from[0]] = (buy[from[0]] || 0) + rest / from[1]; else buy[kind] = (buy[kind] || 0) + rest;
  }
  const list = Object.entries(buy).map(([kind, amount]) => ({ kind, n: cat.kinds[kind].u === "cl" ? Math.ceil(round(amount / cat.kinds[kind].size)) : cat.kinds[kind].u === "stk" ? Math.ceil(round(amount)) : 1 }));
  const cold = servings.filter((x) => x.r.how !== "hot").reduce((a, x) => a + x.n, 0);
  return { total: servings.reduce((a, x) => a + x.n, 0), servings, buy: list, ice: Math.ceil(cold * ICE_KG), units: total ? servings.reduce((a, x) => a + units(cat, x.r) * x.n, 0) / guests : 0 };
}

// ---- Bland selv ----
const cl = (cat, kind, amt) => (cat.kinds[kind].u === "stk" ? amt * (cat.kinds[kind].cl || 0) : cat.kinds[kind].u === "-" ? 0 : amt);
const FAMILY = { lime: "lime_juice", lemon: "lemon_juice", orange: "orange_juice" };
function profile(cat, list) {
  const v = {}; let sum = 0;
  for (const [kind, amt] of list) { const c = cl(cat, kind, amt); if (c > 0) { const k = FAMILY[kind] || kind; v[k] = (v[k] || 0) + c; sum += c; } }
  for (const k in v) v[k] /= sum;
  return v;
}
export function closest(cat, recipes, mix) {
  const mine = profile(cat, mix);
  let best = null;
  if (!Object.keys(mine).length) return null;
  for (const r of recipes) {
    // Sukker i teske svarer til sirup på skærmen
    const list = r.ing.filter((i) => i[0] !== "water" && i[2] !== "gar" && i[2] !== "opt").map((i) => (i[0] === "sugar" || i[0] === "honey" ? ["sugar_syrup", i[1] * 0.6] : i[0] === "coffee" ? ["coffee", 0] : [i[0], i[1]]));
    const his = profile(cat, list);
    let d = 0;
    for (const k of new Set([...Object.keys(mine), ...Object.keys(his)])) d += Math.abs((mine[k] || 0) - (his[k] || 0)) / 2;
    const loose = r.ing.filter((i) => required(i) && cat.kinds[i[0]].u === "-" && !["sugar", "honey"].includes(i[0]) && !mix.some((m) => m[0] === i[0])).map((i) => i[0]);
    d += loose.length * 0.02;
    for (const k in his) if (!mine[k] && his[k] > 0.04) d += 0.1; // en ren gin er ikke en Dry Martini
    if (!best || d < best.d - 1e-9) best = { id: r.id, d, loose };
  }
  return best;
}
// mix: [[kind, mængde]], how: {shake: sekunder, stir: bool, fizz: der var brus i shakeren}. Svaret er nøgler, som skærmen oversætter.
export function taste(cat, recipes, mix, how = {}) {
  const real = mix.filter((m) => m[1] > 0 && cat.kinds[m[0]]);
  let total = 0, alc = 0; const s = [0, 0, 0, 0], strong = new Set(), v = { sweet: 0, sour: 0, bitter: 0, cream: 0 };
  for (const [kind, amt] of real) {
    const k = cat.kinds[kind], c = cl(cat, kind, amt); total += c; alc += (c * (k.abv || 0)) / 100;
    (k.t || []).forEach((x, i) => { s[i] += x * c; }); if ((k.abv || 0) > 10) strong.add(kind);
    if (kind === "sugar" || kind === "honey") s[0] += 6 * amt;
    if (kind === "bitters") s[2] += 3 * amt;
  }
  const out = (mood, stars, say, more = {}) => ({ mood, stars, say, total: round(total), units: Math.round(((alc * 10 * 0.789) / 12) * 10) / 10, match: null, ...v, abv: total ? alc / (total * 1.2) : 0, ...more });
  if (total < 2) return out("puzzled", 0, "empty");
  [v.sweet, v.sour, v.bitter, v.cream] = s.map((x) => round(x / total));
  const abv = alc / (total * 1.2), fizz = real.some(([k]) => cat.kinds[k].fizz);
  if (fizz && how.fizz) return out("splash", 1, "fizz");
  const near = closest(cat, recipes, real), hit = near && near.d <= 0.16 ? recipes.find((r) => r.id === near.id) : null;
  if (hit) {
    let stars = near.d <= 0.09 ? 5 : 4, say = stars === 5 ? "perfect" : "close";
    if (hit.how === "shake" && !(how.shake >= 3)) { stars -= 1; say = "shake_it"; }
    else if (hit.how !== "shake" && hit.how !== "stir" && how.shake > 0) { stars -= 1; say = "dont_shake"; }
    else if (hit.how === "stir" && how.shake > 0) { stars -= 1; say = "stir_it"; }
    else if (near.loose.length) { stars = Math.min(stars, 4); say = "forgot"; }
    return out(stars >= 5 ? "love" : "happy", stars, say, { match: hit.id, loose: near.loose });
  }
  const hint = near && near.d < 0.4 ? { near: near.id } : {};
  if (v.cream > 0.8 && v.sour > 0.6) return out("sick", 1, "curdled", hint);
  if (real.some(([k]) => k === "tomato_juice") && v.cream > 0.5) return out("sick", 1, "tomato", hint);
  if (abv > 0.3) return out("fire", 2, "fire", hint);
  if (strong.size > 5) return out("dizzy", 2, "messy", hint);
  const sweet = v.sweet - v.sour * 0.9 - v.bitter * 0.5, sour = v.sour - v.sweet, bitter = v.bitter - v.sweet;
  if (sour > 0.9) return out("sour", 2, "sour", hint);
  if (sweet > 2.2) return out("sweet", 2, "sweet", hint);
  if (bitter > 1.2) return out("sour", 2, "bitter", hint);
  if (abv < 0.05 && v.sweet + v.sour + v.bitter < 0.7) return out("bored", 2, "bland", hint);
  const even = Math.abs(v.sweet - v.sour) < 0.6 && v.sour > 0.3;
  return out("happy", even ? 4 : 3, even ? "balanced" : "fine", hint);
}
export const PIECES = { mint: "leaf", basil: "leaf", ginger: "slice", sugar: "tsp", honey: "tsp", bitters: "dash", cinnamon: "stk", cherry: "stk", olive: "stk", salt: "pinch", coffee: "cl", hot_sauce: "dash" };
// Lav en egen opskrift ud af det, der er blandet på skærmen
export const mixRecipe = (cat, mix, how, id, name) => {
  const fizz = (k) => cat.kinds[k].fizz, unit = PIECES;
  const list = mix.filter((m) => m[1] > 0 && m[0] !== "ice").sort((a, b) => !!fizz(a[0]) - !!fizz(b[0]));
  const total = list.reduce((s, m) => s + cl(cat, m[0], m[1]), 0);
  return { id, name, own: true, glass: total > 13 ? "high" : how.shake ? "martini" : "low", how: how.shake ? "shake" : how.stir ? "stir" : "build", col: blend(cat, mix), tags: [...(list.some(([k]) => cat.kinds[k].abv) ? [] : ["zero"]), ...(list.some(([k]) => fizz(k)) ? ["bubbly"] : [])],
    ing: list.map(([k, a]) => cat.kinds[k].u === "-" ? [k, k === "coffee" ? a * 4 : a, "", unit[k] || "stk"] : fizz(k) ? [k, round(a), "top"] : [k, round(a)]) };
};
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
export function blend(cat, mix) {
  let w = 0; const c = [0, 0, 0];
  for (const [kind, amt] of mix) { const v = cl(cat, kind, amt), k = cat.kinds[kind]; if (v <= 0) continue; const clear = { gin: "#eef3ee", vodka: "#eef3f5", white_rum: "#eef1ee", soda: "#e9f4f8", tonic: "#eef3ea", dry_vermouth: "#eeeecb", sparkling: "#f3e9b4", cachaca: "#eef0dc", jagermeister: "#4a2a18", irish_whiskey: "#cf8a35", white_wine: "#efe7a8" }[kind] || k.col; rgb(clear).forEach((x, i) => { c[i] += x * v; }); w += v; }
  return w ? `#${c.map((x) => Math.round(x / w).toString(16).padStart(2, "0")).join("")}` : "#eef3f5";
}

// ---- Egne opskrifter ----
export const GLASSES = ["low", "high", "martini", "margarita", "wine", "flute", "shot", "mug"], METHODS = ["shake", "stir", "build", "hot", "layer"], ROLES = ["", "mud", "top", "hot", "float", "sink", "gar", "opt"], UNITS = ["leaf", "slice", "tsp", "dash", "stk", "pinch", "sprig", "cl", "rim"], MAX_ING = 30;
export const MARKS = ["classic", "fresh", "sour", "sweet", "bitter", "strong", "bubbly", "tropical", "coffee", "dessert", "hot", "shot", "party", "light"], QUIET = ["creamy", "long", "winter"]; // de sidste vises ikke, men hjælper med at finde drinken
// Gør en opskrift ren, uanset om den er skrevet på skærmen eller kommer fra andre. Giver null, når den ikke kan bruges.
export function cleanRecipe(cat, r) {
  if (!r || typeof r !== "object" || !Array.isArray(r.ing) || r.ing.length > MAX_ING) return null;
  const ing = [];
  for (const [kind, amount, role = "", unit = ""] of r.ing) {
    const k = Object.hasOwn(cat.kinds, kind) ? cat.kinds[kind] : null, n = round(Number(amount)); if ((!k && kind !== "water") || !(n >= 0.01 && n <= 200) || !ROLES.includes(role)) return null;
    const u = k?.u === "-" ? (UNITS.includes(unit) ? unit : PIECES[kind] || "stk") : ""; ing.push(u ? [kind, n, u === "rim" ? "gar" : role, u] : role ? [kind, n, role] : [kind, n]);
  }
  const name = String(r.name ?? "").replace(/\s+/g, " ").trim().slice(0, 60); if (!name || !ing.some((i) => !["water", "ice"].includes(i[0]))) return null;
  const strong = ing.some((i) => cat.kinds[i[0]]?.abv), tags = [...new Set(r.tags || [])].filter((g) => MARKS.includes(g) || QUIET.includes(g)).slice(0, 10);
  return { ...(r.id ? { id: r.id } : {}), name, own: true, glass: GLASSES.includes(r.glass) ? r.glass : "low", how: METHODS.includes(r.how) ? r.how : "build", col: /^#[0-9a-f]{6}$/i.test(r.col) ? r.col : blend(cat, ing), tags: strong ? tags : [...tags, "zero"], ing };
}
// Del en opskrift som én kort linje, der kan sendes i en besked eller stå i en QR-kode
const SHARE = "BarMate:";
export const writeRecipe = (r) => `${SHARE}${r.name.replace(/[%|]/g, (c) => encodeURIComponent(c))}|${r.glass}|${r.how}|${r.col.slice(1)}|${r.tags.filter((g) => g !== "zero").join(",")}|${r.ing.map((i) => i.join("=").replace(/=+$/, "")).join(",")}`;
export function readRecipe(cat, text) {
  const line = String(text ?? "").split("\n").map((l) => l.trim()).filter((l) => l.startsWith(SHARE)).at(-1); if (!line) return null;
  const [name, glass, how, col, tags, ing] = line.slice(SHARE.length).split("|"); if (!ing) return null;
  try { return cleanRecipe(cat, { name: decodeURIComponent(name.replace(/%(?!25|7C)/gi, "%25")), glass, how, col: `#${col}`, tags: tags.split(","), ing: ing.split(",").map((x) => x.split("=")) }); } catch { return null; }
}

// ---- Ønsker ----
const TAGS = {
  fresh: "frisk friskt friske forfriskende sommer sommerlig sommerligt let lette fresh refreshing summer crisp", sweet: "sød sødt søde sweet", sour: "sur surt syrlig syrligt citrus sour tart", bitter: "bitter bittert bitre",
  strong: "stærk stærkt stærke kraftig kraftigt strong stiff", creamy: "cremet cremede flødeagtig creamy", coffee: "kaffe espresso coffee", hot: "varm varmt varme hot warm", winter: "vinter jul winter christmas", tropical: "tropisk tropiske tiki eksotisk tropical exotic",
  bubbly: "bobler boblende brus bubbles bubbly fizzy sparkling", long: "lang høj tall long", shot: "shot shots", dessert: "dessert desserten", classic: "klassiker klassisk klassiske classic", party: "fest festlig party", light: "svag svagt mild mildt light weak low",
};
const WORDS = {};
for (const [tag, list] of Object.entries(TAGS)) for (const w of list.split(" ")) WORDS[w] = tag;
const BASES = { rom: ["white_rum", "dark_rum", "overproof_rum"], rum: ["white_rum", "dark_rum", "overproof_rum"], whisky: ["bourbon", "scotch", "irish_whiskey"], whiskey: ["bourbon", "scotch", "irish_whiskey"], limoncello: ["limoncello"], vermouth: ["dry_vermouth", "sweet_vermouth"], vin: ["red_wine", "white_wine", "sparkling"], wine: ["red_wine", "white_wine", "sparkling"], juice: ["orange_juice", "pineapple_juice", "cranberry_juice", "apple_juice", "grapefruit_juice"], lime: ["lime_juice", "lime"], citron: ["lemon_juice", "lemon"], lemon: ["lemon_juice", "lemon"], appelsin: ["orange_juice", "orange"], orange: ["orange_juice", "orange"], ananas: ["pineapple_juice"], pineapple: ["pineapple_juice"], kokos: ["coconut_cream"], coconut: ["coconut_cream"], ingefær: ["ginger_beer", "ginger"], ginger: ["ginger_beer", "ginger"], æble: ["apple_juice"], apple: ["apple_juice"], fløde: ["cream", "cream_liqueur"], æg: ["egg"], likør: [] };
const NO = ["ikke", "uden", "ingen", "not", "no", "without"], SKIP = ["for", "too", "så", "alt", "meget", "very", "noget", "any", "en", "et", "a"];
export function understand(cat, text) {
  const want = { tags: [], not: [], kinds: [], avoid: [], zero: false, name: norm(text) };
  let t = ` ${norm(text).replace(/[.,;:!?()"]/g, " , ")} `;
  t = t.replace(/ (uden|ingen|ikke|without|no) (alkohol|alcohol|spiritus|sprut|booze) | (alkoholfri|alkoholfrit|alcohol-free|non-alcoholic|virgin|mocktail|mocktails) /g, () => { want.zero = true; return " , "; });
  let no = 0;
  for (const w of t.trim().split(/\s+/)) {
    if (w === "," || w === "og" || w === "and" || w === "men" || w === "but" || w === "med" || w === "with") { if (!["og", "and"].includes(w)) no = 0; continue; }
    if (NO.includes(w)) { no = 1; continue; }
    if (SKIP.includes(w)) continue;
    if (WORDS[w]) (no ? want.not : want.tags).push(WORDS[w]);
    const exact = Object.entries(cat.kinds).filter(([, k]) => k.syn.includes(w)).map(([key]) => key);
    const kinds = BASES[w] || (exact.length ? exact : w.length > 4 ? [guess(cat, w)].filter(Boolean) : []);
    if (kinds.length && !(WORDS[w] === "coffee")) (no ? want.avoid : want.kinds).push(kinds);
    if (WORDS[w] === "coffee" && no) want.avoid.push(["coffee", "coffee_liqueur"]);
  }
  return want;
}
export function fit(cat, r, want) {
  const kinds = r.ing.map((i) => i[0]), alcohol = r.ing.some((i) => cat.kinds[i[0]]?.abv);
  if (want.zero && alcohol) return -100;
  if (want.avoid.some((g) => g.some((k) => kinds.includes(k)))) return -100;
  let s = want.zero ? 4 : 0;
  const names = [norm(r.name), norm(r.en)].filter(Boolean);
  if (want.name && names.some((n) => n === want.name || (n.length > 4 && want.name.includes(n)))) s += 30;
  for (const g of want.kinds) s += g.some((k) => kinds.includes(k)) ? 6 : -4;
  for (const t of want.tags) s += r.tags.includes(t) ? 3 : t === "light" && !alcohol ? 1 : -1;
  for (const t of want.not) s += r.tags.includes(t) ? -8 : 1;
  return s;
}
export function suggest(cat, items, recipes, texts, max = 3, canOnly = true) {
  const wants = texts.map((t) => understand(cat, t));
  return recipes.map((r) => { const f = wants.map((w) => fit(cat, r, w)); return { r, s: Math.min(...f) * 2 + f.reduce((a, b) => a + b, 0), bad: Math.min(...f) <= -8, p: plan(cat, items, r) }; })
    .filter((x) => !x.bad && (!canOnly || x.p.ok)).sort((a, b) => (b.p.ok - a.p.ok) * 4 + b.s - a.s || a.p.missing.length - b.p.missing.length || (a.r.id < b.r.id ? -1 : 1)).slice(0, max);
}
// En gæsts smag: det, der er skrevet, og det, stjernerne siger. Drinks med en eller to stjerner foreslås aldrig igen.
export function tasteOf(recipes, person) {
  const good = {}; for (const r of recipes) if (person.had?.[r.id]?.stars >= 4) for (const g of r.tags) good[g] = (good[g] || 0) + 1;
  return Object.entries(good).filter(([g]) => !["zero", "shot", "party"].includes(g)).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)).slice(0, 3).map((x) => x[0]);
}
export function forPerson(cat, items, recipes, person, max = 3) {
  const want = understand(cat, person.likes || ""), tags = tasteOf(recipes, person), had = person.had || {}; if (!person.likes && !Object.keys(had).length) return [];
  return recipes.map((r) => { const f = fit(cat, r, want), h = had[r.id], stars = h?.stars || 0; return { r, bad: f <= -8 || (stars > 0 && stars < 3), s: f + tags.filter((g) => r.tags.includes(g)).length * 1.5 + (stars > 3 ? (stars - 3) * 2 : 0) - (h && !stars ? 0.5 : 0) }; })
    .filter((x) => !x.bad && x.s > 0).sort((a, b) => b.s - a.s || (a.r.id < b.r.id ? -1 : 1)).filter((x) => plan(cat, items, x.r).ok).slice(0, max).map((x) => x.r);
}
// Bestillinger på samme drink laves sammen. De ældste først.
export function tickets(wishes) {
  const out = []; for (const w of wishes) { if (!w.order) continue; const same = w.recipe && out.find((t) => t.recipe === w.recipe); if (same) same.rows.push(w); else out.push({ recipe: w.recipe || "", rows: [w] }); }
  return out;
}
// "24-05 Anna", "24/5 Anna" og "24. maj" bliver til mærkedage
export function parseDays(text) {
  const months = "jan feb mar apr maj jun jul aug sep okt nov dec".split(" "), days = [], bad = [];
  for (const line of String(text).split("\n").map((l) => l.trim()).filter(Boolean)) {
    const m = line.match(/^(\d{1,2})\s*(?:[-/.]\s*(\d{1,2})|\.?\s*([a-zæøå]{3,}))\.?(?:[-/. ]\d{4})?(?:\s+(.*))?$/i), d = m && +m[1], mo = m && (m[2] ? +m[2] : months.indexOf(m[3].slice(0, 3).toLowerCase().replace("may", "maj").replace("oct", "okt")) + 1);
    if (!m || mo < 1 || mo > 12 || d < 1 || d > new Date(2024, mo, 0).getDate()) bad.push(line); else days.push({ day: `${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`, name: (m[4] || "").trim().slice(0, 30) });
  }
  return { days, bad };
}
// "=ost" er kun hele ordet, "*bøf" også sidst i et ord, ellers skal ordet starte sådan
export function says(text, word) {
  const mode = "=*".includes(word[0]) ? word[0] : "", plain = mode ? word.slice(1) : word;
  for (let at = text.indexOf(plain); at >= 0; at = text.indexOf(plain, at + 1)) {
    const start = !at || !LETTER.test(text[at - 1]), end = at + plain.length, whole = end === text.length || !LETTER.test(text[end]);
    if (mode === "*" || (start && (!mode || whole))) return true;
  }
  return false;
}
// Hvad passer til maden? Kun det, der står på hylden og må bruges. bar.py svarer det samme.
export function pairFood(cat, items, recipes, dish, max = 2) {
  const d = norm(dish), rule = d && cat.food.find((f) => f.words.some((w) => says(d, w)));
  if (!rule) return null;
  const free = items.filter((i) => i.left > 0 && !i.keep && !i.id.startsWith("mm-"));
  const bottle = rule.kinds.map((k) => free.filter((i) => i.kind === k).sort((a, b) => a.left / a.size - b.left / b.size || (a.id < b.id ? -1 : 1))[0]).find(Boolean) || null;
  const hits = (r) => rule.tags.filter((g) => r.tags.includes(g)).length;
  const drinks = recipes.map((r) => ({ r, n: hits(r) })).filter((x) => x.n >= 2 && !x.r.tags.includes("hot") && !x.r.tags.includes("shot") && !x.r.tags.includes("zero") && plan(cat, items, x.r).ok).sort((a, b) => b.n - a.n || (a.r.id < b.r.id ? -1 : 1)).slice(0, max).map((x) => x.r);
  return bottle || drinks.length ? { bottle, drinks } : null;
}
// Den anden vej: hvilken slags mad er drinken eller flasken god til?
export function goodWith(cat, { tags = [], kind = "" }) {
  if (kind) return { white_wine: "fish", sparkling: "snacks", red_wine: "beef", port: "cheese", fortified: "cheese", aquavit: "lunch", cream_liqueur: "dessert", coffee_liqueur: "dessert", amaretto: "dessert", limoncello: "dessert", aperol: "snacks", campari: "snacks", cognac: "dessert" }[kind] || null;
  for (const [tag, food] of [["dessert", "dessert"], ["hot", "winter"], ["bitter", "snacks"], ["tropical", "spicy"], ["strong", "beef"], ["creamy", "dessert"], ["sour", "fish"], ["fresh", "chicken"], ["sweet", "dessert"], ["bubbly", "snacks"]]) if (tags.includes(tag)) return food;
  return null;
}

// Vælg op til tre varer ud fra de manglende ingredienser. Tjek hver drink separat.
export function basketIdeas(cat, items, recipes) {
  const options = [];
  for (const r of recipes) {
    const { missing } = plan(cat, items, r);
    if (missing.length && missing.length <= 3 && missing.every((k) => cat.kinds[k])) options.push({ r, missing });
  }
  const scores = new Map();
  for (const { missing } of options) {
    for (const k of missing) scores.set(k, (scores.get(k) || 0) + 1 / missing.length);
  }
  // Begræns søgningen på telefoner med store opskriftssamlinger.
  const top = [...scores.keys()].sort((a, b) => scores.get(b) - scores.get(a)).slice(0, 12);
  let best = [], count = 0;
  function choose(start, kinds) {
    const n = options.filter(({ missing }) => missing.every((k) => kinds.includes(k))).length;
    if (n > count || (n === count && kinds.length < best.length)) { best = kinds; count = n; }
    if (kinds.length < 3) for (let i = start; i < top.length; i++) choose(i + 1, [...kinds, top[i]]);
  }
  choose(0, []);
  if (best.length < 2) return null;
  const stock = [...items, ...best.map((kind) => ({ kind, id: "idea-" + kind, left: cat.kinds[kind].size || 1 }))];
  const ids = options.filter(({ r }) => plan(cat, stock, r).ok).map(({ r }) => r.id);
  return ids.length >= 2 ? { kinds: best, ids } : null;
}
