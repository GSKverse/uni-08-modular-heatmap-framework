"""
Tests for the Generator System Kit.

Two of these are worth more than the rest and are the reason this file
exists at all:

  * ``test_cell_address_round_trips_through_a_real_workbook`` writes a
    spreadsheet, computes a label, and reads the cell back at that address.
    An off-by-one in the row arithmetic shifts every annotation by one row
    and leaves a figure that looks perfectly correct, so it cannot be caught
    by inspection.

  * ``test_interior_nan_does_not_misalign_labels`` pins the defect that the
    rewrite exists to fix: the original paired annotations with data by
    matplotlib drawing order, which silently breaks as soon as a NaN appears
    anywhere other than the trailing padding.

Run: pytest -q
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib
matplotlib.use("Agg")

from gsk import (BLANK_LABEL, ColumnMap, RenderConfig, build_grid,
                 cell_address, column_letter, label_for, pathway_colors,
                 prepare, read_sheet, render, resolve_column, summarise,
                 value_limits)
from gsk.ingest import parse_percentage


# ---------------------------------------------------------------- Excel refs
def test_column_letters_match_openpyxl():
    """Cross-check against an independent implementation, not by eye.

    Bijective base-26 is easy to get subtly wrong: the usual bug appears
    only at the Z/AA and ZZ/AAA boundaries, which a handful of hand-picked
    examples will not reach.
    """
    from openpyxl.utils import get_column_letter
    for i in range(0, 3000):
        assert column_letter(i) == get_column_letter(i + 1), i


def test_column_letter_boundaries():
    assert column_letter(0) == "A"
    assert column_letter(25) == "Z"
    assert column_letter(26) == "AA"
    assert column_letter(51) == "AZ"
    assert column_letter(52) == "BA"
    assert column_letter(701) == "ZZ"
    assert column_letter(702) == "AAA"


def test_column_letter_rejects_negative():
    with pytest.raises(ValueError):
        column_letter(-1)


def test_cell_address_matches_openpyxl():
    from openpyxl.utils import get_column_letter
    for r in (0, 1, 5, 99, 1048575):
        for c in (0, 1, 26, 701):
            assert cell_address(r, c) == f"{get_column_letter(c + 1)}{r + 1}"


def test_cell_address_round_trips_through_a_real_workbook(tmp_path):
    """Write a sheet, compute a label, read that cell back.

    This is the test that actually proves the row arithmetic, because it
    goes through openpyxl's own addressing rather than re-using ours.
    """
    import openpyxl
    header_row_index = 5            # header on Excel row 6
    wb = openpyxl.Workbook()
    ws = wb.active
    for _ in range(header_row_index):
        ws.append(["provenance"])
    ws.append(["Biochemical", "SuperPathway", "% Presence"])
    for i in range(20):
        ws.append([f"compound_{i}", "Lipid", 50 + i])
    path = tmp_path / "wb.xlsx"
    wb.save(path)

    wb2 = openpyxl.load_workbook(path)
    ws2 = wb2.active
    for data_position in (0, 1, 7, 19):
        addr = label_for(data_position, header_row_index, 0)
        assert ws2[addr].value == f"compound_{data_position}", addr


# ---------------------------------------------------------------- ingest
def test_parse_percentage_handles_signs_blanks_and_junk():
    s = pd.Series(["72.5%", " 100 ", "", "N/D", None, "1,000", "<LOD", "0"])
    out = parse_percentage(s)
    assert out.iloc[0] == 72.5
    assert out.iloc[1] == 100.0
    assert np.isnan(out.iloc[2])
    assert np.isnan(out.iloc[3])       # coerced, not raised
    assert np.isnan(out.iloc[4])
    assert out.iloc[5] == 1000.0
    assert np.isnan(out.iloc[6])
    assert out.iloc[7] == 0.0


def test_resolve_column_is_exact_not_substring():
    df = pd.DataFrame(columns=["% Presence", "% Presence (QC)", "Biochemical"])
    assert resolve_column(df, "% presence") == "% Presence"
    with pytest.raises(KeyError):
        resolve_column(df, "Presence")        # substring must not match


def test_blank_superpathway_is_labelled_not_dropped():
    """The unclassified group is a finding in this study (57 compounds),
    so it must survive cleaning rather than being discarded as missing."""
    df = pd.DataFrame({
        "Biochemical": ["a", "b", "c", "d"],
        "SuperPathway": ["Lipid", None, "", "   "],
        "% Presence": [10, 20, 30, 40],
    })
    ds = prepare(df, ColumnMap("Biochemical", "SuperPathway", "% Presence"), 0)
    assert len(ds.frame) == 4
    assert (ds.frame["SuperPathway"] == BLANK_LABEL).sum() == 3


def test_labels_survive_dropped_rows():
    """Excel labels must come from original row positions.

    If they were recomputed after dropping unparseable rows, every label
    after the first bad value would point one row too high -- the kind of
    error that only shows up when someone checks a specific compound.
    """
    df = pd.DataFrame({
        "Biochemical": ["a", "b", "c", "d"],
        "SuperPathway": ["Lipid"] * 4,
        "% Presence": [10, "N/D", 30, 40],
    })
    ds = prepare(df, ColumnMap("Biochemical", "SuperPathway", "% Presence"), 0)
    assert ds.n_dropped == 1
    assert list(ds.frame["Biochemical"]) == ["a", "c", "d"]
    # header on Excel row 1 -> data starts at row 2; 'c' was the 3rd data row
    assert list(ds.frame["Label"]) == ["A2", "A4", "A5"]


# ---------------------------------------------------------------- layout
def test_grid_shape_and_padding_match_the_study_geometry():
    """393 metabolites at 30 rows gives the 30x14 grid with 27 padded cells
    that the published figure shows."""
    g = build_grid(np.arange(393, dtype=float), rows=30)
    assert g.shape == (30, 14)
    assert g.n_items == 393
    assert g.n_padded == 27
    assert np.isnan(g.values[29, 13])
    assert g.position_at(29, 13) == -1


def test_grid_index_maps_every_item_exactly_once():
    g = build_grid(np.arange(57, dtype=float), rows=7)
    seen = sorted(int(v) for v in g.index.ravel() if v >= 0)
    assert seen == list(range(57))


def test_interior_nan_does_not_misalign_labels():
    """The defect the rewrite exists to fix.

    With a NaN in the middle of the data, matplotlib draws no text for that
    cell. Pairing annotations with rows by drawing order therefore shifts
    every later label by one. The index array is unaffected, so the mapping
    stays correct.
    """
    values = np.array([10.0, np.nan, 30.0, 40.0, 50.0, 60.0])
    g = build_grid(values, rows=2)
    assert g.shape == (2, 3)
    # position 1 is the NaN, and it is still position 1 -- not skipped
    assert g.position_at(0, 1) == 1
    assert np.isnan(g.values[0, 1])
    # everything after it still maps to its own row
    assert g.position_at(0, 2) == 2
    assert g.position_at(1, 0) == 3
    # the naive drawing-order approach would have paired cell (0,2) with
    # row 1, because only five text objects would exist for six cells
    n_drawn = int(np.sum(np.isfinite(g.values)))
    assert n_drawn == 5 and g.n_items == 6


def test_build_grid_rejects_empty_input():
    with pytest.raises(ValueError):
        build_grid([], rows=5)


# ---------------------------------------------------------------- palette
def test_pathway_colours_are_stable_under_row_order():
    """Two exports of the same data in different orders must produce the
    same colour mapping, or the figures cannot be compared."""
    a = pathway_colors(["Lipid", "Amino acid", "Blank"])
    b = pathway_colors(["Blank", "Lipid", "Amino acid", "Lipid"])
    assert a == b


def test_nine_pathways_get_nine_distinct_colours():
    names = ["Amino acid", "Blank", "Carbohydrate", "Cofactors and vitamins",
             "Energy", "Lipid", "Nucleotide", "Peptide", "Xenobiotics"]
    colors = pathway_colors(names)
    assert len(set(colors.values())) == 9


def test_value_limits_percentage_vs_derived():
    vals = [5.0, 20.0, 35.0]
    assert value_limits(vals, percentage=True) == (0.0, 100.0)
    lo, hi = value_limits(vals, percentage=False)
    assert (lo, hi) == (5.0, 35.0)


def test_value_limits_handles_a_constant_column():
    lo, hi = value_limits([7.0, 7.0, 7.0], percentage=False)
    assert lo < hi      # must not produce a zero-width colour scale


# ---------------------------------------------------------------- summary
def test_summary_marginals_agree_with_the_dataset():
    df = pd.DataFrame({
        "Biochemical": [f"c{i}" for i in range(6)],
        "SuperPathway": ["Lipid", "Lipid", "Energy", "Energy", "Energy", ""],
        "% Presence": [100, 50, 100, 100, 10, 100],
    })
    ds = prepare(df, ColumnMap("Biochemical", "SuperPathway", "% Presence"), 0)
    s = summarise(ds)
    assert s["Count"].sum() == 6
    assert s["FullyPresent"].sum() == 4
    energy = s[s["SuperPathway"] == "Energy"].iloc[0]
    assert energy["Count"] == 3 and energy["FullyPresent"] == 2


# ---------------------------------------------------------------- end to end
@pytest.mark.skipif(not (ROOT / "examples" / "synthetic_metabolomics.xlsx").exists(),
                    reason="run examples/make_dataset.py first")
def test_example_dataset_reproduces_the_reported_statistics():
    """The synthetic dataset exists to mirror the study's marginals; if it
    drifts, the figures in the README stop illustrating the reported work."""
    ds = prepare(
        read_sheet(ROOT / "examples" / "synthetic_metabolomics.xlsx",
                   header_row_index=5),
        ColumnMap("Biochemical", "SuperPathway", "% Presence"),
        header_row_index=5)

    assert ds.n == 393
    assert len(ds.fully_present()) == 112
    assert round(100.0 * 112 / 393, 1) == 28.5
    assert ds.frame["SuperPathway"].nunique() == 9

    s = summarise(ds).set_index("SuperPathway")
    assert s.loc["Blank", "Count"] == 57
    assert s.loc["Blank", "FullyPresent"] == 25
    assert s.loc["Carbohydrate", "FullyPresent"] == 18
    assert s.loc["Amino acid", "FullyPresent"] == 16

    # TCA intermediates are recorded as absent in every strain
    for name in ("citric acid", "malic acid", "succinic acid"):
        row = ds.frame[ds.frame["Biochemical"] == name]
        assert len(row) == 1, name
        assert row.iloc[0]["Value"] == 0.0, name


@pytest.mark.skipif(not (ROOT / "examples" / "synthetic_metabolomics.xlsx").exists(),
                    reason="run examples/make_dataset.py first")
def test_render_annotates_every_data_cell_and_no_padding():
    ds = prepare(
        read_sheet(ROOT / "examples" / "synthetic_metabolomics.xlsx",
                   header_row_index=5),
        ColumnMap("Biochemical", "SuperPathway", "% Presence"),
        header_row_index=5)
    fig, grid, colors = render(ds, RenderConfig(rows=30, figsize=(20, 4)))
    # one text per data cell, plus the legend entries and the note
    heat_ax = fig.axes[0]
    assert len(heat_ax.texts) == grid.n_items == 393
    assert grid.n_padded == 27
    # a spot check that the label in the figure is the right one
    pos = grid.position_at(0, 0)
    assert ds.frame.iloc[pos]["Label"] in heat_ax.texts[0].get_text()
