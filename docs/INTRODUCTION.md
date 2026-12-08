# Introduction — Mapping snRNA-seq Disease States onto MERFISH Space (SEA-AD)

![Concept figure: deep but location-blind snRNA-seq defines disease cell states (DAM microglia, DAA astrocytes, vulnerable neurons); cell2location, Tangram and scVI/scANVI are benchmarked on held-out matched cells; the winner places states at MERFISH coordinates with per-cell uncertainty, and the mapped states are compared against the companion niche maps.](figures/01-concept-schematic.svg)

*Figure 1: The repository's pipeline in one view — disease states defined in the deep snRNA-seq atlas are transferred onto the spatial MERFISH map by the best of three benchmarked methods, with uncertainty kept for every cell. (Editable Mermaid source: [docs/figures/concept_figure.md](figures/concept_figure.md).)*

## Background

Alzheimer's disease (AD) is driven, at the cellular level, not only by the loss or gain of cell *types* but by changes in cell *states* — transient molecular programs that a given cell type enters in response to pathology. The most prominent example is the disease-associated microglia (DAM) state, discovered by single-cell RNA sequencing in AD mouse models: plaque-adjacent microglia down-regulate homeostatic genes and up-regulate phagocytic and lipid-handling genes in a TREM2-dependent program [1]. An analogous disease-associated astrocyte (DAA) state, marked by GFAP and complement-pathway genes, appears in both aging and AD brains [2]. Human snRNA-seq studies confirmed that microglial, astrocytic, neuronal, and oligodendrocyte states shift systematically with AD pathology and cognition [3, 4].

Discovering these states requires deep molecular phenotyping — thousands of genes per nucleus — which only dissociated snRNA-seq provides. However, states discovered in a tissue homogenate have no address: it is impossible to tell whether DAM-like microglia actually sit next to plaques, or whether DAA-like astrocytes preferentially neighbor the vulnerable Sst+ interneurons lost early in disease [5]. Spatial transcriptomics restores the missing coordinates, but imaging-based platforms such as MERFISH [6] measure only a targeted gene panel (~1,100 genes in SEA-AD), far too shallow to re-discover fine disease states directly from the spatial data alone. The natural solution is *mapping*: use the deep snRNA-seq atlas to define states, then transfer those labels or abundance estimates onto the spatially resolved cells.

The Seattle Alzheimer's Disease Brain Cell Atlas (SEA-AD) is uniquely suited to this task: it contains both snRNA-seq and MERFISH from the *same donors* in middle temporal gyrus (MTG), together with quantitative neuropathology and a continuous pseudo-progression score [5]. This matched design means that mapping methods can be validated on real held-out cells rather than only in simulation. Several computational frameworks exist for this problem: cell2location, a Bayesian model that estimates cell-type and state abundance at spatial locations from a sc/snRNA-seq reference with explicit uncertainty quantification [7]; Tangram, a deep-learning alignment method that places dissociated cells onto spatial coordinates by maximizing recipe–measurement agreement [8]; and the scVI/scANVI family of deep generative models, which learn joint probabilistic representations of single-cell data for label transfer and integration [9, 10].

## Prior work and gap

Mapping methods are routinely benchmarked on healthy tissue atlases and on simulated data [7, 8], but no systematic benchmark of state-level mapping exists for *aged, diseased human cortex*, where expression is noisy, pathology-driven states are subtle and continuous, and donor effects are large. Nor has mapped-state accuracy been evaluated against independent spatial structure. The companion repository `sea-ad-spatial-progression-niches` defined remodeling spatial niches in SEA-AD MTG, but did not resolve *which molecular disease states* populate those niches. That is the gap this work fills.

## Research questions

1. Which mapping method (cell2location, Tangram, scANVI/scVI label transfer) most accurately recovers cell type and disease state in held-out matched SEA-AD cells?
2. Can snRNA-seq-defined disease states (DAM-like microglia, DAA-like astrocytes, vulnerable neuronal states) be placed in MERFISH space with quantified uncertainty?
3. Do mapped disease states respect the niche boundaries identified in `sea-ad-spatial-progression-niches` — for example, are inflammatory glial states concentrated in early-remodeling niches?

## Data

![Data collection and measurement workflow: adjacent sections from the same donor tissue are measured by single-nucleus RNA sequencing and by MERFISH spatial imaging.](figures/02-data-collection.png)

*Figure 2: Matched-modality design — snRNA-seq and MERFISH are measured from adjacent sections of the same SEA-AD donor tissue.*

