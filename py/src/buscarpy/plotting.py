"""Plots of the results of `recall_frontier` and `retrospective_h0`."""

try:
    import matplotlib.pyplot as plt
    from matplotlib.axes import Axes
except ImportError as e:
    raise ImportError(
        "buscarpy.plotting needs matplotlib: pip install 'buscarpy[plot]'"
    ) from e
import numpy as np
from numpy.typing import ArrayLike


def plot_recall_frontier(result: dict, ax: Axes | None = None) -> Axes:
    """
    Plot the p score against the recall target.

    :param result: The dictionary returned by `recall_frontier`.
    :param ax: The axes to draw on. A new figure is created when this is None.
    :return: The axes drawn on.
    """
    if ax is None:
        _, ax = plt.subplots()
    ax.plot(result["recall_target"], result["p"], "o-")
    ax.set_xlabel("Recall target")
    ax.set_ylabel("p score for H0 that recall target missed")
    return ax


def plot_retrospective_h0(
    labels_: ArrayLike, result: dict, ax: Axes | None = None
) -> tuple[Axes, Axes]:
    """
    Plot the relevant documents found and the p score after each batch.

    The cumulative number of relevant documents is drawn on `ax`
    and the p scores on a second y axis.

    :param labels_: The labels passed to `retrospective_h0`.
    :param result: The dictionary returned by `retrospective_h0`.
    :param ax: The axes to draw on. A new figure is created when this is None.
    :return: The axes with the cumulative count and the axes with the p scores.
    """
    if ax is None:
        _, ax = plt.subplots()
    ax.plot(np.asarray(labels_).cumsum())
    ax_p = ax.twinx()
    ax_p.scatter(result["batch_sizes"], result["p"])
    ax.set_xlabel("Documents screened")
    ax.set_ylabel("Relevant documents identified")
    ax_p.set_ylabel("p score for H0 that recall target missed")
    return ax, ax_p
