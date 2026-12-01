"""Compare buscar stops under the full criterion and the irrelevant-run test.

Run as `uv run python -m stopping_sim.run_test data/zenodo-18303280 calibration`.

The irrelevant-run test is the test of the buscar web calculator: it uses only
the irrelevant records screened since the last relevant one, and is the term of
the full criterion for that window, so it never stops earlier.
Each whole order of the Zenodo rankings is screened with both tests applied
at the same points, from the end of its random start
and then every `sim.default_step(N)` records.
"""

from __future__ import annotations

import bisect
import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from stopping_sim import sim
from stopping_sim.calibrate import Ranking, load, write_csv
from stopping_sim.theory import hypergeom_logcdf

TAUS = [0.8, 0.9, 0.95, 0.99]
ALPHA = 0.05


def run_log_p(positions: list[int], n: int, N: int, tau: float) -> float:
    """log p of the irrelevant-run test after screening the first n records.

    Mirrors `irrelevantRunH0` in `js/buscar`.
    """
    r = bisect.bisect_left(positions, n)
    s = positions[r - 1] + 1 if r else 0
    u = n - s
    if u < 1:
        return 0.0
    K = math.floor(r / tau + 1) - r
    M = N - s
    if K > M:
        return -math.inf
    return hypergeom_logcdf(0, M, K, u)


def run_stop_point(
    positions: list[int], N: int, tau: float, alpha: float, step: int, sample: int = 0
) -> sim.Run:
    """Outcome of screening until the irrelevant-run test first rejects.

    The test is applied at the same points as in `sim.stop_point`.
    """
    need = sim.target_count(len(positions), tau)
    target = positions[need - 1] + 1 if need > 0 else 0
    log_alpha = math.log(alpha)
    for n in list(range(sample or step, N, step)) + [N]:
        if run_log_p(positions, n, N, tau) < log_alpha:
            return sim.Run(n, bisect.bisect_left(positions, n), target)
    return sim.Run(N, len(positions), target)


def compare(r: Ranking) -> list[dict]:
    sample = r.random_start
    N = sample + r.N
    positions = r.start_positions + [sample + q for q in r.positions]
    step = sim.default_step(N)
    rows = []
    for tau in TAUS:
        full = sim.stop_point(positions, N, tau, ALPHA, step, sample)
        run = run_stop_point(positions, N, tau, ALPHA, step, sample)
        rows.append(
            {
                "dataset": r.dataset,
                "run": r.run,
                "N": N,
                "relevant": len(positions),
                "tau": tau,
                "target": full.target,
                "full_stop": full.screened,
                "full_found": full.found,
                "run_stop": run.screened,
                "run_found": run.found,
            }
        )
    return rows


def summarise(rows: list[dict]) -> list[dict]:
    """Extra records screened under the irrelevant-run test, per target recall.

    Shares of records are percentages of the dataset.
    """
    out = []
    for tau in TAUS:
        sel = [r for r in rows if r["tau"] == tau]
        extra = [(r["run_stop"] - r["full_stop"], r["N"]) for r in sel]
        later = [(e, N) for e, N in extra if e > 0]
        need = [sim.target_count(r["relevant"], tau) for r in sel]
        out.append(
            {
                "tau": tau,
                "rankings": len(sel),
                "same_stop": sum(e == 0 for e, _ in extra) / len(sel),
                "later_extra_median": statistics.median(e for e, _ in later),
                "later_extra_pct_median": statistics.median(
                    100 * e / N for e, N in later
                ),
                "extra_max": max(e for e, _ in extra),
                "extra_pct_max": max(100 * e / N for e, N in extra),
                "full_missed": sum(
                    r["full_found"] < k for r, k in zip(sel, need, strict=True)
                )
                / len(sel),
                "run_missed": sum(
                    r["run_found"] < k for r, k in zip(sel, need, strict=True)
                )
                / len(sel),
            }
        )
    return out


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    with ProcessPoolExecutor() as pool:
        rows = [row for result in pool.map(compare, load(src)) for row in result]
    write_csv(out / "run_test.csv", rows)
    summary = summarise(rows)
    write_csv(out / "run_test_summary.csv", summary)
    for s in summary:
        print({k: round(v, 3) if isinstance(v, float) else v for k, v in s.items()})
