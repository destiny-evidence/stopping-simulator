"""Figure of the records saved at a 95% recall target and 95% confidence by buscar's
original criterion.

`mise run savings:figure` plots `calibration/savings.csv`, written by
`stopping_sim.savings`, to `figures/savings.svg` and `figures/savings.png`.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Any

import matplotlib as mpl
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.layout_engine import ConstrainedLayoutEngine
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
from matplotlib.typing import RcKeyType

INK = "#191919"
MUTED = "#666666"
AXIS = "#b8b8b8"
GRID = "#e6e6e6"
SERIES = "#257de0"
OTHERS = "#c8c8c8"
TICKS = [1000, 3000, 10000, 50000]
STYLE: dict[RcKeyType, Any] = {
    "font.size": 7.5,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.titlecolor": INK,
    "axes.titlesize": 8.5,
    "axes.titlelocation": "left",
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "xtick.color": AXIS,
    "ytick.color": AXIS,
    "xtick.labelcolor": MUTED,
    "ytick.labelcolor": MUTED,
    "legend.frameon": False,
    "svg.hashsalt": "stopping-sim",
}

Series = dict[float, list[dict[str, float]]]


def read(
    path: Path, tau: float = 0.95, confidence: float = 0.95, test: str = "original"
) -> Series:
    """Rows of one test and setting by prevalence, ordered by number of records."""
    series: Series = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            if row.pop("test") != test:
                continue
            r = {k: float(v) for k, v in row.items()}
            if r["recall_target"] == tau and r["confidence"] == confidence:
                series.setdefault(r["prevalence"], []).append(r)
    return {
        p: sorted(rows, key=lambda r: r["records"])
        for p, rows in sorted(series.items())
    }


def _thousands(x: float, _pos: int) -> str:
    return f"{x:,.0f}"


def _panel(ax: Axes, series: Series, p: float, key: str, scale: float) -> None:
    """Median and 5th-95th percentile range at prevalence p, over the other medians."""

    def values(rows: list[dict[str, float]], q: str) -> list[float]:
        return [r[f"{key}_q{q}"] * scale for r in rows]

    for other, rows in series.items():
        if other != p:
            x = [r["records"] for r in rows]
            ax.plot(x, values(rows, "50"), color=OTHERS, linewidth=1)
    rows = series[p]
    x = [r["records"] for r in rows]
    ax.fill_between(
        x, values(rows, "05"), values(rows, "95"), color=SERIES, alpha=0.12, lw=0
    )
    ax.plot(x, values(rows, "50"), color=SERIES, linewidth=1.5)
    ax.set_xscale("log")
    ax.set_xlim(TICKS[0], TICKS[-1])
    ax.xaxis.set_major_locator(FixedLocator(TICKS))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(_thousands))


def plot(series: Series) -> Figure:
    """Share of records saved above the number saved, one column per prevalence."""
    with mpl.rc_context(STYLE):
        fig = Figure(figsize=(6.3, 4.2), layout=ConstrainedLayoutEngine(wspace=0.08))
        axes = fig.subplots(2, len(series), sharex=True, sharey="row", squeeze=False)
        for col, p in enumerate(series):
            share, count = axes[0][col], axes[1][col]
            _panel(share, series, p, "saved_share", 100)
            _panel(count, series, p, "saved", 1)
            share.set_title(f"{p:.0%} of records relevant")
            count.set_xlabel("Records")
        share, count = axes[0][0], axes[1][0]
        share.set_ylim(0, 70)
        share.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.0f}%"))
        share.set_ylabel("Share of records saved")
        count.set_yscale("log")
        count.set_ylim(10, 50000)
        count.yaxis.set_major_locator(FixedLocator([10, 100, 1000, 10000]))
        count.yaxis.set_minor_locator(NullLocator())
        count.yaxis.set_major_formatter(FuncFormatter(_thousands))
        count.set_ylabel("Records saved")
    return fig


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    fig = plot(read(src))
    with mpl.rc_context(STYLE):
        fig.savefig(out.with_suffix(".svg"), metadata={"Date": None})
        fig.savefig(out.with_suffix(".png"), dpi=300)
