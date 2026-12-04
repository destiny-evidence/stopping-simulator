import json
import math
import random
from pathlib import Path

from scipy.stats import hypergeom

from stopping_sim import fixtures, theory


def test_hypergeom_logcdf_matches_scipy():
    rng = random.Random(0)
    for _ in range(2000):
        M = rng.randint(2, 5000)
        K = rng.randint(1, M)
        n = rng.randint(1, M)
        k = rng.randint(0, min(K, n))
        expected = hypergeom.logcdf(k, M, K, n)
        if math.isfinite(expected) and expected > -700:
            got = theory.hypergeom_logcdf(k, M, K, n)
            assert math.isclose(got, expected, rel_tol=1e-9, abs_tol=1e-12)


def test_lehmann_limit_matches_closed_form():
    omega, tau, p = 10.0, 0.95, 0.05
    recall = tau * omega / (1 - tau + tau * omega)
    limit = theory.large_r_limit(p, theory.Lehmann(omega), tau)
    assert math.isclose(limit.recall, recall, rel_tol=1e-3)


def test_binormal_auc_round_trip():
    roc = theory.Binormal.from_auc(0.9, sigma=1.5)
    auc = theory._STD.cdf(roc.mu / math.sqrt(1 + roc.sigma**2))
    assert math.isclose(auc, 0.9, rel_tol=1e-12)


def _assert_close(got, expected, where="fixtures"):
    """Equal structure and integers; floats equal to a relative 1e-12."""
    if isinstance(expected, dict):
        assert isinstance(got, dict) and got.keys() == expected.keys(), where
        for key in expected:
            _assert_close(got[key], expected[key], f"{where}.{key}")
    elif isinstance(expected, list):
        assert isinstance(got, list) and len(got) == len(expected), where
        for i, (g, e) in enumerate(zip(got, expected, strict=True)):
            _assert_close(g, e, f"{where}[{i}]")
    elif isinstance(expected, float):
        assert math.isclose(got, expected, rel_tol=1e-12, abs_tol=1e-300), where
    else:
        assert got == expected, where


def test_js_fixtures_are_current():
    path = Path(__file__).parent / "fixtures" / "theory.json"
    rebuilt = json.loads(json.dumps(fixtures.build()))
    _assert_close(rebuilt, json.loads(path.read_text()))
