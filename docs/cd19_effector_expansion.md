# Effective CAR-T expansion: first durability increment

Implemented in the well-mixed engine only. The aim is to prepare a controlled initial-response / later-challenge experiment around functional persistence, relevant to a possible pediatric CAR-T collaboration. This increment is not a mechanistic model of type 1/type 2 coordination or a clinical relapse model. The subsequent [second-challenge increment](cd19_target_rechallenge.md) adds an external target pulse; no new video is supplied.

## Model definition

An additional Gillespie event creates one daughter from a living effector at constant rate gE per living-effector-minute. Both free and engaged living effectors are eligible. Lost effectors never divide. The parent retains its identity and current partner; the daughter is alive, free and has a new ID, parent ID, original founder ID and birth time. This is an effective birth process, not literal geometry/mitosis or antigen-triggered activation.

The initial population, all subsequent daughters and lost cells remain traceable. Daughter budgets start at zero at birth. For each effector, free + engaged + lost time equals observation horizon minus birth time; no pre-birth time is invented. For the population, E_initial + effector_births = E_alive + E_lost. Target births/deaths keep their separate conservation law and child-ID namespace.

The existing irreversible loss rate mu competes with effector birth and other model events. In the no-target controls, pure birth is a Yule process. With both rates, E[E_alive(t)] = E0*exp((gE-mu)*t); critical gE=mu=lambda gives variance 2*E0*lambda*t and extinction probability (lambda*t/(1+lambda*t))^E0. These closed forms supply independent numerical controls, not biological parameter estimates.

**Important limitation:** gE is constant and can produce growth even without remaining antigen. It must not be presented as antigen-driven proliferation, a memory phenotype, IL-4 action, exhaustion reversal or enhanced type-2 function. The next scientific choice is an experiment-supported activation/deactivation rule and/or a finite externally defined growth interval. Arbitrary rates can force a desired outcome; calibration and a held-out comparison remain necessary.

## Interface and compatibility

```sh
./build/coculture_demo results/new_expansion_case \
  --targets 8 --effectors 3 --beta 100 --volume 100 \
  --duration 10 --sample 0.5 --division 0.05 --loss 0.1 \
  --effector-division 0.2 --max-effectors 1000
python3 python/validate_coculture_expansion.py results/new_expansion_case
```

All rates above are illustrative and in inverse minutes except beta (um3/min); volume is um3. No mapping to patient treatment schedules is claimed. Output directory must be new.

--effector-division defaults to zero. With zero expansion, schema selection and all old output columns remain unchanged. Exact legacy v2 and v4 regression checks passed for all six output files each, including run.txt; the shared random stream consumes no additional draws when expansion is disabled. Existing C++ rate aggregates and constructor calls remain valid through trailing default fields/arguments.

Positive expansion selects coculture_v5 and model well_mixed_target_effector_birth_loss_population:

- events.csv adds the effector_division event; effector_id is the parent, child_id is the new effector, target_id is the parent's current target or blank. child_id denotes a target only for the distinct division event.
- counts.csv includes target births, effector births, alive/lost effectors and free/engaged/lost person-time. Initial effectors in metadata remain E0, not the final population.
- effectors.csv includes alive status, all budgets, parent_id, founder_id and birth_min for every initial/new effector.
- Metadata records expansion/loss rules, per-minute rates and max_effectors.

max_effectors is a computational resource ceiling, not density feedback or a carrying capacity. Reaching it raises an error without inserting the rejected daughter; the output remains partial without status=complete. It must not be used to create a biological saturation plateau. The default is 100000. max_targets remains separate.

## Independent verification and inference gate

validate_coculture_expansion.py independently replays every target/effector event, occupancy, lineage, state, class count, cap and lifetime budget. validate_coculture_growth.py dispatches v5 data to this validator. Validation accepts complete observed histories; it is not a fitter for real images.

The previous dynamic estimator explicitly rejects v5 even if a particular realization has no effector births. Its fixed-effector risk integration is not silently reused. Fixed-population estimators already reject non-v2 data. An expansion-aware likelihood and its observation assumptions are a subsequent increment.

Eight new GoogleTests cover zero-rate path preservation, pure-birth mean/variance, critical birth-death mean/variance/extinction, occupied-parent behavior/free daughters, output-cadence invariance, exposure since birth, lost/empty populations, cap failure and CLI validation. Statistical controls use fixed seed cohorts of 10000 and 12000 runs with analytic six-standard-error engineering tolerances. They do not establish clinical accuracy.

Seven new Python tests cover independent replay/dispatch, rejection of pre-birth exposure and wrong daughter IDs, rejection by the legacy estimator, the empty-population absorbing control, resource-limit incomplete output and byte-identical explicit-zero behavior.

All 194 GoogleTest and 165 Python tests pass. The 194 GoogleTest also pass in the separate AddressSanitizer/UndefinedBehaviorSanitizer build with leak detection and halt-on-UB enabled; no sanitizer diagnostic was observed in this run. A technical run (3 initial effectors, 10 min, gE=.2, mu=.1) replayed 22 effector births and 6 losses, leaving 19 living effectors; its target population had 8 initial targets, 1 birth and 9 killings. This single stochastic case is only an integration check and is not a therapy result. The technical source/executable hashes and output audits are stored in results/effector_expansion_verification_20261029/manifest.json. The two prior saved legacy cases passed 12 byte-level output comparisons.

## Related assay protocol

The [external target-challenge protocol](cd19_target_rechallenge.md) preserves existing contacts, event timing and target identities while adding a defined target cohort. It supports comparisons of equal initial cytotoxic settings under different expansion/loss assumptions. Constraining effector growth after antigen clearance requires experimental observations. Biological activation rules and expansion-aware fitting remain unresolved.
