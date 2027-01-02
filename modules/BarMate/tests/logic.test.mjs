import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import * as SEA from "../custom_components/barmate/frontend/season.js";
import * as L from "../custom_components/barmate/frontend/logic.js";
import { translator } from "../custom_components/barmate/frontend/text.js";
import { steps, amountText } from "../custom_components/barmate/frontend/steps.js";
import * as A from "../custom_components/barmate/frontend/art.js";
import * as B from "../custom_components/barmate/frontend/barcode.js";

const cat = JSON.parse(fs.readFileSync(new URL("../custom_components/barmate/frontend/catalog.json", import.meta.url)));
const cases = JSON.parse(fs.readFileSync(new URL("./cases.json", import.meta.url)));
const by = (id) => cat.recipes.find((r) => r.id === id);
const full = Object.entries(cat.kinds).map(([kind, k]) => ({ id: kind, name: k.en, kind, size: k.size, left: k.size * 3 }));

test("kataloget hænger sammen", () => {
  assert.equal(new Set(cat.recipes.map((r) => r.id)).size, cat.recipes.length);
  for (const k of Object.values(cat.kinds)) { assert.ok(k.da && k.en && k.syn.length); for (const a of [...(k.alt || []), ...(k.from ? [k.from[0]] : [])]) assert.ok(cat.kinds[a]); }
  for (const r of cat.recipes) for (const [kind, n] of r.ing) { assert.ok(kind === "water" || cat.kinds[kind], `${r.id}: ${kind}`); assert.ok(n > 0); }
  for (const r of cat.recipes) { const zero = !r.ing.some(([k]) => cat.kinds[k]?.abv); assert.equal(r.tags.includes("zero"), zero, r.id); }
});
test("samme indkøb til festen som i Python", () => {
  assert.ok(cases.party.filter((c) => c.buy.length).length > 30);
  for (const c of cases.party) { const p = L.party(cat, c.items, c.recipes.map(by), c.guests, c.per); assert.deepEqual([p.buy.map((x) => [x.kind, x.n]), p.ice], [c.buy, c.ice], c.recipes.join(" ")); }
});
test("samme gæt som i Python", () => { for (const [name, kind] of cases.guess) assert.equal(L.guess(cat, name), kind, name); });
test("samme regnestykke som i Python", () => {
  for (const c of cases.plan) { const p = L.plan(cat, c.items, by(c.recipe), c.servings); assert.deepEqual({ ok: p.ok, missing: p.missing, used: p.used }, { ok: c.ok, missing: c.missing, used: c.used }, `${c.recipe} x${c.servings}`); }
});
test("samme madforslag som i Python", () => {
  for (const c of cases.plan) { const f = L.pairFood(cat, c.items, cat.recipes, c.dish); assert.deepEqual(f && [f.bottle && f.bottle.id, f.drinks.map((r) => r.id)], c.food, c.dish); }
  assert.ok(cases.plan.filter((c) => c.food).length > 40);
});
test("en linje bliver til en flaske", () => {
  assert.deepEqual(L.parseLine(cat, "3 x Aperol 70 cl 129 kr"), { name: "Aperol", kind: "aperol", size: 70, left: 210, price: 129 });
  assert.deepEqual(L.parseLine(cat, "- absolut 40% 1 l, 25% tilbage"), { name: "Absolut", kind: "vodka", size: 100, left: 25, abv: 40 });
  assert.equal(L.parseLine(cat, "Absolut 99% 70 cl").abv, undefined); // højst 96, som i bar.py
  assert.equal(L.parseLine(cat, "2 stk lime").left, 2); assert.equal(L.parseLine(cat, "2 x Bols Blue 70 cl, ½ tilbage").left, 105);
  assert.equal(L.parseLine(cat, "7 Up 1.5 l").kind, "lemonade"); assert.equal(L.parseLine(cat, "  "), null); assert.equal(L.parseLine(cat, "12"), null);
});
test("alt på hylden: alle drinks kan laves", () => { for (const r of cat.recipes) assert.ok(L.plan(cat, full, r).ok, r.id); });
test("bartenderen kender alle opskrifter, når de er lavet rigtigt", () => {
  for (const r of cat.recipes) {
    const mix = r.ing.filter((i) => i[0] !== "water" && !["gar", "opt"].includes(i[2])).map((i) => (["sugar", "honey"].includes(i[0]) ? ["sugar_syrup", i[1] * 0.6] : [i[0], i[1]]));
    const x = L.taste(cat, cat.recipes, mix, { shake: r.how === "shake" ? 6 : 0, stir: r.how === "stir" });
    assert.equal(x.match, r.id); assert.equal(x.stars, 5, r.id);
  }
});
test("bartenderens reaktioner", () => {
  const mood = (mix, how) => L.taste(cat, cat.recipes, mix, how).say;
  assert.equal(mood([]), "empty"); assert.equal(mood([["gin", 5], ["tonic", 15]], { shake: 4, fizz: true }), "fizz"); assert.equal(mood([["cream", 4], ["lemon_juice", 4], ["vodka", 2]]), "curdled");
  assert.equal(mood([["gin", 10]]), "fire"); assert.equal(mood([["lime_juice", 6], ["vodka", 4]]), "sour"); assert.equal(mood([["sugar_syrup", 5], ["vodka", 5]]), "sweet"); assert.equal(mood([["whatever", 5]]), "empty");
});
test("ønsker på dansk og engelsk", () => {
  const top = (w) => L.suggest(cat, full, cat.recipes, [w]).map((x) => x.r);
  for (const w of ["uden alkohol", "alcohol-free please", "noget alkoholfrit med ananas"]) for (const r of top(w)) assert.ok(r.tags.includes("zero"), w);
  for (const r of top("noget friskt med gin, ikke for sødt")) { assert.ok(r.ing.some((i) => i[0] === "gin")); assert.ok(!r.tags.includes("sweet")); }
  for (const r of top("noget varmt uden kaffe")) { assert.ok(r.tags.includes("hot")); assert.ok(!r.ing.some((i) => i[0] === "coffee")); }
  assert.equal(top("Mojito")[0].id, "mojito"); assert.ok(L.suggest(cat, full, cat.recipes, ["uden alkohol"])[0].s > 0);
  assert.ok(L.suggest(cat, [], cat.recipes, ["gin"]).length === 0);
});
test("trin på begge sprog for alle drinks", () => {
  for (const lang of ["da", "en"]) { const t = translator(lang); for (const r of cat.recipes) for (const n of [1, 3]) {
    const list = steps(t, cat, r, L.plan(cat, full, r, n).lines, () => "", n); assert.ok(list.length >= 3, r.id); assert.ok(list.at(-1).last);
    for (const s of list) assert.doesNotMatch(s.text + s.note, /undefined|NaN|\{|\b[a-z]_[a-z]/, `${r.id}: ${s.text}`);
    for (const ing of r.ing) assert.doesNotMatch(amountText(t, cat, ing, n), /undefined|NaN|\{|u_/);
  } }
});
test("alt kan tegnes", () => {
  for (const k of Object.values(cat.kinds)) for (const left of [0, 1, k.size]) assert.doesNotMatch(A.thing(k, { size: k.size, left }), /undefined|NaN/);
  for (const r of cat.recipes) assert.doesNotMatch(A.drink(r), /undefined|NaN/);
  for (const m of ["idle", "love", "sick", "fire", "splash", "dizzy", "sour", "sweet", "bored", "puzzled", "shake"]) assert.doesNotMatch(A.keeper(m), /undefined|NaN/);
  for (const n of [1, 2, 7, 10]) assert.doesNotMatch(A.wheel(cat.recipes.slice(0, n), (r) => r.name), /undefined|NaN/);
});
test("skærmens tekst findes på begge sprog", () => {
  const src = ["barmate.js", "steps.js"].map((f) => fs.readFileSync(new URL(`../custom_components/barmate/frontend/${f}`, import.meta.url), "utf8")).join(""), t = translator("da");
  for (const [, key] of src.matchAll(/\bt\("([a-z0-9_]+)"/g)) assert.ok(t.has(key), key);
});
test("køb næste gang", () => { const less = full.filter((i) => i.kind !== "amaretto"); const buy = L.buyNext(cat, less, cat.recipes); assert.equal(buy[0].kind, "amaretto"); assert.ok(buy[0].ids.length >= 3); });

test("fejl fundet ved gennemlæsning, som ikke må komme igen", () => {
  // Spiritus vinder over frugt, der også står på etiketten
  for (const [name, kind] of [["Whitley Neill Rhubarb & Ginger Gin", "gin"], ["Orange Gin", "gin"], ["Vodka Citron", "vodka"], ["Ginger beer", "ginger_beer"], ["Kaffe patroner", "coffee"], ["Port", "port"]]) assert.equal(L.guess(cat, name), kind, name);
  // Danske tusinder og 129,-
  assert.equal(L.num("1.299,95"), 1299.95); assert.equal(L.num("1.299"), 1299); assert.equal(L.num("0.7"), 0.7); assert.equal(L.num("0,7"), 0.7); assert.equal(L.num("abc"), null); assert.equal(L.num(""), null);
  assert.equal(L.parseLine(cat, "Hennessy XO 70 cl 1.299 kr").price, 1299); assert.equal(L.parseLine(cat, "Aperol 70 cl 129,-").price, 129); assert.equal(L.parseLine(cat, "Aperol 129,95 kr").price, 129.95);
  assert.equal(L.parseLine(cat, "2 flasker Gordon's Gin 70 cl").left, 140); assert.equal(L.parseLine(cat, "Aperol 70 cl x 3").left, 210); assert.equal(L.parseLine(cat, "12 x Cola 33 cl").left, 396);
  // Dubletter lægges sammen, og en pris, man selv har skrevet, bliver stående
  const old = [{ id: "a", name: "Aperol", kind: "aperol", size: 70, left: 35, price: 99, keep: true }], line = L.parseLine(cat, "aperol 70 cl");
  assert.deepEqual(L.merge(old, [line, line]), [{ id: "a", name: "Aperol", kind: "aperol", size: 70, left: 175, price: 99, keep: true }]);
  assert.equal(L.merge(old, [{ ...line, price: 150, est: true }])[0].price, 99); assert.equal(L.merge([], [line, line]).length, 1);
  // Skiver i stedet for "0,2 appelsin"
  const t = translator("da"); assert.equal(amountText(t, cat, ["orange", 0.1, "gar"], 1), "en skive"); assert.equal(amountText(t, cat, ["orange", 0.2], 1), "2 skiver"); assert.equal(amountText(t, cat, ["orange", 0.1, "gar"], 3), "3 skiver"); assert.equal(amountText(t, cat, ["bitters", 1, "", "dash"], 1), "1 stænk");
  for (const lang of ["da", "en"]) for (const r of cat.recipes) for (const ing of r.ing) if (cat.kinds[ing[0]]?.u === "stk") assert.doesNotMatch(amountText(translator(lang), cat, ing, 3), /^0[.,]/, r.id);
  // En blanding uden alkohol tæller med under "Uden alkohol"
  assert.ok(L.mixRecipe(cat, [["orange_juice", 10], ["soda", 5]], {}, "x", "x").tags.includes("zero")); assert.ok(!L.mixRecipe(cat, [["gin", 5]], {}, "x", "x").tags.includes("zero"));
  // Retter, der før gav forkerte forslag
  const wine = Object.keys(cat.kinds).map((k) => ({ id: k, name: k, kind: k, size: cat.kinds[k].size, left: cat.kinds[k].size })), food = (d) => L.pairFood(cat, wine, cat.recipes, d)?.bottle?.kind;
  assert.equal(food("Ris med kylling"), "white_wine"); assert.equal(food("Fiskekager"), "white_wine"); assert.equal(food("Salamipizza"), "red_wine"); assert.equal(food("Pizza med salami"), "red_wine"); assert.equal(food("Hakkebøf"), "red_wine"); assert.equal(food("Æggekage"), "white_wine"); assert.equal(food("Frokosttallerken"), "aquavit"); assert.equal(food("Mac and cheese"), undefined);
  for (const d of ["Frikadeller med kartofler", "Kødboller i tomatsauce", "Karbonader", "Moussaka"]) assert.equal(food(d), "red_wine", d);
  for (const d of ["Fiskefrikadeller", "Boller i karry", "Wienerschnitzel", "Quiche", "Paella"]) assert.equal(food(d), "white_wine", d);
});

test("drik først: det, der taber smagen hurtigst, står øverst", () => {
  const row = (kind, opened, left = 40, more = {}) => ({ id: kind, name: kind, kind, size: 75, left, opened, ...more });
  const items = [row("gin", "2026-01-01"), row("red_wine", "2026-12-26"), row("orange_juice", "2026-12-27"), row("port", "2026-12-27", 40, { keep: true }), row("vodka", undefined), row("sparkling", "2026-12-20", 0)];
  const out = L.drinkFirst(cat, items, cat.recipes, "2026-12-28");
  assert.deepEqual(out.map((x) => [x.item.id, x.days]), [["gin", 361], ["red_wine", 2], ["orange_juice", 1]]);
  assert.ok(out[2].drinks.length && out[2].drinks.every((r) => r.ing.some((i) => i[0] === "orange_juice" || i[0] === "orange")));
  assert.equal(L.drinkFirst(cat, [row("gin", "2027-01-01")], [], "2026-12-28")[0].days, 0); // en dato i fremtiden
  assert.equal(L.today(new Date(2026, 0, 5, 0, 30)), "2026-01-05");
});

test("festen: drinks fordeles, hylden bruges først, og resten købes", () => {
  const find = (id) => cat.recipes.find((r) => r.id === id), gt = find("gin_tonic"), gin = gt.ing.find((i) => i[0] === "gin")[1], tonic = gt.ing.find((i) => i[0] === "tonic")[1];
  const bare = L.party(cat, [], [gt], 10, 2), n = (p, kind) => p.buy.find((x) => x.kind === kind)?.n;
  assert.equal(bare.total, 20); assert.equal(n(bare, "gin"), Math.ceil((gin * 20) / 70)); assert.equal(n(bare, "tonic"), Math.ceil((tonic * 20) / 100)); assert.equal(bare.ice, 4); assert.ok(!n(bare, "ice"));
  const items = [{ id: "a", name: "Gin", kind: "gin", size: 70, left: 1000 }, { id: "b", name: "Dyr gin", kind: "gin", size: 70, left: 1000, keep: true }], copy = JSON.stringify(items);
  assert.equal(n(L.party(cat, items, [gt], 10, 2), "gin"), undefined); assert.equal(JSON.stringify(items), copy); // hylden røres ikke
  assert.ok(n(L.party(cat, items.slice(1), [gt], 10, 2), "gin")); // den låste tæller ikke med
  const three = L.party(cat, [], [gt, find("mojito"), find("virgin_mojito")], 5, 2); assert.deepEqual(three.servings.map((x) => x.n), [4, 3, 3]);
  assert.ok(n(three, "lime") > 0 && !n(three, "lime_juice")); assert.equal(n(three, "mint"), 1);
  assert.equal(L.party(cat, [], [gt, find("mojito")], 1, 1).servings.length, 1);
  for (const r of cat.recipes) for (const x of L.party(cat, [], [r], 99, 8).buy) assert.ok(Number.isInteger(x.n) && x.n > 0 && x.n < 2000, `${r.id} ${x.kind} ${x.n}`);
});

test("ingen tekst står der to gange, for så vinder den sidste i stilhed", () => {
  const keys = [...fs.readFileSync(new URL("../custom_components/barmate/frontend/text.js", import.meta.url), "utf8").matchAll(/(?:^\s*|, )([a-z][a-z0-9_]*): \[/gm)].map((m) => m[1]);
  assert.ok(keys.length > 250); assert.deepEqual(keys.filter((k, i) => keys.indexOf(k) !== i), []);
});

test("kalenderen rammer højtiderne", () => {
  const at = (s, days = []) => SEA.season(new Date(`${s}T12:00:00`), days).key;
  for (const [day, key] of [["2026-12-24", "xmas"], ["2026-12-26", "xmas"], ["2026-12-27", "winter"], ["2026-12-31", "newyear"], ["2027-01-01", "newyear"], ["2027-01-02", "winter"], ["2027-02-07", "carnival"], ["2027-02-14", "valentine"], ["2027-03-28", "easter"], ["2027-03-29", "easter"], ["2027-03-30", "spring"], ["2027-06-05", "flag"], ["2027-06-23", "midsummer"], ["2027-07-15", "summer"], ["2027-10-31", "halloween"], ["2027-11-05", "autumn"]]) assert.equal(at(day), key, day);
  const days = [{ day: "12-24", name: "Anna" }, { day: "02-29", name: "Bo" }];
  assert.deepEqual(SEA.season(new Date("2026-12-24T12:00:00"), days), { key: "birthday", names: ["Anna"] }); // egen mærkedag vinder
  assert.equal(at("2027-02-28", days), "birthday"); assert.equal(at("2024-02-28", days), "winter"); assert.equal(at("2024-02-29", days), "birthday");
  assert.equal(SEA.season(new Date(), [], "off").key, ""); assert.equal(SEA.season(new Date(), [], "halloween").key, "halloween");
});

test("alle temaer har tegninger, tekster og drinks", () => {
  const da = translator("da"), py = fs.readFileSync(new URL("../custom_components/barmate/bar.py", import.meta.url), "utf8");
  for (const key of [...SEA.SEASONS, ...SEA.DAYS]) {
    assert.ok(SEA.garland(key).startsWith('url("data:'), key); assert.ok(SEA.stand(key).includes("<path") || SEA.stand(key).includes("<circle"), key); assert.ok(da.has(`sea_${key}`) && da.has(`hi_${key}`), key); assert.ok(SEA.seasonal(key, cat.recipes).length > 2, key); assert.ok(py.includes(`"${key}"`), key);
    for (const svg of [SEA.stand(key), decodeURIComponent(SEA.garland(key)), JSON.stringify(SEA.HATS[key] || "")]) assert.doesNotMatch(svg, /undefined|NaN/, key);
  }
  assert.equal(SEA.garland(""), ""); assert.equal(SEA.falling("summer"), "");
});

test("mærkedage kan skrives på flere måder", () => {
  assert.deepEqual(L.parseDays("24-05 Anna\n17/9 Bryllupsdag\n\n24. maj Bo\n1.12.2020 Ida\n29-02"), { days: [{ day: "05-24", name: "Anna" }, { day: "09-17", name: "Bryllupsdag" }, { day: "05-24", name: "Bo" }, { day: "12-01", name: "Ida" }, { day: "02-29", name: "" }], bad: [] });
  assert.deepEqual(L.parseDays("31-02 X\nAnna\n5-13 Y").bad, ["31-02 X", "Anna", "5-13 Y"]);
});

test("en gæsts smag", () => {
  const items = Object.keys(cat.kinds).map((k) => ({ id: k, name: k, kind: k, size: cat.kinds[k].size, left: 500 })), who = (p) => L.forPerson(cat, items, cat.recipes, { had: {}, ...p }, 8);
  assert.deepEqual(who({}), []);
  const sour = who({ likes: "surt og gin" }); assert.ok(sour.length && sour[0].tags.includes("sour") && sour[0].ing.some((i) => i[0] === "gin"));
  assert.ok(who({ likes: "ikke gin, frisk" }).every((r) => !r.ing.some((i) => i[0] === "gin")));
  assert.ok(who({ likes: "uden alkohol" }).every((r) => r.tags.includes("zero")));
  const top = sour[0].id; assert.ok(!who({ likes: "surt og gin", had: { [top]: { n: 1, stars: 2 } } }).some((r) => r.id === top)); // kunne ikke lide den
  assert.equal(who({ likes: "", had: { mojito: { n: 2, stars: 5 } } })[0].id, "mojito");
  assert.deepEqual(L.forPerson(cat, [], cat.recipes, { likes: "gin", had: {} }), []); // kun det, hylden rækker til
});

test("ens bestillinger bliver til én seddel", () => {
  const w = (id, recipe, order = true) => ({ id, recipe, order, who: id });
  assert.deepEqual(L.tickets([w("a", "mojito"), w("b", ""), w("c", "mojito"), w("d", ""), w("e", "mojito", false)]).map((k) => [k.recipe, k.rows.map((r) => r.id).join("")]), [["mojito", "ac"], ["", "b"], ["", "d"]]);
});

test("alle bartendere kan tegnes, og alle valg har en tekst", () => {
  const da = translator("da"), en = translator("en");
  for (const [key, list] of Object.entries(cat.looks)) {
    for (const t of [da, en]) assert.ok(t.has(`k_${key}`));
    for (const v of list) {
      if (A.SWATCH[key]) { assert.match(A.SWATCH[key][v], /^#[0-9a-f]{6}$/); if (key !== "skin") assert.ok(da.has(`c_${v}`), v); } else assert.ok(da.has(`k_${key}_${v}`), v);
      for (const mood of ["idle", "love", "sick", "fire", "shake"]) for (const hat of [{}, ...Object.values(SEA.HATS)]) assert.doesNotMatch(A.keeper(mood, "Bo", hat, { [key]: v }), /undefined|NaN|\{skin\}/, `${key} ${v}`);
    }
    if (A.SWATCH[key]) assert.deepEqual(Object.keys(A.SWATCH[key]).sort(), [...list].sort());
  }
  for (const k of A.KEEPERS) for (const [key, v] of Object.entries(k)) assert.ok(cat.looks[key].includes(v), `${key} ${v}`);
  for (const [key, list] of Object.entries(cat.looks)) assert.equal(A.KEEPERS[0][key], list[0]);
});
test("årstidens drinks findes i kataloget", () => {
  const src = fs.readFileSync(new URL("../custom_components/barmate/frontend/season.js", import.meta.url), "utf8").match(/const TASTE = (\{.*\});/)[1];
  for (const [ids] of Object.values(new Function(`return ${src}`)())) for (const id of ids) assert.ok(by(id), id);
});

// ---- 0.8.0 ----
const SIDE = ["3211", "2221", "2122", "1411", "1132", "1231", "1114", "1312", "1213", "3112"], ODD = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"];
const bars = (code) => {
  const rev = (s) => [...s].reverse().join(""), half = code.length === 13 ? 6 : 4, d = code.length === 13 ? code.slice(1) : code, set = code.length === 13 ? ODD[code[0]] : "LLLL";
  const runs = `111${[...d.slice(0, half)].map((n, i) => (set[i] === "L" ? SIDE[n] : rev(SIDE[n]))).join("")}11111${[...d.slice(half)].map((n) => SIDE[n]).join("")}111`;
  return [...runs].flatMap((w, i) => Array(+w).fill(i % 2 ? 1 : 0));
};
// Et "foto": skaleret, drejet, uskarpt, med støj og skæv belysning
function photo(code, { width = 900, height = 500, unit = 4, angle = 0, blur = 0, noise = 0, flip = false } = {}) {
  const m = bars(code), data = new Uint8ClampedArray(width * height * 4), cos = Math.cos(angle), sin = Math.sin(angle); let seed = 5; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) - 0.5;
  const at = (x, y) => { const X = (x - width / 2) * cos + (y - height / 2) * sin, Y = -(x - width / 2) * sin + (y - height / 2) * cos, i = Math.floor((flip ? -X : X) / unit + m.length / 2); return Math.abs(Y) < 120 && i >= 0 && i < m.length ? m[i] : 1; };
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) { let v = 0, n = 0; for (let k = -blur; k <= blur; k += 1) { v += at(x + k, y); n++; } const g = (40 + 170 * (v / n)) * (0.6 + (0.4 * x) / width) + rnd() * noise, i = (y * width + x) * 4; data[i] = data[i + 1] = data[i + 2] = g; data[i + 3] = 255; }
  return { data, width, height };
}
test("stregkoder læses på et foto", () => {
  for (const code of ["5010103800457", "8000040000802", "0080432400432", "9780201379624", "96385074"]) {
    for (const o of [{}, { flip: true }, { unit: 2.3, noise: 20 }, { angle: 0.12, blur: 1, noise: 25 }, { angle: Math.PI / 2, height: 900, blur: 1 }]) assert.equal(B.readImage(photo(B.cleanCode(code), o)), code, JSON.stringify([code, o]));
  }
});
test("ingen kode er bedre end en forkert", () => {
  let seed = 9; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let n = 0; n < 6; n++) { const width = 600, height = 300, data = new Uint8ClampedArray(width * height * 4), cols = Array.from({ length: width }, () => rnd() * 255), wide = 1 + n; for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) data.fill(cols[Math.floor(x / wide)], (y * width + x) * 4, (y * width + x) * 4 + 3); assert.equal(B.readImage({ data, width, height }), ""); }
  assert.equal(B.cleanCode("5010103800458"), ""); assert.equal(B.cleanCode("080432400432"), "0080432400432"); assert.equal(B.cleanCode("5 010103 800457"), "5010103800457"); assert.equal(B.cleanCode("hej"), "");
});
test("en opskrift kan sendes og hentes", () => {
  const own = L.cleanRecipe(cat, { name: "Fars 50% | æble = \u{1F378}", glass: "low", how: "stir", col: "#aa1122", tags: ["strong", "zero", "x"], ing: [["gin", 4.5], ["orange", 0.5, "gar"], ["mint", 8, "mud", "leaf"], ["water", 2]] });
  assert.deepEqual(own.tags, ["strong"]); const sent = L.writeRecipe(own); assert.deepEqual(L.readRecipe(cat, `Prøv den her!\r\n4,5 cl gin\r\n\r\n${sent}\r\n`), own);
  for (const r of cat.recipes) { const c = L.cleanRecipe(cat, r); assert.ok(c, r.id); assert.deepEqual(L.readRecipe(cat, L.writeRecipe(c)).ing, c.ing, r.id); assert.ok(L.writeRecipe(c).length < 213, r.id); }
  for (const bad of ["", "hej", "BarMate:", "BarMate:x|low|stir|fff||", "BarMate:x|low|stir|fff||guld=2", "BarMate:x|low|stir|fff||gin=-2", "BarMate:x|low|stir|fff||constructor=2", "BarMate:|low|stir|fff||gin=2", "BarMate:x|low|stir|fff||water=2"]) assert.equal(L.readRecipe(cat, bad), null, bad);
  // Det, der tegnes, må aldrig være kode fra andre
  const evil = L.readRecipe(cat, 'BarMate:<img src=x>|"><script>|x|"/><script>|<b>|gin=2'); assert.match(evil.col, /^#[0-9a-f]{6}$/); assert.equal(evil.glass, "low"); assert.deepEqual(evil.tags, []);
});
test("ingen ingrediens forsvinder fra trinene, uanset hvordan drinken laves", () => {
  const t = translator("da");
  for (const how of L.METHODS) for (const role of L.ROLES.filter((r) => r !== "opt")) { const r = { ...L.cleanRecipe(cat, { name: "x", how, ing: [["gin", 4], ["campari", 2, role]] }) }; assert.ok(steps(t, cat, r, L.plan(cat, full, r).lines, () => "").some((s) => /campari/i.test(s.text)), `${how} ${role}`); }
  for (const [p, list] of [["gl", L.GLASSES], ["how", L.METHODS], ["ro", L.ROLES], ["un", L.UNITS], ["t", L.MARKS]]) for (const x of list) assert.ok(t.has(`${p}_${x}`), `${p}_${x}`);
});

test("festskærmen har alle tekster på begge sprog", () => {
  const src = fs.readFileSync(new URL("../custom_components/barmate/frontend/screen.js", import.meta.url), "utf8"), T = new Function(`return ${src.match(/const T = (\{[\s\S]*?\n\});/)[1]}`)();
  assert.deepEqual(Object.keys(T.da), Object.keys(T.en)); for (const [, k] of src.matchAll(/\b(?:t|wait)\("([a-z0-9]+)"/g)) assert.ok(T.da[k] && T.en[k], k);
  const js = fs.readFileSync(new URL("../custom_components/barmate/frontend/barmate.js", import.meta.url), "utf8"), t = translator("da");
  for (const [, k] of js.matchAll(/\bt\("([a-z0-9_]+)"/g)) assert.ok(t.has(k), k);
});

test("Indkøbsforslaget tæller nye valgmuligheder, ikke drinks der allerede kan laves", () => {
  const recipes = [{id:"one",ing:[["gin",2]]},{id:"two",ing:[["gin",2],["vodka",2]]},{id:"water",ing:[["water",1]]}];
  const idea = L.basketIdeas(cat, [], recipes);
  assert.deepEqual(idea.ids, ["one","two"]);
  assert.deepEqual(idea.kinds.sort(), ["gin","vodka"]);
  assert.equal(L.basketIdeas(cat, full, recipes), null);
  const items = full.filter((i) => ["gin", "vodka"].includes(i.kind));
  const before = structuredClone(items);
  const suggestion = L.basketIdeas(cat,items,cat.recipes);
  assert.ok(suggestion.kinds.length <= 3);
  assert.deepEqual(items, before);
});
