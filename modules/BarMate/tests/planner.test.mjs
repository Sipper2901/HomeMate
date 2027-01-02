import test from "node:test";
import assert from "node:assert/strict";
import * as mod from "../custom_components/barmate/frontend/planner.js";

test("BarMate · planner", () => {
const cat={kinds:{juice:{u:"cl"}}}, items=[{kind:"juice",id:"x",left:10,size:10,price:20}], r={ing:[["juice",5]]};
assert.deepEqual(mod.batch(cat,items,[[r,2]]),{total:20,partial:false});
assert.equal(mod.batch(cat,items,[[r,2],[r,1]]).partial,true);
assert.equal(items[0].left,10);
});

test("BarMate · lokale forslag", () => {
const cat={kinds:{juice:{u:"cl"}}}, items=[{kind:"juice",id:"x",left:10}], recipes=[{tags:["fresh"],ing:[["juice",5]]}];
assert.equal(mod.guestChoices(cat,items,recipes,"fresh",2).length,1);
assert.equal(mod.guestChoices(cat,items,recipes,"fresh",3).length,0);
});

test("Demoen bruger separate eksempler uden forbindelse til hjemmet", () => {
  const one=mod.example(true), two=mod.example(false);
  assert.equal(one.sample,true);
  const h=one._hass||one._h;
  assert.equal(h.callWS,undefined);
  assert.equal(h.connection,undefined);
  assert.notEqual(h.states,(two._hass||two._h).states);
});
