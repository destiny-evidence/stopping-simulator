import math

import numpy as np

from stopping_sim import calibrate, theory


def test_masses_match_theory_curves():
    lo = np.array([0.0, 1e-4, 0.01, 0.3, 0.9, 0.999])
    hi = np.array([1e-4, 0.002, 0.05, 0.31, 0.95, 1.0])
    cases = [
        (theory.make_roc("lehmann", 0.9), calibrate.lehmann_mass(lo, hi, 9.0)),
        (
            theory.make_roc("binormal", 0.92, 0.7),
            calibrate.binormal_mass(lo, hi, calibrate.binormal_mu(0.92, 0.7), 0.7),
        ),
        (
            theory.make_roc("binormal", 0.92, 0.7, 0.1, 0.4),
            calibrate.mixture_mass(
                lo,
                hi,
                calibrate.binormal_mu(0.92, 0.7),
                0.7,
                0.1,
                calibrate.binormal_mu(0.4),
            ),
        ),
    ]
    for roc, mass in cases:
        expected = [roc.tpr(h) - roc.tpr(lw) for lw, h in zip(lo, hi, strict=True)]
        for got, want in zip(mass, expected, strict=True):
            assert math.isclose(got, want, rel_tol=1e-9, abs_tol=1e-14)


def test_reference_falls_back_to_binormal_without_significant_hard_group():
    base = {"binormal_auc": 0.9, "binormal_sigma": 0.6, "binormal_ll": -100.0}
    own = {"own_auc": 0.95, "own_sigma": 0.5, "own_share": 0.2, "own_hard_auc": 0.7}
    rows = [
        {"dataset": "a", **base, **own, "own_ll": -97.0},
        {"dataset": "a", **base, **own, "own_ll": -99.0},
        {"dataset": "b", **base, **own, "own_ll": -100.0, "own_hard_auc": None},
    ]
    ref = calibrate.reference(rows)
    assert ref["datasets"] == 2
    first, second, third = ref["rankings"]
    assert (first["auc"], first["hardShare"], first["hardAuc"]) == (0.95, 0.2, 0.7)
    for r in (second, third):
        assert (r["auc"], r["sigma"], r["hardShare"], r["hardAuc"]) == (
            0.9,
            0.6,
            0.0,
            0.9,
        )
    assert [r["weight"] for r in ref["rankings"]] == [0.5, 0.5, 1.0]
