// Checks the stopping rules of the stopping simulations page in web/plan/rules.mjs.
// Run with `node --test tests/js/rules.test.mjs`.
import assert from "node:assert/strict";
import { test } from "node:test";

import { irrelevantRunH0 } from "../../js/buscar/src/index.mjs";
import { makeRoc } from "../../web/plan/calc.mjs";
import {
  geometricAlpha,
  makeEvidence,
  RULES,
  ruleStop,
  runErrorBound,
  spendShare,
  windowLogP,
} from "../../web/plan/rules.mjs";
import { makeRng, sampleRelevantPositions, stopPoint } from "../../web/plan/sim.mjs";

// 95 relevant records among the first 900 of 2,000, the last at record 900, then 100 irrelevant.
const oldDefaults = Int32Array.from({ length: 95 }, (_, i) => 899 - 9 * (94 - i));

test("buscar is stopPoint", () => {
  const roc = makeRoc("binormal", 0.9, 0.8);
  const rng = makeRng(2);
  for (let i = 0; i < 20; i++) {
    const pos = sampleRelevantPositions(3000, 0.03, roc, rng, 200);
    assert.deepEqual(ruleStop("buscar", pos, 3000, 0.95, 0.05, 10, 200), {
      ...stopPoint(pos, 3000, 0.95, 0.05, 10, 200),
      positions: pos,
    });
  }
});

test("the window after the last relevant record is the old calculator's run test", () => {
  const p = irrelevantRunH0(2000, 1000, 95, 100, 0.95);
  assert.ok(Math.abs(Math.exp(windowLogP(oldDefaults, 1000, 2000, 0.95, 900)) - p) < 1e-12);
});

test("the geometric threshold solves a = alpha (1 - a^(1/K))", () => {
  for (const K of [1, 6, 51]) {
    for (const alpha of [0.01, 0.05, 0.1]) {
      const a = geometricAlpha(K, alpha);
      assert.ok(Math.abs(a - alpha * (1 - a ** (1 / K))) < 1e-12);
    }
  }
});

test("the geometric threshold keeps the bound on the run test's error within alpha", () => {
  for (const tau of [0.8, 0.95, 0.99]) {
    for (const alpha of [0.01, 0.05, 0.1]) {
      for (let R = 2; R <= 600; R++) {
        assert.ok(runErrorBound((K) => geometricAlpha(K, alpha), R, tau) <= alpha * (1 + 1e-9));
      }
    }
  }
});

test("at buscar's threshold the bound on the run test's error exceeds alpha", () => {
  assert.ok(runErrorBound(() => 0.05, 100, 0.95) > 0.05);
});

test("the spending shares sum to 1", () => {
  let sum = 0;
  for (let k = 1; k <= 999; k++) sum += spendShare(k);
  assert.ok(Math.abs(sum - 0.999) < 1e-12);
});

test("an e-value without relevant records in its window lies between 1 / 2p and 1 / p", () => {
  const evidence = makeEvidence(oldDefaults, 2000, 0.95);
  const logP = windowLogP(oldDefaults, 1000, 2000, 0.95, 900);
  const logE = evidence(1000, 900);
  assert.ok(logE >= Math.log(0.5) - logP - 1e-9);
  assert.ok(logE <= -logP + 1e-9);
});

test("switch keeps the records before its trigger and redraws the rest", () => {
  const roc = makeRoc("binormal", 0.95, 0.6);
  const rng = makeRng(4);
  for (let i = 0; i < 20; i++) {
    const pos = sampleRelevantPositions(5000, 0.02, roc, rng, 0);
    const res = ruleStop("switch", pos, 5000, 0.95, 0.05, 10, 0, makeRng(i));
    assert.equal(res.positions.length, pos.length);
    for (let j = 1; j < pos.length; j++) assert.ok(res.positions[j] > res.positions[j - 1]);
    assert.ok(res.positions[pos.length - 1] < 5000);
  }
});

test("every rule stops between the first test and the last record", () => {
  const roc = makeRoc("binormal", 0.85, 0.9, 0.1, 0.5);
  const rng = makeRng(6);
  for (let i = 0; i < 5; i++) {
    const pos = sampleRelevantPositions(4000, 0.02, roc, rng, 300);
    for (const rule of RULES) {
      const res = ruleStop(rule, pos, 4000, 0.9, 0.1, 8, 300, makeRng(i));
      assert.ok(res.screened >= 300 && res.screened <= 4000, rule);
      assert.ok(res.found <= pos.length, rule);
    }
  }
});
