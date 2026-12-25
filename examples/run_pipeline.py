#!/usr/bin/env python3
"""
End-to-end run: worksheet in, annotated heatmap and summary out.

    python examples/make_dataset.py     # once, to create the input
    python examples/run_pipeline.py

Writes docs/example_heatmap.png and prints the superpathway summary.
"""
from __future__ import annotations

import pathlib
import sys

import matplotlib
matplotlib.use("Agg")

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from gsk import (ColumnMap, RenderConfig, prepare, read_sheet, render,
                 summarise, to_text)

HERE = pathlib.Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"
XLSX = HERE / "synthetic_metabolomics.xlsx"
HEADER_ROW = 5          # 0-based; the header is on Excel row 6


def main() -> int:
    if not XLSX.exists():
        print(f"missing {XLSX}; run examples/make_dataset.py first")
        return 1

    df = read_sheet(XLSX, header_row_index=HEADER_ROW)
    cmap = ColumnMap(biochemical="Biochemical",
                     superpathway="SuperPathway",
                     value="% Presence")
    ds = prepare(df, cmap, header_row_index=HEADER_ROW)

    print(f"loaded {ds.n_input_rows} rows, dropped {ds.n_dropped} unparseable, "
          f"{ds.n} usable")
    s = summarise(ds)
    print()
    print(to_text(s, ds.n))

    full = len(ds.fully_present())
    print(f"\nfully present in all samples: {full} of {ds.n} "
          f"({100.0 * full / ds.n:.1f} %)")

    fig, grid, colors = render(ds, RenderConfig(rows=30, figsize=(42, 6)))
    print(f"grid: {grid.shape[0]} x {grid.shape[1]}, "
          f"{grid.n_padded} padded cells")

    DOCS.mkdir(exist_ok=True)
    out = DOCS / "example_heatmap.png"
    fig.savefig(out, dpi=110, bbox_inches="tight")
    print(f"wrote {out}")

    s.to_csv(DOCS / "example_summary.csv", index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
