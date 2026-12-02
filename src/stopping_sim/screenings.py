"""Write the screening orders of Repke et al. (2026) for the stopping game.

Run as `uv run python -m stopping_sim.screenings data/zenodo-18303280 calibration`.

Each whole order is written with its dataset, run, number of records, the size of
its random start and the positions of its relevant records as gaps: the position
of the first relevant record, then the number of irrelevant records between each
relevant record and the next.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from stopping_sim.calibrate import Ranking, load

SOURCE = (
    "Repke et al. (2026), Zenodo record 18303280 "
    "(https://doi.org/10.5281/zenodo.18303280), CC-BY-4.0"
)


def gaps(positions: list[int]) -> list[int]:
    """Irrelevant records before each relevant record since the previous one."""
    return [b - a - 1 for a, b in zip([-1, *positions], positions, strict=False)]


def positions(gaps: list[int]) -> list[int]:
    """Positions of the relevant records, the inverse of `gaps`."""
    out, p = [], -1
    for g in gaps:
        p += g + 1
        out.append(p)
    return out


def order(r: Ranking, name: str) -> dict:
    """One screening order: random start followed by the ranked records."""
    relevant = r.start_positions + [r.random_start + p for p in r.positions]
    return {
        "dataset": r.dataset,
        "name": name,
        "run": int(r.run),
        "N": r.random_start + r.N,
        "sample": r.random_start,
        "gaps": gaps(relevant),
    }


def names(root: Path) -> dict[str, str]:
    """Display name of each dataset, by file stem."""
    return {
        p.stem: json.loads(p.read_text())["name"] for p in sorted(root.glob("*.json"))
    }


def write(path: Path, orders: list[dict]) -> None:
    """Writes one order per line."""
    lines = ",\n".join(json.dumps(o, separators=(",", ":")) for o in orders)
    path.write_text(f'{{"source": {json.dumps(SOURCE)}, "orders": [\n{lines}\n]}}\n')


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    label = names(src)
    orders = [order(r, label[r.dataset]) for r in load(src)]
    out.mkdir(parents=True, exist_ok=True)
    write(out / "screenings.json", orders)
    print(f"{len(orders)} orders from {len(label)} datasets")
