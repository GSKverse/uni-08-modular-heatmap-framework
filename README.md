# Generator System Kit (GSK)

**Pathway-annotated metabolomics heatmaps where every cell carries the spreadsheet address it came from.**

[![Tests](https://github.com/GSKverse/uni-08-modular-heatmap-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/GSKverse/uni-08-modular-heatmap-framework/actions/workflows/ci.yml)
![Academic](https://img.shields.io/badge/Academic-project-4338ca)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB)
![Domain](https://img.shields.io/badge/domain-metabolomics-11557c)
![Tests](https://img.shields.io/badge/tests-20%20passing-0A9EDC)
![License](https://img.shields.io/badge/license-MIT-green)

> **Original project: UMass Dartmouth, graduate project.** GSK was written to
> visualise global metabolomic profiling of four engineered *Ralstonia eutropha*
> H16 strains. This repository keeps the original workflow and rebuilds the
> engine underneath it as a tested library — including fixes for three defects
> in the original that produced plausible-looking but wrong figures.

![Architecture](docs/architecture.svg)

---

## The problem it solves

A metabolomics export is a few hundred rows of biochemical names, pathway
labels and detection percentages, under several rows of provenance headers.
Plotting it is easy. **Trusting the plot is not.**

When a reviewer points at an anomalous cell and asks "which compound is that?",
a normal heatmap gives you a row index and a colour. GSK annotates every cell
with its source address:

```
(B197) 72.5
```

so the answer is "row 197 of the worksheet" — no counting, no re-deriving the
sort order, no chance of answering about the wrong compound. That traceability
is the whole point of the tool, and it is why the Excel-address arithmetic gets
the most careful test in the repository.

---

## The original figure

![Original study heatmap](docs/fig1_original_report.png)

*393 biochemicals from four strains, laid out as a 30 × 14 grid. Cell fill
encodes percentage presence (red → blue → green); text colour encodes one of
nine superpathways; each annotation carries the worksheet address.*

Results from the study are summarised in [`docs/findings.md`](docs/findings.md):
**112 of 393 compounds (28.5 %) were detected in all four strains**, TCA
intermediates were absent across every strain, and the single largest block of
fully-present compounds — 25 of the 112 — had no pathway assignment at all.

---

## Three defects found while rebuilding it

This is the part worth reading. All three produce figures that look correct.

### 1. Annotations were paired with data by drawing order

The original labelled cells by walking matplotlib's text objects:

```python
for idx, text in enumerate(ax.texts):
    label = df_selected.iloc[idx]['Label']      # assumes text i ↔ row i
```

Matplotlib draws **no text object for a NaN cell**. That assumption therefore
holds only while every missing value sits in the trailing padding. Put one NaN
in the middle of the data and every label after it attaches to the wrong
metabolite — and the figure still looks entirely normal. A reviewer tracing
`B197` would be sent to the wrong row, which is a worse failure than a missing
label, because it is silent and it is confidently wrong.

The grid now carries an explicit index array (`index[r, c]` → dataframe
position, or `-1` for padding) and annotations are looked up through it.
`test_interior_nan_does_not_misalign_labels` pins the behaviour.

### 2. The colour scale was hard-coded to 0–100

```python
sns.heatmap(..., vmin=0, vmax=100)
```

Correct for a percentage, wrong for everything else — and the documented
feature list says the tool accepts "% presence **or abundance**". Feed it raw
abundances and every cell saturates at the top of the scale, producing a
uniformly coloured figure that reads as a finding. `value_limits(...,
percentage=False)` now derives the limits from the data, and the CLI exposes it
as `--absolute`.

### 3. Pathway colours depended on row order

Colours were assigned in the order pathways happened to appear, so two exports
of the same data sorted differently produced figures whose legends did not
agree. The mapping is now a function of the sorted label set, so the same
pathway is the same colour in every figure.

Two smaller ones: a single unparseable cell (`N/D`, `<LOD`) aborted the whole
run, and the Tkinter summary window was opened on a background thread, so in CI
or over SSH it raised, the exception was swallowed because it was not the main
thread, and the run reported success having produced no summary.

---

## Verification

```text
$ python -m pytest -q
....................                                          [100%]
20 passed in 0.79s
```

Two of the twenty carry most of the weight:

| Test | What it proves |
|---|---|
| `test_cell_address_round_trips_through_a_real_workbook` | Writes a spreadsheet, computes a label, reads the cell back **through openpyxl's own addressing**. An off-by-one in the row arithmetic shifts every annotation by one row and leaves a figure that looks perfectly correct — it cannot be caught by inspection. |
| `test_column_letters_match_openpyxl` | Bijective base-26 checked against an independent implementation for 3000 columns. The usual bug appears only at the Z/AA and ZZ/AAA boundaries, which hand-picked examples never reach. |

The rest cover value coercion, label survival across dropped rows, grid padding,
colour stability, and an end-to-end check that the example dataset still
reproduces the study's marginals (393 / 112 / 28.5 % / 9 superpathways).

![Example output](docs/example_heatmap.png)

*Generated by `examples/run_pipeline.py` from the synthetic dataset — same
geometry, same annotation scheme, values not measured.*

---

## Run it

```bash
pip install -r requirements.txt

python examples/make_dataset.py      # synthetic worksheet, study structure
python examples/run_pipeline.py      # → docs/example_heatmap.png + summary
python -m pytest -q                  # 20 tests
```

On your own data, interactively — the original workflow:

```bash
PYTHONPATH=src python -m gsk.cli yourdata.xlsx
```

or non-interactively:

```bash
PYTHONPATH=src python -m gsk.cli yourdata.xlsx \
    --header-row 6 \
    --biochemical Biochemical --superpathway SuperPathway --value "% Presence" \
    --rows 30 --out heatmap.png --no-window
```

As a library:

```python
from gsk import ColumnMap, prepare, read_sheet, render, summarise, to_text

df = read_sheet("data.xlsx", header_row_index=5)       # header on Excel row 6
ds = prepare(df, ColumnMap("Biochemical", "SuperPathway", "% Presence"), 5)

print(to_text(summarise(ds), ds.n))
fig, grid, colors = render(ds)
fig.savefig("heatmap.png", dpi=150, bbox_inches="tight")
```

---

## Data availability

The measurements came from **Metabolon's MAIT-01-11VW+ global metabolomics
panel (2011)**, which is licensed and is not redistributed here.
`examples/make_dataset.py` generates a worksheet matching the study's
*structure* and marginals so everything is runnable; its values are drawn from
a distribution, not measured, and **no biological conclusion should be drawn
from the example figure**.

## What this does not do

- **No statistics.** Presence/absence at a threshold, with no fold-changes,
  replicate-level tests or significance. A compound "fully present" in two
  strains may still differ several-fold in concentration between them.
- **Non-detection is not absence.** It conflates true absence with
  concentrations below the limit of detection — which is the alternative
  reading of the missing TCA intermediates, and these data do not exclude it.
- **No clustering or dendrograms.** The grid order is the worksheet order by
  design, because that is what makes the Excel addresses readable in sequence.
- **No interactive output.** PNG only; a Plotly renderer would suit hover-based
  exploration better.
- Grid rows default to 30 to reproduce the original figure; for a few thousand
  metabolites that aspect ratio stops being legible.

## Layout

```text
src/gsk/
    excel_ref.py    A1 addressing — the traceability feature
    ingest.py       header selection, column mapping, coercion, labelling
    layout.py       grid + index array (fixes the annotation misalignment)
    palette.py      superpathway colours, gradient, scale limits
    render.py       annotated heatmap
    summary.py      pathway summary — data first, Tk optional
    cli.py          the original interactive workflow
examples/
    make_dataset.py   synthetic worksheet with the study's structure
    run_pipeline.py   end to end
tests/test_gsk.py     20 tests
docs/
    findings.md                 the study results, and their limits
    fig1_original_report.png    figure from the project report
    example_heatmap.png         generated by the code here
```

---

**UNI-08 · Academic Project** — ⬅️ [Digital Buck Converter for an Implantable Device](https://github.com/GSKverse/uni-07-digital-buck-converter-implant) · 🏠 [All projects](https://github.com/GSKverse) · [Phytochemical Drug-Potential Prediction](https://github.com/GSKverse/uni-09-phytochemical-drug-prediction) ➡️

<sub>© 2026 Gudipudi Sravan Kumar · MIT License</sub>
