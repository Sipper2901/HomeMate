import test from "node:test";
import assert from "node:assert/strict";
import { fiveYears } from "../custom_components/fixmate/frontend/money.js";
test("Kun én udskiftning pr. ting inden for fem år", () => {
  const thing = {name:"Tv", kind:"tv", price:6000};
  const result = fiveYears(["2024-01-02","2024-01-03","2010-03-04",""].map(bought => ({...thing,bought})), "2026-01-02", 100, 50);
  assert.equal(result.unknown, 1);
  assert.equal(result.total, 21000);
  assert.deepEqual(result.rows.map(r => r.due), [2017,2031]);
});
