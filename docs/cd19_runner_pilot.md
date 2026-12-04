# CD19 assay runner and engineering pilot

Completed. This is a synthetic software/integration pilot, not biological validation or the predeclared production campaign.

## Reproduction

Build with `cmake --build build-release -j 2`. The new executable is separate from the existing spatial demo:

```sh
./build-release/coculture_demo results/new_coculture --seed 1900 --targets 200 --effectors 20 --null-count 20 --recognition 1 --beta 1000 --volume 1000000 --kill 1 --detach 1 --duration 120 --sample 1
python3 python/validate_coculture.py results/new_coculture
python3 python/coculture_pilot.py results/new_coculture_pilot --executable build-release/coculture_demo
```

Output parent directories must exist for the executable. Existing output folders are refused. The pilot creates its own parent and refuses reuse. Checkpoints/resume and imported experimental cell tables are not implemented for this new runner.

Rates are per minute of encounter; beta is cubic micrometres/min and volume cubic micrometres. `--recognition` is an effective coefficient for the non-null group. The first `--null-count` target IDs have q=0, all remaining IDs have the supplied coefficient. This assignment is explicit and constant across runs. In a well-mixed model its ordering has no geometric meaning. If recognition itself is zero, all targets are unrecognized regardless of null-count.

## Auditable outputs

- `counts.csv`: living/killed counts, surviving initial recognition classes, free/engaged effectors and cumulative effector-time budgets at observations, including exactly 0 and the requested final horizon.
- `targets.csv`: stable IDs, initial effective recognition, final alive state and partner if occupied.
- `events.csv`: ordered encounter/separation/killing events with physical times and both IDs.
- `effectors.csv`: final partner and individual free/engaged times.
- `run.txt`: effective configuration, units, schema, model/recognition assumptions and calibrated=false. Complete status is written only after closing the other files successfully; invalid/partial files are rejected by validation.

The Python validator reconstructs pair occupancy, irreversible deaths and time budgets from events; it compares every sampled row and final cell table. It checks schedules, zero-rate events, recognition assignment and output hashes. This verifies consistency, not that observed biology follows these rules. The pilot manifest records executable/source hashes, exact cases and five hashes per validated run.

## Pilot design and results

Four engineering seeds 1900–1903, 200 targets, 20 effectors, 120 min, baseline beta=1000, volume=10^6, separation=1/min. Three synthetic profiles, each at killing scales 1 and 4/min, give 24 cases. Three zero-killing controls and one output-cadence repeat bring the total to 28 audited runs. The controls use zero encounters, zero killing scale and all-null recognition. These seeds are distinct from the planned production cohort.

| Profile | Mean killed, k=1 | Mean killed, k=4 |
|---|---:|---:|
| All q=1 | 137.00 | 169.75 |
| All q=.25 | 72.50 | 137.00 |
| 20 q=0, 180 q=1 | 121.25 | 150.00 |

These four-seed means are engineering diagnostics, without inferential intervals or a treatment-effect claim. All three negative controls had zero deaths. Whole pilot execution and validation took approximately .33 s on this local run; this is not a benchmark or an HPC scaling measurement.

An important structural limit is visible: all q=.25 at k=4 exactly reproduces all q=1 at k=1 for each matched seed, because the model depends on k*q and all other rules are identical. Viability data alone cannot identify these two factors separately. Recognition measurements and independent functional constraints are required before attributing residual targets to either mechanism. The q=0 survival floor is imposed by construction.

## Observation-cadence check and retained failed attempt

The first pilot directory `results/cd19_engineering_pilot_20261028` is preserved with failed status because the initial postprocessing check required byte-identical effector budgets at different observation intervals. Event histories and target endpoints were identical; budget summation differed at about 1e-14 min. No model rule or random trajectory was changed.

The corrected check keeps exact comparisons for events/target endpoints/partner IDs and uses the validator's existing time-budget tolerance (relative 1e-10, absolute 1e-8 min) for accumulated floating-point times. It does not change any killing/count acceptance criterion. The verified run is `results/cd19_engineering_pilot_verified_20261028`.

## Status and next increment

This runner supports synthetic homogeneous/two-class recognition only. It does not import measured CD19, infer a measurement-to-recognition relationship or represent clinical ALL. Growth, effector expansion/loss and biological observation errors remain absent. No direct simulation of immune type-1/type-2 coordination or metabolism is claimed.

Next: define and validate an explicit per-target input table, keeping measured antigen data separate from effective recognition. Before a larger mechanistic campaign, address the structural k*q ambiguity and specify what data or controlled interventions constrain each factor. Multi-antigen logic remains later work.

Final checks: release build, 154 GoogleTest cases (3 new), 76 Python tests (3 new integration cases), and git diff --check passed. The four matched-seed k*q equivalences were verified directly in events, counts and effector budgets.
