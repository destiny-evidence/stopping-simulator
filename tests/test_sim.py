import math
import random

import numpy as np
from buscarpy import calculate_h0

from stopping_sim import sim, theory


def test_min_log_p_matches_buscarpy():
    rng = random.Random(1)
    for _ in range(150):
        N = rng.randint(50, 2000)
        p = rng.choice([0.01, 0.03, 0.1, 0.3])
        roc = theory.Binormal.from_auc(
            rng.uniform(0.6, 0.99), rng.choice([0.7, 1, 1.5])
        )
        positions = sim.sample_relevant_positions(N, p, roc, rng)
        labels = np.zeros(N, dtype=np.int_)
        labels[positions] = 1
        for n in rng.sample(range(1, N + 1), 5):
            tau = rng.choice([0.8, 0.9, 0.95, 0.99])
            expected = calculate_h0(labels[:n], N, tau)
            assert expected is not None
            if math.isnan(expected):
                # buscarpy returns NaN when a window's null count exceeds its urn;
                # sim.min_log_p caps the count at the urn size and rejects.
                continue
            got = math.exp(sim.min_log_p(positions, n, N, tau))
            if expected < 0.5:
                assert math.isclose(got, expected, rel_tol=1e-7, abs_tol=1e-300)
            else:
                assert got >= 0.5


def test_positions_follow_expected_recall_curve():
    roc = theory.Binormal.from_auc(0.9)
    rng = random.Random(2)
    N, p, depth = 20000, 0.02, 0.2
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if p * roc.tpr(m) + (1 - p) * m < depth else (lo, m)
    recalls = [
        sum(q < depth * N for q in pos) / len(pos)
        for pos in (sim.sample_relevant_positions(N, p, roc, rng) for _ in range(200))
    ]
    assert math.isclose(sum(recalls) / len(recalls), roc.tpr(lo), rel_tol=0.01)


def test_positions_follow_expected_recall_curve_after_random_sample():
    roc = theory.Binormal.from_auc(0.9)
    rng = random.Random(3)
    N, p, sample = 20000, 0.02, 2000
    d0 = sample / N
    runs = [sim.sample_relevant_positions(N, p, roc, rng, sample) for _ in range(200)]

    def mean_recall(depth: float) -> float:
        return sum(sum(q < depth * N for q in pos) / len(pos) for pos in runs) / 200

    assert math.isclose(mean_recall(0.05), 0.05, rel_tol=0.03)
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        x = d0 + (1 - d0) * (p * roc.tpr(m) + (1 - p) * m)
        lo, hi = (m, hi) if x < 0.3 else (lo, m)
    assert math.isclose(mean_recall(0.3), d0 + (1 - d0) * roc.tpr(lo), rel_tol=0.01)


def test_stop_point_checks_from_the_end_of_the_sample():
    positions = list(range(0, 1000, 50))
    run = sim.stop_point(positions, 1000, 0.5, 0.5, 7, sample=300)
    assert run.screened >= 300
    assert (run.screened - 300) % 7 == 0 or run.screened == 1000
