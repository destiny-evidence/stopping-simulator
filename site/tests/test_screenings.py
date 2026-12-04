import json

from stopping_sim import screenings
from stopping_sim.calibrate import Ranking


def test_gaps_round_trip():
    for positions in ([], [0], [0, 1, 2], [4, 9, 10, 250]):
        gaps = screenings.gaps(positions)
        assert all(g >= 0 for g in gaps)
        assert screenings.positions(gaps) == positions


def test_order_puts_ranked_records_after_random_start():
    r = Ranking(
        dataset="d",
        run=2,
        random_start=5,
        start_relevant=1,
        N=10,
        positions=[0, 3],
        start_positions=[2],
    )
    o = screenings.order(r, "D")
    assert o == {
        "dataset": "d",
        "name": "D",
        "run": 2,
        "N": 15,
        "sample": 5,
        "gaps": [2, 2, 2],
    }
    assert screenings.positions(o["gaps"]) == [2, 5, 8]


def test_write_is_valid_json(tmp_path):
    orders = [
        {"dataset": "d", "name": "D", "run": 1, "N": 3, "sample": 0, "gaps": [0, 1]}
    ]
    path = tmp_path / "screenings.json"
    screenings.write(path, orders)
    d = json.loads(path.read_text())
    assert d["orders"] == orders
    assert "CC-BY-4.0" in d["source"]
