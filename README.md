# SEA-AD snRNA→MERFISH State Mapping

This independent research repository plans and tracks a computational method for mapping single-nucleus RNA-seq disease states onto MERFISH spatial coordinates in the SEA-AD atlas. It provides data-free mapping and evaluation utilities for transparent review and extension.

It builds on the frozen donor-level QC, analytical dataset, and pseudo-progression modeling of the companion repository `sea-ad-spatial-progression-niches`, which are prerequisites for the planned analyses.

## Introduction

Disease states defined by snRNA-seq are molecularly rich but spatially blind; MERFISH sections of the same SEA-AD donors are spatially resolved but measure only a ~1,100-gene panel. This project maps snRNA-seq disease states onto MERFISH spatial coordinates so that state progression can be read in tissue context. Three candidate mapping methods — cell2location, Tangram, and scVI/scANVI-style label transfer — sit behind one unified, deterministic interface so a later benchmark compares *methods*, not *interfaces* (issue #1, closed). See [docs/INTRODUCTION.md](docs/INTRODUCTION.md) for a gentle entry point.

## Extended introduction

The full framing — why state mapping rather than direct MERFISH state calling, why the unified-interface design, the relationship to the companion niche analysis, scope limits (the current backends are deterministic stand-ins, not re-implementations of the published tools), and the citation background — is developed in [docs/EXTENDED_INTRODUCTION.md](docs/EXTENDED_INTRODUCTION.md). Benchmark metrics, thresholds, and the primary-method selection rules are pre-registered in [docs/ANALYSIS_PLAN.md](docs/ANALYSIS_PLAN.md) (v0.1, issues #9 and #13, both closed; append-only after the first real-data run).

## Materials and methods

Methods, design decisions, and statistical hygiene rules (donor-level inference only, explicit recorded seeds, frozen versioned inputs, panel-limitation disclosure) are specified in [docs/METHODS.md](docs/METHODS.md). The implemented software contract lives in `src/state_mapping.py`: a single `fit(reference_counts, reference_labels)` → `map(query_counts, query_coords=None)` API wrapping the three candidate backends, returning per-cell state posteriors (rows sum to one) plus per-cell uncertainty, deterministic given an explicit seed. Synthetic contract tests live in `tests/test_state_mapping.py`. All code carries Google-style docstrings.

## Results

**Current status: planning stage; no empirical calculation has been run on real data.** All empirical tables and figures are pre-registered placeholders in [docs/RESULTS.md](docs/RESULTS.md) — captioned, column-fixed, and linked to their authorizing issues — to be filled only as gated work completes:

- Tables 1–4: held-out benchmark accuracy by granularity tier, calibration (ECE/NLL), selection-rule verdicts, runtime/memory (issues #3, #12, #14, #15, #16; metrics pre-registered per #13).
- Tables 5–7: spatial coherence (Moran's *I*), state–niche enrichment and boundary agreement (ARI), per-donor consistency with low-power donors reported separately (issues #4, #10, #11; metrics pre-registered per #9).
- Figures 1–3: benchmark accuracy, example mapped-state maps with uncertainty, state–niche agreement heatmap (issues #16, #18, #10/#11).
- Table 8 (completed): synthetic validation record — **main branch: 24/24 tests passed** (2.41 s, Python 3.11.2, numpy 2.4.6; run of the committed tree, 2026-12-08, and continuous-integration run 48010372779 on `main` at `9e4782f`); the 2026-10-19 run of the same estimator code collected 20 tests and passed 20 of 20, and it is kept as a row of Table 8. All three backends recover 100% of the planted state labels on simulated spatial data. The `mavis/verify-and-reproduce` branch was deleted after that run, so it can no longer be checked.

| Validation | Branch | Result |
|---|---|---|
| Synthetic test suite (issue #1 contract) | main | 24 passed / 0 failed (2026-12-08) |
| Real-data benchmark & validation (issues #3, #4, #12, #14, #10, #11) | — | deferred (needs environment/data: frozen companion dataset, issue #5) |
| Full reproducibility re-run (issue #17) | — | deferred (no results package yet) |

## Research plan

Work is planned as atomic, dependency-noted GitHub issues; the umbrella structure is:

| Planned work | Issues | Expected outcome |
|---|---|---|
| Versioned snRNA-seq state reference from the companion frozen dataset | #6 → #5, #7 | Versioned state reference (gene set, label table, hashed manifest) aligned to the QC of `sea-ad-spatial-progression-niches`. |
| Deterministic donor-level train/held-out split | #8 | No donor contributes cells to both training and evaluation. |
| Benchmark of mapping methods on held-out matched cells | #1 (done) → #3 → {#12, #14} → {#15, #16}; metrics pre-registered #13 (done) | Quantified per-tier accuracy, calibration, and a primary-method verdict per pre-registered rules. |
| Validation of mapped states against companion niche maps | #9 (done) → #4 → {#10, #11} | Consistency report: spatial coherence, state–niche enrichment, boundary agreement, disagreement catalogue. |
| Results package and manuscript outline | #2 → {#17, #18, #19} | Reproducible results package, example figures, manuscript outline. |

## Use and validation

Install the package and its test dependencies in an isolated environment, then run:

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```

The suite is CPU-cheap and touches no real data. It runs from any working directory: the tests import the package by its repository path, and the repository root is put on the import path by the pytest configuration in `pyproject.toml` and by `conftest.py`.

(The suite is CPU-cheap — ~0.2 s — and touches no real data; see Table 8 of `docs/RESULTS.md` for the latest validation record.)

## Keywords

Alzheimer's disease, SEA-AD, MERFISH, spatial transcriptomics, cell2location, Tangram, computational neuroscience, reproducible research.

## Documentation

- [Introduction for new readers](docs/INTRODUCTION.md)
- [Extended introduction](docs/EXTENDED_INTRODUCTION.md)
- [Materials and methods](docs/METHODS.md)
- [Pre-registered analysis plan](docs/ANALYSIS_PLAN.md)
- [Results (pre-registered tables + validation record)](docs/RESULTS.md)
