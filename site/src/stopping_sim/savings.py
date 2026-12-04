"""Expected work savings of the buscar criterion by number of records and prevalence.

Run as `uv run python -m stopping_sim.savings calibration`
after `stopping_sim.calibrate`.

Each simulated review screens a random sample of SAMPLE records first and ranks
the rest with a curve drawn from `reviews.json` with its weight, so the spread of
the results includes the spread of ranking quality in Repke et al. (2026).
The same simulated reviews are stopped at every recall target and confidence level,
with each of the tests in `sim.TESTS`.
Records saved are the records not screened, with the random sample counted as screened.
"""

from __future__ import annotations

import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stopping_sim import sim, theory
from stopping_sim.calibrate import write_csv
from stopping_sim.validate import quantile

RECORDS = [1000, 1500, 2000, 3000, 5000, 7000, 10000, 15000, 20000, 30000, 50000]
PREVALENCES = [0.01, 0.03, 0.1]
# Recall target and confidence level.
SETTINGS = [(0.9, 0.9), (0.95, 0.95), (0.99, 0.99)]
SAMPLE = 500
RUNS = 200


def load_rankings(path: Path) -> tuple[list[theory.Roc], list[float]]:
    """ROC curves and weights of the rankings in `reviews.json`."""
    rankings = json.loads(path.read_text())["rankings"]
    rocs = [
        theory.make_roc("binormal", r["auc"], r["sigma"], r["hardShare"], r["hardAuc"])
        for r in rankings
    ]
    return rocs, [r["weight"] for r in rankings]


Job = tuple[int, int, float, list[theory.Roc], list[float], int]


def simulate_cell(job: Job) -> list[dict]:
    """One row per test and setting for reviews of N records with prevalence p."""
    seed, N, p, rocs, weights, runs = job
    rng = random.Random(seed)
    step = sim.default_step(N)
    stops: dict[tuple[str, float, float], list[sim.Run]] = {
        (test, *s): [] for test in sim.TESTS for s in SETTINGS
    }
    for _ in range(runs):
        roc = rng.choices(rocs, weights)[0]
        positions = sim.sample_relevant_positions(N, p, roc, rng, SAMPLE)
        for test, tau, confidence in stops:
            run = sim.stop_point(positions, N, tau, 1 - confidence, step, SAMPLE, test)
            stops[(test, tau, confidence)].append(run)
    R = theory.round_half_up(N * p)
    rows = []
    for (test, tau, confidence), rs in stops.items():
        saved = sorted(N - r.screened for r in rs)
        found = sorted(r.found for r in rs)
        need = sim.target_count(R, tau)
        rows.append(
            {
                "test": test,
                "records": N,
                "prevalence": p,
                "relevant": R,
                "sample": SAMPLE,
                "recall_target": tau,
                "confidence": confidence,
                "runs": runs,
                **{f"saved_q{q:02d}": quantile(saved, q / 100) for q in (5, 50, 95)},
                **{
                    f"saved_share_q{q:02d}": quantile(saved, q / 100) / N
                    for q in (5, 50, 95)
                },
                "recall_q05": quantile(found, 0.05) / R,
                "recall_q50": quantile(found, 0.5) / R,
                "below_target": sum(f < need for f in found) / runs,
            }
        )
    return rows


def grid(rocs: list[theory.Roc], weights: list[float], runs: int = RUNS) -> list[dict]:
    """Rows for every test, setting, prevalence and number of records, in that order."""
    cells = [(N, p) for p in PREVALENCES for N in RECORDS]
    jobs = [(i, N, p, rocs, weights, runs) for i, (N, p) in enumerate(cells)]
    with ProcessPoolExecutor() as pool:
        rows = [row for result in pool.map(simulate_cell, jobs) for row in result]
    return sorted(
        rows,
        key=lambda r: (
            sim.TESTS.index(r["test"]),
            SETTINGS.index((r["recall_target"], r["confidence"])),
            r["prevalence"],
            r["records"],
        ),
    )


if __name__ == "__main__":
    out = Path(sys.argv[1])
    write_csv(out / "savings.csv", grid(*load_rankings(out / "reviews.json")))
