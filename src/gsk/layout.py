"""
Laying a linear list of metabolites out as a 2-D grid.

This module exists to fix a specific defect in the original implementation.

The original reshaped the values into a 30 x N array, drew it with
``seaborn.heatmap(annot=True)``, and then rewrote the annotation strings by
walking ``ax.texts`` and pairing text *i* with dataframe row *i*::

    for idx, text in enumerate(ax.texts):
        label = df_selected.iloc[idx]['Label']

That pairing holds only while every drawn cell has an annotation and the
annotations come out in the same order as the data. Matplotlib does not draw
a text object for a NaN cell, so the moment a NaN appears anywhere other than
the trailing padding, every label after it is attached to the wrong
metabolite -- and the figure still looks completely normal. A reader tracing
cell "B197" would be sent to the wrong spreadsheet row.

The grid built here therefore carries an explicit index array: ``index[r, c]``
is the dataframe position drawn at that cell, or -1 for padding. Labels are
looked up through it instead of through drawing order.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Grid:
    values: np.ndarray      # (rows, cols) float, NaN where padded
    index: np.ndarray       # (rows, cols) int, -1 where padded
    n_items: int

    @property
    def shape(self):
        return self.values.shape

    @property
    def n_padded(self) -> int:
        return int(self.values.size - self.n_items)

    def position_at(self, r: int, c: int) -> int:
        """Dataframe position drawn at (r, c), or -1 if the cell is padding."""
        return int(self.index[r, c])


def build_grid(values, rows: int = 30) -> Grid:
    """Reshape a 1-D sequence into a ``rows`` x ceil(n/rows) grid, row-major.

    ``rows = 30`` is the original tool's hard-coded value and remains the
    default so existing figures reproduce; it is a parameter here because the
    right aspect ratio depends on how many metabolites a run has, and 30 rows
    of 14 columns is only sensible for a few hundred.
    """
    values = np.asarray(values, dtype=float).ravel()
    n = values.size
    if rows < 1:
        raise ValueError("rows must be >= 1")
    if n == 0:
        raise ValueError("no values to lay out")

    cols = int(np.ceil(n / rows))
    total = rows * cols

    padded = np.full(total, np.nan, dtype=float)
    padded[:n] = values

    index = np.full(total, -1, dtype=int)
    index[:n] = np.arange(n)

    return Grid(values=padded.reshape(rows, cols),
                index=index.reshape(rows, cols),
                n_items=n)
