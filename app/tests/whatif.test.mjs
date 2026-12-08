import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { scenario, penalisedGrid } from "../web/src/whatif.js";

const load = n => JSON.parse(readFileSync(new URL(`./fixtures/site-data/2026-22/${n}.paid.json`, import.meta.url), "utf8"));
const snap = load("quali");
const pub = snap.drivers;
const sum = (rows, k) => rows.reduce((a, r) => a + r[k], 0);
const get = (rows, c) => rows.find(r => r.code === c);

test("neutral scenario returns the published numbers exactly", () => {
  const rows = scenario(pub, snap.whatif, {});
  for (const r of rows) {
    const p = get(pub, r.code);
    assert.ok(Math.abs(r.win - p.win) < 1e-9, r.code);
  }
});
test("totals stay put: win 1, podium 3, points 10", () => {
  const rows = scenario(pub, snap.whatif, { rain_pct: 90, sc_pct: 100, penalties: { RUS: 10 } });
  assert.ok(Math.abs(sum(rows, "win") - 1) < 5e-6);   // published numbers are rounded to 6 dp
  assert.ok(Math.abs(sum(rows, "podium") - 3) < 5e-6);
  assert.ok(Math.abs(sum(rows, "points") - 10) < 5e-6);
});
test("a grid penalty hurts the penalised driver and helps the others", () => {
  const rows = scenario(pub, snap.whatif, { penalties: { RUS: 10 } });
  assert.ok(get(rows, "RUS").win < get(pub, "RUS").win - 0.1);
  assert.ok(get(rows, "ANT").win > get(pub, "ANT").win);
});
test("more rain flattens the field: favourite drops, back-markers gain", () => {
  const rows = scenario(pub, snap.whatif, { rain_pct: 100 });
  assert.ok(get(rows, "RUS").win < get(pub, "RUS").win);
  assert.ok(get(rows, "LIN").win > get(pub, "LIN").win);
});
test("more safety cars raise retirements", () => {
  const rows = scenario(pub, snap.whatif, { sc_pct: 100 });
  assert.ok(sum(rows, "dnf") > sum(pub, "dnf"));
});
test("deterministic", () => {
  const a = scenario(pub, snap.whatif, { rain_pct: 60 }), b = scenario(pub, snap.whatif, { rain_pct: 60 });
  assert.deepEqual(a, b);
});
test("penalised grid shuffles slots", () => {
  const s = penalisedGrid(snap.whatif.drivers, { RUS: 2 });
  assert.equal(s.ANT, 1); assert.equal(s.NOR, 2); assert.equal(s.RUS, 3);
});
