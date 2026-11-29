"""Monte Carlo simulation of prioritised screening stopped with the buscar criterion.

`docs/sim.mjs` mirrors this module.
"""

from __future__ import annotations

import bisect
import math
import random
from dataclasses import dataclass

from stopping_sim.theory import Roc, hypergeom_logcdf, round_half_up


def sample_relevant_positions(
    N: int, p: float, roc: Roc, rng: random.Random
) -> list[int]:
    """Screening positions (0-based) of the relevant records in one simulated ranking.

    The share of irrelevant records ranked above a relevant record is distributed
    as roc.fpr_at(U) for uniform U, and the irrelevant records falling between
    consecutive relevant records are multinomial.
    """
    R = round_half_up(N * p)
    fs = sorted(min(1.0, max(0.0, roc.fpr_at(_open_uniform(rng)))) for _ in range(R))
    positions = []
    remaining = N - R
    above = 0
    prev = 0.0
    for i, f in enumerate(fs):
        q = 0.0 if prev >= 1 else min(1.0, max(0.0, (f - prev) / (1 - prev)))
        c = rng.binomialvariate(remaining, q)
        above += c
        remaining -= c
        prev = f
        positions.append(above + i)
    return positions


def _open_uniform(rng: random.Random) -> float:
    while True:
        u = rng.random()
        if u > 0:
            return u


def min_log_p(
    positions: list[int], n: int, N: int, tau: float, stop_below: float = -math.inf
) -> float:
    """log of `buscarpy.calculate_h0` after screening the first n records.

    The value is exact when it is below log(0.5); windows with p-values above 0.5
    are skipped, so larger values are only bounded from below by the true one.

    Extending a window back over an irrelevant record never raises its p-value,
    so only windows starting at the first record or just after a relevant record
    are evaluated.
    Returns as soon as a value below stop_below is found.
    """
    r = bisect.bisect_left(positions, n)
    k_total = math.floor(r / tau + 1)
    best = 0.0
    for i in range(r + 1):
        s = 0 if i == 0 else positions[i - 1] + 1
        u = n - s
        if u < 1:
            continue
        M = N - s
        k = r - i
        K = min(k_total - i, M)
        if k * M >= u * K:
            continue
        best = min(best, hypergeom_logcdf(k, M, K, u))
        if best < stop_below:
            break
    return best


def default_step(N: int) -> int:
    """Records screened between applications of the criterion."""
    return max(1, math.ceil(N / 500))


@dataclass(frozen=True)
class Run:
    screened: int
    found: int


def stop_point(
    positions: list[int], N: int, tau: float, alpha: float, step: int
) -> Run:
    """Records screened and relevant records found when the criterion first rejects.

    The criterion is applied after every `step` records and after the last record.
    """
    log_alpha = math.log(alpha)
    checks = list(range(step, N, step)) + [N]
    for n in checks:
        if min_log_p(positions, n, N, tau, log_alpha) < log_alpha:
            return Run(n, bisect.bisect_left(positions, n))
    return Run(N, len(positions))


def simulate(
    N: int,
    p: float,
    roc: Roc,
    tau: float,
    alpha: float,
    runs: int,
    seed: int = 0,
    step: int | None = None,
) -> list[Run]:
    rng = random.Random(seed)
    step = step or default_step(N)
    return [
        stop_point(sample_relevant_positions(N, p, roc, rng), N, tau, alpha, step)
        for _ in range(runs)
    ]
