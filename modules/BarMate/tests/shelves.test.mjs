import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as S from "../custom_components/barmate/frontend/shelves.js";

const cat = JSON.parse(readFileSync(new URL("../custom_components/barmate/frontend/catalog.json", import.meta.url)));
const item = (id, kind, more = {}) => ({ id, kind, name: id, left: 70, size: 70, ...more });
const items = [item("a", "gin"), item("b", "vodka"), item("v", "red_wine"), item("c", "cola"), item("mm-lime", "lime")];
const on = (rows, id) => rows.find((r) => r.id === id).items.map((i) => i.id);

test("alt står på sin egen hylde, til nogen flytter det", () => {
  let rows = S.layout(cat, [], items);
  assert.deepEqual([on(rows, "strong"), on(rows, "wine"), on(rows, "mixers"), on(rows, "fresh")], [["a", "b"], ["v"], ["c"], ["mm-lime"]]);
  rows = S.layout(cat, S.moveItem(rows, "v", "strong", "b"), items); assert.deepEqual(on(rows, "strong"), ["a", "v", "b"]); assert.deepEqual(on(rows, "wine"), []);
  rows = S.layout(cat, S.moveItem(rows, "a", "strong"), items); assert.deepEqual(on(rows, "strong"), ["v", "b", "a"]);
  rows = S.layout(cat, S.moveItem(rows, "a", "strong", "a"), items); assert.deepEqual(on(rows, "strong"), ["v", "b", "a"]);
});
test("egne hylder kan laves, flyttes og fjernes, uden at en flaske forsvinder", () => {
  let rows = S.layout(cat, S.addShelf(S.layout(cat, [], items), "own-1", " Gaver "), items); assert.equal(rows[0].name, "Gaver");
  rows = S.layout(cat, S.moveItem(rows, "a", "own-1"), items); rows = S.layout(cat, S.moveShelf(rows, "own-1", 1), items); assert.equal(rows[1].id, "own-1");
  assert.equal(S.moveShelf(rows, "strong", -1)[0].id, "strong");
  rows = S.layout(cat, S.dropShelf(rows, "own-1"), items); assert.deepEqual(on(rows, "strong"), ["a", "b"]); assert.equal(rows.flatMap((r) => r.items).length, items.length);
});
test("vinen: egn, drue, årgang og hvornår den skal drikkes", () => {
  const w = (name, kind = "red_wine", more = {}) => S.wineInfo(cat, item("x", kind, { name, ...more }), 2026);
  assert.equal(w("Tenuta Barolo 2019").first, 2025); assert.equal(w("Tenuta Barolo 2019").state, "now"); assert.equal(w("Barolo 2024").state, "young");
  assert.equal(w("Vinho Verde 2020", "white_wine").state, "late"); assert.match(w("Chablis", "white_wine").food[0], /fisk/); assert.equal(w("Husets").known, false);
  assert.equal(w("Husets", "red_wine", { grape: "Malbec", year: 2024 }).known, true); assert.equal(w("Tanqueray", "gin"), null); assert.equal(w("Prosecco Extra Dry", "prosecco").known, true);
});
