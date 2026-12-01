// Logic of the check page: input validation, the test on the run of irrelevant records,
// and the sentences that report it.
import { irrelevantRunH0 } from "../buscar/index.mjs";

export const CITATION =
  "Callaghan, M. W. and Müller-Hansen, F. (2020). " +
  "Statistical stopping criteria for automated screening in systematic reviews. " +
  "Systematic Reviews 9, 273. https://doi.org/10.1186/s13643-020-01521-4";

/**
 * @typedef {object} Inputs
 * @property {number} N Records to be screened in total.
 * @property {number} screened Records screened so far.
 * @property {number} relevant Relevant records found so far.
 * @property {number} run Irrelevant records screened since the last relevant one.
 * @property {number} tau Recall target in percent.
 * @property {number} conf Confidence level in percent.
 */

export const FIELDS = /** @type {const} */ (["N", "screened", "relevant", "run", "tau", "conf"]);

export const fmt = (x) => x.toLocaleString("en-GB", { maximumFractionDigits: 6 });

/**
 * Reads the inputs from form values, with NaN for empty or non-numeric values.
 * @param {Record<string, string>} values
 * @returns {Inputs}
 */
export function parse(values) {
  const num = (s) => (s === undefined || String(s).trim() === "" ? Number.NaN : Number(s));
  return /** @type {Inputs} */ (Object.fromEntries(FIELDS.map((f) => [f, num(values[f])])));
}

/**
 * Checks each input, and the counts against each other.
 * A count is checked against another only when the other is valid.
 * @param {Inputs} v
 * @returns {Partial<Record<keyof Inputs, string>>} A message for each invalid input.
 */
export function validate(v) {
  /** @type {Partial<Record<keyof Inputs, string>>} */
  const errors = {};
  const count = (name, min, max, tooMany) => {
    const x = v[name];
    if (Number.isNaN(x)) errors[name] = "Enter a number.";
    else if (!Number.isInteger(x) || x < min) errors[name] = `Enter a whole number from ${min} up.`;
    else if (max !== undefined && x > max) errors[name] = tooMany;
  };
  count("N", 1);
  count("screened", 0, errors.N ? undefined : v.N, `There are ${fmt(v.N)} records in total.`);
  count(
    "relevant",
    0,
    errors.screened ? undefined : v.screened,
    `Only ${fmt(v.screened)} records have been screened.`,
  );
  count(
    "run",
    0,
    errors.screened || errors.relevant ? undefined : v.screened - v.relevant,
    `Only ${fmt(v.screened - v.relevant)} screened records are irrelevant.`,
  );
  const percent = (name, ok, message) => {
    if (Number.isNaN(v[name])) errors[name] = "Enter a number.";
    else if (!ok(v[name])) errors[name] = message;
  };
  percent("tau", (x) => x > 0 && x <= 100, "Enter a target above 0% and up to 100%.");
  percent("conf", (x) => x > 0 && x < 100, "Enter a level above 0% and below 100%.");
  return errors;
}

/** Significance level for a confidence level in percent, without floating-point noise. */
export const alphaOf = (conf) => Number((1 - conf / 100).toFixed(10));

/**
 * Fewest relevant records left unfound that would put recall below the target,
 * computed as `irrelevantRunH0` does.
 */
export const missedUnderH0 = (relevant, recallTarget) =>
  Math.floor(relevant / recallTarget + 1 - relevant);

/**
 * The test on the run of irrelevant records for valid inputs.
 * @param {Inputs} v
 */
export function runTest(v) {
  const recallTarget = v.tau / 100;
  const missed = missedUnderH0(v.relevant, recallTarget);
  const population = v.N - v.screened + v.run;
  const p = irrelevantRunH0(v.N, v.screened, v.relevant, v.run, recallTarget);
  const alpha = alphaOf(v.conf);
  return { p, alpha, stop: p < alpha, missed, population };
}

/**
 * Number of further records that, all irrelevant, would bring p below alpha.
 * Returns 0 when p is below alpha already.
 * @param {Inputs} v
 */
