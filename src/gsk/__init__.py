"""
Generator System Kit (GSK)
==========================

Pathway-annotated, gradient-scaled heatmaps from metabolomics spreadsheets,
with every cell traceable back to its source row in the original worksheet.

Originally written for a graduate project analysing LC/MS and GC/MS profiling
of four engineered *Ralstonia eutropha* H16 strains; see README.md and
docs/findings.md for the biology and the results.

    from gsk import read_sheet, ColumnMap, prepare, render, summarise
"""
from .excel_ref import cell_address, column_letter, label_for
from .ingest import BLANK_LABEL, ColumnMap, Dataset, prepare, preview, \
    read_sheet, resolve_column
from .layout import Grid, build_grid
from .palette import gradient, monochrome, pathway_colors, value_limits
from .render import RenderConfig, render
from .summary import summarise, to_text

__version__ = "2.0.0"
__all__ = [
    "cell_address", "column_letter", "label_for",
    "BLANK_LABEL", "ColumnMap", "Dataset", "prepare", "preview",
    "read_sheet", "resolve_column",
    "Grid", "build_grid",
    "gradient", "monochrome", "pathway_colors", "value_limits",
    "RenderConfig", "render",
    "summarise", "to_text",
]
