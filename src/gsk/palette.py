"""
Colours: one per superpathway, plus the value gradient.

Two separate colour channels carry two separate variables, which is the whole
design idea of the figure:

  * the CELL FILL is a continuous gradient encoding the detection percentage
  * the TEXT COLOUR is categorical, encoding the superpathway

Keeping them independent is what lets a reader see "this pathway is
consistently green" at a glance without a second figure.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

from matplotlib.colors import LinearSegmentedColormap, to_hex
import matplotlib.pyplot as plt

# Qualitative palette. Dark2 is colour-blind-safe for up to 8 categories;
# this dataset has 9, so the ninth is taken from Set2 rather than cycling
# Dark2 and emitting two indistinguishable colours.
_QUALITATIVE = [
    "#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e",
    "#e6ab02", "#a6761d", "#666666", "#1f78b4",
]


def pathway_colors(pathways) -> dict:
    """Assign a stable colour to each superpathway.

    Sorted, not insertion-ordered: the original assigned colours in the order
    pathways happened to appear, so two runs over differently sorted exports
    of the same data produced figures that could not be compared side by
    side. Sorting makes the mapping a function of the label set alone.
    """
    unique = sorted({str(p) for p in pathways})
    if len(unique) > len(_QUALITATIVE):
        extra = plt.get_cmap("tab20")
        palette = _QUALITATIVE + [to_hex(extra(i / 20.0))
                                  for i in range(len(unique) - len(_QUALITATIVE))]
    else:
        palette = _QUALITATIVE
    return {p: palette[i] for i, p in enumerate(unique)}


def gradient(start: str = "red", mid: str = "blue", end: str = "green",
             name: str = "gsk_gradient") -> LinearSegmentedColormap:
    """Three-stop continuous colormap for the cell fill."""
    return LinearSegmentedColormap.from_list(name, [start, mid, end])


def monochrome(name: str = "Greys"):
    """Single-hue colormap, for print or for colour-blind-safe output."""
    return plt.get_cmap(name)


def value_limits(values, percentage: bool = True):
    """Colour-scale limits.

    The original hard-coded ``vmin=0, vmax=100``. That is right for a
    percentage and wrong for everything else -- feed it raw abundances and
    every cell saturates at the top of the scale, producing a uniformly
    coloured figure that looks like a finding. ``percentage=False`` derives
    the limits from the data instead.
    """
    if percentage:
        return 0.0, 100.0
    import numpy as np
    finite = np.asarray(values, dtype=float)
    finite = finite[np.isfinite(finite)]
    if finite.size == 0:
        raise ValueError("no finite values to scale")
    lo, hi = float(finite.min()), float(finite.max())
    if lo == hi:
        lo, hi = lo - 0.5, hi + 0.5
    return lo, hi
