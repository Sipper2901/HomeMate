import test from "node:test";
import assert from "node:assert/strict";
import * as mod from "../custom_components/fixmate/frontend/planner.js";

test("FixMate · planner", () => {
assert.equal(mod.forecast([{day:"2025-01-01"},{day:"2025-01-05"},{day:"2025-01-03"}]),"2025-01-07");
assert.equal(mod.forecast([{day:"2025-01-01"},{day:"2025-01-01"}]),"");
});

test("FixMate · lokale forslag", () => {
const [r]=mod.upkeep([{due:"2027-01-03",history:[{cost:20},{cost:null},{cost:10}]},{due:"2028-01-01",history:[]}],"2027-01-01");
assert.equal(r.days,2);
assert.equal(r.cost,15);
});

test("Demoen bruger separate eksempler uden forbindelse til hjemmet", () => {
  const one=mod.example(true), two=mod.example(false);
  assert.equal(one.sample,true);
  const h=one._hass||one._h;
  assert.equal(h.callWS,undefined);
  assert.equal(h.connection,undefined);
  assert.notEqual(h.states,(two._hass||two._h).states);
});
