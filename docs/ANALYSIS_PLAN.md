# Analysis Plan — Pre-Registered Metrics and Selection Criteria

**Status:** planning stage. No analysis has been run on real data in this repository. This file records metric definitions, thresholds, and method-selection criteria **before** any benchmark or validation run, so that later numbers are evaluated against rules fixed in advance rather than rules fitted to the numbers.

**Version:** v0.1 (initial pre-registration, issues #9 and #13).

**Amendment rule:** after the first run on real data, this file is append-only. Any change to a metric, threshold, or criterion must be recorded in the *Amendments* section at the bottom with a date and rationale; the original text is never edited in place.

## 1. Benchmark metrics and method-selection criteria (issue #13)

These definitions govern the held-out benchmark of mapping methods (issue #3 umbrella: cell2location, Tangram, scVI/scANVI). They are fixed here before any method is run on real data.

### 1.1 Granularity tiers

Accuracy is scored at three nested tiers, consistent with `docs/METHODS.md`:

1. **Coarse** — major cell class.
2. **Medium** — subtype within class.
3. **Fine** — disease state within subtype (the hardest tier, and the unit this paper exists to map).

### 1.2 Accuracy metrics

For each held-out donor and each tier:

- **Accuracy:** fraction of held-out cells whose argmax predicted label matches the label derived from the matched snRNA-seq assay.
- **Balanced accuracy:** mean of per-class recall, so that rare states count as much as abundant ones. Both raw and balanced accuracy are reported; balanced accuracy is the primary metric.

Aggregation across donors is **donor-level, never cell-level**: report the median and interquartile range of per-donor values (see the hygiene rules in `docs/METHODS.md` — cells within a donor are not independent observations).

### 1.3 Calibration error

Mapped labels must carry honest probabilities. Calibration is quantified with the expected calibration error (ECE). Predicted confidences are binned into $`M = 10`$ equal-width bins $`B_1, \dots, B_M`$ over the $`n`$ held-out cells of a donor:

```math
\mathrm{ECE} = \sum_{m=1}^{M} \frac{|B_m|}{n} \, \bigl| \mathrm{acc}(B_m) - \mathrm{conf}(B_m) \bigr|,
```

where $`\mathrm{acc}(B_m)`$ is the observed accuracy in bin $`m`$ and $`\mathrm{conf}(B_m)`$ is the mean predicted confidence in that bin.

In addition, the **negative log-likelihood (NLL)** of the true labels under the predicted posterior is reported per donor as a proper scoring rule:

```math
\mathrm{NLL} = -\frac{1}{n} \sum_{i=1}^{n} \log p_i(y_i),
```

with $`p_i(y_i)`$ the posterior probability assigned to the true label $`y_i`$ of cell $`i`$. Methods that output only point labels (e.g., default Tangram) are scored with their best available probability surrogate, and the surrogate is documented in the benchmark report.

### 1.4 Held-out-only rule

- Final benchmark numbers use **held-out donors only**, from the deterministic donor-level split (issue #8). No donor contributes cells to both training and evaluation.
- Any number computed on training-partition donors is marked *preliminary* and never appears in the results package.

### 1.5 Primary-method selection criteria

The primary mapping method is selected by applying these rules **in order**; the outcome and each rule's verdict are recorded in the benchmark comparison report:

1. **Eligibility.** The method must pass the synthetic tests of the unified interface (issue #1) and run deterministically with a recorded seed.
2. **Primary criterion.** Fine-granularity (disease-state) balanced accuracy, compared across methods with a paired Wilcoxon signed-rank test on per-donor values (non-parametric, per the test-choice rules in `docs/METHODS.md`).
3. **Default rule.** If no method is significantly better at the fine tier (Wilcoxon $`p \ge 0.05`$) or the median balanced-accuracy difference is below 2 percentage points, the methods are considered tied within noise and **cell2location is selected**, because its native credible intervals are required for uncertainty propagation into downstream work.
4. **Tie-breakers** (if a winner is not determined by rules 2–3): lower ECE wins; if still tied, feasibility of runtime and memory on the full atlas decides.
5. **Uncertainty export.** Whatever wins must export per-cell uncertainty by its best available mechanism; if the winner is not cell2location, the export mechanism is documented in the benchmark report before downstream use.

## 2. Niche-agreement validation metrics (issue #9)

These definitions govern the validation of mapped disease states against the companion niche assignments of `sea-ad-spatial-progression-niches` (issue #4 umbrella). Thresholds are fixed here, before any comparison is run.

### 2.1 Inputs and pinning

- Mapped-state assignments and posteriors come from the benchmark winner's output (issue #3), applied to all MERFISH cells of evaluable donors.
- Companion niche assignments (8 niches per section) from `sea-ad-spatial-progression-niches` are a **read-only, cross-repo input pinned to that repository's frozen manifest hash**. The hash is recorded in the run metadata of every validation output; if the upstream manifest changes, validation is re-run in full under a new version tag, never patched silently.
- This section defines metrics only; running the comparison is a separate sub-task (issues #10 and #11).

### 2.2 Spatial coherence metric

A mapped state that is real should be spatially organized, not scattered. For each state $`s`$ and each MERFISH section, build a fixed spatial neighbor graph ($`k = 6`$ nearest neighbors by centroid distance) and compute **Moran's $`I`$** of the state's per-cell posterior probability:

```math
I = \frac{n}{\sum_{i} \sum_{j} w_{ij}} \; \frac{\sum_{i} \sum_{j} w_{ij} \, (x_i - \bar{x})(x_j - \bar{x})}{\sum_{i} (x_i - \bar{x})^2},
```

where $`x_i`$ is the posterior of state $`s`$ at cell $`i`$, $`w_{ij}`$ are the graph weights, and $`n`$ is the number of cells in the section. Significance is assessed by a permutation null (999 label permutations, seed recorded). Per donor, coherence is summarized as the median Moran's $`I`$ across that donor's sections.

- **Threshold:** a state is declared *spatially coherent* in a donor if median Moran's $`I > 0.1`$ with permutation $`p < 0.05`$.

### 2.3 Niche-boundary agreement metric

States and niches were derived independently (niches use no state information), so agreement is a meaningful cross-check. Two complementary quantities are computed per section:

1. **State–niche enrichment.** Neighborhood-enrichment $`z`$-scores between mapped-state labels and niche labels, with the permutation null generated by shuffling labels (non-parametric, respecting spatial structure — the planned Squidpy workflow in `docs/METHODS.md`).
2. **Boundary agreement.** The adjusted Rand index (ARI) between per-cell mapped-state labels and per-cell niche labels, a chance-corrected measure of partition overlap.

- **Thresholds:** a state–niche pair is declared *enriched* if $`z > 2`$ and permutation $`p < 0.05`$ after Benjamini–Hochberg correction across all tested pairs. Overall boundary agreement is declared if section-level ARI exceeds $`0.1`$ — deliberately modest, because states are *not* expected to reproduce niches one-to-one; ARI near 1 would instead suggest the two constructions are redundant.

### 2.4 Per-donor consistency definition

All validation metrics are computed **per donor** (aggregating sections within a donor), then checked for consistency across donors:

- A finding (a coherent state, an enriched state–niche pair, or boundary agreement) is declared *consistent* if it exceeds its threshold in **at least 70% of evaluable donors**, with the same direction of effect in those donors.
- Donors with fewer than 100 mapped cells of the relevant state are flagged *low-power* and reported separately — never silently dropped, per the disagreement-cataloguing rule of the parent issue.

### 2.5 Threshold summary

| Metric | Statistic | Threshold | Multiplicity handling |
|---|---|---|---|
| Spatial coherence | Median Moran's $`I`$ per donor | $`I > 0.1`$, permutation $`p < 0.05`$ | 999 permutations per section |
| State–niche enrichment | Enrichment $`z`$-score | $`z > 2`$, $`p < 0.05`$ | Benjamini–Hochberg across pairs |
| Boundary agreement | ARI per section | ARI $`> 0.1`$ | None (single summary per section) |
| Per-donor consistency | Fraction of evaluable donors above threshold | $`\ge 70\%`$, same direction | Low-power donors reported separately |

## 3. Statistical conventions

The hygiene rules of `docs/METHODS.md` apply to every number derived from this plan: donor-level inference only (never cell-level pseudoreplication), explicit recorded seeds for every stochastic step, frozen inputs with version tags, and disclosure of the ~1,100-gene MERFISH panel limitation on every figure and table that uses mapped states.

## Amendments

*(None. This section will record any post-run changes with date and rationale.)*
