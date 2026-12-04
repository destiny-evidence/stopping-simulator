"""Fit ROC curves to the screening orders of Repke et al. (2026).

Run as `uv run python -m stopping_sim.calibrate data/zenodo-18303280 calibration`.

Each simulated review screens a random start of 500 records and then the order
chosen by active learning.
The curves are fitted to the order after the random start with the likelihood
of `sim.sample_relevant_positions`: the share of irrelevant records ranked above
a relevant record has cumulative distribution `tpr`.
A relevant record with c of the M irrelevant records above it contributes
tpr((c + 1) / (M + 1)) - tpr(c / (M + 1)).
The hard-to-find AUC is shared by all rankings and chosen on a grid by the
summed log-likelihood.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import optimize
from scipy.special import ndtr, ndtri

HARD_AUCS = [round(0.1 + 0.05 * i, 2) for i in range(18)]


@dataclass(frozen=True)
class Ranking:
    """Screening order of one simulated review.

    `positions` are the 0-based positions of the relevant records among the N
    records screened after the random start, and `start_positions` their
    positions within the random start.
    """

    dataset: str
    run: int
    random_start: int
    start_relevant: int
    N: int
    positions: list[int]
    start_positions: list[int]

    def counts(self) -> tuple[np.ndarray, int]:
        """Irrelevant records above each relevant record, and all irrelevant records."""
        c = np.array(self.positions) - np.arange(len(self.positions))
        return c, self.N - len(self.positions)


def load(root: Path) -> list[Ranking]:
    """Rankings that cover the whole dataset."""
    out = []
    for path in sorted(root.glob("*.json")):
        d = json.loads(path.read_text())
        for s in d["simulations"]:
            labels, score = s["ranking"]["labels"], s["ranking"]["score"]
            if len(labels) < d["n_total"]:
                continue
            start = next(i for i, x in enumerate(score) if x != -1)
            ranked = labels[start:]
            out.append(
                Ranking(
                    dataset=path.stem,
                    run=s["ranking_info"]["repeat"],
                    random_start=start,
                    start_relevant=sum(labels[:start]),
                    N=len(ranked),
                    positions=[i for i, y in enumerate(ranked) if y],
                    start_positions=[i for i, y in enumerate(labels[:start]) if y],
                )
            )
    return out


def lehmann_mass(lo, hi, omega: float):
    """tpr(hi) - tpr(lo) for `theory.Lehmann(omega)`."""
    with np.errstate(divide="ignore"):
        a = omega * np.log1p(-lo)
        b = omega * np.log1p(-hi)
    return -np.exp(a) * np.expm1(b - a)


def binormal_mass(lo, hi, mu: float, sigma: float):
    """tpr(hi) - tpr(lo) for `theory.Binormal(mu, sigma)`."""
    a = (mu + ndtri(lo)) / sigma
    b = (mu + ndtri(hi)) / sigma
    return np.where(a > 0, ndtr(-a) - ndtr(-b), ndtr(b) - ndtr(a))


def mixture_mass(lo, hi, mu: float, sigma: float, share: float, mu_hard: float):
    """tpr(hi) - tpr(lo) for a binormal `theory.Mixture`, hard group of unit spread."""
    return (1 - share) * binormal_mass(lo, hi, mu, sigma) + share * binormal_mass(
        lo, hi, mu_hard, 1.0
    )


def binormal_mu(auc: float, sigma: float = 1.0) -> float:
    return float(ndtri(auc)) * math.sqrt(1 + sigma**2)


def _ll(mass) -> float:
    return float(np.log(np.maximum(mass, 1e-300)).sum())


def _cells(c: np.ndarray, M: int) -> tuple[np.ndarray, np.ndarray]:
    return c / (M + 1), (c + 1) / (M + 1)


def fit_lehmann(c: np.ndarray, M: int) -> tuple[float, float]:
    """Log-likelihood and omega."""
    lo, hi = _cells(c, M)
    r = optimize.minimize_scalar(
        lambda x: -_ll(lehmann_mass(lo, hi, math.exp(x))),
        bounds=(-3, 9),
        method="bounded",
    )
    return -r.fun, math.exp(r.x)


AUC_BOUNDS = (0.5, 0.999)
LOG_SIGMA_BOUNDS = (math.log(0.2), math.log(5))
SHARE_BOUNDS = (0.0, 0.5)


def fit_binormal(c: np.ndarray, M: int) -> tuple[float, float, float]:
    """Log-likelihood, AUC and sigma."""
    lo, hi = _cells(c, M)

    def nll(x):
        sigma = math.exp(x[1])
        return -_ll(binormal_mass(lo, hi, binormal_mu(x[0], sigma), sigma))

    r = optimize.minimize(
        nll,
        x0=[0.9, 0.0],
        bounds=[AUC_BOUNDS, LOG_SIGMA_BOUNDS],
        method="L-BFGS-B",
    )
    return -r.fun, r.x[0], math.exp(r.x[1])


def fit_mixture(
    c: np.ndarray, M: int, hard_auc: float, binormal: tuple[float, float, float]
) -> tuple[float, float, float, float]:
    """Log-likelihood, AUC, sigma and share, given the hard group's AUC.

    `binormal` is the fit with no hard group, which the mixture nests at share 0.
    The share is at most one half, so the hard group is the smaller one.
    """
    lo, hi = _cells(c, M)
    mu_hard = binormal_mu(hard_auc)

    def nll(x):
        sigma = math.exp(x[1])
        mu = binormal_mu(x[0], sigma)
        return -_ll(mixture_mass(lo, hi, mu, sigma, x[2], mu_hard))

    ll0, auc0, sigma0 = binormal
    best = (ll0, auc0, sigma0, 0.0)
    for x0 in (
        [auc0, math.log(sigma0), 0.02],
        [(auc0 + 1) / 2, math.log(sigma0), 0.15],
    ):
        r = optimize.minimize(
            nll,
            x0=x0,
            bounds=[AUC_BOUNDS, LOG_SIGMA_BOUNDS, SHARE_BOUNDS],
            method="L-BFGS-B",
        )
        if -r.fun > best[0]:
            best = (-r.fun, r.x[0], math.exp(r.x[1]), r.x[2])
    return best


def fit_all(rankings: list[Ranking]) -> tuple[list[dict], list[dict]]:
    """Per-ranking fits, and the profile over the shared hard-to-find AUC.

    The `mixture_` columns use the best shared hard-to-find AUC, the `own_`
    columns the ranking's best on the grid, left empty without a hard group.
    `below_random_ll` is the best log-likelihood with a hard-to-find AUC below 0.5.
    """
    base = []
    for r in rankings:
        c, M = r.counts()
        base.append((c, M, fit_lehmann(c, M), fit_binormal(c, M)))
    mixtures = {h: [fit_mixture(c, M, h, b) for c, M, _, b in base] for h in HARD_AUCS}
    profile = [
        {
            "hard_auc": h,
            "log_likelihood": sum(m[0] for m in fits),
            "rankings_with_hard_group": sum(m[3] > 0.001 for m in fits),
        }
        for h, fits in mixtures.items()
    ]
    best = max(profile, key=lambda p: p["log_likelihood"])["hard_auc"]
    rows = []
    for i, (r, (c, M, leh, bn)) in enumerate(zip(rankings, base, strict=True)):
        mix = mixtures[best][i]
        own_h, own = max(
            ((h, fits[i]) for h, fits in mixtures.items()), key=lambda x: x[1][0]
        )
        below = max(fits[i][0] for h, fits in mixtures.items() if h < 0.5)
        rows.append(
            {
                "dataset": r.dataset,
                "run": r.run,
                "random_start": r.random_start,
                "start_relevant": r.start_relevant,
                "N": r.N,
                "relevant": len(r.positions),
                "auc_empirical": 1 - float(np.mean(c)) / M,
                "lehmann_auc": leh[1] / (1 + leh[1]),
                "lehmann_ll": leh[0],
                "binormal_auc": bn[1],
                "binormal_sigma": bn[2],
                "binormal_ll": bn[0],
                "mixture_auc": mix[1],
                "mixture_sigma": mix[2],
                "mixture_share": mix[3],
                "mixture_hard_auc": best,
                "mixture_ll": mix[0],
                "own_auc": own[1],
                "own_sigma": own[2],
                "own_share": own[3],
                "own_hard_auc": own_h if own[3] > 0.001 else None,
                "own_ll": own[0],
                "below_random_ll": below,
            }
        )
    return rows, profile


# Half the 95% critical value of the chi-squared distribution with one degree
# of freedom.
SIGNIFICANT_GAIN = 1.92


def reference(rows: list[dict]) -> dict:
    """Ranking settings per ranking for the calculator, each dataset weighted equally.

    Rankings whose hard-to-find group does not raise the log-likelihood
    significantly over the binormal fit take that fit, with no hard-to-find
    records and a hard-to-find AUC equal to the main AUC.
    """
    sizes = Counter(r["dataset"] for r in rows)
    out = []
    for r in rows:
        hard = (
            r["own_hard_auc"] is not None
            and r["own_ll"] - r["binormal_ll"] > SIGNIFICANT_GAIN
        )
        auc = r["own_auc"] if hard else r["binormal_auc"]
        out.append(
            {
                "dataset": r["dataset"],
                "weight": 1 / sizes[r["dataset"]],
                "auc": auc,
                "sigma": r["own_sigma"] if hard else r["binormal_sigma"],
                "hardShare": r["own_share"] if hard else 0.0,
                "hardAuc": r["own_hard_auc"] if hard else auc,
            }
        )
    return {"datasets": len(sizes), "rankings": out}


def write_reference(path: Path, ref: dict) -> None:
    """JSON with one ranking per line and values to four significant digits."""

    def short(row: dict) -> str:
        return json.dumps(
            {
                k: float(f"{v:.4g}") if isinstance(v, float) else v
                for k, v in row.items()
            }
        )

    lines = ",\n".join(short(r) for r in ref["rankings"])
    path.write_text(f'{{"datasets": {ref["datasets"]}, "rankings": [\n{lines}\n]}}\n')


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow(
                {k: f"{v:.6g}" if isinstance(v, float) else v for k, v in row.items()}
            )


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    rows, profile = fit_all(load(src))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "fits.csv", rows)
    write_csv(out / "hard_auc_profile.csv", profile)
    write_reference(out / "reviews.json", reference(rows))
    best = max(profile, key=lambda p: p["log_likelihood"])
    print(f"{len(rows)} rankings; best shared hard-to-find AUC {best['hard_auc']}")
