"""Synthetic tests for the unified state-mapping interface.

All tests run on simulated data with planted ground truth: a small number of
"states" are defined by distinct marker-gene blocks, reference and query
cells are drawn from those state profiles by Poisson sampling, and query
cells are placed on jittered grid coordinates to mimic spatial data. No real
dataset is touched; the tests verify the *software contract* of the unified
interface (one API, posterior + uncertainty, determinism, validation), not
any empirical property of real biology.
"""

import numpy as np
import pytest

from src.state_mapping import (
    BaseMapper,
    Cell2locationMapper,
    MappingResult,
    ScviScanviMapper,
    TangramMapper,
    UnifiedMapper,
    available_methods,
)

# Fixed simulation defaults: small enough to run in well under a second,
# structured enough that the planted states are clearly recoverable.
N_STATES = 3
N_GENES = 60
MARKERS_PER_STATE = 12
N_REFERENCE = 300
N_QUERY = 120
SIM_SEED = 20240901


def simulate_spatial_dataset(
    seed=SIM_SEED,
    n_states=N_STATES,
    n_genes=N_GENES,
    markers_per_state=MARKERS_PER_STATE,
    n_reference=N_REFERENCE,
    n_query=N_QUERY,
):
    """Simulate a labeled reference and spatial query with planted states.

    Each state owns a block of ``markers_per_state`` genes whose expression
    is strongly boosted relative to a shared low background program, so the
    states are separable by expression alone. Counts are Poisson-sampled
    from state profiles scaled by per-cell library sizes, which injects
    realistic sampling noise without blurring the planted structure.

    Args:
        seed: Seed for the simulation RNG.
        n_states: Number of planted states.
        n_genes: Total number of genes (must exceed
            ``n_states * markers_per_state``).
        markers_per_state: Number of marker genes boosted per state.
        n_reference: Number of labeled reference cells to draw.
        n_query: Number of query cells to draw.

    Returns:
        Tuple ``(reference_counts, reference_labels, query_counts,
        query_labels, query_coords)`` where counts are ``float64`` matrices,
        labels are string arrays, and ``query_coords`` is an ``(n_query, 2)``
        array of jittered grid coordinates mimicking spatial positions.
    """
    rng = np.random.default_rng(seed)
    if n_states * markers_per_state > n_genes:
        raise ValueError("marker blocks must fit inside the gene panel")

    # Shared low-background program plus per-state marker boosts.
    profiles = rng.gamma(shape=0.5, scale=0.2, size=(n_states, n_genes)) + 0.05
    for state in range(n_states):
        block = slice(state * markers_per_state, (state + 1) * markers_per_state)
        profiles[state, block] += 3.0
    profiles /= profiles.sum(axis=1, keepdims=True)

    def _sample_cells(labels_idx):
        """Draw Poisson counts for cells of the given state indices."""
        library = rng.integers(1500, 2500, size=labels_idx.shape[0])
        lam = library[:, None] * profiles[labels_idx]
        return rng.poisson(lam).astype(np.float64)

    reference_idx = np.repeat(np.arange(n_states), n_reference // n_states)
    rng.shuffle(reference_idx)
    reference_counts = _sample_cells(reference_idx)
    reference_labels = np.array([f"state_{i}" for i in reference_idx])

    query_idx = rng.integers(0, n_states, size=n_query)
    query_counts = _sample_cells(query_idx)
    query_labels = np.array([f"state_{i}" for i in query_idx])

    # Jittered grid coordinates: spatial layout is deliberately independent
    # of state identity (current backends are expression-only).
    side = int(np.ceil(np.sqrt(n_query)))
    rows, cols = np.meshgrid(np.arange(side), np.arange(side), indexing="ij")
    grid = np.stack([rows.ravel(), cols.ravel()], axis=1)[:n_query] * 100.0
    query_coords = grid + rng.uniform(-10.0, 10.0, size=grid.shape)

    return reference_counts, reference_labels, query_counts, query_labels, query_coords


@pytest.fixture(scope="module")
def spatial_dataset():
    """Module-scoped simulated dataset shared across tests."""
    return simulate_spatial_dataset()


# ---------------------------------------------------------------------------
# Contract: one API, registered methods
# ---------------------------------------------------------------------------


def test_available_methods_lists_three_candidates():
    """The registry exposes exactly the three planned candidate methods."""
    assert available_methods() == ("cell2location", "scvi_scanvi", "tangram")


def test_unknown_method_raises():
    """An unregistered method name is rejected with a clear error."""
    with pytest.raises(ValueError, match="unknown method"):
        UnifiedMapper(method="not_a_method")


def test_all_backends_share_one_api(spatial_dataset):
    """Every registered backend honors fit(reference) -> map(query)."""
    reference_counts, reference_labels, query_counts, _, query_coords = spatial_dataset
    for method in available_methods():
        mapper = UnifiedMapper(method=method, seed=7)
        result = mapper.fit(reference_counts, reference_labels).map(
            query_counts, query_coords=query_coords
        )
        assert isinstance(result, MappingResult)
        assert result.method == method
        assert result.posterior.shape == (query_counts.shape[0], N_STATES)


# ---------------------------------------------------------------------------
# Acceptance: recover known labels on simulated spatial data
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "method, min_accuracy",
    [
        ("cell2location", 0.95),
        ("tangram", 0.95),
        ("scvi_scanvi", 0.90),
    ],
)
def test_recovers_known_labels(spatial_dataset, method, min_accuracy):
    """Each backend recovers planted state labels well above chance."""
    reference_counts, reference_labels, query_counts, query_labels, query_coords = (
        spatial_dataset
    )
    result = UnifiedMapper(method=method, seed=0).fit(
        reference_counts, reference_labels
    ).map(query_counts, query_coords=query_coords)
    accuracy = float(np.mean(result.predicted_labels == query_labels))
    assert accuracy >= min_accuracy, (
        f"{method} recovered only {accuracy:.3f} of planted labels"
    )


