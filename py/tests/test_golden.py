"""Compare results with the values in data/golden.json, written by make_golden.py."""

import functools
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

import buscarpy

GOLDEN = json.loads((Path(__file__).parent / "data" / "golden.json").read_text())
DATASETS = GOLDEN["datasets"]

# Tolerances for floating-point reordering; results were bit-identical
# between the lowest and the latest supported numpy and scipy when written
RTOL = 1e-10
ATOL = 1e-15


@functools.cache
def labels(name: str) -> np.ndarray:
    spec = DATASETS[name]
    if "generate" in spec:
        return buscarpy.generate_dataset(**spec["generate"])["relevant"].to_numpy()
    return np.asarray(spec["labels"])


def haystack(name: str) -> int:
    spec = DATASETS[name]
    return spec["generate"]["N"] if "generate" in spec else spec["N"]


def case_id(case: dict) -> str:
    return "-".join(
        str(v) for k, v in case.items() if k != "p" and not isinstance(v, list)
    )


@pytest.mark.parametrize("name", [k for k, v in DATASETS.items() if "generate" in v])
def test_generated_inputs_unchanged(name):
    digest = hashlib.sha256(labels(name).astype(np.int8).tobytes()).hexdigest()
    assert digest == DATASETS[name]["sha256"], (
        "generate_dataset produced a different sequence, so the golden values"
        " no longer describe the same input"
    )


@pytest.mark.parametrize("case", GOLDEN["calculate_h0"], ids=case_id)
def test_calculate_h0(case):
    x = labels(case["dataset"])[: case["n_screened"]]
    p = buscarpy.calculate_h0(
        x, haystack(case["dataset"]), case["recall_target"], case["bias"]
    )
    np.testing.assert_allclose(p, case["p"], rtol=RTOL, atol=ATOL)


@pytest.mark.parametrize("case", GOLDEN["recall_frontier"], ids=case_id)
def test_recall_frontier(case):
    x = labels(case["dataset"])[: case["n_screened"]]
    result = buscarpy.recall_frontier(
        x, haystack(case["dataset"]), bias=case["bias"], plot=False
    )
    assert result["recall_target"] == case["recall_target"]
    np.testing.assert_allclose(result["p"], case["p"], rtol=RTOL, atol=ATOL)


@pytest.mark.parametrize("case", GOLDEN["retrospective_h0"], ids=case_id)
def test_retrospective_h0(case):
    result = buscarpy.retrospective_h0(
        labels(case["dataset"]),
        haystack(case["dataset"]),
        recall_target=case["recall_target"],
        bias=case["bias"],
        batch_size=case["batch_size"],
        plot=False,
    )
    assert result["batch_sizes"].tolist() == case["batch_sizes"]
    np.testing.assert_allclose(result["p"], case["p"], rtol=RTOL, atol=ATOL)
