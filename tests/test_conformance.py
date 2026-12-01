"""Check that js/buscar/test/conformance.json was written from the current cases."""

import json
from importlib.metadata import version
from pathlib import Path

from stopping_sim import conformance

PATH = Path(__file__).parents[1] / "js" / "buscar" / "test" / "conformance.json"


def test_conformance_cases_are_current():
    data = json.loads(PATH.read_text())
    assert data["buscarpy"] == version("buscarpy")
    assert data["scipy"] == version("scipy")
    written = [
        (s["name"], s["labels"], s["N"], sorted({h["n"] for h in s["h0"]}))
        for s in data["sequences"]
    ]
    expected = [
        (name, "".join(map(str, labels)), N, prefixes)
        for name, labels, N, prefixes in conformance.cases()
    ]
    assert written == expected
    for s in data["sequences"]:
        assert (
            sorted({h["recall_target"] for h in s["h0"]}) == conformance.RECALL_TARGETS
        )
    written_runs = [
        (r["N"], r["screened"], r["relevant"], r["run"], r["recall_target"])
        for r in data["irrelevant_run"]
    ]
    assert written_runs == conformance.IRRELEVANT_RUNS