# ---------------------------------------------------------------------------
# Acceptance: deterministic given a seed
# ---------------------------------------------------------------------------


def test_deterministic_given_seed(spatial_dataset):
    """Identical inputs and seed give bitwise-identical outputs."""
    reference_counts, reference_labels, query_counts, _, _ = spatial_dataset
    for method in available_methods():
        first = UnifiedMapper(method=method, seed=42).fit(
            reference_counts, reference_labels
        ).map(query_counts)
        second = UnifiedMapper(method=method, seed=42).fit(
            reference_counts, reference_labels
        ).map(query_counts)
        np.testing.assert_array_equal(first.posterior, second.posterior)
        np.testing.assert_array_equal(first.uncertainty, second.uncertainty)


def test_facade_matches_direct_backend(spatial_dataset):
    """The facade adds no computation of its own over the wrapped backend."""
    reference_counts, reference_labels, query_counts, _, _ = spatial_dataset
    direct = TangramMapper(seed=3).fit(reference_counts, reference_labels).map(
        query_counts
    )
    via_facade = UnifiedMapper(method="tangram", seed=3).fit(
        reference_counts, reference_labels
    ).map(query_counts)
    np.testing.assert_array_equal(direct.posterior, via_facade.posterior)


# ---------------------------------------------------------------------------
# Contract: posterior + uncertainty semantics
# ---------------------------------------------------------------------------


def test_posterior_is_row_stochastic(spatial_dataset):
    """Posterior rows are non-negative and sum to one."""
    reference_counts, reference_labels, query_counts, _, _ = spatial_dataset
    for method in available_methods():
        result = UnifiedMapper(method=method, seed=0).fit(
            reference_counts, reference_labels
        ).map(query_counts)
        assert np.all(result.posterior >= 0.0)
        np.testing.assert_allclose(
            result.posterior.sum(axis=1), np.ones(query_counts.shape[0]), atol=1e-8
        )


def test_uncertainty_is_bounded_and_consistent(spatial_dataset):
    """Uncertainty equals 1 - max posterior and stays within [0, 1]."""
    reference_counts, reference_labels, query_counts, _, _ = spatial_dataset
    result = UnifiedMapper(method="cell2location", seed=0).fit(
        reference_counts, reference_labels
    ).map(query_counts)
    assert np.all(result.uncertainty >= 0.0)
    assert np.all(result.uncertainty <= 1.0)
    np.testing.assert_allclose(
        result.uncertainty, 1.0 - np.max(result.posterior, axis=1), atol=1e-12
    )


