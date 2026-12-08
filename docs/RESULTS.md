# Results — SEA-AD snRNA→MERFISH State Mapping

**Status:** planning stage. **No analysis has been run on real data in this repository.** Every empirical table and figure below is a *pre-registered placeholder*: the caption, column structure, thresholds, and the authorizing issue are fixed in advance, and cells are filled only when the corresponding gated work is completed. Metric definitions, thresholds, and the method-selection rules referenced here are fixed in `docs/ANALYSIS_PLAN.md` (v0.1); statistical hygiene (donor-level inference, recorded seeds, frozen inputs) follows `docs/METHODS.md`.

**Honesty rule:** a placeholder cell reads *pending* until the authorizing issue is closed and its committed output exists. No number in Sections 1–3 is currently empirical; the only completed table in this file is Table 8 (synthetic validation record).

---

## 1. Held-out benchmark of mapping methods (issue #3; metrics pre-registered in issue #13)

**Table 1. Per-donor mapping accuracy on held-out donors, by granularity tier and method.**
Entries are the median [IQR] of per-donor values across held-out donors only (deterministic donor-level split, issue #8); balanced accuracy is the primary metric, raw accuracy secondary (ANALYSIS_PLAN §1.2). Donor-level aggregation only — never cell-level.

| Method | Tier | Balanced accuracy, median [IQR] | Raw accuracy, median [IQR] | n donors |
|---|---|---|---|---|
| cell2location | Coarse | *pending* (issue #12) | *pending* (issue #12) | *pending* (issue #8) |
| cell2location | Medium | *pending* (issue #12) | *pending* (issue #12) | *pending* (issue #8) |
| cell2location | Fine (disease state) | *pending* (issue #12) | *pending* (issue #12) | *pending* (issue #8) |
| Tangram | Coarse | *pending* (issue #12) | *pending* (issue #12) | *pending* (issue #8) |
| Tangram | Medium | *pending* (issue #12) | *pending* (issue #12) | *pending* (issue #8) |
| Tangram | Fine (disease state) | *pending* (issue #12) | *pending* (issue #12) | *pending* (issue #8) |
| scVI/scANVI | Coarse | *pending* (issue #14) | *pending* (issue #14) | *pending* (issue #8) |
| scVI/scANVI | Medium | *pending* (issue #14) | *pending* (issue #14) | *pending* (issue #8) |
| scVI/scANVI | Fine (disease state) | *pending* (issue #14) | *pending* (issue #14) | *pending* (issue #8) |

Depends on: #5 → #8, #1 (closed), #13 (closed) → #3 → {#12, #14}.

**Table 2. Posterior calibration on held-out donors.**
Expected calibration error (ECE, 10 equal-width bins) and negative log-likelihood (NLL) of true labels under the predicted posterior, per method, as median [IQR] across held-out donors (ANALYSIS_PLAN §1.3). Probability surrogates for point-label outputs are documented in the benchmark report (issue #15).

| Method | ECE, median [IQR] | NLL, median [IQR] | Probability source |
|---|---|---|---|
| cell2location | *pending* (issue #12) | *pending* (issue #12) | native posterior |
| Tangram | *pending* (issue #12) | *pending* (issue #12) | surrogate (documented in #15) |
| scVI/scANVI | *pending* (issue #14) | *pending* (issue #14) | *pending* (issue #14) |

**Table 3. Primary-method selection verdict (ANALYSIS_PLAN §1.5).**
The five pre-registered selection rules applied in order; the verdict of each rule is recorded verbatim in the benchmark comparison report (issue #15). Paired Wilcoxon signed-rank test on per-donor fine-tier balanced accuracy; tie margin 2 percentage points; default winner cell2location when tied.

| Rule | Verdict | Outcome |
|---|---|---|
| 1. Eligibility (synthetic tests pass, deterministic seed) | *pending* (issue #15) | *pending* |
| 2. Fine-tier balanced accuracy, Wilcoxon p | *pending* (issue #15) | *pending* |
| 3. Default rule (tie → cell2location) | *pending* (issue #15) | *pending* |
| 4. Tie-breakers (ECE, then runtime/memory) | *pending* (issue #15) | *pending* |
| 5. Uncertainty export mechanism | *pending* (issue #15) | *pending* |
| **Selected primary method** | — | *pending* (issue #15) |

**Table 4. Runtime and memory on the full atlas (feasibility tie-breaker).**
Wall time and peak memory per method on the full evaluable MERFISH atlas, with hardware recorded (ANALYSIS_PLAN §1.5 rule 4; report in issue #15, script in issue #16).

| Method | Wall time | Peak memory | Hardware | Seed/version |
|---|---|---|---|---|
| cell2location | *pending* (issue #15) | *pending* (issue #15) | *pending* | *pending* |
| Tangram | *pending* (issue #15) | *pending* (issue #15) | *pending* | *pending* |
| scVI/scANVI | *pending* (issue #15) | *pending* (issue #15) | *pending* | *pending* |

## 2. Validation against companion niche maps (issue #4; metrics pre-registered in issue #9)

All inputs pinned: mapped states from the Table-3 winner (issue #3); companion niche assignments read-only from `sea-ad-spatial-progression-niches`, pinned to that repository's frozen manifest hash, recorded in run metadata (ANALYSIS_PLAN §2.1).

**Table 5. Spatial coherence of mapped states (Moran's I).**
Per state: median Moran's *I* across a donor's sections (k = 6 neighbor graph), permutation p (999 permutations), and the fraction of evaluable donors passing *I* > 0.1 with p < 0.05 (ANALYSIS_PLAN §2.2). Declared *consistent* at ≥ 70% of evaluable donors (§2.4).

| Mapped state | Median Moran's I per donor, median [IQR] | Permutation p | Donors passing, n/N (%) | Consistent? |
|---|---|---|---|---|
| *per disease state* | *pending* (issue #10) | *pending* (issue #10) | *pending* (issue #10) | *pending* (issue #11) |

**Table 6. State–niche enrichment and boundary agreement.**
Per section: neighborhood-enrichment z-scores between mapped-state and niche labels (label-shuffle permutation null), Benjamini–Hochberg corrected across pairs (enriched: z > 2, p < 0.05); boundary agreement as adjusted Rand index (agreement: ARI > 0.1) (ANALYSIS_PLAN §2.3). ARI near 1 is not the goal — states are not expected to reproduce niches one-to-one.

| Quantity | Summary across sections/donors | Threshold | Result |
|---|---|---|---|
| State–niche enrichment z (per pair) | *pending* (issue #10) | z > 2, BH p < 0.05 | *pending* (issue #11) |
| Boundary agreement ARI (per section) | *pending* (issue #10) | ARI > 0.1 | *pending* (issue #11) |

**Table 7. Per-donor consistency and low-power donors.**
Each finding (coherent state, enriched pair, boundary agreement) with the fraction of evaluable donors above threshold in the same direction (consistency: ≥ 70%), and donors flagged low-power (< 100 mapped cells of the relevant state) reported separately — never silently dropped (ANALYSIS_PLAN §2.4; disagreement cataloguing in issue #11).

| Finding | Donors above threshold, n/N (%) | Same direction? | Consistent? | Low-power donors (reported separately) |
|---|---|---|---|---|
| *per finding* | *pending* (issue #11) | *pending* (issue #11) | *pending* (issue #11) | *pending* (issue #11) |

## 3. Figures (planned)

| Figure | Caption (pre-registered) | Authorizing issue | Status |
|---|---|---|---|
| Figure 1 | Held-out benchmark: per-donor balanced accuracy by granularity tier (coarse/medium/fine) for each candidate method; donor-level points, median [IQR]; fine tier is primary. Panel limitation note: ~1,100-gene MERFISH panel disclosed on the figure (ANALYSIS_PLAN §3). | #16 (script), #3 (data) | *pending* |
| Figure 2 | Example mapped-state spatial maps with per-cell uncertainty for representative donors/sections: posterior of the winning method per state overlaid on MERFISH coordinates, uncertainty masking shown. | #18 | *pending* |
| Figure 3 | State–niche agreement: enrichment z-score heatmap (mapped states × companion niches) with BH-significant pairs marked, and per-section ARI distribution. | #10, #11 | *pending* |

## 4. Validation record

**Table 8. Synthetic test-suite validation record (completed — latest run 2026-12-08; the 2026-10-19 run is kept as history).**
The suite in `tests/test_state_mapping.py` verifies the software contract of the unified mapping interface (issue #1, closed) on simulated data with planted states (3 states, 60 genes, 12 markers/state, 300 reference / 120 query cells, Poisson counts, jittered grid coordinates; simulation seed 20240901). It tests software invariants — one API across backends, planted-label recovery, determinism, posterior/uncertainty semantics, input validation — not any property of real biology.

The **2026-10-19** run was executed on Python 3.12, CPU, numpy only, via a minimal offline fixture/raises/parametrize shim (pytest not installable in the offline sandbox); all executed files verified bit-identical to the committed blobs by git blob-SHA parity (`src/__init__.py` f57cbfc…, `src/state_mapping.py` da768d9…, `tests/test_state_mapping.py` 56a6438…, branch `main` @ 13e4365).

The **2026-12-08** run was executed with pytest itself, on Python 3.11.2, CPU, numpy 2.4.6, in an isolated environment built from the packaging metadata (`pip install -e ".[test]"`). The estimator code is unchanged, so the run collected the 20 tests of the 2026-10-19 run plus four suite-integrity checks; it also passed from a working directory outside the repository, which the 2026-10-19 run could not do, because the import path then depended on the working directory and on an empty `conftest.py` whose purpose was undocumented.

| Branch | Tests | Result | Runtime | Notes |
|---|---|---|---|---|
| main | 20 collected (16 functions + 2 parametrized expansions) | **20 passed / 0 failed** | 0.15 s | Clean-room run on blob-verified copies |
| mavis/verify-and-reproduce | — | **not runnable** | — | Branch predates the code: it is docs-only (parent 4e37944 + a results.md note) and contains no `src/` or `tests/`; its existing results.md honestly records that the suite could not be run in that environment. The branch was deleted after that run, so it can no longer be checked. |
| main | 24 collected (20 contract tests + 4 suite-integrity checks) | **24 passed / 0 failed** | 2.41 s | pytest run of the committed tree, 2026-12-08; the estimator code is byte-identical to the 2026-10-19 run; continuous-integration run 48010372779 on `main` at `9e4782f` (six jobs, green) and a fresh clone of the same commit, where the documented command passes from the clone root and from a directory outside the clone |

Synthetic-run summary (seeded, deterministic; acceptance thresholds per test parametrization):

| Backend (method registry name) | Planted-label accuracy (min required) | Median uncertainty |
|---|---|---|
| cell2location | 1.000 (≥ 0.95) | < 0.001 |
| tangram | 1.000 (≥ 0.95) | 0.242 |
| scvi_scanvi | 1.000 (≥ 0.90) | < 0.001 |

Real-data re-runs (issues #12, #14, #10, #11) and the full reproducibility re-run (issue #17) are **deferred (needs environment/data)**: they require the frozen companion dataset of `sea-ad-spatial-progression-niches` (issue #5) and are gated behind the reference-build and split issues (#6 → #5, #7; #8).
