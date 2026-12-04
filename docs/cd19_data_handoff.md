# CD19 CAR-T image-data specification

## Scientific question and first milestone

We aim to distinguish limited opportunities for effector-target interaction from limited target elimination after observed interaction. The first real-data milestone is narrower: can we reliably identify targets, observe interaction opportunities and delimit target-specific death-marker onset? Neither mechanism alone explains clinical CAR-T failure, and this image dataset cannot establish clinical relapse mechanisms.

Please start with one short, contiguous, representative 3D multichannel acquisition from a CD19 CAR-T / ALL coculture, with target identity and a death marker. Include unsuccessful interactions and cells without observed marker onset. A single reviewed segment establishes measurement feasibility, not statistical power or biological validation. The reviewed segment should be selected independently of our model predictions; document any event-based selection.

## What to provide

| Item | Minimum information | Why it matters |
|---|---|---|
| Experimental context | ALL source, CAR construct, effector source/subsets, treatment/control condition, initial counts, culture volume if known, batch and independent replicate IDs | Define the system and distinguish initial conditions from inferred biology |
| Images and timing | Consecutive multichannel 3D frames, actual timestamps, voxel spacing, field coverage, missing frames, acquisition settings and registration | Quantify temporal and geometric uncertainty |
| Channel meaning | Label identities, raw/derived channel mapping, exact processing equations and clipping/masking, marker interpretation and relevant controls | Shared live-cell signal is insufficient to identify targets |
| Object identity | Per-frame masks with effector/target labels, persistent identity links, merges/splits, lineage if observed, uncertain assignments | Avoid converting track loss into death |
| Interaction observations | Effector and target IDs, reviewed proximity/contact criterion, onset/end brackets, observation gaps and spatial uncertainty | Separate geometry from demonstrated synapse and avoid inventing exposure during gaps |
| Marker observations | Target ID, last marker-negative and first marker-positive times, marker name, confidence/review status | Preserve marker-onset uncertainty rather than assume exact killing time |
| Censoring and provenance | Last reliable time, reason for field exit/track loss/end of acquisition, source paths/checksums and processing versions | Retain unresolved outcomes and make processing reproducible |

Unknown metadata should be explicit. Do not substitute fluorescence intensity for accessible CD19 density or model recognition q. No patient names, dates of birth or direct clinical identifiers are needed; use study-local pseudonymous IDs.

## Fictional worked example

See `../data/cd19/handoff_example/example.json`. Every record is fictional, fitting is disabled, and supporting images/masks are deliberately marked not supplied. The file is an exchange-design example, not an implemented importer or accepted real-data payload.

- T01: E01 first appears in proximity between minutes 3 and 6. A missing frame leaves continuity between minutes 6 and 12 unresolved. Target marker onset lies between minutes 12 and 15. We cannot infer continuous contact, assign a causal effector or equate minute 13.5 with killing.
- T02: identity is lost at the field boundary after minute 12. Outcome is unknown; no death is created.
- T03: remains marker-negative through minute 18. This is right-censoring, not evidence of permanent resistance.

The distance threshold and cadence are illustrative values, not recommended biological settings. Actual thresholds and marker delay need experimental justification and uncertainty review.

## Acceptance before biological fitting

1. Verify source integrity, channel definitions, actual timestamps, units and coordinate transforms.
2. Review target/effector identity in 3D and retain disagreement/uncertainty flags. Check a subset independently of model predictions.
3. Confirm at least one attributable target-specific marker transition and explicitly record negative/censored observations. This is a feasibility gate, not sufficient sample size for rate estimation.
4. Check whether temporal resolution can delimit the relevant contacts and marker dynamics. Report ambiguity instead of interpolating missing events.
5. Specify the observation likelihood and what is identifiable before fitting; freeze calibration/evaluation groups by independent well, donor or experiment as appropriate. Frames and individual cells are not automatically independent biological replicates.

The current estimator assumes exact events in fully observed windows with exact boundary states. This handoff includes interval censoring, gaps and marker delay; it must not be passed to that estimator unchanged. A compatible likelihood is a subsequent development step, justified by the actual supplied observations. Encounter estimation also needs population-at-risk and sampling-volume information; post-interaction elimination needs exposure and a validated relationship between marker onset and the modeled outcome. Unknown recognition scale retains the existing killing/recognition confounding.

## Model-comparison deliverable

Return a traceable annotation-quality report, measured timing/contact uncertainties and an explicit list of estimable versus unresolved quantities. Proceed to parameter inference and an independently specified prediction only when those measurement conditions are met. Compute capacity is useful after these conditions are established.