def test_confident_simulation_yields_low_median_uncertainty(spatial_dataset):
    """On clearly separable simulated data, most cells map confidently."""
    reference_counts, reference_labels, query_counts, _, _ = spatial_dataset
    result = UnifiedMapper(method="cell2location", seed=0).fit(
        reference_counts, reference_labels
    ).map(query_counts)
    assert float(np.median(result.uncertainty)) < 0.1


def test_coordinates_validated_and_echoed(spatial_dataset):
    """Valid coordinates pass through unchanged; bad shapes are rejected."""
    reference_counts, reference_labels, query_counts, _, query_coords = spatial_dataset
    mapper = UnifiedMapper(method="tangram", seed=0).fit(
        reference_counts, reference_labels
    )
    result = mapper.map(query_counts, query_coords=query_coords)
    np.testing.assert_array_equal(result.coordinates, query_coords)
    with pytest.raises(ValueError, match="query_coords"):
        mapper.map(query_counts, query_coords=query_coords[:, :1])
    with pytest.raises(ValueError, match="query_coords"):
        mapper.map(query_counts, query_coords=query_coords[:-1])


# ---------------------------------------------------------------------------
# Contract: input validation
# ---------------------------------------------------------------------------


def test_map_before_fit_raises(spatial_dataset):
    """map() before fit() is a RuntimeError, not silent garbage."""
    _, _, query_counts, _, _ = spatial_dataset
    with pytest.raises(RuntimeError, match="before fit"):
        UnifiedMapper(method="cell2location").map(query_counts)


def test_gene_dimension_mismatch_raises(spatial_dataset):
    """Query gene count must match the fitted reference."""
    reference_counts, reference_labels, query_counts, _, _ = spatial_dataset
    mapper = UnifiedMapper(method="cell2location").fit(
        reference_counts, reference_labels
    )
    with pytest.raises(ValueError, match="genes"):
        mapper.map(query_counts[:, :-1])


@pytest.mark.parametrize("method", available_methods())
def test_invalid_inputs_raise(spatial_dataset, method):
    """Malformed reference/query inputs are rejected for every backend."""
    reference_counts, reference_labels, query_counts, _, _ = spatial_dataset
    mapper = UnifiedMapper(method=method)

    with pytest.raises(ValueError, match="non-negative"):
        mapper.fit(-reference_counts, reference_labels)

    non_finite = reference_counts.copy()
    non_finite[0, 0] = np.nan
    with pytest.raises(ValueError, match="finite"):
        mapper.fit(non_finite, reference_labels)

    with pytest.raises(ValueError, match="does not match"):
        mapper.fit(reference_counts, reference_labels[:-1])

    with pytest.raises(ValueError, match="2-D"):
        mapper.fit(reference_counts.ravel(), reference_labels)

    fitted = mapper.fit(reference_counts, reference_labels)
    with pytest.raises(ValueError, match="non-empty"):
        fitted.map(query_counts[:0])


def test_constructor_arguments_validated():
    """Backend hyperparameters are validated at construction time."""
    with pytest.raises(ValueError, match="seed"):
        UnifiedMapper(method="cell2location", seed=-1)
    with pytest.raises(ValueError, match="dispersion"):
        Cell2locationMapper(dispersion=0.0)
    with pytest.raises(ValueError, match="temperature"):
        TangramMapper(temperature=-0.5)
    with pytest.raises(ValueError, match="n_neighbors"):
        ScviScanviMapper(n_neighbors=0)


def test_knn_clips_neighbors_to_reference_size():
    """k larger than the reference is clipped instead of failing."""
    rng = np.random.default_rng(0)
    reference_counts = rng.poisson(5, size=(6, 10)).astype(float)
    reference_labels = np.array(["a", "a", "a", "b", "b", "b"])
    mapper = ScviScanviMapper(seed=0, n_neighbors=100)
    result = mapper.fit(reference_counts, reference_labels).map(reference_counts)
    assert result.posterior.shape == (6, 2)


def test_base_mapper_is_abstract():
    """The shared contract cannot be instantiated without a backend."""
    with pytest.raises(TypeError):
        BaseMapper(seed=0)
