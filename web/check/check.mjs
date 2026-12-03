// Logic of the check page: input validation, the test on the run of irrelevant records
// at the original or the corrected threshold, and the sentences that report it.
import { irrelevantRunH0, irrelevantRunThreshold } from "../buscar/index.mjs";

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

/** A threshold for p to three significant digits: "0.05" or "0.0233". */
export const thresholdText = (a) => fmt(Number(a.toPrecision(3)));

/**
 * Threshold for p at a recall target, as a share: the significance level for the original
 * criterion, and the lower threshold of `irrelevantRunThreshold` for the corrected one.
 * @param {Inputs} v
 * @param {number} recallTarget
 * @param {"original" | "corrected"} test
 */
export const thresholdAt = (v, recallTarget, test) =>
  test === "corrected"
    ? irrelevantRunThreshold(v.relevant, recallTarget, v.conf / 100)
    : alphaOf(v.conf);

/**
 * Fewest relevant records left unfound that would put recall below the target,
 * computed as `irrelevantRunH0` does.
 */
export const missedUnderH0 = (relevant, recallTarget) =>
  Math.floor(relevant / recallTarget + 1 - relevant);

/**
 * The test on the run of irrelevant records for valid inputs.
 * @param {Inputs} v
 * @param {"original" | "corrected"} [test]
 */
export function runTest(v, test = "original") {
  const recallTarget = v.tau / 100;
  const missed = missedUnderH0(v.relevant, recallTarget);
  const population = v.N - v.screened + v.run;
  const p = irrelevantRunH0(v.N, v.screened, v.relevant, v.run, recallTarget);
  const alpha = alphaOf(v.conf);
  const threshold = thresholdAt(v, recallTarget, test);
  return { p, alpha, threshold, stop: p < threshold, missed, population };
}

/**
 * Number of further records that, all irrelevant, would bring p below the threshold.
 * Returns 0 when p is below the threshold already.
 * @param {Inputs} v
 * @param {"original" | "corrected"} [test]
 */
export function furtherRecords(v, test = "original") {
  const { threshold } = runTest(v, test);
  const p = (x) => irrelevantRunH0(v.N, v.screened + x, v.relevant, v.run + x, v.tau / 100);
  if (p(0) < threshold) return 0;
  // p falls as the run grows and is 0 once every record is screened.
  let lo = 0;
  let hi = v.N - v.screened;
  while (hi - lo > 1) {
    const mid = Math.floor((lo + hi) / 2);
    if (p(mid) < threshold) hi = mid;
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
 * @param {"original" | "corrected"} [test]
 */
export function verdictSentence(v, test = "original") {
  const { p, threshold, stop } = runTest(v, test);
  const h0 = `the null hypothesis that recall is below ${fmt(v.tau)}%`;
  const level = `at a ${fmt(v.conf)}% confidence level`;
  const below = `${test === "corrected" ? "the corrected threshold of " : ""}${thresholdText(threshold)}`;
  return stop
    ? `Screening can stop. With ${pText(p)}, below ${below}, ${h0} is rejected ${level}.`
    : `Screening should continue. With ${pText(p)}, not below ${below}, ${h0} cannot be rejected ${level}.`;
}

/**
 * Sentence on how the corrected threshold is set, for valid inputs.
 * @param {Inputs} v
 */
export function thresholdSentence(v) {
  const { alpha, threshold, missed } = runTest(v, "corrected");
  return (
    `The corrected threshold ${thresholdText(threshold)} is the value of a that solves ` +
    `a = ${fmt(alpha)} × (1 − a^(1/${fmt(missed)})), where ${fmt(missed)} is the number of ` +
    `relevant records missed under the null hypothesis. ` +
    `Each relevant record found starts a new run of irrelevant records, ` +
    `and with this threshold the chances that the runs of a screening stop below the target ` +
    `sum to at most ${fmt(alpha)}.`
  );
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
 * @param {"original" | "corrected"} [test]
 */
export function methodsSentence(v, test = "original") {
  const { p, alpha, threshold, stop, missed } = runTest(v, test);
  const corrected =
    test === "corrected"
      ? `Because each relevant record found starts a new run, we tested p against ` +
        `the corrected threshold a = ${thresholdText(threshold)}, ` +
        `which solves a = ${fmt(alpha)} × (1 − a^(1/${fmt(missed)})) ` +
        `for the ${fmt(missed)} relevant record${missed === 1 ? "" : "s"} missed under the null hypothesis. `
      : "";
  return (
    `After screening ${fmt(v.screened)} of ${fmt(v.N)} records, ` +
    `the last ${fmt(v.run)} of them irrelevant, we tested whether we had missed our recall target ` +
    `with the buscar stopping criterion (Callaghan and Müller-Hansen 2020), ` +
    `applied to the irrelevant records screened since the last relevant one. ` +
    corrected +
    `With ${pText(p)}, we ${stop ? "rejected" : "could not reject"} the null hypothesis ` +
    `that recall was below ${fmt(v.tau)}%, at a confidence level of ${fmt(v.conf)}%.`
  );
}

/** Lowest recall target in percent shown on the curve: 80, or lower to keep the target in view. */
export const curveStart = (tau) => Math.max(0, Math.min(80, Math.floor((tau - 5) / 10) * 10));

/**
 * p and its threshold for recall targets from `from` to 100% in steps of 0.1%, with the same counts.
 * @param {Inputs} v
 * @param {number} from
 * @param {"original" | "corrected"} [test]
 * @returns {[number, number, number][]} Recall target in percent, p and the threshold.
 */
export function pCurve(v, from, test = "original") {
  const out = [];
  for (let i = Math.max(1, Math.round(from * 10)); i <= 1000; i++) {
    const t = i / 1000;
    out.push([
      i / 10,
      irrelevantRunH0(v.N, v.screened, v.relevant, v.run, t),
      thresholdAt(v, t, test),
    ]);
  }
  return out;
}
