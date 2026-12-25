"""
Rendering the annotated heatmap.

Annotations are written from the grid's index array, never from matplotlib's
drawing order -- see ``gsk.layout`` for why that distinction matters.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

from dataclasses import dataclass

import matplotlib
import numpy as np

from .layout import Grid, build_grid
from .palette import gradient, pathway_colors, value_limits


@dataclass
class RenderConfig:
    rows: int = 30
    percentage: bool = True
    start: str = "red"
    mid: str = "blue"
    end: str = "green"
    monochrome: bool = False
    annotate: bool = True
    show_excel_refs: bool = True
    fontsize: float = 6.0
    figsize: tuple = (42.0, 6.0)
    title: str | None = None


def render(dataset, config: RenderConfig | None = None, ax=None):
    """Draw the heatmap. Returns (figure, Grid, colour map).

    ``dataset`` is a ``gsk.ingest.Dataset``.
    """
    import matplotlib.pyplot as plt

    cfg = config or RenderConfig()
    frame = dataset.frame
    grid: Grid = build_grid(frame["Value"].to_numpy(), rows=cfg.rows)
    colors = pathway_colors(frame["SuperPathway"])
    vmin, vmax = value_limits(frame["Value"].to_numpy(), percentage=cfg.percentage)

    if cfg.monochrome:
        from .palette import monochrome
        cmap = monochrome()
    else:
        cmap = gradient(cfg.start, cfg.mid, cfg.end)

    if ax is None:
        fig, ax = plt.subplots(figsize=cfg.figsize)
    else:
        fig = ax.figure

    masked = np.ma.masked_invalid(grid.values)
    mesh = ax.pcolormesh(masked, cmap=cmap, vmin=vmin, vmax=vmax,
                         edgecolors="white", linewidth=0.7)
    ax.invert_yaxis()
    ax.set_aspect("auto")
    fig.colorbar(mesh, ax=ax, fraction=0.012, pad=0.01)

    if cfg.annotate:
        rows, cols = grid.shape
        for r in range(rows):
            for c in range(cols):
                pos = grid.position_at(r, c)
                if pos < 0:
                    continue                      # padding: nothing to label
                row = frame.iloc[pos]
                color = colors[str(row["SuperPathway"])]
                text = (f"({row['Label']}) {row['Value']:.1f}"
                        if cfg.show_excel_refs else f"{row['Value']:.1f}")
                ax.text(c + 0.5, r + 0.5, text, ha="center", va="center",
                        fontsize=cfg.fontsize, color=color,
                        fontweight="bold", fontstyle="italic",
                        bbox=dict(facecolor="white", edgecolor=color,
                                  boxstyle="round,pad=0.35", alpha=0.85))

    value_name = dataset.column_map.value
    group_name = dataset.column_map.superpathway
    ax.set_title(cfg.title or f"Gradient heatmap of {value_name} by {group_name}",
                 fontsize=18, fontweight="bold")
    ax.set_xticks(np.arange(grid.shape[1]) + 0.5)
    ax.set_xticklabels(range(grid.shape[1]), fontsize=8)
    ax.set_yticks(np.arange(grid.shape[0]) + 0.5)
    ax.set_yticklabels(range(grid.shape[0]), fontsize=8)

    _draw_legend(fig, colors, group_name, cfg)
    return fig, grid, colors


def _draw_legend(fig, colors, group_name, cfg):
    legend_ax = fig.add_axes([0.92, 0.10, 0.07, 0.80])
    legend_ax.axis("off")
    legend_ax.set_title(f"{group_name} index", fontsize=11, fontweight="bold")
    for i, path in enumerate(sorted(colors), 1):
        y = 1.0 - i * 0.055
        legend_ax.add_patch(matplotlib.patches.Rectangle(
            (0, y), 0.12, 0.035, color=colors[path], transform=legend_ax.transAxes))
        legend_ax.text(0.16, y + 0.016, f"{i}. {path}", fontsize=9,
                       color=colors[path], transform=legend_ax.transAxes,
                       va="center")
    if cfg.show_excel_refs:
        legend_ax.text(0, -0.04,
                       "Each cell shows:\n(Excel cell) value",
                       fontsize=8, transform=legend_ax.transAxes, va="top")
