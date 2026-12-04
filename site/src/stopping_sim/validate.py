"""Compare buscar stops on the Zenodo rankings with simulations from the fitted curves.

Run as `uv run python -m stopping_sim.validate data/zenodo-18303280 calibration`
after `stopping_sim.calibrate`.

Each whole order is screened with the criterion applied from the end of its
random start, and its stopping point and the point where it reaches the target
recall are compared with simulated reviews of the same size and number of
relevant records that screen a random sample of the same size first and rank
the rest by each curve fitted to the order after the start.
A PIT value is the share of simulated reviews below the observed one, counting
ties as half; across rankings it is uniform when the curve fits.
"""

from __future__ import annotations

import csv
import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stopping_sim import sim, theory
from stopping_sim.calibrate import Ranking, load, write_csv

TAUS = [0.8, 0.9, 0.95, 0.99]
ALPHA = 0.05
RUNS = 200


def curves(fit: dict[str, str]) -> dict[str, theory.Roc]:
    """ROC curves fitted to one ranking, from a row of `fits.csv`."""

    def x(k: str) -> float:
        return float(fit[k])

    return {
        "lehmann": theory.make_roc("lehmann", x("lehmann_auc")),
        "binormal": theory.make_roc("binormal", x("binormal_auc"), x("binormal_sigma")),
        "mixture": theory.make_roc(
            "binormal",
            x("mixture_auc"),
            x("mixture_sigma"),
            x("mixture_share"),
            x("mixture_hard_auc"),
        ),
    }


def pit(x: int, sample: list[int]) -> float:
    below = sum(s < x for s in sample)
    ties = sum(s == x for s in sample)
    return (below + ties / 2) / len(sample)


def quantile(sorted_sample: list[int], q: float) -> int:
    return sorted_sample[round(q * (len(sorted_sample) - 1))]


def compare(job: tuple[int, Ranking, dict[str, str]]) -> list[dict]:
    i, r, fit = job
    sample = r.random_start
    N = sample + r.N
    positions = r.start_positions + [sample + q for q in r.positions]
    step = sim.default_step(N)
    p = len(positions) / N
    rows = []
    for j, tau in enumerate(TAUS):
        observed = sim.stop_point(positions, N, tau, ALPHA, step, sample)
        for k, (model, roc) in enumerate(curves(fit).items()):
            seed = 100 * i + 10 * j + k
            runs = sim.simulate(N, p, roc, tau, ALPHA, RUNS, seed, step, sample)
            stops = sorted(run.screened for run in runs)
            targets = sorted(run.target for run in runs)
            rows.append(
                {
                    "dataset": r.dataset,
                    "run": r.run,
                    "N": N,
                    "relevant": len(positions),
                    "tau": tau,
                    "model": model,
                    "observed_stop": observed.screened,
                    "observed_found": observed.found,
                    "stop_q05": quantile(stops, 0.05),
                    "stop_q50": quantile(stops, 0.5),
                    "stop_q95": quantile(stops, 0.95),
                    "stop_pit": pit(observed.screened, stops),
                    "observed_target": observed.target,
                    "target_q05": quantile(targets, 0.05),
                    "target_q50": quantile(targets, 0.5),
                    "target_q95": quantile(targets, 0.95),
                    "target_pit": pit(observed.target, targets),
                }
            )
    return rows


def summarise(rows: list[dict]) -> list[dict]:
    """Calibration of the simulated stops and target points per curve and recall."""
    out = []
    for model in ("lehmann", "binormal", "mixture"):
        for tau in TAUS:
            sel = [r for r in rows if r["model"] == model and r["tau"] == tau]
            summary: dict = {"model": model, "tau": tau}
            for what in ("stop", "target"):
                pits = [r[f"{what}_pit"] for r in sel]
                inside = [
                    r[f"{what}_q05"] <= r[f"observed_{what}"] <= r[f"{what}_q95"]
                    for r in sel
                ]
                ratio = [
                    math.log(r[f"observed_{what}"] / r[f"{what}_q50"])
                    for r in sel
                    if r[f"observed_{what}"] > 0 and r[f"{what}_q50"] > 0
                ]
                summary |= {
                    f"{what}_in_90": sum(inside) / len(sel),
                    f"{what}_pit_below_05": sum(x < 0.05 for x in pits) / len(sel),
                    f"{what}_pit_above_95": sum(x > 0.95 for x in pits) / len(sel),
                    f"{what}_ratio": math.exp(statistics.median(ratio)),
                }
            out.append(summary)
    return out


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    with (out / "fits.csv").open() as f:
        fits = {(r["dataset"], int(r["run"])): r for r in csv.DictReader(f)}
    jobs = [(i, r, fits[(r.dataset, r.run)]) for i, r in enumerate(load(src))]
    with ProcessPoolExecutor() as pool:
        rows = [row for result in pool.map(compare, jobs) for row in result]
    write_csv(out / "stops.csv", rows)
    summary = summarise(rows)
    write_csv(out / "stops_summary.csv", summary)
    for s in summary:
        print({k: round(v, 3) if isinstance(v, float) else v for k, v in s.items()})
