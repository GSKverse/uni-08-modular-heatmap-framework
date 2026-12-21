"""
Modular heatmap visualisation framework.

Three pluggable layers, so a new dataset never requires touching the renderer:

    DataSource  ->  Transform(s)  ->  Renderer

Any object implementing ``load() -> Matrix`` is a source, any callable
``Matrix -> Matrix`` is a transform, and any object with ``render(Matrix, ax)``
is a renderer. ``HeatmapPipeline`` wires them together.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Protocol, Sequence

import numpy as np


# --------------------------------------------------------------------- model
@dataclass
class Matrix:
    """A labelled 2-D array: the single data structure passed between layers."""
    values: np.ndarray
    rows: Sequence[str]
    cols: Sequence[str]
    name: str = ""
    unit: str = ""

    def __post_init__(self):
        self.values = np.asarray(self.values, dtype=float)
        if self.values.shape != (len(self.rows), len(self.cols)):
            raise ValueError(f"shape {self.values.shape} does not match "
                             f"{len(self.rows)} rows x {len(self.cols)} cols")

    def replace(self, values, **kw) -> "Matrix":
        return Matrix(values, kw.get("rows", self.rows), kw.get("cols", self.cols),
                      kw.get("name", self.name), kw.get("unit", self.unit))


class DataSource(Protocol):
    def load(self) -> Matrix: ...


class Renderer(Protocol):
    def render(self, m: Matrix, ax) -> None: ...


Transform = Callable[[Matrix], Matrix]


# -------------------------------------------------------------------- sources
@dataclass
class ArraySource:
    """Wraps an in-memory array."""
    values: np.ndarray
    rows: Sequence[str]
    cols: Sequence[str]
    name: str = "array"
    unit: str = ""

    def load(self) -> Matrix:
        return Matrix(self.values, self.rows, self.cols, self.name, self.unit)


@dataclass
class CSVSource:
    """First column holds row labels, the header row holds column labels."""
    path: str
    name: str = ""
    unit: str = ""

    def load(self) -> Matrix:
        import csv
        with open(self.path, newline="") as f:
            reader = list(csv.reader(f))
        cols = reader[0][1:]
        rows = [r[0] for r in reader[1:]]
        vals = [[float(x) if x not in ("", "NA", "NaN") else np.nan for x in r[1:]]
                for r in reader[1:]]
        return Matrix(np.array(vals), rows, cols, self.name or self.path, self.unit)


@dataclass
class CorrelationSource:
    """Turns an observations x variables table into a correlation matrix."""
    values: np.ndarray
    variables: Sequence[str]
    method: str = "pearson"

    def load(self) -> Matrix:
        x = np.asarray(self.values, dtype=float)
        if self.method == "spearman":
            x = np.apply_along_axis(lambda c: np.argsort(np.argsort(c)), 0, x).astype(float)
        c = np.corrcoef(x, rowvar=False)
        return Matrix(c, list(self.variables), list(self.variables),
                      f"{self.method} correlation", "r")


# ----------------------------------------------------------------- transforms
def zscore(axis: int | None = 0) -> Transform:
    """Standardise along rows (axis=1), columns (axis=0) or globally (None)."""
    def f(m: Matrix) -> Matrix:
        mu = np.nanmean(m.values, axis=axis, keepdims=axis is not None)
        sd = np.nanstd(m.values, axis=axis, keepdims=axis is not None)
        return m.replace((m.values - mu) / np.where(sd == 0, 1, sd), unit="z")
    return f


def log1p() -> Transform:
    def f(m: Matrix) -> Matrix:
        return m.replace(np.log1p(np.clip(m.values, 0, None)), unit=f"log1p({m.unit})")
    return f


def clip_quantile(lo: float = 0.01, hi: float = 0.99) -> Transform:
    """Winsorise so a few extreme cells do not flatten the colour scale."""
    def f(m: Matrix) -> Matrix:
        a, b = np.nanquantile(m.values, [lo, hi])
        return m.replace(np.clip(m.values, a, b))
    return f


def cluster_rows() -> Transform:
    """Order rows by hierarchical clustering (average linkage, correlation distance)."""
    def f(m: Matrix) -> Matrix:
        order = _leaf_order(m.values)
        return m.replace(m.values[order], rows=[m.rows[i] for i in order])
    return f


def cluster_cols() -> Transform:
    def f(m: Matrix) -> Matrix:
        order = _leaf_order(m.values.T)
        return m.replace(m.values[:, order], cols=[m.cols[i] for i in order])
    return f


def _leaf_order(x: np.ndarray) -> list[int]:
    """Average-linkage clustering returning a leaf order (no SciPy dependency)."""
    x = np.nan_to_num(x)
    n = x.shape[0]
    if n < 3:
        return list(range(n))
    d = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            d[i, j] = d[j, i] = np.linalg.norm(x[i] - x[j])
    clusters = {i: [i] for i in range(n)}
    while len(clusters) > 1:
        keys = list(clusters)
        best, bi, bj = np.inf, keys[0], keys[1]
        for ii, a in enumerate(keys):
            for b in keys[ii + 1:]:
                dist = np.mean([d[p, q] for p in clusters[a] for q in clusters[b]])
                if dist < best:
                    best, bi, bj = dist, a, b
        clusters[bi] = clusters[bi] + clusters[bj]
        del clusters[bj]
    return next(iter(clusters.values()))


# ------------------------------------------------------------------ renderers
@dataclass
class MatplotlibRenderer:
    cmap: str = "RdBu_r"
    annotate: bool = False
    fmt: str = "{:.2f}"
    symmetric: bool = True
    grid: bool = True

    def render(self, m: Matrix, ax) -> None:
        v = m.values
        if self.symmetric:
            lim = np.nanmax(np.abs(v)) or 1.0
            vmin, vmax = -lim, lim
        else:
            vmin, vmax = np.nanmin(v), np.nanmax(v)
        im = ax.imshow(v, cmap=self.cmap, vmin=vmin, vmax=vmax, aspect="auto")
        ax.set_xticks(range(len(m.cols)), m.cols, rotation=45, ha="right", fontsize=8)
        ax.set_yticks(range(len(m.rows)), m.rows, fontsize=8)
        ax.set_title(f"{m.name}" + (f"  [{m.unit}]" if m.unit else ""), fontsize=11)
        if self.grid:
            ax.set_xticks(np.arange(-.5, len(m.cols), 1), minor=True)
            ax.set_yticks(np.arange(-.5, len(m.rows), 1), minor=True)
            ax.grid(which="minor", color="white", lw=0.8)
            ax.tick_params(which="minor", length=0)
        if self.annotate:
            for i in range(v.shape[0]):
                for j in range(v.shape[1]):
                    if np.isnan(v[i, j]):
                        continue
                    shade = abs(v[i, j] - (vmin + vmax) / 2) / max(vmax - vmin, 1e-9)
                    ax.text(j, i, self.fmt.format(v[i, j]), ha="center", va="center",
                            fontsize=7, color="white" if shade > 0.3 else "#111827")
        ax.figure.colorbar(im, ax=ax, fraction=0.035, pad=0.02)


@dataclass
class TextRenderer:
    """Terminal heatmap: useful in CI logs and over SSH."""
    ramp: str = " .:-=+*#%@"

    def render(self, m: Matrix, ax=None) -> None:
        v = np.nan_to_num(m.values)
        lo, hi = v.min(), v.max()
        span = hi - lo or 1.0
        w = max(len(r) for r in m.rows)
        print(f"{m.name} [{m.unit}]" if m.unit else m.name)
        for name, row in zip(m.rows, v):
            cells = "".join(self.ramp[int((x - lo) / span * (len(self.ramp) - 1))] * 2
                            for x in row)
            print(f"  {name:>{w}} |{cells}|")


# ------------------------------------------------------------------- pipeline
@dataclass
class HeatmapPipeline:
    source: DataSource
    transforms: list[Transform] = field(default_factory=list)
    renderer: Renderer = field(default_factory=MatplotlibRenderer)

    def run(self, ax=None) -> Matrix:
        m = self.source.load()
        for t in self.transforms:
            m = t(m)
        self.renderer.render(m, ax)
        return m
