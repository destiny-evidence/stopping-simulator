// Monte Carlo simulation of prioritised screening stopped with the buscar criterion.
// Mirrors src/stopping_sim/sim.py; random streams differ between the two.
import { hypergeomLogcdf } from "./calc.mjs";

// Seeded uniform generator on [0, 1) (sfc32 seeded by splitmix32).
export function makeRng(seed) {
  let s = seed >>> 0;
  const split = () => {
    s = (s + 0x9e3779b9) >>> 0;
    let z = s;
    z = Math.imul(z ^ (z >>> 16), 0x85ebca6b);
    z = Math.imul(z ^ (z >>> 13), 0xc2b2ae35);
    return (z ^ (z >>> 16)) >>> 0;
  };
  let a = split(), b = split(), c = split(), d = split();
  return () => {
    const t = (((a + b) >>> 0) + d) >>> 0;
    d = (d + 1) >>> 0;
    a = b ^ (b >>> 9);
    b = (c + (c << 3)) >>> 0;
    c = (c << 21) | (c >>> 11);
    c = (c + t) >>> 0;
    return t / 4294967296;
  };
}

const lgammaInt = (() => {
  const cache = [0, 0];
  return (n) => {
    // log Gamma(n) for integer n >= 1, cached.
    for (let i = cache.length; i <= n; i++) cache.push(cache[i - 1] + Math.log(i - 1));
    return cache[n];
  };
})();

// Binomial variate (Devroye's geometric method for small n*p, Hörmann's BTRS
// otherwise), as in Python's random.binomialvariate.
export function binomial(rng, n, p) {
  if (p <= 0 || n === 0) return 0;
  if (p >= 1) return n;
  if (n === 1) return rng() < p ? 1 : 0;
  if (p > 0.5) return n - binomial(rng, n, 1 - p);
  if (n * p < 10) {
    let x = 0, y = 0;
    const c = Math.log2(1 - p);
    if (!c) return 0;
    for (;;) {
      const u = rng();
      if (u === 0) continue;
      y += Math.floor(Math.log2(u) / c) + 1;
      if (y > n) return x;
      x += 1;
    }
  }
  const spq = Math.sqrt(n * p * (1 - p));
  const b = 1.15 + 2.53 * spq;
  const a = -0.0873 + 0.0248 * b + 0.01 * p;
  const c = n * p + 0.5;
  const vr = 0.92 - 4.2 / b;
  const alpha = (2.83 + 5.1 / b) * spq;
  const lpq = Math.log(p / (1 - p));
  const m = Math.floor((n + 1) * p);
  const h = lgammaInt(m + 1) + lgammaInt(n - m + 1);
  for (;;) {
    const u = rng() - 0.5;
    const us = 0.5 - Math.abs(u);
    if (us === 0) continue;
    const k = Math.floor((2 * a / us + b) * u + c);
    if (k < 0 || k > n) continue;
    let v = rng();
    if (us >= 0.07 && v <= vr) return k;
    v *= alpha / (a / (us * us) + b);
    if (Math.log(v) <= h - lgammaInt(k + 1) - lgammaInt(n - k + 1) + (k - m) * lpq) return k;
  }
}

const openUniform = (rng) => {
  for (;;) {
    const u = rng();
    if (u > 0) return u;
  }
};

// Screening positions (0-based) of the relevant records in one simulated ranking.
export function sampleRelevantPositions(N, p, roc, rng) {
  const R = Math.floor(N * p + 0.5);
  const fs = new Float64Array(R);
  for (let i = 0; i < R; i++) fs[i] = Math.min(1, Math.max(0, roc.fprAt(openUniform(rng))));
  fs.sort();
  const positions = new Int32Array(R);
  let remaining = N - R;
  let above = 0;
  let prev = 0;
  for (let i = 0; i < R; i++) {
    const q = prev >= 1 ? 0 : Math.min(1, Math.max(0, (fs[i] - prev) / (1 - prev)));
    const c = binomial(rng, remaining, q);
    above += c;
    remaining -= c;
    prev = fs[i];
    positions[i] = above + i;
  }
  return positions;
}

// Number of positions below n.
function countBelow(positions, n) {
  let lo = 0, hi = positions.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (positions[mid] < n) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

// log of buscarpy.calculate_h0 after screening the first n records (exact below log 0.5).
export function minLogP(positions, n, N, tau, stopBelow = -Infinity) {
  const r = countBelow(positions, n);
  const kTotal = Math.floor(r / tau + 1);
  let best = 0;
  for (let i = 0; i <= r; i++) {
    const s = i === 0 ? 0 : positions[i - 1] + 1;
    const u = n - s;
    if (u < 1) continue;
    const M = N - s;
    const k = r - i;
    const K = Math.min(kTotal - i, M);
    if (k * M >= u * K) continue;
    best = Math.min(best, hypergeomLogcdf(k, M, K, u));
    if (best < stopBelow) break;
  }
  return best;
}

export const defaultStep = (N) => Math.max(1, Math.ceil(N / 500));

// Records screened and relevant records found when the criterion first rejects.
export function stopPoint(positions, N, tau, alpha, step) {
  const logAlpha = Math.log(alpha);
  for (let n = step; ; n += step) {
    if (n > N) n = N;
    if (minLogP(positions, n, N, tau, logAlpha) < logAlpha) {
      return { screened: n, found: countBelow(positions, n) };
    }
    if (n === N) return { screened: N, found: positions.length };
  }
}
