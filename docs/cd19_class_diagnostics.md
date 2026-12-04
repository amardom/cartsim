# Initial recognition-class exposure and survival

Implemented. This postprocessing increment uses verified complete event histories. No C++ model rule or parameter has changed.

## Outputs

```sh
python3 python/coculture_classes.py results/case results/new_class_report
```

The output directory must be new. Reports include `classes.csv`, `per_target.csv`, `report.json` and `report.md`, with source-output and analysis-code hashes. Empty populations retain CSV headers. Target identities map through archived source IDs for v2 runs; historical v1 runs use explicitly labeled legacy IDs.

Each target keeps its initial effective recognition class even after death. Classes are exact supplied q values, not measured CD19 positivity thresholds or data-derived bins. The replay accumulates encounter counts, separations, kills, contact duration, free-alive duration and opportunity exposure integral E_free/V dt while the target is free and alive. Ongoing encounters contribute their time through the final horizon. Dead targets accrue no subsequent exposure.

Class totals report initial/alive/killed counts, contact and encounter exposure, and surviving targets with or without any recorded encounter. Summed class contact/opportunity exposures and kills are checked against the global history statistics.

The effective within-class killing-rate point estimate is deaths divided by ALL contact time in that initial class, including surviving and eventually killed targets. No contact gives an undefined rate, not zero. Positive contact and no deaths give a boundary estimate of zero, not proof of a zero true hazard. No uncertainty intervals or experimental observation-error corrections are implemented.

Survivor-only contact totals are descriptive and are selection-biased for between-group comparisons; they must not be used as an unbiased killing-rate denominator. Even with complete histories, the global k/q ambiguity remains.

## Synthetic example, not new biological evidence

The first predefined engineering seed (1900), mixed-null profile, k=1/min, has:

| Initial q | Initial | Alive | Killed | Encounters | Total contact min | Alive, never encountered | Alive, encountered |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 20 | 20 | 0 | 37 | 34.575 | 3 | 17 |
| 1 | 180 | 54 | 126 | 238 | 110.500 | 19 | 35 |

These are one synthetic realization at 120 min, not replicate estimates or clinical response rates. Null survival is imposed by construction. The 35 recognized targets surviving after an encounter do not demonstrate antigen escape, exhaustion or a lower intrinsic killing rate. This model contains none of those additional mechanisms; finite contact duration and stochastic killing already permit such survival.

This distinction is the purpose of the increment: characterize exposure histories before proposing why a treatment failed. It does not establish that the current mechanisms are sufficient for pediatric ALL.

## Verification and experimental requirements

Five new analytical Python tests cover hand-computed exposure and depletion, censoring at the horizon, undefined no-contact rates, pooling killed/surviving targets, simultaneous occupied pairs and empty populations. One integration test checks identity propagation, output refusal and empty-table schemas. Historical and heterogeneous-input cases are exercised by the updated replay.

The [controlled synthetic study](cd19_controlled_results.md) compares encounter intensity and killing capacity with paired Monte Carlo uncertainty. Experimental evaluation requires a contact/death observation model and a condition held out from calibration.

Completed checks: release build, 157 GoogleTest and 89 Python tests passed; git diff --check passed. All 28 historical engineering cases and the heterogeneous six-target smoke case passed class/global exposure reconciliation. No new simulation campaign was launched.
