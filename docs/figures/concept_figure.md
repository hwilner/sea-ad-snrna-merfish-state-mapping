# Concept Figure — snRNA-seq to MERFISH State Mapping

> **Note.** The rendered concept figure is [`01-concept-schematic.png`](01-concept-schematic.png) in this folder — a generated scientific illustration. This file keeps the Mermaid source of the same diagram so it remains editable and re-renderable.

**Caption:** Deep but location-blind snRNA-seq defines disease cell states (DAM microglia, DAA astrocytes, vulnerable neurons); three mapping methods (cell2location, Tangram, scVI/scANVI) are benchmarked on held-out matched cells; the winner places states at MERFISH coordinates with per-cell uncertainty, and mapped states are compared against the companion niche maps of `sea-ad-spatial-progression-niches`.

```mermaid
flowchart LR
    A["snRNA-seq atlas<br/>~1.2M nuclei, genome-wide<br/>defines disease states"] --> B1["cell2location"]
    A --> B2["Tangram"]
    A --> B3["scVI / scANVI"]
    B1 --> C["Benchmark: mask matched cells,<br/>re-map, score accuracy"]
    B2 --> C
    B3 --> C
    C --> D["Winner: per-cell state labels<br/>+ uncertainty"]
    D --> E["MERFISH space: states at (x, y)<br/>compared to companion niches"]
    E -.-> F["State layer consumed by<br/>later work"]
```
