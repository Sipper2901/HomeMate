import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { COUNTRIES, KINDS, TEXT, UNITS, complaint, every, guessKind, tel, when } from "../custom_components/fixmate/frontend/text.js";
import { LIFE, amount, firstYear, perMonth, repairOrNew, worthAll, worthNow, yearOf } from "../custom_components/fixmate/frontend/money.js";
import { kmOn, serviced } from "../custom_components/fixmate/frontend/service.js";
import { byRoom, csv } from "../custom_components/fixmate/frontend/insure.js";

const root = new URL("../custom_components/fixmate/", import.meta.url);
const read = (name) => fs.readFileSync(new URL(name, root), "utf8");

test("alle tekster findes på begge sprog og bliver brugt", () => {
  const code = read("frontend/fixmate.js") + read("frontend/papers.js") + read("frontend/garage.js") + read("frontend/money.js") + read("frontend/service.js") + read("frontend/text.js").split("export const say")[1];
  for (const [key, pair] of Object.entries(TEXT)) {
    assert.equal(pair.length, 2, key);
    assert.ok(pair.every(Boolean), key);
    if (/^(why|gives|f|w|per|paid|fuel)_/.test(key) || key === "claimsTo" || key === "warrantyTo") continue; // sat sammen af to dele
    if (!key.startsWith("e_")) assert.ok(code.includes(`"${key}"`), `${key} bruges ikke`);
  }
  for (const [, key] of code.matchAll(/this\.t\("(\w+)"/g)) assert.ok(TEXT[key], key);
  for (const [, key] of code.matchAll(/say\([\w.]+, "(\w+)"/g)) assert.ok(TEXT[key], key);
});
test("slags og enheder er de samme som i Python", () => {
  const book = read("book.py");
  const list = book.match(/KINDS = \(([^)]*)\)/)[1].match(/"(\w+)"/g).map((x) => x.slice(1, -1));
  assert.deepEqual(list, Object.keys(KINDS));
  for (const [kind, [, , , tasks]] of Object.entries(KINDS)) for (const x of tasks) assert.ok(UNITS[x[3]] && x[2] > 0 && [4, 6].includes(x.length), kind);
});
test("fejlkoder har en tekst", () => {
  for (const [, key] of (read("book.py") + read("fields.py") + read("papers.py") + read("garage.py") + read("scan.py") + read("backup.py") + read("coordinator.py")).matchAll(/BookError\("(\w+)"\)/g)) if (!["phones", "history"].includes(key)) assert.ok(TEXT[`e_${key}`], key);
});
test("alt fra skønnet har en tekst, og landene er de samme", () => {
  const cover = read("cover.py");
  for (const [, why] of cover.split("PRIVATE =")[0].matchAll(/, "([a-z]+)"\)[,\n]/g)) assert.ok(TEXT[`why_${why}`], why);
  assert.ok(TEXT.why_private && TEXT.why_outside);
  for (const [, key] of cover.matchAll(/gives = (?:60, |36, )?"(\w+)"/g)) assert.ok(TEXT[`gives_${key}`], key);
  const known = [...cover.split("PRIVATE =")[0].matchAll(/"([A-Z]{2})"/g)].map((m) => m[1]).filter((c) => c !== "XX");
  assert.deepEqual([...new Set(known)].sort(), [...COUNTRIES].sort());
});
test("slags bliver gættet ud fra navnet", () => {
  const rows = { "Roborock S7": "vacuum", "Hue motion sensor": "sensor", "Hue white bulb": "light", "Bambu Lab P1S": "printer3d", "Tørretumbler": "dryer", "Bosch Vaskemaskine": "washer", "Samsung TV": "tv", "iPhone 17": "phone", "UniFi Switch": "computer", "Alarm clock": "other", "Danfoss Ally": "heating", "Noget andet": "other", "Parkside bore": "tool" };
  for (const [name, kind] of Object.entries(rows)) assert.equal(guessKind(name), kind, name);
  assert.equal(guessKind(null, undefined), "other");
});
test("dage i ord", () => {
  assert.deepEqual([-3, -1, 0, 1, 5].map((n) => when(0, n)), ["3 dage for sent", "1 dag for sent", "i dag", "i morgen", "om 5 dage"]);
  assert.equal(every(0, 1, "months"), "måned");
  assert.equal(every(1, 2, "weeks"), "2 weeks");
});
test("brevet til butikken", () => {
  const thing = { name: "Ovn", brand: "Bosch", model: "HBA", serial: "FD1", shop: "Power $& Co", left: { claims: 30, warranty: null } };
  const da = complaint(0, thing, { fault: "Den bliver ikke varm", found: "2. januar 2027", day: "1. maj 2026", want: "repair", user: "Ida" });
  assert.equal(da.subject, "Fejl på Ovn (Bosch HBA)");
  assert.match(da.body, /^Hej Power \$& Co\n\nJeg har købt Ovn \(Bosch HBA\) hos jer den 1\. maj 2026\. Serienummeret er FD1\./);
  assert.match(da.body, /Jeg reklamerer derfor over fejlen og vil gerne have den repareret\./);
  const en = complaint(1, { ...thing, shop: "", left: { claims: -1, warranty: 5 } }, { fault: "", found: "", day: "", want: "ask", user: "" });
  assert.match(en.body, /^Hello\n\nI bought Ovn \(Bosch HBA\) from you\./);
  assert.match(en.body, /still under warranty and would like to hear what you suggest\./);
  assert.ok(!/undefined|null|\{/.test(da.body + en.body));
});
test("listen til forsikringen", () => {
  const things = [{ name: "b", price: 0.1, area: "stue" }, { name: "a", price: 0.2, area: "stue" }, { name: "c", price: null, area: "" }];
  assert.deepEqual(byRoom(things, (t) => t.area, "Uden rum").map(([n, rows, sum]) => [n, rows.map((x) => x.name).join(""), sum]), [["stue", "ab", 0.3], ["Uden rum", "c", 0]]);
  assert.equal(csv([["=1+1", 12.5, 'a "b"\nc', null]], true), `\ufeff"'=1+1";12,5;"a ""b"" c";""\r\n`);
  assert.equal(csv([[1.5, "x"]], false), '\ufeff1.5,"x"\r\n');
});
test("hvad tingene er værd nu", () => {
  assert.deepEqual(Object.keys(LIFE), Object.keys(KINDS));
  const tv = { kind: "tv", price: 7000, bought: "2024-12-30" };
  assert.ok(Math.abs(worthNow(tv, "2026-12-30") - 5000) < 5);
  assert.equal(worthNow(tv, "2024-12-30"), 7000);
  assert.equal(worthNow(tv, "2020-01-01"), 7000); // købt i fremtiden
  assert.equal(worthNow(tv, "2060-01-01"), 700);
  assert.equal(worthNow({ ...tv, price: null }, "2026-12-30"), null);
  assert.equal(worthNow({ ...tv, bought: null }, "2026-12-30"), null);
  assert.equal(worthAll([tv, { ...tv, price: null }], "2060-01-01"), 700);
});
test("servicehæftet", () => {
  const fuels = [{ day: "2026-01-01", km: 10000 }, { day: "2026-01-31", km: 13000 }];
  assert.equal(kmOn(fuels, "2026-01-16"), 11500);
  assert.equal(kmOn(fuels, "2026-01-31"), 13000);
  assert.equal(kmOn(fuels, "2025-12-31"), null);
  assert.equal(kmOn(fuels, "2026-02-01"), null);
  assert.equal(kmOn([], "2026-02-01"), null);
  const tasks = [{ thing: "a", name: "Olie", history: [{ day: "2026-01-01" }, { day: "2026-03-01" }] }, { thing: "", name: "Tag", history: [{ day: "2026-02-01" }] }, { thing: "a", name: "Dæk", history: [{ day: "2026-02-01" }] }];
  assert.deepEqual(serviced(tasks, "a").map((h) => h.name), ["Olie", "Dæk", "Olie"]);
  assert.deepEqual(serviced(tasks, ""), []);
});
test("reparere eller købe ny", () => {
  const ask = (bought, repair, fresh = 5000) => repairOrNew("washer", bought, "2026-12-30", repair, fresh);
  assert.ok(ask("2024-12-30", 1500).fix); // 8 år tilbage
  assert.ok(!ask("2014-12-30", 1500).fix); // over tiden
  assert.equal(ask("2014-12-30", 1500).left, 2);
  assert.equal(ask(null, 0).left, 5);
  for (const [text, n] of [["1.500", 1500], ["1,500", 1500], ["1.250,50 kr.", 1250.5], ["1,250.50", 1250.5], ["99,95", 99.95], ["", null], ["x", null], [5000, 5000], [12.5, 12.5]]) assert.equal(amount(text), n, text);
});
test("hvad huset koster om året", () => {
  const h = (day, cost) => ({ day, cost });
  const tasks = [{ thing: "a", history: [h("2025-01-03", 100), h("2026-02-01", 0.1), h("2026-02-02", 0.2), h("2026-03-01", null)] }, { thing: "", history: [h("2026-12-30", 1200)] }];
  const things = [{ id: "a", price: 50, bought: "2026-05-01" }, { id: "b", price: 90, bought: "2024-05-01" }, { id: "c", price: null, bought: "2020-05-01" }];
  const y = yearOf(2026, tasks, things);
  assert.equal(y.months[1], 0.3);
  assert.equal(y.service, 1200.3);
  assert.deepEqual(y.top, [["", 1200], ["a", 0.3]]);
  assert.deepEqual([y.bought.map((t) => t.id), y.buys], [["a"], 50]);
  assert.equal(perMonth(tasks, "2026-12-30"), 100.03);
  assert.equal(firstYear(tasks, things, "2026-12-30"), 2024);
  assert.equal(firstYear([], [], "2026-12-30"), 2026);
});
test("telefonnumre kan ringes op", () => {
  assert.equal(tel("+45 12-34 (56)"), "tel:+45123456");
  assert.equal(tel("12 34 56 78"), "tel:12345678");
});
