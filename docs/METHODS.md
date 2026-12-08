# Methods — Mapping snRNA-seq Disease States onto MERFISH Space

**Audience:** new contributors who are new to data science. This document is the honest ledger of what exists, what is planned, and *why* each planned decision looks the way it does.

## Done

This repository is at the **planning stage**. Concretely, what exists today:

- Repository scaffolding: `src/` (the unified mapping interface, with the benchmarking and evaluation utilities to come), `tests/` (synthetic tests), `docs/` (this documentation), `tools/` (dependency-free repository checks), Python packaging (`pyproject.toml`, with NumPy as the only runtime dependency) and a `pytest` entry point (`python -m pytest -q`, which runs from any working directory).
- The unified mapping interface behind one API — `fit(reference)` then `map(query)` returning a per-cell posterior and a per-cell uncertainty — with synthetic contract tests ([#1](https://github.com/hwilner/sea-ad-snrna-merfish-state-mapping/issues/1), closed).
- An introduction for general readers (`docs/INTRODUCTION.md`) and an extended plain-language introduction (`docs/EXTENDED_INTRODUCTION.md`).
- A backlog of open issues that define the work plan:
  - [#3 Benchmark mapping methods on held-out matched cells](https://github.com/hwilner/sea-ad-snrna-merfish-state-mapping/issues/3)
  - [#5 Build versioned snRNA-seq state reference from the companion frozen dataset](https://github.com/hwilner/sea-ad-snrna-merfish-state-mapping/issues/5)
  - [#4 Validate mapped states against companion niche maps](https://github.com/hwilner/sea-ad-snrna-merfish-state-mapping/issues/4)
  - [#2 Assemble results package and manuscript outline](https://github.com/hwilner/sea-ad-snrna-merfish-state-mapping/issues/2)

**Honest status: no analysis code has been run on real data and there are no results yet.** Everything below is the plan.

## Intended

The full planned pipeline, in execution order:

```mermaid
flowchart LR
    I1[#5 State reference<br/>from companion dataset] --> I2[#1 Unified mapping interface<br/>+ synthetic tests]
    I2 --> I3[#3 Benchmark cell2location vs<br/>Tangram vs scANVI on held-out cells]
    I3 --> I4[Winner maps all MERFISH cells<br/>+ uncertainty]
    I4 --> I5[#4 Validate mapped states<br/>against companion niches]
    I5 --> I6[#2 Results package<br/>+ manuscript outline]
```

### Step 1 — Versioned state reference (issue #5)

**Plan.** Define disease-associated states (DAM-like microglia, DAA-like astrocytes, vulnerable neuronal states) in the SEA-AD snRNA-seq data [1] by subclustering within major cell classes and deriving state signature genes from differential expression, starting from the frozen, QC-passed analytical dataset of `sea-ad-spatial-progression-niches` — we do not redo QC, we inherit it.

**Why.** States are the unit this whole work maps, so their definition must be *versioned and frozen* before benchmarking. If the reference changed mid-project, benchmark numbers would not be comparable across runs. Reusing the companion repository's frozen QC means every donor-level inclusion decision has a single source of truth.

### Step 2 — Unified mapping interface (issue #1)

**Plan.** A thin wrapper API: `fit(reference) -> map(spatial) -> {abundances, uncertainty}`, implemented identically for each candidate method, plus synthetic tests (toy data with known ground truth) that verify invariants — e.g., mapped abundances are non-negative, sum sensibly per location, and recover planted states better than chance.

**Why.** Three different tools with three different native interfaces must be comparable on identical inputs and outputs, otherwise the benchmark in Step 3 compares interfaces, not methods. Synthetic tests catch plumbing bugs *before* we touch real data, where there is no ground truth to catch them.

### Step 3 — Benchmark on held-out matched cells (issue #3)

**Plan.** Exploit SEA-AD's matched design [1]: for donors with both snRNA-seq and MERFISH, hold out cells whose state identity is known from the deep assay, mask them down to the ~1,100-gene panel, re-map, and score accuracy at coarse (cell class), medium (subtype), and fine (disease state) granularity.

**Why held-out, not simulation.** Simulated benchmarks systematically flatter the method whose assumptions match the simulator. A real held-out design in aged, diseased human cortex — noisy expression, subtle continuous states, large donor effects — is the gap in the literature this paper fills.

**Open decision: which method wins?** We present all three with the rule for choosing:

| Method | Strength | Weakness | Choose when |
|---|---|---|---|
| cell2location [2] | Principled Bayesian abundances with credible intervals; handles multiple states per location | Slower; abundance (not per-cell) resolution by default | We need honest uncertainty and mixed-location estimates — **default choice** for abundance questions |
| Tangram [3] | Per-cell placement; flexible aligner | Point estimates; uncertainty requires extra machinery | We need *individual cell* coordinates for neighborhood analysis |
| scVI/scANVI label transfer [4] | Fast, scalable, strong integration of batch effects | Labels without spatial continuity; less natural uncertainty | Donor/batch effects dominate and scale matters most |

**Rule:** if the three methods disagree within noise on the held-out benchmark, pick cell2location for its native uncertainty quantification, because downstream work must propagate mapping uncertainty. If one method is clearly superior at fine state granularity (the hardest tier), pick the winner and export uncertainty by its best available mechanism.

### Step 4 — Uncertainty propagation

**Plan.** Every mapped cell carries not just a state label but a confidence (posterior probability or credible interval). Downstream analyses either threshold on confidence or weight by it.

**Why.** A MERFISH panel of ~1,100 genes cannot fully resolve subtle states; pretending otherwise would manufacture false precision. Propagated uncertainty is what lets later work make honest claims about signaling between *states*.

### Step 5 — Validation against companion niches (issue #4)

**Plan.** Compare mapped states against the niche maps of `sea-ad-spatial-progression-niches` (8 niches/section, from 1.89M cells) using Squidpy neighborhood enrichment [5] and state-trajectory fits along the frozen pseudo-progression axis.

**Why.** This is the scientific test, not just engineering: if inflammatory glial states concentrate in early-remodeling niches, state change and structural remodeling are coupled. It is also an independent-sanity check — niches were built without any state information, so agreement is meaningful.

## Parametric vs non-parametric: a decision guide

Several planned tests (state enrichment in niches, state trajectories along pseudo-progression) require choosing between statistical families.

- **Parametric tests** (t-test, ANOVA, linear regression, negative-binomial models) assume the data follow a specific shape (e.g., normal residuals). With assumptions met they are more *powerful* (better at detecting real effects) and give interpretable parameters (slopes, fold-changes).
- **Non-parametric tests** (permutation tests, Wilcoxon, Spearman correlation) assume much less — typically only that observations are exchangeable under the null. They are safer with skewed, count-based, or heavy-tailed data, at some cost in power and interpretability.

```mermaid
flowchart TD
    A[Need a test] --> B{Enough donors?<br/>n >= ~15-20 donors}
    B -->|No| C[Non-parametric:<br/>small samples break normality tests]
    B -->|Yes| D{Residuals roughly normal<br/>and variance stable?<br/>check QQ plot + residual-vs-fit}
    D -->|Yes| E[Parametric:<br/>linear model / NB GLM<br/>max power + interpretable effects]
    D -->|No| F{Can a transformation<br/>or count model fix it?<br/>log, NB, quasi-likelihood}
    F -->|Yes| E
    F -->|No| G[Non-parametric:<br/>donor-level permutation null<br/>or rank-based test]
```

**Concrete rules for this paper:**

1. *State-vs-niche enrichment:* use Squidpy's built-in **permutation** (non-parametric) test — spatial enrichment nulls are generated by shuffling labels, which makes no normality assumption and respects spatial structure [5].
2. *State abundance vs pseudo-progression:* start with a **parametric** donor-level mixed model (state abundance ~ progression + (1|donor)) because slopes are directly interpretable and comparable to the companion niche analysis; fall back to **Spearman** correlation per donor if diagnostics fail.
3. *Benchmark accuracy comparisons* across methods: **paired non-parametric** tests (Wilcoxon signed-rank across donors), because per-donor accuracy differences are unlikely to be normal with ~tens of donors.

Learn more: StatQuest's [parametric vs non-parametric videos](https://www.youtube.com/c/joshstarmer), Khan Academy's [regression and inference units](https://www.khanacademy.org/math/statistics-probability), and [Seeing Theory](https://seeing-theory.brown.edu/) for visual intuition on distributions.

## Data-science hygiene (applies to every step)

- **Donor-level statistics, never cell-level.** With ~500K cells from ~tens of donors, treating cells as independent observations is *pseudoreplication*: it inflates sample size 10,000-fold and guarantees fake significance. The unit of replication is the **donor**. All p-values are computed at donor level (aggregate per donor, then test).
- **Seeds everywhere.** Every stochastic step (clustering, model training, permutations) takes an explicit seed recorded with outputs. If a number cannot be reproduced from the recorded seed, it does not enter the results package.
- **Batch effects.** Donor, donor age, tissue batch, and sequencing batch are correlated. scVI-style integration [4] handles technical batch, but *biological* donor effects are signal, not noise — we model them at donor level rather than regressing them away.
- **Frozen inputs.** The dataset, QC, and pseudo-progression model of `sea-ad-spatial-progression-niches` are read-only inputs. Any change upstream triggers a full re-run with a new version tag, never a silent patch.
- **Panel limitation disclosure.** Every mapped-state figure and table states that states are predictions from a ~1,100-gene assay with quantified uncertainty [1, 2, 3].

## References

1. Gabitto MI, Travaglini KJ, Rachleff VM, et al. Integrated multimodal cell atlas of Alzheimer's disease. *Nature Neuroscience* 27, 2366–2383 (2024). doi:10.1038/s41593-024-01774-5.
2. Kleshchevnikov V, Shmatko A, Dann E, et al. Cell2location maps fine-grained cell types in spatial transcriptomics. *Nature Biotechnology* 40, 661–671 (2022). doi:10.1038/s41587-021-01139-4.
3. Biancalani T, Scalia G, Buffoni L, et al. Deep learning and alignment of spatially resolved single-cell transcriptomes with Tangram. *Nature Methods* 18, 1352–1362 (2021). doi:10.1038/s41592-021-01264-7.
4. Lopez R, Regier J, Cole MB, Jordan MI, Yosef N. Deep generative modeling for single-cell transcriptomics. *Nature Methods* 15, 1053–1058 (2018). doi:10.1038/s41592-018-0229-2. PMID: 30504886.
5. Palla G, Spitzer H, Klein M, et al. Squidpy: a scalable framework for spatial omics analysis. *Nature Methods* 19, 171–178 (2022). doi:10.1038/s41592-021-01358-2.
