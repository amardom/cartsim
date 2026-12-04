# First GSU assay observation model and control audit

## Scope

This increment adds a separate nonspatial observation primitive in
`include/cartffront/assay.hpp` / `src/assay.cpp`, and audits control fluorescence
with `python/archive/gastric/gsu_control_growth.py`. It does not add growth to the spatial engine,
fit CAR-T cytotoxicity, or claim reproduction of the complete GSU experiment.

The [primary study](https://doi.org/10.1038/s41467-025-61858-z) measures tumor GFP
during co-culture, rather than directly reporting our simulator's alive/dead
counts. Figure 4C uses E:T=3:1; the spatial demo uses 24 CAR-T and 389 tumor cells
and is not that assay geometry or ratio. Its minutes-scale example must not be
compared directly to the hours-scale source trajectories.

## Equations, units and assumptions

`dL/dt = (g-k)L`

`dD/dt = kL-delta*D`

`F(t) = L(t)+eta*D(t)`

- Time t is in **hours**, g, k and delta are in h^-1. Conversion to min^-1 is
  division by 60, not multiplication. No rates have been transferred to the
  spatial engine.
- L is normalized live-cell reporter equivalent. With constant fluorescence per
  live cell, it can stand for normalized live count; that assumption is untested.
- D is retained dead-reporter equivalent, not the physical volume of dead cells.
- g is an effective nonnegative live-growth rate in this primitive, k a nonspatial
  effective death hazard, delta reporter-signal loss. k is not our per-contact
  attack rate: encounters and CAR-T dynamics are absent from this primitive.
- eta in [0,1] is an illustrative effective relative dead brightness. This bound,
  constant brightness, no background, no reporter maturation, linear readout,
  constant rates and initial D=0 are assumptions, not measurements. Transient
  brightening or background-death reporter contributions are not modeled.
- The normalized reference is L(0)=1,D(0)=0; source GFP baseline is 100. Absolute
  initial live-cell counts cannot be recovered from this normalization.

Exact evolution accepts general nonnegative initial L,D, making constant-rate
time partitions consistent. Near coincident exponents it uses a stable exprel
form to avoid cancellation. Invalid states/rates are rejected and nonfinite
output raises an error.

## What is and is not identifiable here

With UTD modeled as k=0 and D(0)=0, `F=exp(g*t)`: eta and delta disappear from the
prediction. Those controls cannot estimate death-reporter persistence. This is
a mathematical property of this proposed model, not proof that the assay has no
background death.

If g=delta=0 and eta=1, F remains 1 even while living cells die and L decreases:
observed fluorescence need not immediately report killing. If eta=0, F ignores
D entirely. Retained reporter and retained excluded volume are distinct quantities;
do not equate delta to our hold/shrink law or choose it from those illustrative
minute-scale settings.

Treated GFP curves may constrain combinations of g,k,delta,eta under additional
assumptions. This increment does not claim structural nonidentifiability of every
such combination, and does not fit or select a reporter-decay value. A parameter
profile/sensitivity analysis is required before interpreting a treated-arm fit.

## Control-only analysis

The audit uses all 18 UTD source series: three genotypes x two donors x three
replicate columns. Each well is fitted separately, with baseline anchored to its
first value. Nonnegative unweighted least squares is applied to log(signal/baseline).
This loss function is a modeling choice; log errors are not claimed to follow a
validated noise law.

An early fit uses 0–24h and predicts 26–98h without refitting. A second 0–98h fit
is descriptive. The temporal holdout consists of the same wells, not independent
donors or independent biological validation. Replicates are never counted as six
donors; no confidence intervals or calibrated cell-doubling times are reported.

For WT GSU, mean well-level early rates were .01846/.01912 h^-1 for ND4/ND5, while
all-time fits gave .02441/.02458 h^-1. The early endpoint predictions are .636/.666
times observed signal: approximately 36%/33% low. Thus early constant effective
signal growth does not extrapolate adequately for this benchmark without further
justification. This does not identify whether the cause is cell-growth dynamics,
reporter dynamics, background, or assay normalization. No pass/fail threshold was
predeclared, so these are descriptive diagnostics, not a formal rejection test.
One knockout series happens to match the endpoint closely; its intermediate
residuals must still be inspected.

Full results are in [the control audit](gsu_control_growth_audit.md), and ignored
`results/gsu_control_growth_20261028/` contains per-well fits, original/predicted
signals, a verified plot, and source/code hashes. The original curated data are
unchanged. The existing 98h-versus-methods-duration discrepancy remains explicit.

```sh
python3 python/archive/gastric/gsu_control_growth.py data/cldn18_gsu_birocchi_2025/observations.csv results/new_control_audit
cmake --build build -j 2
ctest --test-dir build --output-on-failure
python3 -m unittest discover -s tests -p 'test_*.py'
```

## Verification and next decision

Seven new GoogleTest cases check zero-time/rate limits, control-growth solutions,
retained-reporter conservation under death, reporter half-life, semigroup behavior
including coincident exponents, agreement with an independent RK4 integration,
and invalid/overflow inputs. Four Python tests check recovery of known growth,
unit conversion, no temporal holdout leakage, detection of growth curvature,
and malformed or missing data. Full result: **130 GoogleTest and 44 Python tests
passed**, with Debug and Release builds completed.

Next compare a small number of explicit control-law alternatives (for example
an initial adaptation in effective signal growth) with held-out-time diagnostics,
without assuming observed curvature uniquely reveals cell proliferation. Only
then define treated-arm parameter profiles and link observations to a suitable
assay representation. Existing synthetic spatial campaigns remain unchanged; old
campaigns intentionally refuse resume after source/engine changes under their
integrity policy.
