# Extended Introduction — Paper 2: Putting Disease Cell States on the Map

> **Series note.** This is **Paper 2 of 4** in the SEA-AD spatial Alzheimer's progression series. **It builds directly on Paper 1** (`sea-ad-spatial-progression-niches`), which produced real results from the SEA-AD atlas: about 1.89 million MERFISH cells from 27 donors across 69 brain sections, about 8 spatial niches per section, and a top enriched neighborhood pair (L4 IT – L5 IT excitatory neurons, z = 31.2). Paper 1 told us *where* tissue organization breaks down as Alzheimer's progresses. This paper asks *which molecular disease states* live in those places. Papers 3 (`sea-ad-glial-neuronal-rewiring`) and 4 (`sea-ad-cross-region-extension`) build on our outputs.

**Who this is for:** readers with zero biology or academic background. We explain everything from scratch.

## 1. The one-sentence version

Alzheimer's disease changes what individual brain cells are *doing*, not just which types exist — and this paper plans to take a deep but location-blind measurement of those changes (snRNA-seq) and project it onto a detailed but shallow map of where every cell sits (MERFISH), so we can finally see where the sick cells are.

## 2. Brains, cells, and Alzheimer's in five minutes

Your brain is made of roughly 86 billion cells. They come in broad families. **Neurons** are the wiring: they send electrical signals and do the computing. **Glia** are the support staff — and they are far more than glue:

- **Microglia** are the brain's immune cells, part janitor (eating debris and dead cells), part security guard (watching for injury).
- **Astrocytes** are caretakers: they feed neurons, recycle their chemical messengers, and help build and prune connections.
- **Oligodendrocytes** wrap neuronal wires in insulation (myelin) so signals travel fast.

Alzheimer's disease (AD) slowly kills neurons and erases memory. Two abnormal protein deposits accumulate in tissue: **amyloid plaques** (clumps between cells) and **tau tangles** (clumps inside cells). But cells are not passive victims. Under stress they switch into different **states** — the same cell type running a different program, like a smartphone switching into low-power mode.

Two states matter most for this paper:

- **Disease-associated microglia (DAM).** Discovered in 2017 in AD mouse models [1]. Microglia near plaques stop running their quiet "everything is fine" program and switch on genes for eating debris and handling fat. Think of a neighborhood watch volunteer who puts on a firefighter suit: same person, new job, new equipment. Whether this program is protective or ultimately harmful is one of the biggest open questions in the field.
- **Disease-associated astrocytes (DAA).** Caretaker cells that, in aging and AD brains, turn on stress and immune genes (including GFAP and complement genes) [2]. The caretaker starts sounding alarms.

Human studies using single-nucleus RNA sequencing confirmed that microglia, astrocytes, neurons, and oligodendrocytes all shift their programs as AD progresses, and that these shifts track with both pathology and cognitive decline [3, 4]. So: cell *states* are central to the disease. Now the problem.

## 3. The blender problem and the address problem

To study cell states you need to read the **recipe** a cell is running — the set of genes it has switched on. Two technologies read recipes in the SEA-AD atlas [5], and each has a crippling weakness:

**snRNA-seq (single-nucleus RNA sequencing) = the blender.** You take a chunk of brain, blend it, and read the recipe of each individual nucleus separately. You learn *exactly* what every cell is doing — thousands of genes per cell, enough to distinguish DAM from calm microglia, a struggling neuron from a healthy one. But the blender destroys geography. You know the recipe; you have **lost the address**. You cannot tell whether the firefighter microglia were standing next to a plaque or three streets away.

**MERFISH = the address book with a short menu.** MERFISH [6] keeps the thin brain slice intact and lights up RNA molecules in place, giving every cell an (x, y) coordinate on the tissue. Beautiful geography — but it can only look for a pre-chosen panel of genes. SEA-AD's panel covers about 1,100 genes [5], versus the effectively genome-wide readout of snRNA-seq. That is too shallow to *discover* the subtle disease states from scratch. You have the address, but only a partial recipe.

