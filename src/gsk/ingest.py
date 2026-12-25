"""
Loading and cleaning a metabolomics worksheet.

The input is a Metabolon-style export: several rows of provenance above the
real header, then one row per biochemical with a superpathway label and a
detection percentage. The header is not on row 1, the percentage column may
carry a '%' sign, and unclassified compounds have an empty superpathway.

Everything here is a pure function over a DataFrame so it can be tested
without a spreadsheet or a GUI; ``gsk.cli`` supplies the interactive prompts
that the original tool used.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .excel_ref import label_for

BLANK_LABEL = "Blank"


@dataclass(frozen=True)
class ColumnMap:
    """Which worksheet columns hold what. Resolved once, then passed around."""
    biochemical: str
    superpathway: str
    value: str


def resolve_column(df: pd.DataFrame, keyword: str) -> str:
    """Match a column by name, case- and whitespace-insensitively.

    Exact matching (after normalisation) rather than substring matching is
    deliberate: a Metabolon sheet often contains both ``% Presence`` and
    ``% Presence (QC)``, and a substring match would silently pick whichever
    happened to come first.
    """
    want = keyword.strip().lower()
    matches = [c for c in df.columns if str(c).strip().lower() == want]
    if not matches:
        near = [c for c in df.columns if want in str(c).strip().lower()]
        hint = f" Did you mean one of {near}?" if near else ""
        raise KeyError(f"no column named {keyword!r}.{hint}")
    if len(matches) > 1:
        raise KeyError(f"{keyword!r} matches {len(matches)} columns: {matches}")
    return matches[0]


def read_sheet(path, sheet_name=0, header_row_index: int = 0) -> pd.DataFrame:
    """Read a worksheet with the header on a given 0-based row."""
    df = pd.read_excel(path, sheet_name=sheet_name, header=header_row_index)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def preview(path, sheet_name=0, nrows: int = 10) -> pd.DataFrame:
    """First rows with no header applied, to let a user find the header row."""
    return pd.read_excel(path, sheet_name=sheet_name, header=None, nrows=nrows)


def parse_percentage(series: pd.Series) -> pd.Series:
    """Parse a percentage column that may contain '%', blanks or stray text.

    Coercion rather than a hard failure: a real export contains occasional
    'N/D' and '<LOD' entries, and the original implementation raised on the
    first one, which meant the whole run died on a single bad cell. Those
    become NaN here and are dropped with a count reported, so the loss is
    visible instead of fatal or silent.
    """
    cleaned = (series.astype(str)
                     .str.strip()
                     .str.replace("%", "", regex=False)
                     .str.replace(",", "", regex=False))
    return pd.to_numeric(cleaned, errors="coerce")


@dataclass
class Dataset:
    """A cleaned dataset ready for layout and rendering."""
    frame: pd.DataFrame          # Biochemical, SuperPathway, Value, Label
    column_map: ColumnMap
    header_row_index: int
    n_input_rows: int
    n_dropped: int

    @property
    def n(self) -> int:
        return len(self.frame)

    def pathway_counts(self) -> pd.Series:
        return self.frame["SuperPathway"].value_counts()

    def fully_present(self, threshold: float = 100.0) -> pd.DataFrame:
        """Rows at or above a detection threshold (100% = present in all samples)."""
        return self.frame[self.frame["Value"] >= threshold]


def prepare(df: pd.DataFrame, column_map: ColumnMap,
            header_row_index: int) -> Dataset:
    """Select, clean and label the three columns the heatmap needs."""
    for name in (column_map.biochemical, column_map.superpathway,
                 column_map.value):
        if name not in df.columns:
            raise KeyError(f"column {name!r} is not in the sheet")

    out = df[[column_map.biochemical, column_map.superpathway,
              column_map.value]].copy()
    out.columns = ["Biochemical", "SuperPathway", "Value"]

    n_input = len(out)
    out["Value"] = parse_percentage(out["Value"])

    # Unclassified compounds are a real category in this dataset, not an
    # error: the report counts 57 of them. They are labelled rather than
    # dropped so they appear in the summary and in the figure.
    out["SuperPathway"] = (out["SuperPathway"].astype(str).str.strip()
                           .replace({"": np.nan, "nan": np.nan, "None": np.nan})
                           .fillna(BLANK_LABEL))

    out = out.dropna(subset=["Value"])
    n_dropped = n_input - len(out)

    # Excel labels come from the ORIGINAL row positions, so they survive the
    # drop above. Using the post-drop positions would renumber every label
    # after the first missing value.
    col_index = list(df.columns).index(column_map.biochemical)
    out["Label"] = [label_for(int(pos), header_row_index, col_index)
                    for pos in out.index]

    out = out.reset_index(drop=True)
    return Dataset(frame=out, column_map=column_map,
                   header_row_index=header_row_index,
                   n_input_rows=n_input, n_dropped=n_dropped)
