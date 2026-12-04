# Constant versus adapting control-signal growth

## Completed comparison

Both models were fitted separately to each of the 18 UTD source series using
0–48 h, then evaluated on every subsequent measurement (25 times from 50–98 h).
The same training window and baseline normalization are used for both models.
These curves were already inspected in preceding work: this is an exploratory
temporal extrapolation check, not a newly held-out biological validation dataset.

The candidates are:

- Constant: `log(F/F0) = g*t`, g >= 0 (one fitted parameter).
- Adaptation: `log(F/F0) = g*[t-tau*(1-exp(-t/tau))]`, g >= 0, tau >= 0
  (two fitted parameters; tau=0 is the constant-growth limit).

Time and tau are in hours, g in h^-1. The effective log-signal growth rate of the
second model is `g*(1-exp(-t/tau))`. This describes a smooth initial adaptation of
the **signal**, not an experimentally established cell-cycle lag or proliferation
mechanism. It is monotonic in rate and does not model a later saturation/slowdown.
No CAR-mediated killing or reporter persistence parameter is fitted here.

For each tau, baseline-anchored nonnegative least squares solves g analytically in
log space. Tau uses a fixed 0–48 h grid at .25 h spacing; minimum training log-SSE
selects the pair, with smaller tau breaking ties. The range/grid were fixed before
this comparison's execution, but after viewing earlier diagnostics. Neither grid
spacing nor profile loss is a statistical confidence interval. Profiles are exported.

## Results and interpretation

Mean well-level evaluation log-RMSE (lower is better):

| Genotype | Donor | Constant | Adaptation | Wells improved |
|---|---|---:|---:|---:|
| WT | ND4 | .1941 | .0984 | 3/3 |
| WT | ND5 | .1817 | .0917 | 3/3 |
| MesoKO | ND4 | .1301 | .1682 | 0/3 |
| MesoKO | ND5 | .1868 | .1616 | 3/3 |
| CLDN18.2KO | ND4 | .1142 | .2169 | 0/3 |
| CLDN18.2KO | ND5 | .1176 | .2417 | 0/3 |

For WT GSU, adaptation reduces this error by approximately half for both donors,
with the direction consistent in all three source replicates per donor. This is
a descriptive comparison, not a significance claim based on six independent
donors. Source replicate dependence is not characterized beyond the workbook.

For the CLDN18.2-null controls, adaptation worsens extrapolation in all replicates.
MesoKO results differ between donors. Thus adaptation is not a universal replacement
for constant growth across the source conditions. No adaptation fit reaches the
48 h upper bound. The plots still show late curvature not captured by an indefinitely
increasing effective growth rate: improvement is partial, not full reproduction.

Training improvement alone is not evidence because the more flexible model nests
the simpler one. No absolute acceptable-error threshold was declared, so the
relative improvement does not establish that either model is adequate. No model
is automatically selected for a treated-arm fit.

## Implementation and reproducibility

```sh
python3 python/archive/gastric/gsu_growth_comparison.py data/cldn18_gsu_birocchi_2025/observations.csv results/new_growth_comparison
python3 -m unittest discover -s tests -p 'test_*.py'
```

`python/archive/gastric/gsu_growth_comparison.py` exports per-well parameters, training/evaluation
errors, predictions, training-loss profiles, cohort summaries, a figure, report,
and input/source hashes. It uses only training observations for fitting; future
values are used only for evaluation. Original source/curated observations are
unchanged. Results are in ignored `results/gsu_growth_comparison_20261028/`;
[the result report](gsu_growth_comparison_results.md) is versioned separately.

Six new Python tests cover known-parameter recovery, no evaluation-to-training
leakage, the nested constant limit, independent numerical quadrature, small-time
stability, training-loss nesting, and malformed inputs/cohorts. Full validation:
**50 Python tests and 130 GoogleTest pass**; Debug build checked. No C++ code or
spatial dynamics changed in this increment. The constant-rate C++ assay primitive
does not yet implement this time-varying adaptation law.

## Next decision

Keep WT GSU as the first treated-response benchmark. Adaptation is a useful
candidate for that control; retain the constant law as a model-sensitivity
alternative, and keep residual control discrepancy explicit. A subsequent
treated-response analysis should hold control estimates fixed or propagate their
uncertainty and compare parameter profiles under both control laws, instead of
letting growth changes absorb the CAR effect. Late curvature and reporter
persistence remain unresolved. Independent validation still requires new data.
