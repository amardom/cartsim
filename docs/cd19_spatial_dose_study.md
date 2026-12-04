# Spatial dose and persistence: predeclared experiment

Question: under unchanged spatial geometry and attack rules, can initial effector dose produce a response while leaving surviving target cells that later regrow as effectors are lost or leave the initial patch?

This is an illustrative synthetic experiment, not optimization of a clinical dose and not a reconstruction of pediatric relapse. No outcome or visually pleasing trajectory is required for success of the experiment.

## Frozen design

- Initial target count: 200; the existing jittered 5 x 5 x 8 lattice, target radius 5 um.
- Effector doses: 20, 80, 200 and 400 (initial E:T ratios 0.1, 0.4, 1 and 2).
- Persistence arms: no effector loss, or constant loss hazard log(2)/120 per minute, beginning at time zero.
- Target division hazard: log(2)/120 per minute.
- Seeds: 7400–7407, chosen independently of the earlier four-seed spatial pilot.
- Timesteps: 0.10 and 0.05 minutes; duration 720 minutes.
- Negative growth control: dose 400 with effector loss and target division disabled, using the same eight seeds and both timesteps.
- Total: 128 primary cases plus 16 controls, run as independent cases with four workers.

Geometry, speed (6 um/min), motion persistence (2 min), attack rate (1/contact-minute), release/refractory rule, recognition (one), corpse clearance (hold 2 min, shrink 4 min), daughter placement rule and open domain remain unchanged. Targets are never removed to manufacture a response; no targets or effectors are injected later. The control cannot regrow without birth.

## Coupling and inference limits

Target geometry is identical for a given seed in every dose/arm/timestep. Effector placement is nested: a dose of 80 shares the first 20 positions and cell identities with the dose of 20. Higher doses add more cells in the same initial box. Motion and attack streams use immutable cell identities; loss clocks for shared effectors remain unchanged. The coordinator explicitly audits target geometry and placement prefixes across all completed cases.

Initial placement excludes target and effector overlaps. During subsequent motion, CAR-T–CAR-T exclusion remains absent, as in the existing engine. Thus high-dose predictions retain that approximation; no biophysical saturation or clinical dose extrapolation is justified. Increased dose also changes local birth-placement constraints, so it is not an isolated change to killing alone.

Changing timestep changes random draw consumption and the resulting paths. Shared seed labels do not create full pathwise common-random-number coupling. Agreement between two timesteps is useful sensitivity information, not a convergence proof. Eight seeds give broad Monte Carlo uncertainty; the experiment does not identify an optimal dose or rank treatments for patients.

## Outcomes fixed before calculation

Initial response means burden at or below 25% of its initial value (50 targets). Regrowth requires a subsequent burden of at least 50% (100 targets) sustained for 20 minutes. These are illustrative computational thresholds, not clinical response, MRD or relapse definitions.

Classification reconstructs the right-continuous burden from committed target events, aggregating simultaneous deaths/births. Rendering frames do not define response. All runs enter one of four categories: no initial response, extinction without regrowth, residual without observed regrowth, or regrowth after response. All-run frequencies and separately labelled fractions among responders are reported. Residual runs without confirmed regrowth at the horizon remain censored. Extinction is absorbing.

The report also gives outcome agreement per seed between timesteps, the number of seeds showing regrowth at both, and final burden differences. These do not establish biological validity or replace a convergence study.

## Implementation and reproducibility

`make_spatial_patch` accepts an optional trailing effector count (default 20, resource cap 1000). Existing callers retain their previous geometry, initialization streams and outputs. The CLI retains protocol v1 and adds `v2 EFFECTORS`; v2 exports initial effector positions/stream identities. The independent spatial auditor supports both schemas and checks the initial v2 placement as well as dynamic counts, lineages and exported geometry.

`python/spatial_dose_study.py` freezes the design, source/executable hashes and outcome criteria in its manifest before work. Each completed case receives a checkpoint containing its independent audit. Resume replays the audit and rejects changed evidence or a changed source/executable/design. Failed attempts and logs remain preserved; a retry starts the case from time zero. Verification mode has 18 four-minute cases and is not a scientific outcome study.

```bash
python3 python/spatial_dose_study.py results/spatial_dose_persistence_20261030 --executable build-spatial-release/spatial_regrowth_demo --workers 4
# With exactly the same sources, executable and design:
python3 python/spatial_dose_study.py results/spatial_dose_persistence_20261030 --executable build-spatial-release/spatial_regrowth_demo --workers 4 --resume
```

No trajectory is selected and no video is produced by this campaign. Any later illustration must disclose its selection rule and the frequency of that outcome in the complete cohort. A deterministic rerun with frames must match all non-frame outputs; frame-enabled/disabled equivalence is tested.
