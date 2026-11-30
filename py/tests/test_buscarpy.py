import matplotlib

matplotlib.use("Agg")

import subprocess  # noqa: E402
import sys  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

import buscarpy  # noqa: E402

# Three relevant documents seen first, then 20 irrelevant, out of 25
SMALL = [1] * 3 + [0] * 20


@pytest.fixture(autouse=True)
def _close_figures():
    yield
    plt.close("all")


@pytest.fixture(scope="module")
def screened():
    df = buscarpy.generate_dataset(N=5000, prevalence=0.02, bias=10, random_seed=1)
    return df["relevant"].to_numpy()


def test_generate_dataset():
    df = buscarpy.generate_dataset(N=1000, prevalence=0.05, random_seed=2)
    assert list(df.columns) == ["relevant", "id"]
    assert len(df) == 1000
    assert df["relevant"].sum() == 50
    again = buscarpy.generate_dataset(N=1000, prevalence=0.05, random_seed=2)
    pd.testing.assert_frame_equal(df, again)


def test_calculate_h0_known_values():
    assert buscarpy.calculate_h0(SMALL, N=25) == pytest.approx(1 / 11)
    assert buscarpy.calculate_h0(SMALL, N=25, bias=3) == pytest.approx(
        0.001976284584980237, rel=1e-6
    )


def test_calculate_h0_returns_float():
    assert type(buscarpy.calculate_h0(SMALL, N=25)) is float


@pytest.mark.parametrize(
    "labels",
    [SMALL, np.array(SMALL), np.array(SMALL, dtype=bool), pd.Series(SMALL)],
    ids=["list", "int-array", "bool-array", "series"],
)
def test_calculate_h0_input_types(labels):
    assert buscarpy.calculate_h0(labels, N=25) == pytest.approx(1 / 11)


@pytest.mark.parametrize("bias", [1, 3])
@pytest.mark.parametrize(
    ("labels", "N"),
    [([1] * 10, 10), ([1, 0, 1], 3), ([1] * 50 + [0] * 5, 56)],
    ids=["all-relevant", "all-screened", "too-few-unscreened"],
)
def test_calculate_h0_impossible_h0_is_rejected(labels, N, bias):
    # Too few unscreened documents remain to hold the ones h0 says were missed
    assert buscarpy.calculate_h0(labels, N=N, bias=bias) == 0.0


def test_calculate_h0_nothing_found_yet():
    assert buscarpy.calculate_h0([0, 0, 0], N=100) == pytest.approx(0.97)


def test_retrospective_h0_stops_below_threshold(screened):
    result = buscarpy.retrospective_h0(
        screened, N=len(screened), batch_size=250, confidence_level=0.95, plot=False
    )
    p = np.asarray(result["p"])
    assert len(result["batch_sizes"]) == len(p)
    assert p[-1] < 0.05
    assert np.all(p[:-1] >= 0.05)


def test_recall_frontier_stops_below_threshold(screened):
    result = buscarpy.recall_frontier(screened[:1500], N=len(screened), plot=False)
    p = result["p"]
    assert len(result["recall_target"]) == len(p)
    assert result["recall_target"][0] == 0.99
    assert p[-1] < 0.01
    assert all(x >= 0.01 for x in p[:-1])


def test_plots_run(screened):
    buscarpy.retrospective_h0(screened, N=len(screened), batch_size=500)
    buscarpy.recall_frontier(screened[:1500], N=len(screened))


def test_import_does_not_load_pyplot():
    code = "import sys, buscarpy; print('matplotlib.pyplot' in sys.modules)"
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert out.stdout.strip() == "False"
