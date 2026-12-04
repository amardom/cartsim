# Conditional treated WT GSU reporter analysis

## What was implemented

`python/archive/gastric/gsu_treated_profiles.py` adds an exploratory nonspatial reporter fit for
WT GSU exposed to hu8e5-CD28z. It keeps control parameters fixed, and profiles
assumptions about dead-reporter persistence. No spatial engine parameters are
changed; this is an observation-model diagnostic, not a calibrated therapy model.

Source: [Birocchi et al. 2025, Figure 4C](https://doi.org/10.1038/s41467-025-61858-z),
using the previously audited curated observations. Each donor has three source
replicate columns per treatment. Signals are averaged within donor and treatment,
then baseline-normalized. Replicate column numbers across treatments do not imply
paired wells. There are two donor trajectories, not six independent donors.

For each donor, constant and adapting control laws are fitted to the **UTD mean**
over 0–48 h. Their growth parameters are fixed when fitting the treated mean over
the same window. The previous comparison fitted individual wells; aggregation
here is explicitly different and does not reuse a treated/control well pairing.
The later 50–98 h observations are evaluated without refitting. Since full curves
were previously inspected, this temporal check remains exploratory.

## Model, parameter profiles and units

`dL/dt = [g_control(t)-k]L`

`dD/dt = kL-delta*D`

`F = L+eta*D`, with `L(0)=1,D(0)=0`.

Time is in hours. The control is constant or
`g_control(t)=g*(1-exp(-t/tau))`. k and delta have units h^-1. k is constant in
this comparison; it is an effective nonspatial death hazard, not the spatial
hazard per minute of actual contact. CAR counts, encounters, E:T response,
activation delays and CAR proliferation are absent. D is retained reporter,
not cell-debris volume. Background and reporter maturation are also absent.

Sensitivity grid, fixed before this analysis run:

- k = 0–.3 h^-1 with .0025 spacing.
- delta = 0,.01,.03,.1,.3,1 h^-1; zero means no reporter fading in this model.
- eta = 0,.5,1 (assumed relative dead-reporter brightness).

These ranges are exploratory assumptions, not measured physiological bounds.
For every delta/eta scenario, k minimizes training log-SSE. The global grid
minimum is reported separately. The range of scenario-specific optima includes
poor fits: it is **not** a set of equally plausible rates or a confidence interval.
A further 5%-relative-training-SSE neighborhood is a descriptive finite-grid
diagnostic only; it is not a likelihood interval or proof of identifiability.
Sparse grid structure can create artificial local minima in profiled losses.

When eta=0, predicted F does not depend on delta at all. More generally, UTD
controls cannot determine eta/delta under the proposed initialization. This
does not prove every treated-model parameter is structurally unidentifiable;
conditional minima may be narrow within a chosen grid. Noise assumptions,
control uncertainty, grid resolution and model discrepancy are not propagated.

## Numerical method and checks

Live growth is integrated exactly over each interval using the analytic integral
of g_control(t). For reporter D, the interval's mean growth rate is frozen and
the two-compartment update is solved analytically. This is exact for constant
growth, approximate for adapting growth. All grid predictions are computed at
.25 and .125 h substeps; the maximum absolute difference in log signal must be
less than .001 as a declared numerical screen. All four donor/control-law screens
passed: constant cases differ at roundoff, adapting cases by about 1.1e-5.
This is a refinement screen, not a proof of convergence in all possible regimes.

Six new Python tests cover constant-rate analytic solutions including coincident
exponents, exact adapting live growth, reporter conservation under death,
unobservable decay at zero dead brightness, known-k recovery with no temporal
evaluation leakage, refinement behavior, and invalid inputs/cohorts.
Full suite: **56 Python tests and 130 GoogleTest passed**. No C++ code changed in
this increment; the standalone C++ assay primitive remains constant-rate.

## Results and limits

See [the generated result report](gsu_treated_profiles_results.md) for exact values.
The best finite-grid effective k values were .0600/.0575 h^-1 for ND4 under
constant/adapting controls, and .0375/.0450 h^-1 for ND5. These are conditional
fit outputs, not experimentally measured killing rates. All best solutions use
eta=1, at the upper edge of the assumed brightness range. They do not establish
that dead GSU cells retain full brightness or identify a biological decay rate.

Training log-RMSE is approximately .05–.10, whereas later evaluation log-RMSE is
.30–.42. The plotted fits miss part of the early peak and predict more signal
decline at late times than observed. Adaptation improves the later prediction
for ND4 but worsens it for ND5. Thus the better WT control extrapolation from the
previous comparison does not guarantee a better treated-response model.

There is no declared biological adequacy threshold; these are descriptive model
checks. The constant effective-k model has visible extrapolation discrepancy.
Neither its estimated k nor its reporter decay is transferred to the spatial
simulator, and no physical clearance law is fitted from this assay.

## Reproduction and next decision

```sh
python3 python/archive/gastric/gsu_treated_profiles.py data/cldn18_gsu_birocchi_2025/observations.csv results/new_treated_profiles
```

The output records fixed controls, full grid losses, conditional/global summaries,
boundary flags, predictions, a verified figure, data/code hashes and NumPy version.
Artifacts from this increment are in ignored `results/gsu_treated_profiles_20261028/`.
The original observations remain unchanged.

Next examine which minimal assumption could account for the changing treated-signal
slope, while keeping the control discrepancy explicit. Time-varying activity,
target heterogeneity and signal background/persistence are alternative explanations;
this assay alone does not select their biological cause. Any next comparison
should change one assumption at a time and evaluate the later trajectory. Do not
convert a better reporter fit into evidence that spatial clearance is calibrated.
