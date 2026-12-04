"""Check that spec/conformance.json, written by make_conformance.py, is current."""

import json
import math

from make_conformance import OUT, build

# Tolerances for floating-point reordering between numpy and scipy versions
RTOL = 1e-10
ATOL = 1e-15


def assert_matches(got, written, path="$"):
    if isinstance(written, float) or isinstance(got, float):
        assert math.isclose(got, written, rel_tol=RTOL, abs_tol=ATOL), path
    elif isinstance(written, dict):
        assert got.keys() == written.keys(), path
        for key in written:
            assert_matches(got[key], written[key], f"{path}.{key}")
    elif isinstance(written, list):
        assert len(got) == len(written), path
        for i, (g, w) in enumerate(zip(got, written, strict=True)):
            assert_matches(g, w, f"{path}[{i}]")
    else:
        assert got == written, path


def test_conformance_values_are_current():
    assert_matches(build(), json.loads(OUT.read_text()))