export function furtherRecords(v) {
  const alpha = alphaOf(v.conf);
  const p = (x) => irrelevantRunH0(v.N, v.screened + x, v.relevant, v.run + x, v.tau / 100);
  if (p(0) < alpha) return 0;
  // p falls as the run grows and is 0 once every record is screened.
  let lo = 0;
  let hi = v.N - v.screened;
  while (hi - lo > 1) {
    const mid = Math.floor((lo + hi) / 2);
    if (p(mid) < alpha) hi = mid;
    else lo = mid;
  }
  return hi;
}

/** p as text: "p = 0.564", "p = 0.0123", "p < 0.001" or "p = 0". */
export function pText(p) {
  if (p === 0) return "p = 0";
  if (p < 0.001) return "p < 0.001";
  return `p = ${Number(p.toPrecision(3))}`;
}

/** p as a value for display: "0.564", "< 0.001" or "0". */
export const pValue = (p) => pText(p).replace(/^p = /, "").replace(/^p /, "");

/**
 * The verdict on the recall target set in advance, for valid inputs.
 * @param {Inputs} v
 */
export function verdictSentence(v) {
  const { p, alpha, stop } = runTest(v);
  const h0 = `the null hypothesis that recall is below ${fmt(v.tau)}%`;
  const level = `at a ${fmt(v.conf)}% confidence level`;
  return stop
    ? `Screening can stop. With ${pText(p)}, below ${fmt(alpha)}, ${h0} is rejected ${level}.`
    : `Screening should continue. With ${pText(p)}, not below ${fmt(alpha)}, ${h0} cannot be rejected ${level}.`;
}

/**
 * Sentence on what p measures, for valid inputs.
 * @param {Inputs} v
 */
export function urnSentence(v) {
  const { missed, population } = runTest(v);
  const total = v.relevant + missed;
  const short =
    `Under the null hypothesis, at least ${fmt(missed)} relevant record${missed === 1 ? " is" : "s are"} missed, ` +
    `giving a recall of ${fmt(v.relevant)} of ${fmt(total)}, below ${fmt(v.tau)}%.`;
  if (missed > population) {
    return (
      `${short} Only ${fmt(population)} records are unscreened or in the run since the last relevant one, ` +
      `too few to hold them, so p is 0.`
    );
  }
  if (v.run === 0) {
    return `${short} The last screened record was relevant, so the run of irrelevant records is empty and p is 1.`;
  }
  return (
    `${short} p is the probability that a random sample of ${fmt(v.run)} records, drawn without replacement ` +
    `from ${fmt(population)} records, contains none of them (hypergeometric distribution). ` +
    `The sample is the run of irrelevant records since the last relevant one, ` +
    `and the ${fmt(population)} records are the run and the ${fmt(v.N - v.screened)} records not yet screened.`
  );
}

/**
 * A sentence for the methods section of a review, for valid inputs.
 * @param {Inputs} v
 */
export function methodsSentence(v) {
  const { p, stop } = runTest(v);
  return (
    `After screening ${fmt(v.screened)} of ${fmt(v.N)} records, ` +
    `the last ${fmt(v.run)} of them irrelevant, we tested whether we had missed our recall target ` +
    `with the buscar stopping criterion (Callaghan and Müller-Hansen 2020), ` +
    `applied to the irrelevant records screened since the last relevant one. ` +
    `With ${pText(p)}, we ${stop ? "rejected" : "could not reject"} the null hypothesis ` +
    `that recall was below ${fmt(v.tau)}%, at a confidence level of ${fmt(v.conf)}%.`
  );
}

/** Lowest recall target in percent shown on the curve: 80, or lower to keep the target in view. */
export const curveStart = (tau) => Math.max(0, Math.min(80, Math.floor((tau - 5) / 10) * 10));

/**
 * p for recall targets from `from` to 100% in steps of 0.1%, with the same counts.
 * @param {Inputs} v
 * @param {number} from
 * @returns {[number, number][]} Pairs of recall target in percent and p.
 */
export function pCurve(v, from) {
  const out = [];
  for (let i = Math.max(1, Math.round(from * 10)); i <= 1000; i++) {
    out.push([i / 10, irrelevantRunH0(v.N, v.screened, v.relevant, v.run, i / 1000)]);
  }
  return out;
}
