# Introduction — Paper 2: Mapping snRNA-seq Disease States onto MERFISH Space (SEA-AD)

**Series note:** This is **Paper 2 of 4** in the SEA-AD spatial Alzheimer's progression series. **It builds directly on Paper 1** (`sea-ad-spatial-progression-niches`): the frozen analytical dataset, donor-level QC decisions, and pseudo-progression modeling from Paper 1 are inputs to this work, and its mapped states are validated against Paper 1's niche maps. Papers 3 and 4 build on this paper's outputs.

## Background

SEA-AD provides snRNA-seq (deep molecular phenotyping) and MERFISH (spatial, ~1,100-gene panel) from the same donors, but disease *states* are best defined in the deep snRNA-seq data while spatial position lives in MERFISH. Computational mapping (cell2location, Tangram, scVI-family label transfer) can bridge the two, but mapping accuracy for fine-grained disease states in aged human brain has not been systematically benchmarked.

## Research questions

1. Which mapping method most accurately recovers cell type and disease state in held-out matched SEA-AD cells?
2. Can snRNA-seq-defined disease states be placed in MERFISH space with quantified uncertainty?
3. Do mapped disease states respect the niche boundaries found in Paper 1?

## Data

| Resource | Scale | Access |
|---|---|---|
| SEA-AD snRNA-seq (MTG) | ~84 donors | Open (CELLxGENE / AWS) |
| SEA-AD MERFISH (MTG) | matched subset | Open (AWS) |
| Paper 1 frozen dataset | internal | This series |

## Methods

Benchmark of cell2location, Tangram, and scANVI/scVI label transfer with held-out matched cells; uncertainty-aware spatial state assignment; agreement analysis with Paper 1 niches.

## Expected contributions

- A benchmark of state-mapping methods on SEA-AD.
- Spatially resolved disease-state maps reused by Papers 3–4.

## Scope and boundary

This repository contains planning, software, and synthetic tests. Empirical outputs are produced under the project's data-use compliance rules and released only upon owner decision. Mapping results are computational predictions, not direct measurements.
