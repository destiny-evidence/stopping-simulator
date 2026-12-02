// Compares the stopping rules of web/plan/rules.mjs on simulated reviews.
// Usage: node scripts/compare_rules.mjs <block> <runs> [rules]
// Rules are names from RULES, separated by commas; "trigger@0.2" sets the trigger p of a trigger
// rule and "grid@10" the number of starts of a grid rule.
// Blocks: random (random orders), binormal (sigma 1 at low AUC), page (the page's defaults),
// hard (the page's 90/90 scenario with hard-to-find records), repke (the 219 rankings fitted
// to Repke et al. 2026). Writes CSV to stdout.
import { readFileSync } from "node:fs";
import { makeRoc } from "../web/plan/calc.mjs";
import { GRID_RULES, RULES, ruleStop } from "../web/plan/rules.mjs";
import { defaultStep, makeRng, sampleRelevantPositions, targetCount } from "../web/plan/sim.mjs";

const [block = "random", runsArg = "200", rulesArg] = process.argv.slice(2);
const runs = Number(runsArg);
const rules = rulesArg ? rulesArg.split(",") : RULES;
const parse = (rule) => {
  const [name, value] = rule.split("@");
  if (value === undefined) return [name, {}];
  return [
    name,
    GRID_RULES.includes(name) ? { gridStarts: Number(value) } : { triggerP: Number(value) },
  ];
};
const quantile = (xs, q) => {
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.round(q * (s.length - 1))];
};

// Simulates `runs` reviews of one scenario with every rule on the same rankings.
function scenario(S, seed) {
  const roc = makeRoc("binormal", S.auc, S.sigma, S.hardShare ?? 0, S.hardAuc ?? 0.5);
  const R = Math.floor(S.N * S.p + 0.5);
  const need = targetCount(R, S.tau);
  const rng = makeRng(seed);
  const out = Object.fromEntries(
    rules.map((rule) => [rule, { miss: 0, recall: [], saved: [], extra: [], ms: 0 }]),
  );
  for (let i = 0; i < runs; i++) {
    const positions = sampleRelevantPositions(S.N, S.p, roc, rng, S.sample);
    for (const rule of rules) {
      const t0 = performance.now();
      const [name, opts] = parse(rule);
      const res = ruleStop(
        name,
        positions,
        S.N,
        S.tau,
        S.alpha,
        S.step,
        S.sample,
        makeRng(seed * 7919 + i),
        opts,
      );
      const o = out[rule];
      o.ms += performance.now() - t0;
      if (res.found < need) o.miss++;
      o.recall.push(R ? res.found / R : 1);
      o.saved.push(1 - res.screened / S.N);
      o.extra.push(res.screened - res.target);
    }
  }
  return { R, out };
}

const scenarios = [];
const base = { tau: 0.95, alpha: 0.05, sample: 0, hardShare: 0 };
if (block === "random") {
  for (const R of [50, 100, 200, 500, 1000]) {
    for (const every of [true, false]) {
      const N = 20 * R;
      scenarios.push({
        ...base,
        name: `random R${R} ${every ? "every" : "N/500"}`,
        N,
        p: R / N,
        auc: 0.5,
        sigma: 1,
        step: every ? 1 : defaultStep(N),
      });
    }
  }
  for (const R of [100, 500]) {
    const N = 20 * R;
    scenarios.push({
      ...base,
      name: `random R${R} 90/90 every`,
      N,
      p: R / N,
      auc: 0.5,
      sigma: 1,
      step: 1,
      tau: 0.9,
      alpha: 0.1,
    });
  }
} else if (block === "binormal") {
  for (const R of [100, 500, 1000]) {
    for (const auc of [0.6, 0.7, 0.8]) {
      const N = 20 * R;
      scenarios.push({
        ...base,
        name: `sigma1 auc${auc} R${R}`,
        N,
        p: R / N,
        auc,
        sigma: 1,
        step: defaultStep(N),
      });
    }
  }
} else if (block === "page") {
  scenarios.push({
    ...base,
    name: "page default",
    N: 10000,
    p: 0.01,
    auc: 0.925,
    sigma: 0.55,
    sample: 500,
    step: 20,
  });
  scenarios.push({
    ...base,
    name: "page sigma1 auc0.6",
    N: 10000,
    p: 0.01 * 6.91,
    auc: 0.6,
    sigma: 1,
    sample: 500,
    step: 20,
    tau: 0.9,
    alpha: 0.1,
  });
  scenarios.push({
    ...base,
    name: "median sigma 0.64 auc0.9 R500",
    N: 10000,
    p: 0.05,
    auc: 0.9,
    sigma: 0.64,
    sample: 500,
    step: 20,
  });
} else if (block === "hard") {
  const plan = {
    ...base,
    N: 10000,
    p: 0.0691,
    auc: 0.925,
    sigma: 0.55,
    sample: 500,
    step: 20,
    tau: 0.9,
    alpha: 0.1,
  };
  for (const [hardShare, hardAuc] of [
    [0.1, 0.5],
    [0.2, 0.5],
    [0.2, 0.6],
    [0.1, 0.3],
  ]) {
    scenarios.push({ ...plan, name: `hard ${100 * hardShare}% auc${hardAuc}`, hardShare, hardAuc });
  }
} else if (block === "repke") {
  const lines = readFileSync(new URL("../calibration/fits.csv", import.meta.url), "utf8")
    .trim()
    .split("\n");
  const head = lines[0].split(",");
  for (const line of lines.slice(1)) {
    const f = Object.fromEntries(line.split(",").map((v, i) => [head[i], v]));
    const N = +f.N;
    scenarios.push({
      ...base,
      name: `${f.dataset} ${f.run}`,
      N,
      p: +f.relevant / N,
      auc: +f.own_auc,
      sigma: +f.own_sigma,
      hardShare: +f.own_share,
      hardAuc: +f.own_hard_auc,
      sample: Math.min(+f.random_start, N),
      step: defaultStep(N),
    });
  }
}

console.log(
  "scenario,R,rule,runs,miss,recall_median,recall_p5,saved_median,extra_median,ms_per_run",
);
let seed = 1;
for (const S of scenarios) {
  const { R, out } = scenario(S, seed++);
  for (const rule of rules) {
    const o = out[rule];
    console.log(
      [
        S.name,
        R,
        rule,
        runs,
        (o.miss / runs).toFixed(4),
        quantile(o.recall, 0.5).toFixed(4),
        quantile(o.recall, 0.05).toFixed(4),
        quantile(o.saved, 0.5).toFixed(4),
        quantile(o.extra, 0.5),
        (o.ms / runs).toFixed(1),
      ].join(","),
    );
  }
}
