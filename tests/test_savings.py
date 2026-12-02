from pathlib import Path

from stopping_sim import savings, theory

REVIEWS = Path(__file__).parents[1] / "calibration" / "reviews.json"


def test_load_rankings_weights_each_dataset_equally():
    rocs, weights = savings.load_rankings(REVIEWS)
    assert len(rocs) == len(weights)
    assert any(isinstance(r, theory.Mixture) for r in rocs)
    assert round(sum(weights)) == 81


def test_stricter_settings_save_no_more():
    rocs = [theory.make_roc("binormal", 0.9, 0.8)]
    job = (3, 2000, 0.05, rocs, [1.0], 40)
    rows = {
        (r["recall_target"], r["confidence"]): r for r in savings.simulate_cell(job)
    }
    base = rows[(0.95, 0.95)]
    for q in ("saved_q05", "saved_q50", "saved_q95"):
        assert 0 <= base[q] <= 2000 - savings.SAMPLE
        assert rows[(0.99, 0.95)][q] <= base[q]
        assert rows[(0.95, 0.99)][q] <= base[q]
    assert base["saved_q05"] <= base["saved_q50"] <= base["saved_q95"]
    assert savings.simulate_cell(job) == savings.simulate_cell(job)
