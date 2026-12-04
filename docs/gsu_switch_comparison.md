# Bounded one-switch comparison for WT GSU signal

This increment completes the proposed additional comparison without introducing
another biological mechanism into the spatial simulator. It compares a constant
effective death hazard with a hazard that changes exactly once. All results are
exploratory nonspatial reporter fits to the previously audited Figure 4C source.

## Fixed comparison

The same two donor-level mean trajectories are used as in the preceding treated
analysis. UTD control-growth parameters are fitted on 0–48 h and held fixed. Two
growth laws remain separate sensitivity alternatives: constant and initial
adaptation. All treated-model fitting uses 0–48 h only. The later 50–98 h interval
is evaluated without refitting; these data were previously inspected, so this is
not independent validation.

The only additional model freedom is:

`k(t)=k_before` before switch time s, and `k(t)=k_after` afterwards.

The second rate remains fixed throughout extrapolation. Switch candidates are
8,16,24,32,40 h, all strictly inside training. The earliest candidate allows four
positive-time observations before/at the change. Both rate grids use 0–.3 h^-1
at .0025 spacing, including the constant model on the diagonal k_before=k_after.
These ranges are assumed computational choices, not biological bounds.

The reporter model remains `dL/dt=[g_control(t)-k(t)]L`,
`dD/dt=k(t)L-delta*D`, `F=L+eta*D`, L0=1,D0=0. The same persistence grid is searched
for both candidates: delta=0,.01,.03,.1,.3,1 h^-1 and eta=0,.5,1. A common delta
and eta apply throughout any one trajectory; their selected values can differ
between the two fitted models. No growth parameters are refitted on treated data.

## Implementation and checks

`python/archive/gastric/gsu_switch_comparison.py` combines linear two-compartment propagators at
the switch, keeping the absolute assay clock for adapting growth. The shared
`simulate` helper gained an optional `start_h=0` argument; its default behavior
is unchanged. Substeps do not straddle the change point. Training log-SSE chooses
parameters; later errors are not used for selection. Grid minima are exported
for each switch/persistence scenario, without presenting them as confidence sets.

Six new Python tests cover the equal-rate nested limit under both growth laws,
analytic integrated piecewise survival, conservation of retained unit-brightness
reporter, known-switch recovery without later-data leakage, absolute-time growth
after a switch, and rejection of invalid/out-of-training change points.
Full suite: **62 Python tests and 130 GoogleTest passed**. No C++ code changed.

Selected switching fits were recomputed at .25 versus .125 h substeps. Maximum
absolute log-signal changes are <1.4e-6 for adapting growth and roundoff for constant
growth, passing the declared .001 screen. This checks time integration at selected
parameters, not switch/rate/persistence grid convergence or statistical uncertainty.

## Results

Evaluation log-RMSE across 50–98 h:

| Donor | Control growth | Constant k | One switch |
|---|---|---:|---:|
| ND4 | Constant | .422 | .236 |
| ND4 | Adaptation | .297 | .096 |
| ND5 | Constant | .350 | .202 |
| ND5 | Adaptation | .415 | .198 |

The later error falls in all four comparisons, by approximately 42–68%. The two
control alternatives reuse the same donor data and are not four independent
biological replicates. Training improvement is expected from extra parameters;
the consistent direction in later error is the useful descriptive observation.

Three best switch times are 8 h, at the earliest search boundary; the fourth is
16 h. Three fits select k_before=0, a rate boundary. These are conditional grid
solutions, not evidence for exact activation times or absence of early killing.
Reporter-persistence selections also change between candidate fits. Better curves
cannot uniquely identify activation, exhaustion, target heterogeneity or reporter
decay as their biological cause. The prediction still tends to fall below late
observed fluorescence, so the experiment is not fully reproduced.

No adequacy threshold, observation-noise model or independent validation cohort
was specified. No contact killing rate, spatial motility, physical dead-cell
clearance or patient response is calibrated. Keep the model as a descriptive
candidate; do not transfer its effective per-hour rates into the spatial engine.

## Artifacts and next decision

```sh
python3 python/archive/gastric/gsu_switch_comparison.py data/cldn18_gsu_birocchi_2025/observations.csv results/new_switch_comparison
```

The run exports summary/boundary flags, conditional minima, predictions, input and
source hashes, NumPy version, a verified figure and a report. Current artifacts:
ignored `results/gsu_switch_comparison_20261028/` and the versioned
[result report](gsu_switch_comparison_results.md). Original observations are unchanged.

This closes the promised constant-versus-one-switch mechanism search. If pursuing
these parameters further, first check the boundary/grid sensitivity and control-law
discrepancy, then seek independent observations that distinguish reporter retention
from tumor death/contact events. Do not add more mechanisms merely to remove every
residual. The central spatial-clearance question remains a separate, currently
synthetic, model study.
