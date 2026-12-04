# CD19 coculture population kernel

Implemented. This increment extends the verified pair process to a finite population. It is a synthetic well-mixed model, without experimental calibration or clinical relapse prediction.

## Implemented rules

`Coculture` accepts beta (volume/min), volume (same volume unit), killing and separation rates (/min), effector count, per-target recognition coefficients and a seed. Vector indices are stable IDs. Targets retain their initial recognition after death.

A single direct Gillespie scheduler competes the total encounter propensity beta*E_free*N_free/V against all occupied-pair killing and separation channels. A successful encounter selects one free effector and one free living target uniformly, using unbiased integer sampling. Each cell belongs to at most one pair. Killing is irreversible and frees the effector for serial killing; separation frees both participants. Recognition-zero targets can occupy pairs but have zero killing hazard.

Pending events are cached across observation times. Events at a requested horizon are applied once. No integration timestep is introduced. Per-effector free and engaged times cover the complete requested horizon, including free time after the last target dies. This differs only in budget naming from the isolated pair's explicit post-kill idle bucket.

The sampler scans targets/effectors per event and retains the event history. This favors a small auditable implementation; no performance or HPC-scaling claim is made. Large campaigns may require optional streaming and profiling before optimization. There is no CLI, CSV export, checkpointing or production campaign for this new kernel yet.

## Verification

Eleven new GoogleTest cases cover invalid inputs, empty populations, zero encounter/killing controls, unrecognized occupancy, trapped encounters, serial killing and exclusive state conservation through full event replay. Per-effector time budgets and output-cadence invariance are checked, including events exactly at an output boundary.

Distributional checks use fixed cohorts and tolerances declared in test code before running:

- 16000 trajectories: probability of no first encounter is exp(-beta*E*N*t/V), with a uniform first-pair distribution. Tests check absolute probability error within six binomial standard errors plus .002.
- 20000 trajectories: one-target/one-effector killing probability agrees with the previously verified pair sampler. Different internal random draw sequences mean paired seeds are not expected to give identical trajectories; the test compares distributions with a conservative fixed tolerance.
- 20000 trajectories: one effector and two heterogeneous targets (q=0 and q=.5) are compared with an independently enumerated continuous-time master equation. The reference uses RK4 with .001-min steps over 3 min; all state probabilities, including occupancy, are checked within six binomial standard errors plus .002.

These are verification of specified stochastic rules, not biological validation. Fixed q is effective recognition, not measured CD19 density. No proliferation, expansion, exhaustion, antigen change, marrow structure, metabolic mechanism or cross-type immune coordination has been added.

## Next small increment

Add a reproducible runner and auditable outputs with per-target initial recognition and final state, encounter histories and effector-time accounting. Run a small synthetic pilot before the planned factorial campaign. Experimental input will still need an agreed measurement-to-recognition mapping and observation model.

## Completed checks

Release build succeeded. All 151 GoogleTest cases (11 new) and 73 Python tests passed; git diff --check passed. No production campaign or experimental fit was run in this increment.
