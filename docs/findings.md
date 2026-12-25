# Study findings

These are the biological results of the original graduate project, as recorded
in the project report. They are reproduced here so the software has the context
it was written for; the measurements are **not** reproduced by this repository
(see "Data availability" below).

## Study design

Global metabolomic profiling of four genetically distinct *Ralstonia eutropha*
H16 strains grown on acetate, by combined LC/MS and GC/MS in both positive and
negative ionisation modes:

| Strain | Description |
|---|---|
| H16 | wild type |
| ΔaceB | malate synthase knockout — disrupts the glyoxylate shunt |
| Re2133/pCB113 | engineered PHA-pathway strain |
| H16/pCB113 | wild-type background carrying the same plasmid |

Each metabolite was scored by **percentage presence** — the fraction of
biological replicates in which it was detected — rather than by abundance. That
choice is what makes a presence/absence heatmap the right visualisation: the
question being asked is which routes remain functional under each genotype, not
how much flux passes through them.

## Results as reported

| Quantity | Value |
|---|---|
| Biochemicals profiled | 393 |
| Detected in all four strains | **112 (28.5 %)** |
| Superpathways | 9 |
| Unclassified ("blank") entries | 57, of which 25 fully present |
| Carbohydrates fully present | 18 |
| Amino acids fully present | 16 |

The nine superpathways are amino acids, carbohydrates, lipids, nucleotides,
peptides, cofactors and vitamins, energy, xenobiotics, and the unclassified
group.

### Interpretation

**Core metabolism is robust to the knockouts.** Carbohydrate and amino-acid
compounds dominate the fully-detected set, which is consistent with those
pathways being maintained across all four genotypes.

**TCA intermediates are absent across every strain.** Citric, malic and
succinic acids were not detected in any strain. On acetate this is consistent
with carbon being routed through the glyoxylate shunt, which bypasses the two
decarboxylation steps of the TCA cycle and conserves carbon for biosynthesis
and PHB accumulation rather than oxidising it to CO₂.

**The unclassified group is the largest single block of fully-present
compounds** — 25 of the 112. That is a statement about annotation coverage
rather than about biology: a substantial, reproducibly detected fraction of the
metabolome has no pathway assignment in the reference databases used. It is
also the most interesting group to follow up, because reproducible detection
across four genotypes is not what contamination or noise looks like.

### What these results do not establish

Presence/absence at a detection threshold is a coarse measure. A metabolite
scored as fully present in two strains may still differ several-fold in
concentration between them, and this analysis cannot see that. Non-detection
likewise conflates true absence with concentrations below the instrument's
limit of detection — which for the TCA intermediates is the alternative
explanation to the glyoxylate-shunt account above, and it is not excluded by
these data. No replicate-level statistics, fold-changes or significance tests
were computed.

## Data availability

The measurements came from **Metabolon's MAIT-01-11VW+ global metabolomics
panel (2011)**, which is licensed data and is not redistributed here.

`examples/make_dataset.py` generates a synthetic worksheet that reproduces the
*structure* of that dataset — row count, superpathway composition, the detection
marginals in the table above, and the Metabolon export layout with provenance
rows above the header — so the pipeline can be run and tested by anyone who
clones this repository. Its values are drawn from a distribution chosen to hit
those marginals. **No biological conclusion should be drawn from the example
figure.**

## References

1. Brigham CJ, Sinskey AJ. Polyhydroxyalkanoate production enzymes: a survey and
   biological perspective. *J Siberian Fed Univ Biol.* 2012;5(3):220–242.
2. Brigham CJ, et al. β-oxidation in *Ralstonia eutropha* H16 by gene expression
   analysis. *J Bacteriol.* 2010;192(20):5454–5464.
3. Budde CF, et al. Role of acetoacetyl-CoA reductases in PHB biosynthesis.
   *J Bacteriol.* 2010;192(20):5319–5330.
4. Wang Z-X, et al. Glyoxylate bypass in *R. eutropha*: enzymatic and genetic
   studies. *FEMS Microbiol Lett.* 2003;228(1):63–71.
5. Yu J, Si Y. Carbon flux modeling for SCFA-fed PHB production in *R. eutropha*.
   *Biotechnol Prog.* 2008;24(4):1015–1024.
6. Brigham CJ, Reimer EN, Sinskey AJ. The stringent response modulates PHB
   accumulation. *Appl Environ Microbiol.* 2012;78(23):8033–8044.
7. Eisen MB, Spellman PT, Brown PO, Botstein D. Cluster analysis and display of
   genome-wide expression patterns. *Proc Natl Acad Sci USA.*
   1998;95(25):14863–14868.
8. MAIT-01-11VW+ Final Report. Global metabolomics of engineered *R. eutropha*
   strains. Metabolon Inc., 2011.
