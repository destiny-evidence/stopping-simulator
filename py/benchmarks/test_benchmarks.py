"""Timings of the buscarpy calculations, run with pytest-benchmark."""

import pytest

import buscarpy


@pytest.fixture(scope="module")
def labels_20k():
    df = buscarpy.generate_dataset(N=20_000, random_seed=1)
    return df["relevant"].to_numpy()


@pytest.fixture(scope="module")
def labels_5k():
    df = buscarpy.generate_dataset(N=5_000, random_seed=1)
    return df["relevant"].to_numpy()


@pytest.mark.parametrize("n_screened", [1_000, 3_000, 6_000, 12_000])
@pytest.mark.parametrize("bias", [1, 10])
def test_calculate_h0(benchmark, labels_20k, bias, n_screened):
    benchmark.group = f"calculate_h0, N=20000, bias={bias}"
    benchmark(buscarpy.calculate_h0, labels_20k[:n_screened], 20_000, bias=bias)


# One call takes seconds, so the number of rounds is fixed
@pytest.mark.parametrize("bias", [1, 10])
def test_recall_frontier(benchmark, labels_5k, bias):
    benchmark.group = "recall_frontier, N=5000, 1500 screened"
    benchmark.pedantic(
        buscarpy.recall_frontier,
        args=(labels_5k[:1_500], 5_000),
        kwargs={"bias": bias, "plot": False},
        rounds=3,
    )


@pytest.mark.parametrize("bias", [1, 10])
def test_retrospective_h0(benchmark, labels_20k, bias):
    benchmark.group = "retrospective_h0, N=20000, batches of 500"
    benchmark.pedantic(
        buscarpy.retrospective_h0,
        args=(labels_20k, 20_000),
        kwargs={"bias": bias, "batch_size": 500, "plot": False},
        rounds=3,
    )
