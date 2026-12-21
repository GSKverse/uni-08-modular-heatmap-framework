"""Demo: three datasets, three pipelines, one renderer. Writes docs/heatmaps.png."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from heatmap_core import (ArraySource, CorrelationSource, HeatmapPipeline,      # noqa: E402
                          MatplotlibRenderer, TextRenderer, clip_quantile,
                          cluster_cols, cluster_rows, zscore)

rng = np.random.default_rng(7)


def gene_expression():
    """Synthetic expression: 14 genes x 8 samples, two co-regulated modules."""
    genes = [f"GENE{i:02d}" for i in range(1, 15)]
    samples = [f"{g}{i}" for g in ("ctrl", "treat") for i in range(1, 5)]
    base = rng.normal(6, 1.2, (14, 8))
    base[0:5, 4:] += 2.5        # module up-regulated by treatment
    base[5:9, 4:] -= 2.0        # module down-regulated
    return ArraySource(base, genes, samples, "Gene expression (clustered, z-scored)", "log2 TPM")


def correlations():
    n = 200
    lat = rng.normal(size=(n, 2))
    x = np.column_stack([
        lat[:, 0] + rng.normal(0, .3, n), lat[:, 0] * .8 + rng.normal(0, .5, n),
        lat[:, 1] + rng.normal(0, .3, n), -lat[:, 1] + rng.normal(0, .4, n),
        rng.normal(size=n), lat[:, 0] - lat[:, 1] + rng.normal(0, .6, n)])
    names = ["age", "BMI", "dose", "clearance", "noise", "response"]
    return CorrelationSource(x, names)


def confusion():
    labels = ["normal", "AF", "PVC", "VT"]
    cm = np.array([[182, 6, 9, 3], [8, 141, 11, 2], [12, 7, 128, 6], [2, 3, 8, 97]], float)
    cm = cm / cm.sum(axis=1, keepdims=True) * 100
    return ArraySource(cm, labels, labels, "Classifier confusion matrix", "% of true class")


def main():
    out = Path(__file__).resolve().parents[1] / "docs"
    out.mkdir(exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.2))

    HeatmapPipeline(gene_expression(),
                    [zscore(axis=1), clip_quantile(), cluster_rows(), cluster_cols()],
                    MatplotlibRenderer(cmap="RdBu_r")).run(axes[0])
    HeatmapPipeline(correlations(), [],
                    MatplotlibRenderer(cmap="coolwarm", annotate=True)).run(axes[1])
    HeatmapPipeline(confusion(), [],
                    MatplotlibRenderer(cmap="Blues", annotate=True, fmt="{:.0f}",
                                       symmetric=False)).run(axes[2])
    fig.tight_layout()
    fig.savefig(out / "heatmaps.png", dpi=110)
    print("saved", out / "heatmaps.png")

    print()
    HeatmapPipeline(confusion(), [], TextRenderer()).run()


if __name__ == "__main__":
    main()
