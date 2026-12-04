# Bounded search sensitivity for the one-switch reporter model

This increment tests the dependence of previously selected WT GSU reporter fits
on switch-time and death-rate search grids. It adds no biological mechanism and
does not alter the spatial engine, controls, source data or reporter equations.

## Fixed procedure

The existing four donor/control-law fits are reproduced and checked against their
stored evaluation errors. The input CSV hash and all source hashes in the reference
manifest must agree before the sensitivity analysis proceeds. Control g/tau values
are taken unchanged from that reference. All new parameter selection minimizes
training log-SSE at 0–48 h; 50–98 h remains evaluation only. Because these data
were previously inspected, this is exploratory, not independent validation.

The procedure was fixed before executing this increment:

1. Expand the switch grid from {8,16,24,32,40} h to every observed time from 2
   through 46 h at 2 h spacing, keeping the original global rate grid 0–.3 h^-1
   at .0025 spacing. This contains every old candidate, so training loss cannot
   increase. Early 2 h changes are weakly constrained by only one positive-time
   observation before/at the change; expanding the grid does not create new data.
2. At that stage's selected switch time only, expand rate candidates above .3 up
   to .6 h^-1 at .005 increments while preserving all original rate candidates.
   This is a conditional upper-bound audit, not a joint global search over all
   wider times and wider rates.
3. Around each selected before/after rate, form a +/- .01 h^-1 neighborhood, clipped
   to [0,.6], and halve the local rate spacing to .00125 h^-1. Search the union of
   both neighborhoods over the full expanded switch grid. Centers are retained,
   so the selected training loss cannot increase. This is a local search, not
   global rate-grid convergence. Physical zero and neighborhood-edge flags remain.

The reporter decay grid (0,.01,.03,.1,.3,1 h^-1) and relative dead-brightness grid
(0,.5,1) remain identical in every stage. Changing their selected values is allowed
under the same search in both models; their biological meaning is not identified.
The selected fit at every stage receives the existing .25->.125 h integration
screen. This does not refine persistence choices or quantify statistical error.

## Interpretation rules

More candidates must lower or preserve training loss, but can increase later error.
All later errors are reported. Do not select a preferred search resolution from
the already-inspected evaluation data, or discard a worsened prediction. A narrow
local rate minimum is not a biological confidence interval. A best k_before=0 is
the physical nonnegative-death limit; allowing negative death to remove that
boundary would change the model rather than verify it.

The reference constant-death comparison is retained only to assess whether the
qualitative descriptive improvement survives this audit. No acceptance threshold
for biological adequacy or a rate-parameter confidence region is introduced.
The four combinations reuse two donors; they are not four independent replicates.

## Implementation and verification

```sh
python3 python/archive/gastric/gsu_switch_sensitivity.py data/cldn18_gsu_birocchi_2025/observations.csv results/gsu_switch_comparison_20261028 results/new_switch_sensitivity
```

`python/archive/gastric/gsu_switch_sensitivity.py` writes stage summaries, original/final predictions,
conditional minima, all actual local grids, input/reference/code hashes, NumPy
version, and a verified figure/report. Outputs require a new directory. The
reference and source observations are unchanged.

Four new Python tests check preservation of centers/bounds/half-spacing, inclusion
of old candidates in expanded grids, recovery of an early synthetic change without
evaluation leakage, monotonic training loss under expansion, and invalid inputs.
**66 Python tests and 130 GoogleTest pass**, with the Debug build checked. No C++
code changed in this increment.

## Outcome

The improved prediction relative to a constant death rate survives in all four
donor/control combinations. None of the final selected switch times lies on the
expanded 2–46 h time boundary: ND4 selects 12 h with constant control growth and
14 h with adaptation; ND5 selects 8 h under either control law. This removes the
earlier 8 h search-edge concern without identifying exact biological activation.

The wider conditional rate audit changes none of the selected solutions. Local
rate refinement makes small subsequent changes, but the original coarse switch
search did materially affect an inferred rate: ND4 with constant control changes
from .0375/h after the switch to .08625/h after the full audit. Thus the descriptive
curve improvement is more stable than all individual parameter estimates.

Final later log-RMSE is .0849/.0796 for ND4 under constant/adapting controls, and
.2054/.1980 for ND5. The latter constant-control error slightly **worsens** from
.2018 to .2054 on local refinement, despite better training loss; it is retained
and reported. The model continues to underpredict part of the late observed signal.

Three fits retain an initial zero rate. Their three local-neighborhood edge flags
coincide with this physical lower bound; no additional artificial local edge is
hit. This is still a model constraint, not evidence of truly zero early activity.
The selected integration-refinement screens pass. Sparse persistence assumptions,
two donors and local rather than global refinement remain limits.

Detailed stage results are in [the companion report](gsu_switch_sensitivity_results.md).
Artifacts: ignored `results/gsu_switch_sensitivity_20261028/`. This closes the
bounded grid audit; no further mechanism was added to chase residual signal.

Any residual
dependence on search grids, reporter choices and control-law discrepancy remains
explicit; this analysis cannot calibrate spatial per-contact killing or physical
dead-cell clearance. After this bounded audit, prioritize discriminating data over
further mechanisms or repeated tuning to the same fluorescence curves.
