import warnings
from importlib.metadata import version as _version

import numpy as np
from numpy.typing import ArrayLike
from scipy.stats import hypergeom, nchypergeom_wallenius

Array = np.ndarray[tuple[int], np.dtype[np.int8]]

__version__ = _version("buscarpy")


def generate_dataset(
    N: int = 20000,
    prevalence: float = 0.01,
    bias: float = 10,
    random_seed: int | None = None,
) -> Array:
    """
    Generate a dataset resembling the kind created through machine learning
    prioritised screening.

    :param N: The number of documents returned by the query
    :type N: int
    :param prevalence: The proportion of those documents which are relevant
    :type prevalence: float
    :param bias: The likelihood of drawing a random relevant document over the
        likelihood of drawing a random irrelevant document. The higher this is,
        the better our ML has worked.
    :type bias: float
    :param random_seed: A random seed. Set this to ensure the same sequence of
        documents is drawn each time the code is run.
    :type random_seed: int|None
    :return: `N` labels in screening order, of which `prevalence`*`N` are 1
        (relevant) and the rest 0 (irrelevant)
    :rtype: np.ndarray

    """
    sample = np.zeros(N, dtype=np.int8)
    n_relevant_docs = round(N * prevalence)
    sample[:n_relevant_docs] = 1
    ps = np.ones(N)
    ps[:n_relevant_docs] = bias
    ps = ps / ps.sum()

    rng = np.random.default_rng(seed=random_seed)
    return rng.choice(sample, sample.shape, replace=False, p=ps)


def _k_hat(r_seen, r_urn: np.ndarray, recall_target: float) -> np.ndarray:
    """
    Return the number of relevant documents each urn population holds under h0.

    Under h0 fewer than `recall_target` of all relevant documents were found,
    so at least floor(r_seen / recall_target) + 1 exist, and all of them except
    those seen before the urn are in the urn or the unscreened documents.

    :param r_seen: Relevant documents seen in total.
    :param r_urn: Relevant documents in each urn.
    """
    return np.floor(r_seen / recall_target + 1 - (r_seen - r_urn))


def _candidate_urns(urns: np.ndarray) -> np.ndarray:
    """
    Return the indices of the urns that can hold the minimum p.

    Extending an urn by an older irrelevant document never raises p, and by
    an older relevant document never lowers it, so the minimum is at an urn
    whose next older document is relevant, or at the full sequence.
    Both rules are proven for bias 1; for bias != 1 they rest on a numerical
    check against every urn, which found no violation beyond 1e-9 relative.

    :param urns: Labels in reverse screening order, so urn i holds the
        first i + 1 entries.
    """
    return np.append(np.flatnonzero(urns[1:] == 1), urns.shape[0] - 1)


def calculate_h0(
    labels_: ArrayLike,
    N: int,
    recall_target: float = 0.95,
    bias: float = 1,
) -> float:
    """
    Calculates a p-score for our null hypothesis h0,
    that we have missed our recall target `recall_target`.

    :param labels_: An ordered sequence of 1s and 0s representing, in the order
        in which they were screened, relevant and irrelevant documents
        respectively.
    :type labels_: list|np.array|pd.Series
    :param N: The total number of documents from which you want to find the
        relevant examples. The size of the haystack.
    :type N: int
    :param recall_target: The proportion of truly relevant documents you want
        to find, defaults to 0.95
    :type recall_target: float
    :param bias: The assumed likelihood of drawing a random relevant document
        over the likelihood of drawing a random irrelevant document. The higher
        this is, the better our ML has worked. When this is different to 1,
        we calculate the p score using biased urns.
    :type bias: float
    :return: a p-score for our null hypothesis.
        We can reject the null hypothesis (and stop screening)
        if p is below 1 - our confidence level.
    :rtype: float

    """
    labels = np.asarray(labels_, dtype=np.int_)

    r_seen = labels.sum()  # how many relevant docs have been seen
    urns = labels[::-1]  # urns of previous 1,2,...,N documents
    urn_sizes = np.arange(urns.shape[0]) + 1  # The sizes of these urns
    r_urn = urns.cumsum()  # relevant documents in each urn
    k_hat = _k_hat(r_seen, r_urn, recall_target)
    # Each urn plus all unscreened documents
    pop_sizes = N - (urns.shape[0] - urn_sizes)
    # Where k_hat exceeds the population, too few documents remain unscreened
    # to hold the documents h0 says we missed, so h0 is rejected outright
    if np.any(k_hat > pop_sizes):
        return 0.0
    candidates = _candidate_urns(urns)
    r_urn = r_urn[candidates]
    pop_sizes = pop_sizes[candidates]
    k_hat = k_hat[candidates]
    urn_sizes = urn_sizes[candidates]
    if bias == 1:
        p = hypergeom.cdf(  # the probability of observing
            r_urn,  # the number of relevant documents in the sample
            pop_sizes,  # In a population made up out of the urn and all remaining docs
            k_hat,  # Where K_hat docs in the population are actually relevant
            urn_sizes,  # After observing this many documents
        )
    else:
        p = nchypergeom_wallenius.cdf(
            r_urn,  # the number of relevant documents in the sample
            pop_sizes,  # In a population made up out of the urn and all remaining docs
            k_hat,  # Where K_hat docs in the population are actually relevant
            urn_sizes,  # After observing this many documents
            # Where we are bias times more likely to pick a random relevant document
            bias,
        )
    return float(p.min())


