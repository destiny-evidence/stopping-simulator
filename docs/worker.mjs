// Runs simulated reviews and posts the accumulated stopping points as they come in.
import { makeRoc } from "./calc.mjs";
import { defaultStep, makeRng, sampleRelevantPositions, stopPoint } from "./sim.mjs";

self.onmessage = ({ data: P }) => {
  const roc = makeRoc(P.model, P.auc, P.sigma);
  const rng = makeRng(P.seed);
  const step = P.step || defaultStep(P.N);
  const screened = [];
  const found = [];
  let lastPost = performance.now();
  for (let i = 0; i < P.runs; i++) {
    const positions = sampleRelevantPositions(P.N, P.p, roc, rng);
    const s = stopPoint(positions, P.N, P.tau, P.alpha, step);
    screened.push(s.screened);
    found.push(s.found);
    const now = performance.now();
    if (i + 1 === P.runs || i + 1 === 10 || now - lastPost > 100) {
      self.postMessage({ screened, found, done: i + 1 });
      lastPost = now;
    }
  }
};
