// The buscar stopping criterion for prioritised screening (Callaghan & Müller-Hansen 2020).
// The functions follow buscarpy for bias = 1; test/conformance.json holds buscarpy's values.
import { hypergeomLogcdf } from "./hypergeom.mjs";

/**
 * Screening decisions in the order the records were screened:
 * 1 or true for a relevant record, 0 or false for an irrelevant one.
 *
 * @typedef {ArrayLike<number | boolean>} Labels
 */

/** @param {number} bias */
function checkBias(bias) {
  if (bias !== 1) {
    throw new RangeError(
      `bias must be 1; the biased-urn criterion (bias ${bias}) is only in buscarpy`,
    );
  }
}

/** @param {number} recallTarget */
function checkRecallTarget(recallTarget) {
  if (!(recallTarget > 0 && recallTarget <= 1)) {
    throw new RangeError(`recallTarget must be in (0, 1]; got ${recallTarget}`);
  }
}

/**
 * @param {string} name
 * @param {number} value
 * @param {number} min
 * @param {number} max
 */
function checkCount(name, value, min, max) {
  if (!Number.isInteger(value) || value < min || value > max) {
    throw new RangeError(`${name} must be an integer from ${min} to ${max}; got ${value}`);
  }
}

/**
 * @param {Labels} labels
 * @param {number} N
 * @returns {Uint8Array}
 */
function toLabels(labels, N) {
  const out = new Uint8Array(labels.length);
  for (let i = 0; i < labels.length; i++) {
    const v = Number(labels[i]);
    if (v !== 0 && v !== 1) {
      throw new TypeError(`labels must be 0, 1, false or true; got ${labels[i]} at index ${i}`);
    }
    out[i] = v;
  }
  if (out.length === 0) throw new RangeError("labels must hold at least one screened record");
  checkCount("N", N, out.length, Number.MAX_SAFE_INTEGER);
  return out;
}

/**
 * Minimum p over the urns made of the last screened records.
 *
 * Each urn is tested as a sample drawn from itself plus the unscreened records.
 * An urn is only evaluated where its next older record is relevant, or where it
 * holds the whole sequence, since extending an urn over an older irrelevant
 * record never raises p and over an older relevant record never lowers it.
 * Where an urn's population is smaller than the number of relevant records h0
 * puts in it, h0 is impossible and p is 0.
 *
 * @param {Uint8Array} labels
 * @param {number} N
 * @param {number} recallTarget
 * @returns {number}
 */
function h0(labels, N, recallTarget) {
  const n = labels.length;
  let rSeen = 0;
  for (let i = 0; i < n; i++) rSeen += labels[i];
  let rUrn = 0;
  let best = Infinity;
  for (let size = 1; size <= n; size++) {
    rUrn += labels[n - size];
    const kHat = Math.floor(rSeen / recallTarget + 1 - (rSeen - rUrn));
    const population = N - (n - size);
    if (kHat > population) return 0;
    if (size === n || labels[n - size - 1] === 1) {
      best = Math.min(best, Math.exp(hypergeomLogcdf(rUrn, population, kHat, size)));
    }
  }
  return best;
}

/**
 * p-value for h0, the hypothesis that the recall target has been missed.
 *
 * Mirrors `buscarpy.calculate_h0`. Screening can stop once p is below
 * 1 - the confidence level.
 *
 * @param {Labels} labels Screening decisions so far, in screening order.
 * @param {number} N Number of records to be screened in total, including those not yet screened.
 * @param {number} [recallTarget=0.95] Share of relevant records to be found.
 * @param {number} [bias=1] Only 1 is supported.
 * @returns {number}
 */
export function calculateH0(labels, N, recallTarget = 0.95, bias = 1) {
  checkBias(bias);
  checkRecallTarget(recallTarget);
  return h0(toLabels(labels, N), N, recallTarget);
}

/**
 * p-values for h0 over recall targets from 0.99 downwards in steps of 0.005,
 * up to and including the first target with p below 0.01.
 *
 * Mirrors `buscarpy.recall_frontier`, with the keys in camelCase.
 *
 * @param {Labels} labels Screening decisions so far, in screening order.
 * @param {number} N Number of records to be screened in total.
 * @param {number} [bias=1] Only 1 is supported.
 * @returns {{recallTarget: number[], p: number[]}}
 */
export function recallFrontier(labels, N, bias = 1) {
  checkBias(bias);
  const l = toLabels(labels, N);
  const recallTarget = [];
  const p = [];
  let target = 0.99;
  while (target > 0) {
    const pTarget = h0(l, N, target);
    p.push(pTarget);
    recallTarget.push(target);
    target -= 0.005;
    if (pTarget < 0.01) break;
  }
  return { recallTarget, p };
}

