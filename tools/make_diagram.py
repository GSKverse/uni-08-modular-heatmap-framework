import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "tools"))
import svg
DOCS = pathlib.Path(__file__).resolve().parent / "docs"
svg.flow(str(DOCS / "architecture.svg"),
    "Generator System Kit — worksheet to annotated heatmap",
    [["Metabolomics\nworksheet (.xlsx)\nheader not on row 1"],
     ["Header row\nselection", "Column mapping\nexact, not substring"],
     ["Clean values\n'%', blanks, N/D\n→ coerce + count"],
     ["Excel A1 labels\nfrom ORIGINAL\nrow positions"],
     ["Grid layout\n30 × ⌈n/30⌉\n+ index array"],
     ["Gradient fill\n= % presence", "Text colour\n= superpathway"],
     ["Annotated PNG\n+ summary table"]],
    accent="#7c3aed",
    subtitle="Every cell is labelled with the worksheet address it came from — (B197) 72.5")
print("wrote", DOCS / "architecture.svg")