| Resource | Scale | Access |
|---|---|---|
| SEA-AD snRNA-seq (MTG) | ~1.2M nuclei, ~84 donors | Open (CELLxGENE / AWS) [5] |
| SEA-AD MERFISH (MTG, ~1,100-gene panel) | ~500K cells, matched subset | Open (AWS) [5] |
| Frozen analytical dataset, niche maps, pseudo-progression (`sea-ad-spatial-progression-niches`) | internal | Companion repository |

## Methods

We define disease-associated states in the snRNA-seq data (subclustering within major classes; differential-expression-based state signatures). We then benchmark cell2location [7], Tangram [8], and scVI/scANVI label transfer as implemented in scvi-tools [9, 10] using a held-out design that exploits the matched-modality structure: MERFISH cells whose snRNA-seq equivalents are known are masked and re-mapped, and accuracy is scored at each level of state granularity. For the winning approach, we propagate mapping uncertainty (posterior credible intervals) into per-cell state assignments. Mapped states are then compared against the niche maps of `sea-ad-spatial-progression-niches` via spatial enrichment and neighborhood analysis with Squidpy [11], and state trajectories along pseudo-progression are fitted with the donor-level modeling framework frozen in that companion repository.

## Expected contributions

- The first systematic benchmark of snRNA→MERFISH state mapping in aged human AD cortex, with practical guidance on method choice.
- Spatially resolved, uncertainty-quantified maps of AD disease states in MTG.
- A validated state layer that later work on signaling and cross-region extension can consume directly.

## Scope and boundary

This repository contains planning, software, and synthetic tests. Empirical outputs are produced under the project's data-use compliance rules and released only upon owner decision. Mapped states are computational predictions from a gene-panel-limited assay, not direct measurements; all downstream uses propagate mapping uncertainty.

## References

1. Keren-Shaul H, Spinrad A, Weiner A, et al. A unique microglia type associated with restricting development of Alzheimer's disease. *Cell* 169, 1276–1290.e17 (2017). doi:10.1016/j.cell.2017.05.018.
2. Habib N, McCabe C, Medina S, et al. Disease-associated astrocytes in Alzheimer's disease and aging. *Nature Neuroscience* 23, 701–706 (2020). doi:10.1038/s41593-020-0624-8.
3. Mathys H, Davila-Velderrain J, Peng Z, et al. Single-cell transcriptomic analysis of Alzheimer's disease. *Nature* 570, 332–337 (2019). doi:10.1038/s41586-019-1195-2. PMID: 31042697.
4. Mathys H, Boix CA, Akay LA, et al. Single-cell multiregion dissection of Alzheimer's disease. *Nature* 632, 858–868 (2024). doi:10.1038/s41586-024-07606-7. PMID: 39048816.
5. Gabitto MI, Travaglini KJ, Rachleff VM, et al. Integrated multimodal cell atlas of Alzheimer's disease. *Nature Neuroscience* 27, 2366–2383 (2024). doi:10.1038/s41593-024-01774-5.
6. Chen KH, Boettiger AN, Moffitt JR, Wang S, Zhuang X. Spatially resolved, highly multiplexed RNA profiling in single cells. *Science* 348, aaa6090 (2015). doi:10.1126/science.aaa6090.
7. Kleshchevnikov V, Shmatko A, Dann E, et al. Cell2location maps fine-grained cell types in spatial transcriptomics. *Nature Biotechnology* 40, 661–671 (2022). doi:10.1038/s41587-021-01139-4.
8. Biancalani T, Scalia G, Buffoni L, et al. Deep learning and alignment of spatially resolved single-cell transcriptomes with Tangram. *Nature Methods* 18, 1352–1362 (2021). doi:10.1038/s41592-021-01264-7.
9. Lopez R, Regier J, Cole MB, Jordan MI, Yosef N. Deep generative modeling for single-cell transcriptomics. *Nature Methods* 15, 1053–1058 (2018). doi:10.1038/s41592-018-0229-2. PMID: 30504886.
10. Gayoso A, Lopez R, Xing G, et al. A Python library for probabilistic analysis of single-cell omics data. *Nature Biotechnology* 40, 163–166 (2022). doi:10.1038/s41587-021-01206-w.
11. Palla G, Spitzer H, Klein M, et al. Squidpy: a scalable framework for spatial omics analysis. *Nature Methods* 19, 171–178 (2022). doi:10.1038/s41592-021-01358-2.