def _warn_plot_deprecated(plot_function: str) -> None:
    warnings.warn(
        f"The plot argument is deprecated; use buscarpy.plotting.{plot_function}",
        DeprecationWarning,
        stacklevel=3,
    )


def recall_frontier(
    labels_: ArrayLike, N: int, bias: float = 1, plot: bool | None = None
) -> dict:
    """
    Calculates a p-score for our null hypothesis h0,
    that we have missed our recall target `recall_target`,
    across a range of recall_targets.

    :param labels_: An ordered sequence of 1s and 0s representing, in the order
        in which they were screened, relevant and irrelevant documents
        respectively.
    :type labels_: list|np.array|pd.Series
    :param N: The total number of documents from which you want to find the
        relevant examples. The size of the haystack.
    :type N: int
    :param bias: The assumed likelihood of drawing a random relevant document
        over the likelihood of drawing a random irrelevant document. The higher
        this is, the better our ML has worked. When this is different to 1,
        we calculate the p score using biased urns.
    :type bias: float
    :param plot: Deprecated, use `buscarpy.plotting.plot_recall_frontier`.
    :type plot: bool|None
    :return: A dictionary containing a list of recall targets: `recall_target`.
        alongside a list of p-scores: `p`.
    :rtype: dict

    """

    recall_target = 0.99
    p_scores = []
    recall_targets = []
    while recall_target > 0:
        p = calculate_h0(labels_, N, recall_target, bias)
        p_scores.append(p)
        recall_targets.append(recall_target)
        recall_target -= 0.005
        if p < 0.01:
            break

    result = {"recall_target": recall_targets, "p": p_scores}
    if plot is not None:
        _warn_plot_deprecated("plot_recall_frontier")
        if plot:
            from buscarpy.plotting import plot_recall_frontier

            plot_recall_frontier(result)
    return result


def retrospective_h0(
    labels_: ArrayLike,
    N: int,
    recall_target: float = 0.95,
    bias: float = 1,
    batch_size: int = 1000,
    confidence_level: float = 0.95,
    plot: bool | None = None,
) -> dict:
    """
    Calculates a p-score for our null hypothesis h0,
    that we have missed our recall target `recall_target`,
    every `batch_size` documents

    :param labels_: An ordered sequence of 1s and 0s representing, in the order
        in which they were screened, relevant and irrelevant documents
        respectively.
    :type labels_: list|np.array|pd.Series
    :param N: The total number of documents from which you want to find the
        relevant examples. The size of the haystack.
    :type N: int
    :param recall_target: The proportion of truly relevant documents you want
        to find, defaults to 0.95
    :type recall_target: float
    :param bias: The assumed likelihood of drawing a random relevant document
        over the likelihood of drawing a random irrelevant document. The higher
        this is, the better our ML has worked. When this is different to 1,
        we calculate the p score using biased urns.
    :type bias: float
    :param batch_size: The size of the batches for which we will calculate our
        stopping criteria. Smaller batches = greater granularity = more
        computation time.
    :type batch_size: int
    :param confidence_level: The score will be calculated until p is smaller
        than 1-`confidence_level`
    :type batch_size: int
    :param plot: Deprecated, use `buscarpy.plotting.plot_retrospective_h0`.
    :type plot: bool|None
    :return: A dictionary containing a list of batch sizes: `batch_sizes`.
        alongside a list of p-scores: `p`.
    :rtype: dict

    """

    labels = np.asarray(labels_, dtype=np.int_)

    batch_sizes = np.arange(labels.shape[0])[batch_size::batch_size]
    batch_sizes = np.append(batch_sizes, labels.shape[0])

    batch_ps = []

    for n_seen_batch in batch_sizes:
        batch_labels = labels[:n_seen_batch]
        p_h0 = calculate_h0(batch_labels, N=N, recall_target=recall_target, bias=bias)
        batch_ps.append(p_h0)

        if p_h0 < (1.0 - confidence_level):
            break

    batch_ps = np.array(batch_ps)
    batch_sizes = batch_sizes[: batch_ps.shape[0]]

    result = {"batch_sizes": batch_sizes, "p": batch_ps}
    if plot is not None:
        _warn_plot_deprecated("plot_retrospective_h0")
        if plot:
            from buscarpy.plotting import plot_retrospective_h0

            plot_retrospective_h0(labels, result)
    return result
