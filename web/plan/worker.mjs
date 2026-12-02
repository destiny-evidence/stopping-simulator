// Runs simulated reviews and posts the accumulated results as they come in.
import { makeRoc } from "./calc.mjs";
import { ruleStop } from "./rules.mjs";
import { defaultStep, makeRng, recallAt, sampleRelevantPositions } from "./sim.mjs";

// Depths, as numbers of records, at which each review's recall is recorded.
const curveDepths = (N) => Array.from({ length: 201 }, (_, i) => Math.round((i * N) / 200));

self.onmessage = ({ data: P }) => {
  const roc = makeRoc(P.model, P.auc, P.sigma, P.hardShare, P.hardAuc);
  const rng = makeRng(P.seed);
  const step = P.step || defaultStep(P.N);
  const depths = curveDepths(P.N);
  const screened = [];
  const found = [];
  const target = [];
  const curves = [];
  let lastPost = performance.now();
  for (let i = 0; i < P.runs; i++) {
    const positions = sampleRelevantPositions(P.N, P.p, roc, rng, P.sample);
    const s = ruleStop(P.rule ?? "buscar", positions, P.N, P.tau, P.alpha, step, P.sample, rng, {
      triggerP: P.triggerP,
      gridStarts: P.gridStarts,
    });
    screened.push(s.screened);
    found.push(s.found);
    target.push(s.target);
    curves.push(recallAt(s.positions, depths));
    const now = performance.now();
    if (i + 1 === P.runs || i + 1 === 10 || now - lastPost > 100) {
      self.postMessage({ screened, found, target, depths, curves, done: i + 1 });
      lastPost = now;
    }
  }
};
