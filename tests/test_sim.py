import bisect
import math
import random

import numpy as np
from buscarpy import calculate_h0

from stopping_sim import run_test, sim, theory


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


def test_run_threshold_solves_level_split():
    for confidence in (0.9, 0.95, 0.99):
        alpha = 1 - confidence
        for relevant in (0, 1, 19, 50, 100, 1000, 20000):
            for tau in (0.8, 0.95, 0.99):
                K = math.floor(relevant / tau + 1 - relevant)
                a = theory.run_threshold(relevant, tau, confidence)
                assert 0 < a < alpha
                assert math.isclose(a, alpha * (1 - a ** (1 / K)), rel_tol=1e-9)
        assert math.isclose(
            theory.run_threshold(0, 0.95, confidence), alpha / (1 + alpha)
        )
    thresholds = [theory.run_threshold(r, 0.95, 0.95) for r in (0, 50, 100, 200, 1000)]
    assert [round(a, 4) for a in thresholds] == [0.0476, 0.0338, 0.0233, 0.0157, 0.0048]


def test_corrected_test_never_stops_before_run_test():
    rng = random.Random(4)
    for _ in range(100):
        N = rng.randint(200, 3000)
        roc = theory.Binormal.from_auc(rng.uniform(0.5, 0.98))
        positions = sim.sample_relevant_positions(N, rng.choice([0.02, 0.1]), roc, rng)
        tau = rng.choice([0.8, 0.9, 0.95, 0.99])
        alpha = rng.choice([0.01, 0.05, 0.1])
        step = sim.default_step(N)
        for n in rng.sample(range(1, N + 1), 5):
            r = bisect.bisect_left(positions, n)
            threshold = theory.run_threshold(r, tau, 1 - alpha)
            log_p = sim.run_log_p(positions, n, N, tau)
            assert sim.rejects(positions, n, N, tau, alpha, "corrected") == (
                log_p < math.log(threshold)
            )
        original = sim.stop_point(positions, N, tau, alpha, step)
        corrected = sim.stop_point(positions, N, tau, alpha, step, 0, "corrected")
        run = run_test.run_stop_point(positions, N, tau, alpha, step)
        assert corrected.screened >= run.screened >= original.screened
        assert corrected.target == original.target


def test_corrected_plugin_stop_is_never_earlier():
    for auc, sigma, N, p, sample in [
        (0.95, 1.0, 10000, 0.02, 0),
        (0.9, 0.7, 5000, 0.05, 500),
        (0.7, 1.0, 20000, 0.01, 500),
    ]:
        roc = theory.Binormal.from_auc(auc, sigma)
        original, _ = theory.plugin_stop(N, p, roc, 0.95, 0.05, sample)
        corrected, j = theory.plugin_stop(N, p, roc, 0.95, 0.05, sample, "corrected")
        assert j > 0
        assert corrected.depth >= original.depth
