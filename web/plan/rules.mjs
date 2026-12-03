// Stopping rules compared on the stopping simulations page.
// "buscar" is the criterion of buscarpy and "run" the test of the earlier web calculator;
// the others are candidate corrections for rankings whose last records are close to random.
import { hypergeomLogcdf } from "../buscar/hypergeom.mjs";
import { countBelow, minLogP, stopPoint, targetCount } from "./sim.mjs";

export const RULES = [
  "buscar",
  "run",
  "geometric",
  "grid",
  "trigger",
  "spent",
  "switch",
  "egrid",
  "etrigger",
];
export const TRIGGER_RULES = ["trigger", "spent", "switch", "etrigger"];
export const GRID_RULES = ["grid", "egrid"];

// buscar p below which the trigger rules fix their start, and the number of fixed window
// starts of the grid rules, evenly spaced from record 1.
export const DEFAULTS = { triggerP: 0.5, gridStarts: 20 };

// Mixture of alternatives in the e-values: each bets that the relevant records still missing
// are this share of those missing under the least favourable null, with these weights.
const BETS = [
  [0, 0.5],
  [0.5, 0.25],
  [0.75, 0.25],
];

// Share of 1 - the confidence level given to the k-th window after the trigger
// (k = 1, 2, ...) by "spent" and "etrigger"; the shares sum to 1.
export const spendShare = (k) => 1 / (k * (k + 1));

// log p of buscar's test on the window from record s (0-based) up to the first n records,
// with the window as a sample of itself and the unscreened records. As in minLogP,
// windows holding at least the number of relevant records expected under h0 return 0.
export function windowLogP(positions, n, N, tau, s) {
  const u = n - s;
  if (u < 1) return 0;
  const r = countBelow(positions, n);
  const i = countBelow(positions, s);
  const M = N - s;
  const k = r - i;
  const K = Math.min(Math.floor(r / tau + 1) - i, M);
  if (k * M >= u * K) return 0;
  return hypergeomLogcdf(k, M, K, u);
}

// First record of the run of irrelevant records that ends at record n - 1.
function runStart(positions, n) {
  const r = countBelow(positions, n);
  return r > 0 ? positions[r - 1] + 1 : 0;
}

// Number of relevant records missing under the least favourable null after finding r.
const missingUnderH0 = (r, tau) => Math.floor(r / tau + 1) - r;

// Upper bound on the chance that the irrelevant-run test, tested after every record at
// threshold thresholdOf(K), stops below the target when R records are relevant and each record is
// at least as likely to be relevant as the records left on average. The run after the r-th
// relevant record, r below the target, stops with chance at most a^((R - r) / K_r) by
// Bernoulli's inequality, and the bound is the sum over those runs.
export function runErrorBound(thresholdOf, R, tau) {
  let sum = 0;
  for (let r = 1; r < targetCount(R, tau); r++) {
    const K = missingUnderH0(r, tau);
    sum += thresholdOf(K) ** ((R - r) / K);
  }
  return sum;
}

const geometricCache = new Map();

// Threshold a with a = alpha (1 - a^(1/K)), for a run after whose start the null misses K records.
// The run one record short of the target stops below it with chance at most a, and each relevant
// record further below multiplies that chance by a^(1/K), so the chances sum to at most alpha.
export function geometricAlpha(K, alpha) {
  const key = `${K} ${alpha}`;
  let a = geometricCache.get(key);
  if (a !== undefined) return a;
  let lo = 0;
  let hi = alpha;
  for (let it = 0; it < 80; it++) {
    const mid = (lo + hi) / 2;
    if (mid < alpha * (1 - mid ** (1 / K))) lo = mid;
    else hi = mid;
  }
  a = lo;
  geometricCache.set(key, a);
  return a;
}

// log n! for integers, cached.
const logFact = (() => {
  let table = new Float64Array([0, 0]);
  return (n) => {
    if (n >= table.length) {
      const bigger = new Float64Array(Math.max(n + 1, 2 * table.length));
      bigger.set(table);
      for (let i = table.length; i < bigger.length; i++) bigger[i] = bigger[i - 1] + Math.log(i);
      table = bigger;
    }
    return table[n];
  };
})();

// log probability of one particular sequence of u draws holding f relevant records,
// drawn without replacement from M records of which K are relevant.
const logSeqProb = (f, u, M, K) =>
  logFact(K) -
  logFact(K - f) +
  logFact(M - K) -
  logFact(M - K - u + f) -
  logFact(M) +
  logFact(M - u);

const logSumExp = (xs) => {
  const top = Math.max(...xs);
  if (top === -Infinity) return -Infinity;
  return top + Math.log(xs.reduce((sum, x) => sum + Math.exp(x - top), 0));
};