```mermaid
flowchart LR
    A[Brain tissue<br/>SEA-AD donor] --> B[snRNA-seq<br/>the blender]
    A --> C[MERFISH<br/>the address book]
    B -->|deep recipe<br/>~all genes, no location| D[Disease state definitions<br/>DAM, DAA, vulnerable neurons]
    C -->|exact location<br/>~1,100 genes only| E[Spatial coordinates<br/>per cell]
    D --> F[MAPPING<br/>this paper]
    E --> F
    F --> G[Every MERFISH cell gets<br/>a disease-state label<br/>+ uncertainty]
```

**Mapping** is the computational bridge: use the deep recipes to define states, then figure out, for each cell on the map, which state it is most likely in. Because SEA-AD measured **both** assays from the **same donors** [5], we can check our answers against reality — a rare luxury.

## 4. Why location is the whole point

Paper 1 (`sea-ad-spatial-progression-niches`) already proved that geography matters: with 1.89M mapped cells, it found that tissue is organized into repeating **niches** (about 8 per section) — recurring cellular neighborhoods, like room arrangements in an apartment building — and that these niches remodel as disease progresses, with certain neuron pairs (L4 IT and L5 IT) sitting together far more often than chance (z = 31.2).

But Paper 1 worked with cell *types*, not disease *states*. It could say "microglia live in niche 3" but not "the microglia in niche 3 are the ones wearing firefighter suits." If DAM microglia cluster exactly in the early-remodeling niches, that is a clue that state changes drive the remodeling; if they are scattered randomly, a different story. You cannot answer that without putting states on the map. That is the gap this paper fills.

```mermaid
flowchart TB
    P1[Paper 1<br/>sea-ad-spatial-progression-niches<br/>WHERE do niches remodel?] --> P2
    P2[Paper 2: THIS REPO<br/>sea-ad-snrna-merfish-state-mapping<br/>WHICH disease states live where?] --> P3[Paper 3<br/>sea-ad-glial-neuronal-rewiring<br/>WHO talks to whom, and how does it change?]
    P2 --> P4[Paper 4<br/>sea-ad-cross-region-extension<br/>Does it all hold in other brain regions?]
```

## 5. How mapping actually works (the gentle version)

Three established methods are candidates, all benchmarked in this project:

- **cell2location** [7]: a Bayesian model. Given reference recipes for each state, it estimates how many cells of each state sit at each location, with honest error bars. Analogy: given recipes for cuisines, estimate how many Italian vs. Thai kitchens operate in each city block, knowing that blocks can be mixed.
- **Tangram** [8]: a deep-learning aligner that literally *places* blender cells onto map coordinates, optimizing a match between what a cell's partial recipe says and what the map measured there. Analogy: a jigsaw solver that snaps each address-less photo into the spot of the panorama where the colors line up.
- **scVI / scANVI label transfer** [9]: deep generative models that learn a shared "language" (a compressed numerical representation) for both datasets, so a MERFISH cell can borrow the state label of the snRNA-seq cells that speak most similarly.

The key formula behind methods like cell2location is a mapping score of the form:

> **abundance(state s, location l) ≈ Σ genes g of [ reference expression of s at gene g ] × [ observed counts at l for g ], with statistical noise modeled explicitly.**

*Plain sentence:* a state is called abundant at a spot when the genes the map measured there look like that state's signature recipe, weighted so that confident matches count more than noise.

For Tangram, the core idea is a similarity matrix:

> **S(cell i, voxel v) = cosine similarity between cell i's gene profile and voxel v's measured genes; training rearranges cells to maximize total similarity.**

*Plain sentence:* Tangram keeps shuffling blender cells across the map until each cell sits where its partial recipe best matches what the map saw.

Free resources to build the underlying intuition:

