"""Unified in-memory interface for mapping reference states onto query cells.

This module is the planning-stage implementation of the repository's core
software contract: three candidate mapping methods (cell2location, Tangram,
and scVI/scANVI-style label transfer) exposed behind a single, identical API
so that a later benchmark can compare *methods* rather than *interfaces*.

Scope and honesty notes
------------------------
Everything here operates on in-memory count matrices. No real dataset is
loaded, no file is read, and no empirical claim is made or implied. Each
backend is a deliberately lightweight, deterministic estimator that mirrors
the *mathematical flavor* of the method it stands in for (count-model
posterior, similarity alignment, latent-space neighbor voting). It is not a
re-implementation of the corresponding published tool; swapping in the real
tools later is a separate, explicitly out-of-scope task. The public API is
what downstream issues depend on, so it is designed to remain stable when
backends are upgraded.

Unified contract
----------------
``fit(reference_counts, reference_labels)`` learns per-state information from
a labeled single-nucleus reference; ``map(query_counts, query_coords=None)``
returns a :class:`MappingResult` carrying a per-cell posterior over states
(rows sum to one) and a per-cell uncertainty in ``[0, 1]``. All estimators
are deterministic given the constructor seed; identical inputs and seed
produce bitwise-identical outputs.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence, Tuple, Type

import numpy as np

__all__ = [
    "MappingResult",
    "BaseMapper",
    "Cell2locationMapper",
    "TangramMapper",
    "ScviScanviMapper",
    "UnifiedMapper",
    "available_methods",
]


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MappingResult:
    """Output of mapping query cells onto reference states.

    Attributes:
        posterior: Array of shape ``(n_query, n_states)`` with the posterior
            probability of each reference state for each query cell. Every
            row is non-negative and sums to one (within floating-point
            tolerance).
        uncertainty: Array of shape ``(n_query,)`` with per-cell mapping
            uncertainty, defined as ``1 - max(posterior)``: 0 means the
            posterior concentrates on a single state, values near 1 mean the
            cell is essentially unassigned. Downstream consumers may
            threshold or weight by this value.
        state_labels: Array of shape ``(n_states,)`` with the label string
            corresponding to each posterior column, in column order.
        method: Registry name of the backend that produced the result
            (e.g. ``"cell2location"``).
        coordinates: Optional array of shape ``(n_query, 2)`` echoing the
            validated spatial coordinates passed to ``map``. Carried through
            unchanged so downstream spatial steps can join posteriors back to
            positions without re-validating.
    """

    posterior: np.ndarray
    uncertainty: np.ndarray
    state_labels: np.ndarray
    method: str
    coordinates: Optional[np.ndarray] = field(default=None)

    @property
    def predicted_labels(self) -> np.ndarray:
        """Return the argmax state label for each query cell.

        Returns:
            Array of shape ``(n_query,)`` with the highest-posterior state
            label per cell. Convenience accessor; the full posterior remains
            the primary output and should be preferred for any downstream
            uncertainty-aware analysis.
        """
        return self.state_labels[np.argmax(self.posterior, axis=1)]


# ---------------------------------------------------------------------------
# Shared validation helpers
# ---------------------------------------------------------------------------


def _as_count_matrix(x: object, name: str) -> np.ndarray:
    """Validate and return ``x`` as a 2-D non-negative finite float matrix.

    Args:
        x: Candidate count matrix (anything array-like).
        name: Human-readable argument name used in error messages.

    Returns:
        ``x`` converted to a 2-D ``float64`` :class:`numpy.ndarray`.

    Raises:
        ValueError: If ``x`` is not 2-D, has zero rows or zero columns,
            contains non-numeric, non-finite, or negative entries.
    """
    try:
        arr = np.asarray(x, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a numeric 2-D matrix: {exc}") from exc
    if arr.ndim != 2:
        raise ValueError(f"{name} must be 2-D, got {arr.ndim} dimensions")
    if arr.shape[0] == 0 or arr.shape[1] == 0:
        raise ValueError(f"{name} must be non-empty, got shape {arr.shape}")
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite values (no NaN or inf)")
    if np.any(arr < 0):
        raise ValueError(f"{name} must contain non-negative counts")
    return arr


def _as_label_vector(labels: object, n_rows: int) -> np.ndarray:
    """Validate and return state labels as a 1-D string array.

    Args:
        labels: Candidate label sequence, one entry per reference cell.
        n_rows: Expected length (number of reference cells).

    Returns:
        Labels converted to a 1-D ``str`` :class:`numpy.ndarray`.

    Raises:
        ValueError: If ``labels`` is not 1-D, its length differs from
            ``n_rows``, it is empty, or it contains empty labels.
    """
    try:
        arr = np.asarray(list(labels) if not isinstance(labels, np.ndarray) else labels)
    except TypeError as exc:
        raise ValueError(f"reference_labels must be a 1-D sequence: {exc}") from exc
    arr = arr.astype(str)
    if arr.ndim != 1:
        raise ValueError(f"reference_labels must be 1-D, got {arr.ndim} dimensions")
    if arr.shape[0] != n_rows:
        raise ValueError(
            f"reference_labels length {arr.shape[0]} does not match "
            f"the number of reference cells {n_rows}"
        )
    if arr.shape[0] == 0:
        raise ValueError("reference_labels must be non-empty")
    if np.any(np.char.strip(arr) == ""):
        raise ValueError("reference_labels must not contain empty labels")
    return arr


def _as_coordinates(coords: object, n_rows: int) -> np.ndarray:
    """Validate optional spatial coordinates as an ``(n_rows, 2)`` array.

    Args:
        coords: Candidate coordinate array, or ``None``.
        n_rows: Expected number of rows (query cells).

    Returns:
        ``None`` if ``coords`` is ``None``, otherwise a 2-D ``float64``
        :class:`numpy.ndarray` of shape ``(n_rows, 2)``.

    Raises:
        ValueError: If ``coords`` is not a finite ``(n_rows, 2)`` matrix.
    """
    if coords is None:
        return None
    try:
        arr = np.asarray(coords, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"query_coords must be a numeric (n, 2) matrix: {exc}") from exc
    if arr.shape != (n_rows, 2):
        raise ValueError(
            f"query_coords must have shape ({n_rows}, 2), got {arr.shape}"
        )
    if not np.all(np.isfinite(arr)):
        raise ValueError("query_coords must contain only finite values")
    return arr


def _softmax(log_scores: np.ndarray) -> np.ndarray:
    """Convert per-state log-scores to a row-stochastic posterior.

    Args:
        log_scores: Array of shape ``(n_cells, n_states)`` with arbitrary
            per-state log-scores (may contain large negative values).

    Returns:
        Array of the same shape where each row is the softmax of the input
        row, computed with max-subtraction for numerical stability and
        renormalized so rows sum to exactly one up to floating-point error.
    """
    shifted = log_scores - np.max(log_scores, axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=1, keepdims=True)


# ---------------------------------------------------------------------------
# Backend base class
# ---------------------------------------------------------------------------


class BaseMapper(abc.ABC):
    """Abstract base class defining the unified fit/map contract.

    Concrete backends differ only in how they score a query cell against the
    labeled reference; input validation, label bookkeeping, posterior
    normalization, and uncertainty computation live here so that every
    backend honors an identical public contract.

    Attributes:
        seed: Integer seed recorded for the reproducibility contract. All
            backends are deterministic by construction; the seed governs the
            only order-dependent step anywhere (seeded tie-breaking in the
            neighbor-based backend).
    """

    #: Registry name reported in :attr:`MappingResult.method`.
    method_name: str = "base"

    def __init__(self, seed: int = 0) -> None:
        """Initialize the mapper with an explicit seed.

        Args:
            seed: Non-negative integer seed. Stored verbatim; identical
                inputs and seed must yield bitwise-identical outputs.

        Raises:
            ValueError: If ``seed`` is not a non-negative integer.
        """
        if not isinstance(seed, (int, np.integer)) or isinstance(seed, bool) or seed < 0:
            raise ValueError("seed must be a non-negative integer")
        self.seed = int(seed)
        self._fitted = False
        self._state_labels: Optional[np.ndarray] = None
        self._n_genes: Optional[int] = None

    # -- public contract ----------------------------------------------------

    def fit(
        self, reference_counts: object, reference_labels: object
    ) -> "BaseMapper":
        """Learn per-state structure from a labeled reference matrix.

        Args:
            reference_counts: ``(n_reference, n_genes)`` non-negative count
                matrix (e.g. snRNA-seq cells by genes).
            reference_labels: Length-``n_reference`` sequence of state
                labels; each unique value defines one posterior column.

        Returns:
            ``self``, to allow ``fit(...).map(...)`` chaining.

        Raises:
            ValueError: On any malformed input (see the validation helpers).
        """
        counts = _as_count_matrix(reference_counts, "reference_counts")
        labels = _as_label_vector(reference_labels, counts.shape[0])
        # Sorted unique labels keep posterior column order deterministic
        # regardless of the row order of the incoming reference.
        self._state_labels = np.unique(labels)
        self._n_genes = counts.shape[1]
        self._fit(counts, labels)
        self._fitted = True
        return self

    def map(self, query_counts: object, query_coords: object = None) -> MappingResult:
        """Map query cells onto the fitted reference states.

        Args:
            query_counts: ``(n_query, n_genes)`` non-negative count matrix
                with genes in the same column order as the reference.
            query_coords: Optional ``(n_query, 2)`` finite coordinate array.
                Current backends are expression-only; coordinates are
                validated and echoed in the result so spatial joins stay
                trivial for downstream steps.

        Returns:
            A :class:`MappingResult` with per-cell posterior and uncertainty.

        Raises:
            RuntimeError: If called before :meth:`fit`.
            ValueError: On malformed inputs or a gene-count mismatch with
                the fitted reference.
        """
        if not self._fitted:
            raise RuntimeError("map() called before fit(); fit a reference first")
        counts = _as_count_matrix(query_counts, "query_counts")
        if counts.shape[1] != self._n_genes:
            raise ValueError(
                f"query_counts has {counts.shape[1]} genes but the fitted "
                f"reference has {self._n_genes}"
            )
        coords = _as_coordinates(query_coords, counts.shape[0])
        posterior = _softmax(self._log_scores(counts))
        uncertainty = 1.0 - np.max(posterior, axis=1)
        return MappingResult(
            posterior=posterior,
            uncertainty=uncertainty,
            state_labels=self._state_labels,
            method=self.method_name,
            coordinates=coords,
        )

    # -- backend hooks -------------------------------------------------------

    @abc.abstractmethod
    def _fit(self, counts: np.ndarray, labels: np.ndarray) -> None:
        """Store whatever per-state statistics the backend needs.

        Args:
            counts: Validated reference count matrix.
            labels: Validated per-cell state labels (string array).
        """

    @abc.abstractmethod
    def _log_scores(self, counts: np.ndarray) -> np.ndarray:
        """Compute per-state log-scores for validated query counts.

        Args:
            counts: Validated query count matrix.

        Returns:
            Array of shape ``(n_query, n_states)``; rows are turned into a
            posterior by the shared softmax in :meth:`map`.
        """


# ---------------------------------------------------------------------------
# Backend 1: count-model posterior (cell2location flavor)
# ---------------------------------------------------------------------------


class Cell2locationMapper(BaseMapper):
    """Negative-binomial count-model posterior against state profiles.

    Mirrors the flavor of cell2location: the reference defines a per-state
    gene-expression profile, and each query cell is scored by the likelihood
    of its observed counts under a count model with state-specific expected
    expression. Here the model is a fixed-dispersion negative binomial, which
    keeps the estimator closed-form and deterministic while preserving the
    key property that evidence scales with library size and per-gene
    abundance rather than with geometry.
    """

    method_name = "cell2location"

    def __init__(self, seed: int = 0, dispersion: float = 25.0) -> None:
        """Initialize the count-model mapper.

        Args:
            seed: Non-negative integer seed (see :class:`BaseMapper`).
            dispersion: Shared negative-binomial dispersion ``r``; larger
                values approach a Poisson model. Fixed (not estimated) to
                keep the planning-stage estimator deterministic.

        Raises:
            ValueError: If ``dispersion`` is not a positive finite number.
        """
        super().__init__(seed)
        if not np.isfinite(dispersion) or dispersion <= 0:
            raise ValueError("dispersion must be a positive finite number")
        self.dispersion = float(dispersion)
        self._profiles: Optional[np.ndarray] = None  # (n_states, n_genes)

    def _fit(self, counts: np.ndarray, labels: np.ndarray) -> None:
        """Estimate smoothed per-state expression profiles by pooling counts.

        Args:
            counts: Validated reference count matrix.
            labels: Validated per-cell state labels.
        """
        n_states = self._state_labels.shape[0]
        n_genes = counts.shape[1]
        profiles = np.empty((n_states, n_genes), dtype=np.float64)
        for idx, state in enumerate(self._state_labels):
            pooled = counts[labels == state].sum(axis=0)
            # Additive smoothing keeps every expected count strictly
            # positive, so downstream log-ratios are always finite.
            profiles[idx] = (pooled + 0.5) / (pooled.sum() + 0.5 * n_genes)
        self._profiles = profiles

    def _log_scores(self, counts: np.ndarray) -> np.ndarray:
        """Score query cells by NB log-likelihood under each state profile.

        Terms that are constant across states for a given cell (the
        ``lgamma`` normalization terms of the NB pmf) are omitted, which
        leaves the softmax posterior exactly unchanged.

        Args:
            counts: Validated query count matrix.

        Returns:
            ``(n_query, n_states)`` array of NB log-likelihoods.
        """
        r = self.dispersion
        library = counts.sum(axis=1, keepdims=True)  # (n_query, 1)
        scores = np.empty((counts.shape[0], self._state_labels.shape[0]))
        for idx in range(self._state_labels.shape[0]):
            # Expected per-gene counts scale the state profile to the
            # query cell's own library size.
            mu = library * self._profiles[idx][None, :]  # (n_query, n_genes)
            mu = np.clip(mu, 1e-12, None)
            scores[:, idx] = (
                r * np.log(r / (r + mu)) + counts * np.log(mu / (r + mu))
            ).sum(axis=1)
        return scores


# ---------------------------------------------------------------------------
# Backend 2: similarity alignment (Tangram flavor)
# ---------------------------------------------------------------------------


class TangramMapper(BaseMapper):
    """Cosine-similarity alignment against per-state centroids.

    Mirrors the flavor of Tangram: mapping is driven by similarity between
    normalized expression vectors rather than by a generative count model.
    Each query cell is compared to every state centroid in
    log-normalized space, and similarities are turned into a posterior by a
    temperature-scaled softmax.
    """

    method_name = "tangram"

    def __init__(self, seed: int = 0, temperature: float = 0.1) -> None:
        """Initialize the similarity-alignment mapper.

        Args:
            seed: Non-negative integer seed (see :class:`BaseMapper`).
            temperature: Softmax temperature applied to cosine similarities
                (which lie in [-1, 1]); smaller values sharpen the posterior.
                Must be positive and finite.

        Raises:
            ValueError: If ``temperature`` is not a positive finite number.
        """
        super().__init__(seed)
        if not np.isfinite(temperature) or temperature <= 0:
            raise ValueError("temperature must be a positive finite number")
        self.temperature = float(temperature)
        self._centroids: Optional[np.ndarray] = None  # (n_states, n_genes)

    @staticmethod
    def _log_normalize(counts: np.ndarray) -> np.ndarray:
        """Return log1p of counts-per-10k, the shared feature space.

        Args:
            counts: Non-negative count matrix.

        Returns:
            Library-size-normalized, log-transformed matrix of the same
            shape. Library sizes of zero (all-zero cells) are floored to one
            to keep the normalization finite.
        """
        library = np.clip(counts.sum(axis=1, keepdims=True), 1.0, None)
        return np.log1p(1e4 * counts / library)

    def _fit(self, counts: np.ndarray, labels: np.ndarray) -> None:
        """Compute per-state centroids in the log-normalized feature space.

        Args:
            counts: Validated reference count matrix.
            labels: Validated per-cell state labels.
        """
        features = self._log_normalize(counts)
        self._centroids = np.vstack(
            [features[labels == state].mean(axis=0) for state in self._state_labels]
        )

    def _log_scores(self, counts: np.ndarray) -> np.ndarray:
        """Score query cells by cosine similarity to each state centroid.

        Args:
            counts: Validated query count matrix.

        Returns:
            ``(n_query, n_states)`` array of cosine similarities divided by
            the configured temperature (log-scale scores for the softmax).
        """
        features = self._log_normalize(counts)
        # Norms are floored so all-zero cells yield a defined (zero) score
        # instead of a division by zero.
        q_norm = np.clip(np.linalg.norm(features, axis=1, keepdims=True), 1e-12, None)
        c_norm = np.clip(
            np.linalg.norm(self._centroids, axis=1, keepdims=True), 1e-12, None
        )
        similarity = (features / q_norm) @ (self._centroids / c_norm).T
        return similarity / self.temperature


# ---------------------------------------------------------------------------
# Backend 3: latent-space neighbor voting (scVI/scANVI flavor)
# ---------------------------------------------------------------------------


class ScviScanviMapper(BaseMapper):
    """Distance-weighted k-nearest-neighbor label transfer.

    Mirrors the flavor of scANVI label transfer: a query cell's state is
    read off from its nearest labeled reference neighbors in a normalized
    feature space. Votes are inverse-distance weighted and normalized into a
    posterior, so uncertainty falls out naturally when neighbors disagree.
    """

    method_name = "scvi_scanvi"

    def __init__(self, seed: int = 0, n_neighbors: int = 15) -> None:
        """Initialize the neighbor-voting mapper.

        Args:
            seed: Non-negative integer seed. Governs the seeded permutation
                used to break exact distance ties reproducibly.
            n_neighbors: Number of neighbors voting on each query cell;
                clipped to the reference size at map time. Must be a
                positive integer.

        Raises:
            ValueError: If ``n_neighbors`` is not a positive integer.
        """
        super().__init__(seed)
        if (
            not isinstance(n_neighbors, (int, np.integer))
            or isinstance(n_neighbors, bool)
            or n_neighbors < 1
        ):
            raise ValueError("n_neighbors must be a positive integer")
        self.n_neighbors = int(n_neighbors)
        self._ref_features: Optional[np.ndarray] = None
        self._ref_labels: Optional[np.ndarray] = None

    def _fit(self, counts: np.ndarray, labels: np.ndarray) -> None:
        """Store the reference in the log-normalized feature space.

        Args:
            counts: Validated reference count matrix.
            labels: Validated per-cell state labels.
        """
        library = np.clip(counts.sum(axis=1, keepdims=True), 1.0, None)
        self._ref_features = np.log1p(1e4 * counts / library)
        self._ref_labels = labels

    def _log_scores(self, counts: np.ndarray) -> np.ndarray:
        """Score query cells by inverse-distance-weighted neighbor votes.

        Args:
            counts: Validated query count matrix.

        Returns:
            ``(n_query, n_states)`` array of log vote-shares (the log of a
            distribution is a valid log-score for the shared softmax).
        """
        library = np.clip(counts.sum(axis=1, keepdims=True), 1.0, None)
        features = np.log1p(1e4 * counts / library)
        n_ref = self._ref_features.shape[0]
        k = min(self.n_neighbors, n_ref)
        # Seeded permutation + stable sort: exact distance ties are broken
        # reproducibly (and seed-dependently) instead of by row order.
        permutation = np.random.default_rng(self.seed).permutation(n_ref)
        distances = np.linalg.norm(
            features[:, None, :] - self._ref_features[permutation][None, :, :],
            axis=2,
        )  # (n_query, n_ref)
        neighbor_pos = np.argsort(distances, axis=1, kind="stable")[:, :k]
        neighbor_idx = permutation[neighbor_pos]
        neighbor_dist = np.take_along_axis(distances, neighbor_pos, axis=1)
        weights = 1.0 / (neighbor_dist + 1e-8)
        votes = np.zeros((counts.shape[0], self._state_labels.shape[0]))
        state_index = {state: i for i, state in enumerate(self._state_labels)}
        for col in range(k):
            vote_states = self._ref_labels[neighbor_idx[:, col]]
            for state, idx in state_index.items():
                votes[vote_states == state, idx] += weights[vote_states == state, col]
        # Floor votes so the log is finite; the floor is far below any real
        # vote mass, so it only matters for pathological all-tied cells.
        shares = votes / np.clip(votes.sum(axis=1, keepdims=True), 1e-12, None)
        return np.log(np.clip(shares, 1e-12, None))


# ---------------------------------------------------------------------------
# Unified facade
# ---------------------------------------------------------------------------

#: Registry mapping public method names to their backend classes. The three
#: names match the candidate methods named in the research plan.
_METHOD_REGISTRY: Dict[str, Type[BaseMapper]] = {
    "cell2location": Cell2locationMapper,
    "tangram": TangramMapper,
    "scvi_scanvi": ScviScanviMapper,
}


def available_methods() -> Tuple[str, ...]:
    """List the method names accepted by :class:`UnifiedMapper`.

    Returns:
        Sorted tuple of registered backend names.
    """
    return tuple(sorted(_METHOD_REGISTRY))


class UnifiedMapper:
    """Single entry point that hides backend differences behind one API.

    This is the interface downstream issues are written against: callers
    pick a method by registry name and interact only with
    ``fit(reference_counts, reference_labels)`` and
    ``map(query_counts, query_coords=None)``.

    Attributes:
        method: Registry name of the wrapped backend.
        seed: Seed forwarded to the backend.
        backend: The concrete :class:`BaseMapper` instance in use.
    """

    def __init__(self, method: str, seed: int = 0, **backend_kwargs: object) -> None:
        """Create a mapper wrapping the named backend.

        Args:
            method: One of :func:`available_methods`.
            seed: Non-negative integer seed forwarded to the backend.
            **backend_kwargs: Optional backend-specific settings (e.g.
                ``dispersion=...``, ``temperature=...``, ``n_neighbors=...``).

        Raises:
            ValueError: If ``method`` is not a registered name.
        """
        if method not in _METHOD_REGISTRY:
            raise ValueError(
                f"unknown method {method!r}; available: {list(available_methods())}"
            )
        self.method = method
        self.seed = seed
        self.backend = _METHOD_REGISTRY[method](seed=seed, **backend_kwargs)

    def fit(
        self, reference_counts: object, reference_labels: object
    ) -> "UnifiedMapper":
        """Fit the wrapped backend on a labeled reference (see BaseMapper).

        Args:
            reference_counts: ``(n_reference, n_genes)`` count matrix.
            reference_labels: Length-``n_reference`` state labels.

        Returns:
            ``self``, to allow chaining.
        """
        self.backend.fit(reference_counts, reference_labels)
        return self

    def map(self, query_counts: object, query_coords: object = None) -> MappingResult:
        """Map query cells onto reference states (see BaseMapper).

        Args:
            query_counts: ``(n_query, n_genes)`` count matrix with genes in
                reference column order.
            query_coords: Optional ``(n_query, 2)`` spatial coordinates,
                validated and echoed in the result.

        Returns:
            A :class:`MappingResult` with posterior and uncertainty.
        """
        return self.backend.map(query_counts, query_coords=query_coords)
