# First tumor-specific benchmark: gastric GSU / anti-CLDN18.2

## Decision and scope

Keep the research question: when does delayed restoration of traversable space
limit the benefit of faster CAR-T killing in CLDN18.2-positive gastric microtumors?
Use gastric GSU with hu8e5-CD28z as the first **recognition specificity benchmark**.
This is not a calibration of clearance or a validated 3D microtumor model.

Primary source: Birocchi et al., *Nature Communications* 16, 9650 (2025),
[article and methods](https://doi.org/10.1038/s41467-025-61858-z), Figure 4C.
The CAR is this paper's hu8e5-CD28z construct; it must not be identified as the
clinical CT041/satri-cel product. LINK AND-gate data are excluded from this subset.

Figure 4C compares GSU WT, mesothelin knockout (MesoKO), and CLDN18.2 knockout,
at effector:target = 3:1, with untransduced T cells (UTD) and CAR-T. The source
workbook identifies two donors (ND4, ND5), three replicate columns each, and
50 measurements per condition. Replicate columns are not six independent donors;
matching replicate numbers across treatments does not establish well pairing.

## Reproducible data ingestion

- Original XLSX: `data/raw/Birocchi_2025_source_data.xlsx` (ignored by Git).
- Download URL and SHA256 are pinned in `python/archive/gastric/cldn18_benchmark.py` and the
  generated `data/cldn18_gsu_birocchi_2025/manifest.json`.
- `observations.csv`: 1,800 measurements, original values, donor/condition labels,
  source sheet and cell, and explicit clock references.
- `reporter_ratios.csv`: 300 donor/genotype/time contrasts. No clipping, imputation,
  smoothing, inferred absolute antigen densities, or mechanistic fit.

```sh
python3 python/archive/gastric/cldn18_benchmark.py data/raw/Birocchi_2025_source_data.xlsx data/new_gsu_audit
python3 python/archive/gastric/plot_cldn18_benchmark.py data/new_gsu_audit/reporter_ratios.csv results/cldn18_gsu_benchmark.png
python3 -m unittest discover -s tests -p 'test_*.py'
```

Extraction requires only Python's standard library. Plotting requires matplotlib.
The importer refuses a changed workbook hash, changed headers/donors, missing or
invalid selected signals, and inconsistent clock columns. Output must be a new
directory. No original workbook cells are modified.

### Source audit findings

Figure 4C clock columns B18:B67 and V18:V67 agree: 0,2,...,98 **hours**. The WT
block has no local clock, so the processed data explicitly borrow B and retain
V as a cross-check. The endpoint exceeds the generic methods' 72–96 h description;
we preserve the source's 98 h, flag the discrepancy, and do not silently truncate.
All selected signals start at 100 and can exceed 100 later. They represent
normalized GFP, not percent killing. Figure 1 has a different unresolved clock
label discrepancy and is deliberately excluded from this benchmark.

## Descriptive comparison (not a killing estimate)

For each donor and genotype, let F be the mean of three source replicates:

`R(t) = [F_CAR(t)/F_CAR(0)] / [F_UTD(t)/F_UTD(0)]`.

At the source endpoint, 98 h:

| GSU genotype | ND4 relative GFP | ND5 relative GFP |
|---|---:|---:|
| WT | 0.05295 | 0.04370 |
| MesoKO | 0.05000 | 0.04809 |
| CLDN18.2KO | 1.06974 | 1.01813 |

These contrasts support antigen-dependent reporter suppression for this construct
and assay. Do not call `1-R` a killed-cell fraction: proliferation, reporter
persistence, contact history and assay geometry are not individually measured.
Values above one are retained. With only two donors, do not bootstrap wells or
time points to claim a population-level confidence interval.

## Minimal recognition rule and acceptance criteria

1. Add a dimensionless target-recognition competence `q` in [0,1] to each tumor
   cell. Candidate effective contact hazard: `lambda_i = lambda_contact * q_i`.
   `lambda_contact` is in min^-1 during contact; default values remain synthetic.
2. Use q=0 as an idealized CLDN18.2-null control and q=1 as a reference-positive
   condition, explicitly a model normalization. Do not interpret q as molecule
   count, measured accessible-antigen fraction or a calibrated Hill curve.
3. Recognition must affect attack, not geometric exclusion: an antigen-null live
   tumor cell remains an obstacle. q=1 must preserve the existing attack behavior;
   q=0 must never generate a CAR-mediated death even during prolonged contact.
   Include bounds validation, mixed-target selection and timestep/seed regression
   coverage in GoogleTest before changing campaign results.
4. Permit residual non-CAR effects only through a separately justified mechanism.
   The observed knockout ratios do not prove biological killing is exactly zero;
   do not tune q from GFP ratios or subtract arbitrary background death.

These rules are now implemented and verified in the subsequent [recognition increment](recognition_model.md).
Binary specificity precedes an antigen-density model because these observations
do not identify a density-response curve or independent accessibility coefficient.

## What is still required before fitting or claiming validation

- An assay observation model: growth in controls, GFP dynamics, and how the
  simulated cell states map to the actual reporter. Dead tumor volume is not GFP.
- An explicit assay geometry and horizon. The current 30-minute spherical demo
  cannot be fitted directly to a 98-hour co-culture without additional biology.
- Independent measurements or constraints for contact durations, migration,
  contact-to-death timing, and post-death physical clearance. None is identified
  by this workbook; the present 2+4 min clearance remains illustrative.
- Graded antigen measurements with controlled context before fitting recognition
  density parameters. Different gastric lines are not a clean density titration.
- A predeclared independent validation dataset, preferably 3D gastric imaging
  with dead-cell persistence and penetration. This source is a development
  benchmark, not a held-out validation set after it informs model design.

The source study also reports on-target recognition outside tumors. Our selected
tumor assay does not establish clinical safety or a therapeutic window. Adding
HPC samples cannot resolve these missing biological observations.
