// Closed-form and plug-in estimates of screening effort under the buscar criterion.
// Mirrors src/stopping_sim/theory.py; tests/js/calc.test.mjs checks the two agree.

// Standard normal CDF (Hart 1968, as given by West 2005).
export function normCdf(x) {
  const a = Math.abs(x);
  let c;
  if (a > 37) {
    c = 0;
  } else if (a < 7.07106781186547) {
    const e = Math.exp(-a * a / 2);
    let num = 3.52624965998911e-2 * a + 0.700383064443688;
    num = num * a + 6.37396220353165;
    num = num * a + 33.912866078383;
    num = num * a + 112.079291497871;
    num = num * a + 221.213596169931;
    num = num * a + 220.206867912376;
    let den = 8.83883476483184e-2 * a + 1.75566716318264;
    den = den * a + 16.064177579207;
    den = den * a + 86.7807322029461;
    den = den * a + 296.564248779674;
    den = den * a + 637.333633378831;
    den = den * a + 793.826512519948;
    den = den * a + 440.413735824752;
    c = e * num / den;
  } else {
    const e = Math.exp(-a * a / 2);
    let b = a + 0.65;
    b = a + 4 / b;
    b = a + 3 / b;
    b = a + 2 / b;
    b = a + 1 / b;
    c = e / b / 2.506628274631;
  }
  return x > 0 ? 1 - c : c;
}

export function normPdf(x) {
  return Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI);
}

// Inverse standard normal CDF (Wichura 1988, AS241), as in Python's statistics module.
export function normInv(p) {
  const q = p - 0.5;
  if (Math.abs(q) <= 0.425) {
    const r = 0.180625 - q * q;
    const num = (((((((2.5090809287301226727e+3 * r +
      3.3430575583588128105e+4) * r +
      6.7265770927008700853e+4) * r +
      4.5921953931549871457e+4) * r +
      1.3731693765509461125e+4) * r +
      1.9715909503065514427e+3) * r +
      1.3314166789178437745e+2) * r +
      3.3871328727963666080e+0) * q;
    const den = (((((((5.2264952788528545610e+3 * r +
      2.8729085735721942674e+4) * r +
      3.9307895800092710610e+4) * r +
      2.1213794301586595867e+4) * r +
      5.3941960214247511077e+3) * r +
      6.8718700749205790830e+2) * r +
      4.2313330701600911252e+1) * r +
      1.0);
    return num / den;
  }
  let r = q <= 0 ? p : 1 - p;
  r = Math.sqrt(-Math.log(r));
  let num, den;
  if (r <= 5) {
    r -= 1.6;
    num = (((((((7.74545014278341407640e-4 * r +
      2.27238449892691845833e-2) * r +
      2.41780725177450611770e-1) * r +
      1.27045825245236838258e+0) * r +
      3.64784832476320460504e+0) * r +
      5.76949722146069140550e+0) * r +
      4.63033784615654529590e+0) * r +
      1.42343711074968357734e+0);
    den = (((((((1.05075007164441684324e-9 * r +
      5.47593808499534494600e-4) * r +
      1.51986665636164571966e-2) * r +
      1.48103976427480074590e-1) * r +
      6.89767334985100004550e-1) * r +
      1.67638483018380384940e+0) * r +
      2.05319162663775882187e+0) * r +
      1.0);
  } else {
    r -= 5;
    num = (((((((2.01033439929228813265e-7 * r +
      2.71155556874348757815e-5) * r +
      1.24266094738807843860e-3) * r +
      2.65321895265761230930e-2) * r +
      2.96560571828504891230e-1) * r +
      1.78482653991729133580e+0) * r +
      5.46378491116411436990e+0) * r +
      6.65790464350110377720e+0);
    den = (((((((2.04426310338993978564e-15 * r +
      1.42151175831644588870e-7) * r +
      1.84631831751005468180e-5) * r +
      7.86869131145613259100e-4) * r +
      1.48753612908506148525e-2) * r +
      1.36929880922735805310e-1) * r +
      5.99832206555887937690e-1) * r +
      1.0);
  }
  const x = num / den;
  return q < 0 ? -x : x;
}

// log Gamma(x) for x >= 0.5 (Lanczos, g = 7).
const LANCZOS = [
  0.99999999999980993, 676.5203681218851, -1259.1392167224028,
  771.32342877765313, -176.61502916214059, 12.507343278686905,
  -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7,
];
export function lgamma(x) {
  x -= 1;
  let a = LANCZOS[0];
  const t = x + 7.5;
  for (let i = 1; i < 9; i++) a += LANCZOS[i] / (x + i);
  return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(a);
}

// ROC curve TPR = 1 - (1 - FPR)^omega of buscar's biased-urn ranking model.
export function lehmann(omega) {
  return {
    tpr: (f) => 1 - (1 - f) ** omega,
    slope: (f) => omega * (1 - f) ** (omega - 1),
    fprAt: (tpr) => 1 - (1 - tpr) ** (1 / omega),
  };
}
lehmann.fromAuc = (auc) => lehmann(auc / (1 - auc));

// ROC curve for irrelevant scores N(0, 1) and relevant scores N(mu, sigma^2).
export function binormal(mu, sigma = 1) {
  return {
    tpr: (f) => (f <= 0 ? 0 : f >= 1 ? 1 : normCdf((mu + normInv(f)) / sigma)),
    slope: (f) => {
      const z = normInv(f);
      return normPdf((mu + z) / sigma) / (sigma * normPdf(z));
    },
    fprAt: (tpr) => normCdf(sigma * normInv(tpr) - mu),
  };
}
binormal.fromAuc = (auc, sigma = 1) =>
  binormal(normInv(auc) * Math.sqrt(1 + sigma ** 2), sigma);

