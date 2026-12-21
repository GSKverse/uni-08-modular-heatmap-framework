# Modular Heatmap Visualisation Framework

**A three-layer Python framework (source → transform → renderer) so a new dataset never requires touching the rendering code. 9 unit tests.**

[![Run simulation](https://github.com/GSKverse/uni-08-modular-heatmap-framework/actions/workflows/simulate.yml/badge.svg)](https://github.com/GSKverse/uni-08-modular-heatmap-framework/actions/workflows/simulate.yml) ![Academic](https://img.shields.io/badge/Academic-project-4338ca) ![Python](https://img.shields.io/badge/-Python-3776AB) ![Data visualisation](https://img.shields.io/badge/-Data%20visualisation-11557c) ![pytest](https://img.shields.io/badge/-pytest-0A9EDC) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

> **Original project: University of Massachusetts Dartmouth, graduate project.** This repository documents the original design and adds a modern, reproducible implementation of its core engineering. Sections marked *original* describe the work as built; everything else is the re-implementation written for this portfolio.

![System architecture](docs/architecture.svg)

## Overview

Heatmaps get rewritten from scratch for every dataset: load, normalise, cluster, draw, with the four
concerns tangled together. The original graduate project built reusable, modular components so
different datasets could be plugged in and visualised consistently.

This implementation formalises that into three swappable layers connected by one data structure.
Any object with `load() -> Matrix` is a source, any callable `Matrix -> Matrix` is a transform, and
any object with `render(Matrix, ax)` is a renderer — so adding a dataset, a normalisation or an
output format never touches the other two layers.

### Key features

- Three-layer architecture with a single labelled `Matrix` type
- Sources: in-memory array, CSV, correlation matrix (Pearson or Spearman)
- Transforms: z-score, log1p, quantile winsorising, row/column clustering
- Renderers: Matplotlib and a terminal text renderer for CI logs
- Average-linkage clustering implemented without a SciPy dependency
- Validation at construction: label/shape mismatches fail immediately
- 9 unit tests covering transforms, clustering and pipeline ordering

## How it works

**The design rule is that each layer only knows about `Matrix`.** That is what makes the pieces
interchangeable, and it is enforced by `Matrix.__post_init__`, which rejects a values array whose
shape disagrees with its row and column labels — so a mislabelled dataset fails at construction
rather than producing a silently wrong figure.

**Clustering without SciPy.** Average-linkage agglomerative clustering is implemented directly
(~20 lines) so the framework installs with NumPy and Matplotlib alone. It returns a leaf ordering,
and the transform applies that ordering to rows or columns — keeping the labels in step with the
data, which is the usual source of bugs in hand-written heatmap code.

**Why `zscore` has an `axis` argument.** Per-row standardisation compares *patterns* (each gene's
own profile), per-column compares *samples*. Picking the wrong one is the most common
misinterpretation in expression heatmaps, so it is an explicit argument with no default hidden in
the renderer.

```mermaid
classDiagram
    class Matrix {
        +ndarray values
        +list rows
        +list cols
        +str name
        +replace()
    }
    class DataSource {
        <<protocol>>
        +load() Matrix
    }
    class Renderer {
        <<protocol>>
        +render(Matrix, ax)
    }
    class HeatmapPipeline {
        +source
        +transforms
        +renderer
        +run(ax) Matrix
    }
    DataSource --> Matrix
    Matrix --> Renderer
    HeatmapPipeline --> DataSource
    HeatmapPipeline --> Renderer
```

![Three datasets through three pipelines sharing one renderer: clustered gene expression, a correlation matrix, and a classifier confusion matrix.](docs/heatmaps.png)

*Three datasets through three pipelines sharing one renderer: clustered gene expression, a correlation matrix, and a classifier confusion matrix.*

### Serial output (115200 baud)

```text
$ python -m pytest -q
.........                                                       [100%]
9 passed in 0.07s
```

## Run it

```bash
pip install -r requirements.txt
python examples/demo.py      # writes docs/heatmaps.png
python -m pytest -q          # 9 tests
```

## Verification plan

| Test | Method | Pass criterion |
|---|---|---|
| Label integrity | `test_matrix_rejects_mismatched_labels` | Raises on shape mismatch |
| Transform maths | `test_zscore_*`, `test_log1p_*` | Mean 0 / sd 1; no divide-by-zero on constant columns |
| Clustering | `test_cluster_groups_similar_rows_together` | Identical rows end up adjacent |
| Pipeline | `test_pipeline_applies_transforms_in_order` | Transforms applied in sequence |

## Roadmap

- [ ] Plotly renderer for interactive hover
- [ ] Dendrogram drawing alongside clustered axes
- [ ] Streaming source for out-of-memory matrices

## Repository layout

```text
.github/workflows/simulate.yml
.gitignore
LICENSE
README.md
docs/architecture.svg
docs/heatmaps.png
examples/demo.py
requirements.txt
src/heatmap_core.py
tests/test_heatmap.py
```

---

**UNI-08 · Academic Project** — ⬅️ Previous: [Digital Buck Converter for an Implantable Device](https://github.com/GSKverse/uni-07-digital-buck-converter-implant) · 🏠 [All projects](https://github.com/GSKverse) · Next: [Phytochemical Drug-Potential Prediction (Multimodal)](https://github.com/GSKverse/uni-09-phytochemical-drug-prediction) ➡️


<sub>© 2026 Gudipudi Sravan Kumar · MIT License</sub>
