"""
Interactive command line, preserving the original tool's workflow.

The original was a single script that prompted for everything. That is a
reasonable interface for a bench scientist with one spreadsheet, and it is
kept here -- but the prompts now only *collect* arguments and then call the
same library functions the tests exercise. Nothing in gsk/ except this file
reads from stdin or opens a window, which is what makes the rest testable.

    python -m gsk.cli data.xlsx
    python -m gsk.cli data.xlsx --header-row 6 --biochemical Biochemical \
        --superpathway SuperPathway --value "% Presence" --out heatmap.png

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import argparse
import sys

from .ingest import ColumnMap, prepare, preview, read_sheet, resolve_column
from .render import RenderConfig, render
from .summary import summarise, to_text


def _ask_header_row(path, sheet) -> int:
    frame = preview(path, sheet_name=sheet, nrows=10)
    print("\nFirst rows of the sheet (Excel row numbers on the left):\n")
    for i, row in enumerate(frame.itertuples(index=False), start=1):
        cells = [str(v)[:22] for v in row[:6]]
        print(f"  {i:>3} | " + " | ".join(cells))
    while True:
        raw = input("\nWhich Excel row holds the column headers? ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(frame):
            return int(raw) - 1
        print(f"  enter a number between 1 and {len(frame)}")


def _ask_column(df, prompt: str) -> str:
    print(f"\nColumns: {', '.join(str(c) for c in df.columns)}")
    while True:
        try:
            return resolve_column(df, input(f"{prompt}: "))
        except KeyError as exc:
            print(f"  {exc}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="gsk", description="Pathway-annotated metabolomics heatmaps")
    p.add_argument("xlsx")
    p.add_argument("--sheet", default=0)
    p.add_argument("--header-row", type=int,
                   help="1-based Excel row holding the headers")
    p.add_argument("--biochemical")
    p.add_argument("--superpathway")
    p.add_argument("--value")
    p.add_argument("--rows", type=int, default=30,
                   help="grid rows (default 30, as in the original)")
    p.add_argument("--out", default="heatmap.png")
    p.add_argument("--monochrome", action="store_true")
    p.add_argument("--colors", nargs=3, metavar=("START", "MID", "END"),
                   default=["red", "blue", "green"])
    p.add_argument("--absolute", action="store_true",
                   help="scale colours to the data instead of 0-100 %%")
    p.add_argument("--no-window", action="store_true",
                   help="print the summary instead of opening a Tk window")
    a = p.parse_args(argv)

    header = (a.header_row - 1) if a.header_row else _ask_header_row(a.xlsx, a.sheet)
    df = read_sheet(a.xlsx, sheet_name=a.sheet, header_row_index=header)

    cmap = ColumnMap(
        biochemical=a.biochemical or _ask_column(df, "Column for the biochemical name"),
        superpathway=a.superpathway or _ask_column(df, "Column for the superpathway"),
        value=a.value or _ask_column(df, "Column for the value"),
    )

    ds = prepare(df, cmap, header_row_index=header)
    print(f"\n{ds.n} usable rows ({ds.n_dropped} dropped as unparseable)")

    s = summarise(ds)
    print()
    print(to_text(s, ds.n))

    cfg = RenderConfig(rows=a.rows, monochrome=a.monochrome,
                       percentage=not a.absolute,
                       start=a.colors[0], mid=a.colors[1], end=a.colors[2])
    fig, grid, colors = render(ds, cfg)
    fig.savefig(a.out, dpi=150, bbox_inches="tight")
    print(f"\nwrote {a.out}  ({grid.shape[0]} x {grid.shape[1]} grid, "
          f"{grid.n_padded} padded cells)")

    if not a.no_window:
        try:
            from .summary import show_window
            show_window(s, colors, f"{cmap.superpathway} summary")
        except RuntimeError as exc:
            print(f"(summary window unavailable: {exc})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