const roundHalfUp = (x) => Math.floor(x + 0.5);

// FPR values at which the plug-in criterion is evaluated.
export function fprGrid() {
  const values = [];
  for (let i = 0; i <= 200; i++) values.push(10 ** (-6 + 6 * i / 200));
  for (let i = 0; i <= 300; i++) values.push(i / 300);
  return [...new Set(values)].sort((a, b) => a - b);
}

// Depth at which the ranking reaches recall tau.
export function oracle(p, roc, tau) {
  return { depth: p * tau + (1 - p) * roc.fprAt(tau), recall: tau };
}

// Stopping point of the criterion as the number of relevant records grows.
export function largeRLimit(p, roc, tau) {
  const stops = (f) => {
    const g = roc.tpr(f);
    const s = roc.slope(f);
    const x = p * g + (1 - p) * f;
    return s / (p * s + 1 - p) * (1 - x) < g * (1 - tau) / tau;
  };
  const grid = fprGrid();
  let prev = 0;
  for (const f of grid.slice(1, -1)) {
    if (stops(f)) {
      let lo = prev;
      let hi = f;
      for (let it = 0; it < 60; it++) {
        const mid = (lo + hi) / 2;
        if (stops(mid)) hi = mid;
        else lo = mid;
      }
      const g = roc.tpr(hi);
      return { depth: p * g + (1 - p) * hi, recall: g };
    }
    prev = f;
  }
  return { depth: 1, recall: 1 };
}

const logComb = (n, k) => lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1);

// log P(X <= k) for X ~ Hypergeometric(population M, K successes, n draws).
export function hypergeomLogcdf(k, M, K, n) {
  const lo = Math.max(0, n - (M - K));
  const hi = Math.min(K, n);
  if (k < lo) return -Infinity;
  if (k >= hi) return 0;
  const mode = Math.floor((n + 1) * (K + 1) / (M + 2));
  if (k < mode) {
    const logT = logComb(K, k) + logComb(M - K, n - k) - logComb(M, n);
    let total = 1;
    let t = 1;
    for (let i = k; i > lo; i--) {
      t *= i * (M - K - n + i) / ((K - i + 1) * (n - i + 1));
      total += t;
      if (t < total * 1e-17) break;
    }
    return logT + Math.log(total);
  }
  const j = k + 1;
  const logT = logComb(K, j) + logComb(M - K, n - j) - logComb(M, n);
  let total = 1;
  let t = 1;
  for (let i = j; i < hi; i++) {
    t *= (K - i) * (n - i) / ((i + 1) * (M - K - n + i + 1));
    total += t;
    if (t < total * 1e-17) break;
  }
  return Math.log1p(-Math.min(1, Math.exp(logT) * total));
}

// First grid depth at which buscar's test rejects on the expected recall curve.
export function pluginStop(N, p, roc, tau, alpha) {
  const R = N * p;
  const fs = fprGrid();
  const g = fs.map((f) => roc.tpr(f));
  const d = fs.map((f, i) => N * (p * g[i] + (1 - p) * f));
  const r = g.map((gi) => roundHalfUp(R * gi));
  const logAlpha = Math.log(alpha);
  for (let j = 1; j < fs.length; j++) {
    const rSeen = r[j];
    const kTotal = Math.floor(rSeen / tau + 1);
    for (let i = 0; i < j; i++) {
      const n = roundHalfUp(d[j] - d[i]);
      if (n < 1) continue;
      const M = roundHalfUp(N - d[i]);
      const k = rSeen - r[i];
      const K = Math.min(kTotal - r[i], M);
      if (k * M >= n * K) continue;
      if (hypergeomLogcdf(k, M, K, n) < logAlpha) {
        return { depth: d[j] / N, recall: g[j], index: j };
      }
    }
  }
  return { depth: 1, recall: 1, index: -1 };
}

// ROC curve when a share of relevant records is ranked by a second curve.
// Simulations give exactly round(share * R) relevant records the second curve.
export function mixture(main, hard, share) {
  const tpr = (f) => (1 - share) * main.tpr(f) + share * hard.tpr(f);
  return {
    main,
    hard,
    share,
    tpr,
    slope: (f) => (1 - share) * main.slope(f) + share * hard.slope(f),
    fprAt: (t) => {
      let lo = 0;
      let hi = 1;
      for (let i = 0; i < 100; i++) {
        const mid = (lo + hi) / 2;
        if (tpr(mid) < t) lo = mid;
        else hi = mid;
      }
      return hi;
    },
  };
}

// ROC curve of the main ranking model, mixed with a hard-to-find group that
// uses the same model family with unit spread.
export function makeRoc(model, auc, sigma = 1, hardShare = 0, hardAuc = 0.5) {
  const main = model === "lehmann" ? lehmann.fromAuc(auc) : binormal.fromAuc(auc, sigma);
  if (!(hardShare > 0)) return main;
  const hard = model === "lehmann" ? lehmann.fromAuc(hardAuc) : binormal.fromAuc(hardAuc);
  return mixture(main, hard, hardShare);
}

// Expected recall curve as [depth, recall] pairs.
export function recallCurve(p, roc) {
  return fprGrid().map((f) => {
    const g = roc.tpr(f);
    return [p * g + (1 - p) * f, g];
  });
}
