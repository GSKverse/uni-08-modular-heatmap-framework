"""
Superpathway summary table.

The original opened a Tkinter window on a background thread. That is fine on
a workstation and fatal in CI or over SSH, where there is no display: the
thread raises, the exception is swallowed because it is not the main thread,
and the run appears to succeed while producing no summary at all.

Here the table is built as data first. Rendering it to a terminal, to a
Markdown file or into a Tk window are three thin wrappers over the same
function, and only the last one needs a display.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import pandas as pd


def summarise(dataset, threshold: float = 100.0) -> pd.DataFrame:
    """Counts per superpathway, with the fully-detected subset.

    Columns: SuperPathway, Count, FullyPresent, PercentOfTotal.
    """
    frame = dataset.frame
    total = len(frame)
    counts = frame.groupby("SuperPathway").size()
    full = (frame[frame["Value"] >= threshold]
            .groupby("SuperPathway").size()
            .reindex(counts.index, fill_value=0))
    out = pd.DataFrame({
        "SuperPathway": counts.index,
        "Count": counts.to_numpy(),
        "FullyPresent": full.to_numpy(),
        "PercentOfTotal": (100.0 * counts.to_numpy() / total).round(2),
    }).sort_values("SuperPathway").reset_index(drop=True)
    return out


def to_text(summary: pd.DataFrame, total: int) -> str:
    lines = [f"{'SuperPathway':<26}{'Count':>7}{'Full':>7}{'% total':>9}",
             "-" * 49]
    for _, r in summary.iterrows():
        lines.append(f"{r['SuperPathway']:<26}{r['Count']:>7}"
                     f"{r['FullyPresent']:>7}{r['PercentOfTotal']:>9.2f}")
    lines.append("-" * 49)
    lines.append(f"{'TOTAL':<26}{total:>7}"
                 f"{int(summary['FullyPresent'].sum()):>7}{100.00:>9.2f}")
    return "\n".join(lines)


def show_window(summary: pd.DataFrame, colors: dict, title: str = "Summary"):
    """Tk popup. Raises RuntimeError with a clear message if no display."""
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError as exc:                       # pragma: no cover
        raise RuntimeError("tkinter is not installed") from exc
    try:
        root = tk.Tk()
    except Exception as exc:                         # pragma: no cover
        raise RuntimeError(
            "no display available; use to_text() or write the summary to a "
            "file instead") from exc
    root.title(title)
    root.geometry("760x460")
    tree = ttk.Treeview(root, columns=("n", "path", "count", "full"),
                        show="headings")
    for c, h in zip(("n", "path", "count", "full"),
                    ("#", "SuperPathway", "Count", "Fully present")):
        tree.heading(c, text=h)
        tree.column(c, anchor="center", width=160)
    for i, (_, r) in enumerate(summary.iterrows(), 1):
        colour = colors.get(r["SuperPathway"], "#000000")
        tree.insert("", "end", values=(i, r["SuperPathway"], r["Count"],
                                       r["FullyPresent"]), tags=(colour,))
        tree.tag_configure(colour, foreground=colour)
    tree.pack(expand=True, fill="both")
    tk.Button(root, text="Close", command=root.destroy).pack(pady=8)
    root.mainloop()