- StatQuest: ["A gentle introduction to machine learning" playlist](https://www.youtube.com/c/joshstarmer) — especially the Bayesian and neural-network videos for cell2location and Tangram.
- 3Blue1Brown: [Neural networks series](https://www.3blue1brown.com/topics/neural-networks) — the visual foundation for how Tangram and scVI learn.
- 3Blue1Brown: [Essence of linear algebra](https://www.3blue1brown.com/topics/linear-algebra) — what cosine similarity and embeddings really are.
- Khan Academy: [Statistics and probability](https://www.khanacademy.org/math/statistics-probability) — uncertainty, distributions, hypothesis testing.
- Seeing Theory: [seeing-theory.brown.edu](https://seeing-theory.brown.edu/) — interactive visualizations of probability and Bayesian inference.

## 6. How we will know the mapping is right

Because SEA-AD donors have both assays, we can run a fair exam: hide the true deep recipes of some cells, map them using only the 1,100-gene view, and grade the predictions. Accuracy is scored at increasing difficulty — broad family ("microglia") is easy, fine state ("DAM stage 2") is hard. Whichever method wins is then used for the real analysis, and — critically — we keep each method's **uncertainty** (how sure it is about each cell) and carry it into every downstream claim. A mapped state is a well-quantified prediction, not a direct measurement, and this repo treats it that way [7, 8, 9].

Finally, mapped states are compared with Paper 1's niche maps using spatial statistics from Squidpy [10]: do inflammatory glial states concentrate in the niches that remodel early? That comparison is the scientific payoff — it connects the *what* (molecular states) to the *where* (tissue organization) along the whole progression of the disease.

## 7. What this paper will contribute

1. The first systematic benchmark of snRNA-seq → MERFISH state mapping in aged human AD cortex, with practical guidance on which method to trust when.
2. Uncertainty-quantified spatial maps of DAM-like, DAA-like, and vulnerable neuronal states in middle temporal gyrus.
3. A validated "state layer" that Paper 3 uses to ask who-is-talking-to-whom, and Paper 4 uses to ask whether it all generalizes across brain regions.

## References

1. Keren-Shaul H, Spinrad A, Weiner A, et al. A unique microglia type associated with restricting development of Alzheimer's disease. *Cell* 169, 1276–1290.e17 (2017). doi:10.1016/j.cell.2017.05.018.
2. Habib N, McCabe C, Medina S, et al. Disease-associated astrocytes in Alzheimer's disease and aging. *Nature Neuroscience* 23, 701–706 (2020). doi:10.1038/s41593-020-0624-8.
3. Mathys H, Davila-Velderrain J, Peng Z, et al. Single-cell transcriptomic analysis of Alzheimer's disease. *Nature* 570, 332–337 (2019). doi:10.1038/s41586-019-1195-2. PMID: 31042697.
4. Mathys H, Boix CA, Akay LA, et al. Single-cell multiregion dissection of Alzheimer's disease. *Nature* 632, 858–868 (2024). doi:10.1038/s41586-024-07606-7. PMID: 39048816.
5. Gabitto MI, Travaglini KJ, Rachleff VM, et al. Integrated multimodal cell atlas of Alzheimer's disease. *Nature Neuroscience* 27, 2366–2383 (2024). doi:10.1038/s41593-024-01774-5.
6. Chen KH, Boettiger AN, Moffitt JR, Wang S, Zhuang X. Spatially resolved, highly multiplexed RNA profiling in single cells. *Science* 348, aaa6090 (2015). doi:10.1126/science.aaa6090.
7. Kleshchevnikov V, Shmatko A, Dann E, et al. Cell2location maps fine-grained cell types in spatial transcriptomics. *Nature Biotechnology* 40, 661–661 (2022). doi:10.1038/s41587-021-01139-4.
8. Biancalani T, Scalia G, Buffoni L, et al. Deep learning and alignment of spatially resolved single-cell transcriptomes with Tangram. *Nature Methods* 18, 1352–1362 (2021). doi:10.1038/s41592-021-01264-7.
9. Lopez R, Regier J, Cole MB, Jordan MI, Yosef N. Deep generative modeling for single-cell transcriptomics. *Nature Methods* 15, 1053–1058 (2018). doi:10.1038/s41592-018-0229-2. PMID: 30504886.
10. Palla G, Spitzer H, Klein M, et al. Squidpy: a scalable framework for spatial omics analysis. *Nature Methods* 19, 171–178 (2022). doi:10.1038/s41592-021-01358-2.
