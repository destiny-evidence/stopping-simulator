// Checks the package against buscarpy's values in conformance.json.
// Run with `node --test js/buscar/test/buscar.test.mjs`.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  calculateH0,
  irrelevantRunH0,
  irrelevantRunThreshold,
  recallFrontier,
  retrospectiveH0,
} from "../src/index.mjs";

const fixtures = JSON.parse(readFileSync(new URL("./conformance.json", import.meta.url), "utf8"));

const REL = 1e-9;
const ABS = 1e-12;

const close = (a, b, msg) =>
  assert.ok(Math.abs(a - b) <= Math.max(ABS, REL * Math.abs(b)), `${msg}: ${a} vs ${b}`);

const closeAll = (as, bs, msg) => {
  assert.equal(as.length, bs.length, `${msg}: length`);
  as.forEach((a, i) => {
    close(a, bs[i], `${msg}[${i}]`);
  });
};

// buscarpy 0.0.2 returns NaN, written as null, when too few records remain
// unscreened to hold the relevant records h0 says were missed; h0 is then
// impossible, and the package returns 0.
const expectedP = (p) => (p === null ? 0 : p);

for (const s of fixtures.sequences) {
  const labels = Array.from(s.labels, Number);
  test(`${s.name}: calculateH0`, () => {
    for (const { n, recall_target: t, p } of s.h0) {
      close(calculateH0(labels.slice(0, n), s.N, t), expectedP(p), `n=${n} target=${t}`);
    }
  });
  test(`${s.name}: recallFrontier`, () => {
    for (const f of s.recall_frontier) {
      const got = recallFrontier(labels.slice(0, f.n), s.N);
      assert.deepEqual(got.recallTarget, f.recall_target, `n=${f.n} targets`);
      closeAll(got.p, f.p, `n=${f.n} p`);
    }
  });
  test(`${s.name}: retrospectiveH0`, () => {
    for (const r of s.retrospective_h0) {
      const got = retrospectiveH0(
        labels,
        s.N,
        r.recall_target,
        1,
        r.batch_size,
        r.confidence_level,
      );
      assert.deepEqual(got.batchSizes, r.batch_sizes, `target=${r.recall_target} batch sizes`);
      closeAll(got.p, r.p, `target=${r.recall_target} p`);
    }
  });
}

test("irrelevantRunH0 matches buscarpy", () => {
  for (const c of fixtures.irrelevant_run) {
    close(
      irrelevantRunH0(c.N, c.screened, c.relevant, c.run, c.recall_target),
      expectedP(c.p),
      JSON.stringify(c),
    );
  }
});

test("irrelevantRunH0 is the run's term of calculateH0", () => {
  // Irrelevant records before the last relevant one, then a run of 40.
  const labels = [1, 1, 0, 1, 0, 0, 1, 0, 1, ...Array(10).fill(0), 1, ...Array(40).fill(0)];
  const relevant = labels.filter((x) => x === 1).length;
  for (const t of [0.8, 0.95]) {
    const run = irrelevantRunH0(500, labels.length, relevant, 40, t);
    assert.ok(run >= calculateH0(labels, 500, t), `target=${t}`);
    // A shorter run is weaker evidence.
    assert.ok(irrelevantRunH0(500, labels.length, relevant, 20, t) > run, `target=${t}`);
  }
  assert.equal(irrelevantRunH0(500, 100, 10, 0), 1);
});

test("irrelevantRunThreshold solves a = alpha (1 - a^(1/K))", () => {
  for (const conf of [0.9, 0.95, 0.99]) {
    const alpha = 1 - conf;
    for (const relevant of [0, 1, 19, 50, 100, 1000, 20000]) {
      for (const t of [0.8, 0.95, 0.99]) {
        const K = Math.floor(relevant / t + 1 - relevant);
        const a = irrelevantRunThreshold(relevant, t, conf);
        assert.ok(a > 0 && a < alpha, `relevant=${relevant} target=${t} conf=${conf}`);
        close(a, alpha * (1 - a ** (1 / K)), `relevant=${relevant} target=${t} conf=${conf}`);
      }
    }
    // One record missed under h0: a = alpha (1 - a).
    close(irrelevantRunThreshold(0, 0.95, conf), alpha / (1 + alpha), `conf=${conf}`);
  }
  // The threshold falls as more records are missed under h0.
  const a = [0, 50, 100, 200, 1000].map((r) => irrelevantRunThreshold(r));
  assert.ok(a.every((x, i) => i === 0 || x < a[i - 1]));
  assert.deepEqual(
    a.map((x) => Number(x.toFixed(4))),
    [0.0476, 0.0338, 0.0233, 0.0157, 0.0048],
  );
});

test("labels may be booleans or a typed array", () => {
  const labels = [1, 0, 1, 0, 0, 0, 0, 0];
  const p = calculateH0(labels, 40);
  assert.equal(calculateH0(labels.map(Boolean), 40), p);
  assert.equal(calculateH0(Uint8Array.from(labels), 40), p);
});

test("invalid arguments throw", () => {
  assert.throws(() => calculateH0([1, 0], 10, 0.95, 2), RangeError);
  assert.throws(() => recallFrontier([1, 0], 10, 3), RangeError);
  assert.throws(() => calculateH0([], 10), RangeError);
  assert.throws(() => calculateH0([1, 2], 10), TypeError);
  assert.throws(() => calculateH0([1, 0, 0], 2), RangeError);
  assert.throws(() => calculateH0([1, 0], 10, 0), RangeError);
  assert.throws(() => retrospectiveH0([1, 0], 10, 0.95, 1, 0), RangeError);
  assert.throws(() => irrelevantRunH0(100, 50, 10, 41), RangeError);
  assert.throws(() => irrelevantRunH0(100, 101, 10, 5), RangeError);
  assert.throws(() => irrelevantRunThreshold(-1), RangeError);
  assert.throws(() => irrelevantRunThreshold(10, 0), RangeError);
  assert.throws(() => irrelevantRunThreshold(10, 0.95, 1), RangeError);
});
