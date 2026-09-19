# SEA-AD snRNA→MERFISH State Mapping (Paper 2)

This independent research repository plans and tracks a computational method for mapping single-nucleus RNA-seq disease states onto MERFISH spatial coordinates in the SEA-AD atlas. It provides data-free mapping and evaluation utilities for transparent review and extension.

## Series position

This is **Paper 2** of the SEA-AD spatial Alzheimer's progression series (4 papers). **It builds on Paper 1** (`sea-ad-spatial-progression-niches`), whose frozen donor-level QC, analytical dataset, and pseudo-progression modeling are prerequisites.

## Research plan

| Planned work | Expected outcome |
|---|---|
| Reference construction from Paper 1 dataset | Versioned snRNA-seq state reference aligned to Paper 1 QC. |
| Benchmark of mapping methods (cell2location, Tangram, scVI-based) | Quantified accuracy on held-out matched cells. |
| Spatial mapping of disease states | Spatially resolved disease-state maps per donor. |
| Validation against Paper 1 niches | Consistency report between mapped states and niche assignments. |

**Current status:** planning stage; no empirical calculation has been run.

## What is included

| Path | Contents |
|---|---|
| `src/` | In-memory mapping, benchmarking, and evaluation utilities (added as issues are completed). |
| `tests/` | Synthetic tests for mapping and scoring invariants. |
| `docs/` | Research status, methods scope, and contribution guidance. |

## Use and validation

Install the Python requirements in an isolated environment, then run:

```bash
python -m pytest -q
```

## Keywords

Alzheimer's disease, SEA-AD, MERFISH, spatial transcriptomics, cell2location, Tangram, computational neuroscience, reproducible research.

## Documentation

- [Introduction for new readers](docs/INTRODUCTION.md)
