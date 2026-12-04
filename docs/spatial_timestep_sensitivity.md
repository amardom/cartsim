# Minimal spatial timestep-sensitivity study

## Predeclared question and scope

How much do ensemble target burden and response/regrowth classifications change between dt=0.1, 0.05 and 0.025 minutes in the existing E=200 retained/loss scenarios?

This study checks the existing spatial model under fixed synthetic assumptions. It does not add biology, fit data or benchmark hardware. One script reuses the C++ CLI, independent spatial auditor, event-path reconstruction, response classifier and bootstrap helper. There is no new C++ or configuration framework. The well-mixed coculture engine uses exact event sampling rather than a fixed integration step; its observation-cadence checks remain separate.

## Fixed design, before calculation

- Two existing conditions: `dose_200_retained` and `dose_200_loss`.
- Three timesteps: 0.1, 0.05 and 0.025 min, with the same 720-min horizon.
- Eight new seed labels: 7500-7507, chosen before this calculation; no outcome-based selection.
- 48 independent cases, at most four processes in the local run, with no frame export.
- Existing geometry, initial 200 targets/200 effectors, division log(2)/120 per minute and either zero loss or loss log(2)/120 per minute. All other engine rules and response criteria remain unchanged.
- Exact initial target geometry and effector placement must match across timesteps/conditions for each seed.

Primary metrics are final live-target count and time-mean live-target burden (exact right-continuous committed-event integral divided by 720 min). Mean nadir and all-run outcome counts are secondary descriptions. Response <=50, rebound >=100 continuously for 20 min are the existing computational definitions, not clinical response/relapse criteria. Nonresponders, extinctions and horizon-censored residuals are all retained.

Each of the three refinements (0.1 to 0.05, 0.05 to 0.025 and 0.1 to 0.025) reports coarse-minus-fine metric differences with pointwise 95% Monte Carlo bootstrap intervals (4,000 whole-seed-tuple resamples). It also reports outcome transition counts and changed seed labels. Same seed labels do not mean fully coupled paths: changing the timestep changes random-draw consumption. Eight seeds give broad uncertainty, intervals are not simultaneous, and neither agreement nor an interval containing zero proves convergence. No convergence order, extrapolated truth, clinical probability or arbitrary pass/fail threshold is inferred. The finest step is a reference, not ground truth.

## Run

From the repository root, with the quickstart Python dependencies available:

```sh
cmake -S . -B build-sensitivity-release -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
cmake --build build-sensitivity-release --target spatial_regrowth_demo -j 4
python3 python/spatial_timestep_sensitivity.py results/spatial_timestep_sensitivity_20261031 --executable build-sensitivity-release/spatial_regrowth_demo --workers 4
```

Use a new output folder for a new design. For unchanged sources, executable and design, resume safely:

```sh
python3 python/spatial_timestep_sensitivity.py results/spatial_timestep_sensitivity_20261031 --executable build-sensitivity-release/spatial_regrowth_demo --workers 4 --resume
```

`manifest.json` freezes the design and source/executable hashes before work. Each case is audited before checkpointing; resume re-audits checkpoints and rejects changed evidence. Failed attempts are retained. Read `report.md`, `summary.json` and `cases.json` only with a complete manifest and matching artifact hashes. The JSON includes per-run metrics/classifications and complete classification transitions. Old studies/results are untouched.

For a short technical check, add `--verification` and choose another output folder. It runs 12 cases (two seeds, four minutes), labels the report technical and cannot assess the 720-min question. Unit/integration tests verify exact step-path integration, known contrasts, complete cohorts, stable checkpoints, corrupted evidence, path escape and engine failures. These software tests are distinct from the full numerical study; observed sensitivity must not be hidden by changing a test threshold.

## Completed run

All 48 cases completed independent audits, with exact initial geometry/effector placement matching. Final verification rehashed all case files, source files, executable and report artifacts, and recomputed the summary. No engine code, physical parameter or default timestep was changed.

| Condition | dt (min) | Mean final alive | Mean burden over 720 min | Extinction / residual / regrowth |
|---|---:|---:|---:|---|
| 200 retained | 0.1 | 77.625 | 29.850 | 0 / 6 / 2 |
| 200 retained | 0.05 | 53.875 | 23.062 | 2 / 6 / 0 |
| 200 retained | 0.025 | 64.750 | 25.690 | 1 / 5 / 2 |
| 200 with loss | 0.1 | 355.125 | 102.163 | 0 / 0 / 8 |
| 200 with loss | 0.05 | 300.250 | 87.159 | 0 / 0 / 8 |
| 200 with loss | 0.025 | 336.250 | 100.254 | 0 / 0 / 8 |

Every group contains eight seed replicates; all showed an initial computational response. Residual outcomes are horizon-censored, not cures.

- With loss, response/regrowth occurs in 8/8 seed labels at each tested timestep. This is a consistent qualitative observation in this synthetic cohort, not a clinical probability or proof of quantitative convergence.
- With retention, only 3/8 seed labels retain their category between dt=0.05 and 0.025. Because paths are not fully coupled across timesteps, this alone does not distinguish discretization bias from stochastic path variation.
- Between dt=0.05 and 0.025, coarse-minus-fine mean final burden is -10.875 cells with retention (pointwise MC interval [-45.875, 24.625]) and -36.000 with loss ([-104.125, 35.000]). These broad intervals do not certify numerical equivalence.
- In the loss arm, the 0.1-to-0.05 final-count contrast is 54.875 cells ([8.875, 120.375]); the 0.05-to-0.025 mean-nadir contrast is -3.375 ([-5.750, -0.750]). These are pointwise exploratory intervals among several contrasts; no monotone convergence order is inferred.
- Final/time-mean burden estimates are nonmonotone across the three steps. No timestep is automatically accepted as converged and no threshold was adjusted to obtain a pass. Further precision decisions should specify the relevant metric and required accuracy before adding calculations.

The software suite passes 226 C++ and 267 Python tests (ten new sensitivity tests). This establishes the tested calculations and evidence handling, not biological validity or convergence of the full model.

Local outputs: `results/spatial_timestep_sensitivity_20261031/report.md`, `summary.json`, `cases.json`, `manifest.json` and `final_verification.json`. All per-seed metrics, transitions and Monte Carlo intervals remain available; no trajectories or outcomes were dropped.
