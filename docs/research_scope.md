# Scientific scope

The project simulates CAR-T interactions with tumor cells using a continuous-time well-mixed model and a three-dimensional spatial model. It supports parallel parameter studies, event-level audits and comparisons with experimental observations.

## Demonstration studies

- [Antigen coverage](antigen_coverage_results.md) compares fixed antigen A, antigen B and ideal A-or-B recognition across two target compositions.
- [Response and regrowth](cd19_spatial_dose_results.md) varies initial effector count and irreversible effector loss while allowing surviving targets to divide.

Both studies use synthetic parameters. Their recognition rules and response thresholds are computational definitions. The spatial simulations use static spherical targets, persistent effector motion and an open domain.

## Models and observation requirements

| Topic | Implemented model | Experimental requirement |
| --- | --- | --- |
| Encounter and elimination | Exact well-mixed stochastic events and spatial contact exposure | Operational contact definition, target identities and observation windows |
| Effective recognition | Fixed per-target scalar q and ideal binary A/B/OR policies | Independent functional and antigen measurements to constrain recognition |
| Population dynamics | Target division and effective effector birth/loss, with lineage tracking where supported | Target-only growth controls and serial viable target/effector counts |
| Spatial access | Motion, swept-sphere collision and prescribed post-death volume changes | Assay geometry, boundaries, target movement and physical persistence after death |
| Longitudinal prediction | Synthetic fit/predict exercises with explicit held-out groups | A matched observation model, identifiable parameters and independent experimental evaluation |

The [recognition/killing identifiability analysis](cd19_identifiability.md) describes the ambiguity in k*q. Fluorescence intensity alone does not determine effective recognition. Spatial and well-mixed contact rules require their own calibration.

## Experimental evidence

The [Majzner microwell comparison](majzner_microwell_reproduction.md) evaluates approximate published outcome means under an explicit first-outcome observation model. The [Wang image-data audit](wang2026_calibration_decision.md) records acquired images, timing, segmentation limitations and the requirements for a reviewed event table. Biological rates and patient outcomes remain unvalidated.

The [data handoff specification](cd19_data_handoff.md) and [held-out comparison protocol](cd19_heldout_comparison.md) describe how an assay could constrain the model. Calibration groups, observation rules and evaluation endpoints should be fixed before fitting and evaluating predictions.

## Numerical evidence

[Continuous-reference controls](numerical_reference_verification.md), [timestep sensitivity](spatial_timestep_sensitivity.md) and [pipeline verification](pipeline_integration_tests.md) document the numerical properties tested and their limits. The [coverage audit](numerical_quality_audit.md) states the workload behind each reported coverage measurement.
