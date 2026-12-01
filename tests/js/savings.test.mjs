// Checks the helpers of the records-saved figure in web/drivers/savings.mjs.
// Run with `node --test tests/js/savings.test.mjs`.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { bySetting, fitTicks, nearest, parseSavings } from "../../web/drivers/savings.mjs";

const csv = readFileSync(new URL("../../calibration/savings.csv", import.meta.url), "utf8");

test("parseSavings reads every row as numbers", () => {
  const rows = parseSavings(csv);
  assert.equal(rows.length, csv.trim().split("\n").length - 1);
  for (const r of rows) for (const v of Object.values(r)) assert.ok(Number.isFinite(v));
});

test("bySetting groups one setting by prevalence in order of records", () => {
  const series = bySetting(parseSavings(csv), 0.95, 0.95);
  assert.deepEqual([...series.keys()], [0.01, 0.03, 0.1]);
  for (const rows of series.values()) {
    assert.ok(rows.every((r) => r.recall_target === 0.95 && r.confidence === 0.95));
    assert.ok(rows.every((r, i) => i === 0 || r.records > rows[i - 1].records));
  }
});

test("fitTicks keeps the end labels and drops middle labels that would overlap", () => {
  const ticks = [1000, 3000, 10000, 50000];
  const at = (width) => (t) => (Math.log10(t / 1000) / Math.log10(50)) * width;
  assert.deepEqual(fitTicks(ticks, at(400)), ticks);
  assert.deepEqual(fitTicks(ticks, at(120)), [1000, 50000]);
});

test("nearest picks the closest number of records on a log scale", () => {
  const rows = [1000, 2000, 5000].map((records) => ({ records }));
  assert.equal(nearest(rows, 1400).records, 1000);
  assert.equal(nearest(rows, 1450).records, 2000);
  assert.equal(nearest(rows, 9000).records, 5000);
});