/**
 * p-values for h0 after every `batchSize` records and after the last record,
 * up to and including the first p below 1 - `confidenceLevel`.
 *
 * Mirrors `buscarpy.retrospective_h0`, with the keys in camelCase.
 *
 * @param {Labels} labels Screening decisions, in screening order.
 * @param {number} N Number of records to be screened in total.
 * @param {number} [recallTarget=0.95] Share of relevant records to be found.
 * @param {number} [bias=1] Only 1 is supported.
 * @param {number} [batchSize=1000] Records screened between tests.
 * @param {number} [confidenceLevel=0.95] Confidence level at which testing stops.
 * @returns {{batchSizes: number[], p: number[]}}
 */
export function retrospectiveH0(
  labels,
  N,
  recallTarget = 0.95,
  bias = 1,
  batchSize = 1000,
  confidenceLevel = 0.95,
) {
  checkBias(bias);
  checkRecallTarget(recallTarget);
  checkCount("batchSize", batchSize, 1, Number.MAX_SAFE_INTEGER);
  const l = toLabels(labels, N);
  const batchSizes = [];
  for (let b = batchSize; b < l.length; b += batchSize) batchSizes.push(b);
  batchSizes.push(l.length);
  const p = [];
  for (const b of batchSizes) {
    const pBatch = h0(l.subarray(0, b), N, recallTarget);
    p.push(pBatch);
    if (pBatch < 1 - confidenceLevel) break;
  }
  return { batchSizes: batchSizes.slice(0, p.length), p };
}

/**
 * p-value for h0 from the run of irrelevant records at the end of screening.
 *
 * This is the test of the buscar web calculator: the run is treated as a sample
 * drawn from itself plus the unscreened records. It is the term of
 * `calculateH0` for the urn holding the run, so it is never below
 * `calculateH0` for the same screening.
 *
 * @param {number} N Number of records to be screened in total.
 * @param {number} screened Number of records screened so far.
 * @param {number} relevant Number of relevant records found so far.
 * @param {number} run Number of irrelevant records screened since the last relevant one.
 * @param {number} [recallTarget=0.95] Share of relevant records to be found.
 * @returns {number}
 */
export function irrelevantRunH0(N, screened, relevant, run, recallTarget = 0.95) {
  checkRecallTarget(recallTarget);
  checkCount("N", N, 1, Number.MAX_SAFE_INTEGER);
  checkCount("screened", screened, 0, N);
  checkCount("relevant", relevant, 0, screened);
  checkCount("run", run, 0, screened - relevant);
  const kHat = Math.floor(relevant / recallTarget + 1 - relevant);
  const population = N - screened + run;
  if (kHat > population) return 0;
  return Math.exp(hypergeomLogcdf(0, population, kHat, run));
}

/**
 * Threshold a with a = alpha (1 - a^(1/K)), for alpha in (0, 1) and K >= 1.
 * a is the root of an increasing function of a on (0, alpha), found by bisection.
 *
 * @param {number} K
 * @param {number} alpha
 * @returns {number}
 */
function levelSplit(K, alpha) {
  let lo = 0;
  let hi = alpha;
  for (let i = 0; i < 100; i++) {
    const mid = (lo + hi) / 2;
    if (mid < alpha * (1 - mid ** (1 / K))) lo = mid;
    else hi = mid;
  }
  return lo;
}

/**
 * Threshold for `irrelevantRunH0` under the corrected test.
 *
 * The corrected test stops when `irrelevantRunH0` is below a, where
 * a = alpha (1 - a^(1/K)), alpha is 1 - `confidenceLevel` and K is the number of
 * relevant records missed under h0. Each relevant record found starts a new run,
 * and the chances that the runs stop below the recall target sum to at most alpha,
 * whenever each record screened is at least as likely to be relevant as the
 * records left on average.
 *
 * @param {number} relevant Number of relevant records found so far.
 * @param {number} [recallTarget=0.95] Share of relevant records to be found.
 * @param {number} [confidenceLevel=0.95] Confidence level of the test.
 * @returns {number}
 */
export function irrelevantRunThreshold(relevant, recallTarget = 0.95, confidenceLevel = 0.95) {
  checkRecallTarget(recallTarget);
  checkCount("relevant", relevant, 0, Number.MAX_SAFE_INTEGER);
  if (!(confidenceLevel > 0 && confidenceLevel < 1)) {
    throw new RangeError(`confidenceLevel must be in (0, 1); got ${confidenceLevel}`);
  }
  const kHat = Math.floor(relevant / recallTarget + 1 - relevant);
  return levelSplit(kHat, 1 - confidenceLevel);
}
