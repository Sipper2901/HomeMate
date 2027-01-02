import test from "node:test";
import assert from "node:assert/strict";
import { follow } from "../custom_components/barmate/frontend/look.js";

test("efter en genstart bliver det gamle ikke meldt fra på den nye forbindelse", async () => {
  const gone = [];
  const link = { socket: {}, subscribeMessage: async (take, what, how) => { assert.equal(how.resubscribe, false); return () => gone.push(what.type); } };
  const old = await follow(link, () => {}, { type: "a" });
  link.socket = {};
  const now = await follow(link, () => {}, { type: "b" });
  old();
  assert.deepEqual(gone, []);
  now();
  assert.deepEqual(gone, ["b"]);
});

test("bliver vi meldt fra ved en fejl, følger vi med igen", async () => {
  const takes = [], seen = [], gone = [];
  const link = { socket: {}, subscribeMessage: async (take) => { const n = takes.push(take); return () => gone.push(n); } };
  const stop = await follow(link, (x) => seen.push(x), { type: "a" });
  takes[0](1);
  takes[0](null);
  await 0; await 0;
  assert.equal(takes.length, 2);
  takes[1](2);
  assert.deepEqual(seen, [1, 2]);
  stop();
  takes[1](null); // svaret på vores egen afmelding
  assert.equal(takes.length, 2);
  assert.deepEqual(gone, [2]);
});

test("går siden væk, mens der følges med igen, bliver det nye også meldt fra", async () => {
  const takes = [], gone = [];
  const link = { socket: {}, subscribeMessage: async (take) => { const n = takes.push(take); return () => gone.push(n); } };
  const stop = await follow(link, () => {}, { type: "a" });
  takes[0](null);
  stop();
  await 0; await 0; await 0;
  assert.ok(gone.includes(2));
});
