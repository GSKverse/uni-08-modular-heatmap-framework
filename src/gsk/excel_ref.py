"""
Excel A1-style cell references.

This is the feature that distinguishes GSK from a generic heatmap tool: every
cell in the figure is annotated with the address of the spreadsheet cell it
came from, so a reviewer looking at an anomalous value can go straight back to
the source row rather than counting down a column.

That only works if the arithmetic is right, so the functions here are
cross-checked against openpyxl's own coordinate utilities in
``tests/test_excel_ref.py`` over the full column range used by real
spreadsheets, rather than spot-checked by eye.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations


def column_letter(col_index: int) -> str:
    """Convert a 0-based column index to an Excel column letter.

    Excel columns are *bijective base-26*: A..Z, then AA..AZ, BA.. and so on.
    There is no zero digit, which is why the loop subtracts one before each
    further division -- ordinary base-26 would produce an "A0" style gap at
    every multiple of 26 and silently mislabel column 26 as "AA" when it is
    in fact "AA" only because of that correction.

    >>> column_letter(0), column_letter(25), column_letter(26), column_letter(701)
    ('A', 'Z', 'AA', 'ZZ')
    """
    if col_index < 0:
        raise ValueError(f"column index must be >= 0, got {col_index}")
    letters = ""
    while col_index >= 0:
        letters = chr(col_index % 26 + ord("A")) + letters
        col_index = col_index // 26 - 1
    return letters


def cell_address(row_index: int, col_index: int) -> str:
    """A1-style address from 0-based row and column indices."""
    if row_index < 0:
        raise ValueError(f"row index must be >= 0, got {row_index}")
    return f"{column_letter(col_index)}{row_index + 1}"


def data_row_to_excel_row(data_position: int, header_row_index: int) -> int:
    """Excel row number (1-based) of a data row.

    ``data_position`` is the 0-based position of the row within the DataFrame,
    and ``header_row_index`` is the 0-based index of the header row in the
    original sheet.

    The layout is::

        Excel row 1               ... sheet content above the header
        Excel row header+1        ... the header itself
        Excel row header+2        ... first data row  (data_position 0)

    so the answer is ``header_row_index + data_position + 2``. Off-by-one here
    is invisible in the figure -- every label is simply shifted by one row, and
    the heatmap still looks perfectly correct -- which is exactly why it is
    worth a test rather than an inspection.
    """
    if data_position < 0:
        raise ValueError("data position must be >= 0")
    if header_row_index < 0:
        raise ValueError("header row index must be >= 0")
    return header_row_index + data_position + 2


def label_for(data_position: int, header_row_index: int, col_index: int) -> str:
    """Full A1 label for a data row in a given column."""
    excel_row = data_row_to_excel_row(data_position, header_row_index)
    return f"{column_letter(col_index)}{excel_row}"
