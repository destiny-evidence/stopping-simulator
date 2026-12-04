import math
import random

from stopping_sim import run_test, sim, theory


def test_run_test_never_stops_before_full_criterion():
    rng = random.Random(3)
    for _ in range(100):
        N = rng.randint(200, 3000)
        roc = theory.Binormal.from_auc(rng.uniform(0.7, 0.98))
        positions = sim.sample_relevant_positions(N, rng.choice([0.02, 0.1]), roc, rng)
        if not positions:
            continue
        tau = rng.choice([0.8, 0.9, 0.95, 0.99])
        step = sim.default_step(N)
        for n in rng.sample(range(1, N + 1), 5):
            # min_log_p skips windows with p above 0.5.
            log_p = run_test.run_log_p(positions, n, N, tau)
            if log_p < math.log(0.5):
                assert sim.min_log_p(positions, n, N, tau) <= log_p + 1e-12
        full = sim.stop_point(positions, N, tau, 0.05, step)
        run = run_test.run_stop_point(positions, N, tau, 0.05, step)
        assert run.screened >= full.screened
        assert run.target == full.target
