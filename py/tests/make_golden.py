"""Write tests/data/golden.json from the current buscarpy code.

Run with `uv run python tests/make_golden.py` only when a change to the
results is intended, and review the diff of the JSON file.
"""

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

import buscarpy

OUT = Path(__file__).parent / "data" / "golden.json"

# Generated datasets are rebuilt from these arguments; the full dataset is the
# haystack and a prefix of it is the screened sequence
GENERATED: dict[str, dict[str, Any]] = {
    "low_prevalence": {"N": 2000, "prevalence": 0.02, "bias": 10, "random_seed": 1},
    "high_prevalence": {"N": 1500, "prevalence": 0.1, "bias": 3, "random_seed": 2},
}

# Short hand-written sequences with an explicit haystack size
LITERAL: dict[str, dict[str, Any]] = {
    "three_found_first": {"labels": [1] * 3 + [0] * 20, "N": 25},
    "nothing_found": {"labels": [0] * 50, "N": 100},
    "single_document": {"labels": [1], "N": 10},
}

PREFIXES = [200, 600, 1200]
RECALL_TARGETS = [0.8, 0.95, 0.99]
BIASES = [1, 10]


def generated_labels(spec: dict) -> np.ndarray:
    return buscarpy.generate_dataset(**spec)["relevant"].to_numpy()


def sha256(labels: np.ndarray) -> str:
    return hashlib.sha256(np.asarray(labels, dtype=np.int8).tobytes()).hexdigest()


def main() -> None:
    datasets = {}
    inputs = {}
    for name, spec in GENERATED.items():
        labels = generated_labels(spec)
        datasets[name] = {"generate": spec, "sha256": sha256(labels)}
        inputs[name] = labels
    for name, spec in LITERAL.items():
        datasets[name] = spec
        inputs[name] = np.asarray(spec["labels"])

    def haystack(name: str) -> int:
        return LITERAL[name]["N"] if name in LITERAL else GENERATED[name]["N"]

    h0 = []
    for name in GENERATED:
        for n in PREFIXES:
            for target in RECALL_TARGETS:
                for bias in BIASES:
                    p = buscarpy.calculate_h0(
                        inputs[name][:n], haystack(name), target, bias
                    )
                    h0.append(
                        {
                            "dataset": name,
                            "n_screened": n,
                            "recall_target": target,
                            "bias": bias,
                            "p": p,
                        }
                    )
    # Fully screened haystacks and the hand-written sequences
    for name in [*GENERATED, *LITERAL]:
        for bias in BIASES:
            n = len(inputs[name])
            p = buscarpy.calculate_h0(inputs[name], haystack(name), 0.95, bias)
            h0.append(
                {
                    "dataset": name,
                    "n_screened": n,
                    "recall_target": 0.95,
                    "bias": bias,
                    "p": p,
                }
            )

    frontier = []
    for name in GENERATED:
        for bias in BIASES:
            result = buscarpy.recall_frontier(
                inputs[name][:600], haystack(name), bias=bias, plot=False
            )
            frontier.append(
                {
                    "dataset": name,
                    "n_screened": 600,
                    "bias": bias,
                    "recall_target": result["recall_target"],
                    "p": result["p"],
                }
            )

    retrospective = []
    for name in GENERATED:
        for bias in BIASES:
            result = buscarpy.retrospective_h0(
                inputs[name],
                haystack(name),
                recall_target=0.95,
                bias=bias,
                batch_size=100,
                plot=False,
            )
            retrospective.append(
                {
                    "dataset": name,
                    "recall_target": 0.95,
                    "bias": bias,
                    "batch_size": 100,
                    "batch_sizes": result["batch_sizes"].tolist(),
                    "p": result["p"].tolist(),
                }
            )

    golden = {
        "datasets": datasets,
        "calculate_h0": h0,
        "recall_frontier": frontier,
        "retrospective_h0": retrospective,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(golden, indent=1) + "\n")


if __name__ == "__main__":
    main()
