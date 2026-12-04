# Code-first second target challenge: retained CAR-T and cohort tracking

Implemented in the well-mixed engine. This models a defined external addition of tumor targets after an initial coculture period, for a future initial-response / sustained-control assay. It does not simulate spontaneous relapse, reinfusion, immune memory, type 1/type 2 coordination or an engineered product. No new video was generated.

## Biological processes and experimental intervention

The engine now combines recognition-weighted contact killing, encounters and separation, optional target division, irreversible effector loss, optional effective effector division and a scheduled new target burden. All rates remain illustrative unless independently calibrated. The effector expansion law remains constant per living effector, including without antigen; no antigen-triggered proliferation rule has been introduced in this increment.

A challenge adds new living free targets at the prescribed time. Existing viable and killed targets, existing CAR-T, occupied contacts, effector losses, division lineages and accumulated exposure are retained. No surviving cells are discarded to produce an apparent initial remission. No new CAR-T are supplied and no old CAR-T are reset or revived. Volume stays fixed: this is a cell-addition intervention, not a dilution, wash, transfer or media replacement protocol.

Each external batch creates a target cohort. Initial targets belong to cohort 0; the single CLI challenge creates cohort 1. Target descendants inherit the parent's cohort and founder. New targets receive new IDs, independent founder IDs and the intervention time as birth/entry time. Their effective recognition is supplied explicitly; a different q on the second cohort is an input condition, not modeled antigen evolution.

## Timing and stochastic correctness

Core API: advance_to(T), then add_targets(q_values), then advance_to(end). Endogenous events scheduled exactly at T are committed first; additions occur next; a count snapshot at T is taken after the additions. The runner includes T even when it lies between regular samples. No rounded intervention time or duplicate stochastic death is created.

The added targets change encounter and/or target-birth propensities where applicable. The pending stochastic event is then resampled using the memoryless Markov property; retaining an event selected for the old population would be incorrect. If current hazards cannot change (for example beta=target-division=0), the pending clock and its random coupling are preserved. An empty batch is an exact state/RNG no-op. The API supports batch addition at its current time; the CLI supports one positive-count pulse strictly inside the observation horizon.

Input validity, resource bounds and a finite propensity upper bound are checked before logical mutation. Storage is reserved before inserting any batch records. A rejected batch does not insert a partial target population or consume random draws. Resource limits remain computational failure limits, not biological carrying capacities.

## Run the code

```sh
./build/coculture_demo results/new_rechallenge_case \
  --targets 4 --effectors 2 --beta 100 --volume 10 \
  --duration 8 --sample 1 --division 0.1 \
  --effector-division 0.3 --loss 0.05 \
  --challenge-at 3.25 --challenge-targets 4 --challenge-recognition 1
python3 python/validate_coculture_expansion.py results/new_rechallenge_case
```

Times are minutes; inverse-time rates are per minute, beta is um3/min and volume is um3. These short/faster values are verification parameters, not biological rate estimates or a treatment schedule. Output directory must be new. --challenge-at and a positive --challenge-targets must be supplied together; recognition defaults to 1. The time must satisfy 0 < T < duration. Setting an effective recognition value does not calibrate it from CD19 fluorescence.

## Versioned observations

An enabled challenge writes coculture_v6 with model well_mixed_external_target_challenge:

- interventions.csv records the prescribed event, time, count, effective recognition and cohort.
- challenge_targets.csv links each externally added target ID to its source identity, cohort and q. Source IDs are local to the external cohort; they are not patient identifiers.
- events.csv contains target_addition rows at exactly T; multiple additions share T. Stochastic event times remain strictly increasing. child_id remains blank for external additions and is interpreted by event type for target/effector births.
- targets.csv adds cohort_id. Lineage founders and entry/birth times distinguish external cells from daughters.
- counts.csv separates added_targets, target births, alive_initial and alive_challenge, plus retained effector population/lineage budgets. Initial metadata targets/effectors remain initial counts, not final totals.
- The conservation law is N_initial + N_added + target_births = N_alive + N_killed. Effector birth/loss conservation and person-time since birth remain unchanged.

The independent v5/v6 replay checks the protocol/source table, exact event timing/order, additions, inherited cohorts, lineage, occupancy, counts and all budgets. It rejects missing addition rows, changed q/cohorts and inconsistent source counts. Older exact-history inference explicitly rejects v6, even without effector expansion. A compatible inference/observation model is not supplied by this increment.

## Verification completed

Nine new GoogleTests cover: empty no-op; invalid/oversized atomic rejection and unchanged RNG; retained contacts/budgets; analytic post-challenge encounter probability; descendant cohort/founder inheritance; cadence-invariant paths; endogenous-before-external tie order; CLI validation; and unchanged effector paths for noninteracting additions. The analytic control uses 5000 fixed seeds, one new target, beta/V=2/min and a one-minute post-addition interval, with expected encounter probability 1-exp(-2).

Eight new Python tests cover complete v6 replay including an off-grid challenge, a no-expansion control, explicit rejection by old inference, altered recognition, missing addition events, altered cohort/counts, invalid protocol before output creation and resource-limit partial-output handling.

All 203 GoogleTest and 173 Python tests pass. The 203 GoogleTest also pass in the separate AddressSanitizer/UndefinedBehaviorSanitizer build with leak detection and halt-on-UB enabled; no sanitizer diagnostic was observed in this run. Without a challenge, all six files from each of three saved v2/v4/v5 cases remain byte-identical (18 comparisons). The source/executable hashes and fresh case audits are recorded in results/rechallenge_code_verification_20261029/manifest.json. The smoke run is a technical integration check: 4 initial targets + 1 target birth + 4 added targets = 9 killings; 2 initial effectors + 31 births - 7 losses = 26 living effectors. It is not an efficacy result.

## Scientific next step

Choose a repeat-challenge protocol and parameter ranges with experimental partners, determine how expansion switches off or persists after antigen clearance, and compare conditions using a fixed initial treatment and new target burden. Report per-cohort control, time to control and uncertainty, with independent calibration and prediction conditions. A model designed around an assay can support hypothesis testing; simulated control alone does not explain clinical durability or immune coordination.

The current implementation remains well mixed. No 3D daughter placement, tissue motion, marrow structure, cytokines, metabolic program, molecular exhaustion or antigen evolution is added. Existing videos and scientific campaign outputs are preserved.
