# Concept Figure — snRNA-seq to MERFISH State Mapping (Paper 2)

> **Note.** The primary concept figure for this repository is [`concept_figure.svg`](concept_figure.svg) in this folder — a flat, pastel, NeurIPS-style architecture diagram that renders directly on GitHub. A raster PNG version (1536x1024, opaque white background, same design) was also generated with an image-generation model, but the repository tooling available for this commit accepts text content only, so the binary PNG could not be uploaded. This file additionally records the diagram as Mermaid source so it can be edited and re-rendered.

**Caption:** Deep but location-blind snRNA-seq defines disease cell states (DAM microglia, DAA astrocytes, vulnerable neurons); three mapping methods (cell2location, Tangram, scVI/scANVI) are benchmarked on held-out matched cells; the winner places states at MERFISH coordinates with per-cell uncertainty, and mapped states are compared against Paper 1's niche maps.

```mermaid
flowchart LR
    A["snRNA-seq atlas<br/>~1.2M nuclei, genome-wide<br/>defines disease states"] --> B1["cell2location"]
    A --> B2["Tangram"]
    A --> B3["scVI / scANVI"]
    B1 --> C["Benchmark: mask matched cells,<br/>re-map, score accuracy"]
    B2 --> C
    B3 --> C
    C --> D["Winner: per-cell state labels<br/>+ uncertainty"]
    D --> E["MERFISH space: states at (x, y)<br/>compared to Paper 1 niches"]
    E -.-> F["State layer consumed by<br/>Papers 3 and 4"]
```
