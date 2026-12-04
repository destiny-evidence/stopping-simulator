// Hypergeometric log-CDF.
// Mirrors `hypergeom_logcdf` in site/src/stopping_sim/theory.py.

// log Gamma(x) for x >= 0.5 (Lanczos, g = 7).
const LANCZOS = [
  0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
  -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6,
  1.5056327351493116e-7,
];

/**
 * @param {number} x
 * @returns {number}
 */
function lgamma(x) {
  x -= 1;
  let a = LANCZOS[0];
  const t = x + 7.5;
  for (let i = 1; i < 9; i++) a += LANCZOS[i] / (x + i);
  return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(a);
}

/**
 * @param {number} n
 * @param {number} k
 * @returns {number}
 */
const logComb = (n, k) => lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1);

/**
 * log P(X <= k) for X ~ Hypergeometric(population M, K successes, n draws).
 *
 * @param {number} k
 * @param {number} M
 * @param {number} K
 * @param {number} n
 * @returns {number}
 */
export function hypergeomLogcdf(k, M, K, n) {
  const lo = Math.max(0, n - (M - K));
  const hi = Math.min(K, n);
  if (k < lo) return -Infinity;
  if (k >= hi) return 0;
  const mode = Math.floor(((n + 1) * (K + 1)) / (M + 2));
  if (k < mode) {
    // Terms decrease from k downwards.
    const logT = logComb(K, k) + logComb(M - K, n - k) - logComb(M, n);
    let total = 1;
    let t = 1;
    for (let i = k; i > lo; i--) {
      t *= (i * (M - K - n + i)) / ((K - i + 1) * (n - i + 1));
      total += t;
      if (t < total * 1e-17) break;
    }
    return logT + Math.log(total);
  }
  // Terms decrease from k + 1 upwards; take the complement of the upper tail.
  const j = k + 1;
  const logT = logComb(K, j) + logComb(M - K, n - j) - logComb(M, n);
  let total = 1;
  let t = 1;
  for (let i = j; i < hi; i++) {
    t *= ((K - i) * (n - i)) / ((i + 1) * (M - K - n + i + 1));
    total += t;
    if (t < total * 1e-17) break;
  }
  return Math.log1p(-Math.min(1, Math.exp(logT) * total));
}