// Anytime-valid evidence against h0 for windows that start at chosen records.
// For a start s, the e-value is a mixture of predictable bets on the records after s, divided by
// the largest probability of those records under any number of relevant records that puts
// recall below the target. Each bet gives the next record a chance of being relevant equal to a
// share of the chance under the least favourable null, (relevant records missing) / (records left),
// so the e-value is a supermartingale whenever each record is at least as likely to be relevant
// as the records left on average.
export function makeEvidence(positions, N, tau) {
  const sums = BETS.map(() => new Float64Array(N + 1));
  let done = 0;
  let r = 0;
  const extend = (n) => {
    for (; done < n; done++) {
      const missing = Math.floor(r / tau) + 1 - r;
      const p0 = Math.min(1, missing / (N - done));
      const relevant = r < positions.length && positions[r] === done;
      for (let b = 1; b < BETS.length; b++) {
        const q = BETS[b][0] * p0;
        sums[b][done + 1] =
          sums[b][done] + (relevant ? Math.log(q) : Math.log1p(-Math.min(q, 1 - 1e-12)));
      }
      if (relevant) r++;
    }
  };
  // log e-value after n records for the window starting at record s.
  return (n, s) => {
    if (s >= n) return 0;
    extend(n);
    const rn = countBelow(positions, n);
    const rs = countBelow(positions, s);
    const f = rn - rs;
    const u = n - s;
    const M = N - s;
    const kMin = Math.floor(rn / tau) + 1 - rs;
    const kMax = M - (u - f);
    if (kMin > kMax) return Infinity;
    const kHat = Math.min(kMax, Math.max(kMin, Math.floor(((M + 1) * f) / u)));
    let logP = logSeqProb(f, u, M, kHat);
    if (kHat + 1 <= kMax) logP = Math.max(logP, logSeqProb(f, u, M, kHat + 1));
    const logQ = logSumExp(
      BETS.map(([c, w], b) => {
        if (c === 0) return f === 0 ? Math.log(w) : -Infinity;
        return Math.log(w) + sums[b][n] - sums[b][s];
      }),
    );
    return logQ - logP;
  };
}

// Draws the positions of the relevant records at or after record `from` again, uniformly
// over the records from there to the end, as when the rest is screened in random order.
function reshuffleFrom(positions, from, N, rng) {
  const keep = countBelow(positions, from);
  const out = new Int32Array(positions.length);
  out.set(positions.subarray(0, keep));
  let need = positions.length - keep;
  let filled = keep;
  for (let t = from; t < N && need > 0; t++) {
    if (rng() * (N - t) < need) {
      out[filled++] = t;
      need--;
    }
  }
  return out;
}

// Returns a function of n, the number of records screened, that is true when the rule stops.
// It is called with increasing n, and may replace state.positions ("switch").
function makeTest(rule, state, N, tau, alpha, rng, opts) {
  const { triggerP, gridStarts } = { ...DEFAULTS, ...opts };
  const logAlpha = Math.log(alpha);
  const logTrigger = Math.log(triggerP);
  const grid = Array.from({ length: gridStarts }, (_, j) => Math.floor((j * N) / gridStarts));
  // Record after which the trigger fired, or null.
  let start = null;
  const triggered = (n) => {
    if (start === null && minLogP(state.positions, n, N, tau, logTrigger) < logTrigger) start = n;
    return start !== null && start < n;
  };
  // Starts of the windows after the trigger: the trigger, then the record after each relevant one.
  const startsSinceTrigger = (n) => {
    const from = countBelow(state.positions, start);
    const to = countBelow(state.positions, n);
    const starts = [start];
    for (let i = from; i < to; i++) starts.push(state.positions[i] + 1);
    return starts;
  };
  switch (rule) {
    case "run":
      return (n) => windowLogP(state.positions, n, N, tau, runStart(state.positions, n)) < logAlpha;
    case "geometric":
      return (n) => {
        const K = missingUnderH0(countBelow(state.positions, n), tau);
        const logA = Math.log(geometricAlpha(K, alpha));
        return windowLogP(state.positions, n, N, tau, runStart(state.positions, n)) < logA;
      };
    case "grid": {
      const logA = Math.log(alpha / gridStarts);
      return (n) => grid.some((s) => s < n && windowLogP(state.positions, n, N, tau, s) < logA);
    }
    case "trigger":
      return (n) => triggered(n) && windowLogP(state.positions, n, N, tau, start) < logAlpha;
    case "spent":
      return (n) => {
        if (!triggered(n)) return false;
        const k = startsSinceTrigger(n).length;
        const s = Math.max(start, runStart(state.positions, n));
        return windowLogP(state.positions, n, N, tau, s) < Math.log(alpha * spendShare(k));
      };
    case "switch":
      return (n) => {
        if (start === null) {
          if (minLogP(state.positions, n, N, tau, logTrigger) < logTrigger) {
            start = n;
            state.positions = reshuffleFrom(state.positions, n, N, rng);
          }
          return false;
        }
        return windowLogP(state.positions, n, N, tau, start) < logAlpha;
      };
    case "egrid": {
      const evidence = makeEvidence(state.positions, N, tau);
      const logW = -Math.log(gridStarts);
      return (n) => logSumExp(grid.map((s) => logW + evidence(n, s))) >= -logAlpha;
    }
    case "etrigger": {
      const evidence = makeEvidence(state.positions, N, tau);
      return (n) => {
        if (!triggered(n)) return false;
        const starts = startsSinceTrigger(n);
        // Windows not yet started count with their weight, as e-values of 1.
        const terms = starts.map((s, i) => Math.log(spendShare(i + 1)) + evidence(n, s));
        terms.push(-Math.log(starts.length + 1));
        return logSumExp(terms) >= -logAlpha;
      };
    }
    default:
      throw new RangeError(`unknown rule ${rule}`);
  }
}

// As stopPoint in sim.mjs, for any rule in RULES, with options as in DEFAULTS. Also returns the
// positions of the relevant records in the order screened, which "switch" changes after its trigger.
export function ruleStop(
  rule,
  positions,
  N,
  tau,
  alpha,
  step,
  sample = 0,
  rng = Math.random,
  opts = {},
) {
  if (rule === "buscar") return { ...stopPoint(positions, N, tau, alpha, step, sample), positions };
  const state = { positions };
  const test = makeTest(rule, state, N, tau, alpha, rng, opts);
  let n = sample || step;
  for (; ; n += step) {
    if (n > N) n = N;
    if (test(n) || n === N) break;
  }
  const pos = state.positions;
  const need = targetCount(pos.length, tau);
  return {
    screened: n,
    found: countBelow(pos, n),
    target: need > 0 ? pos[need - 1] + 1 : 0,
    positions: pos,
  };
}
