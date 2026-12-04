# First held-out experimental comparison

Design proposal prepared before experimental data. The machine-readable companion is `data/cd19/heldout_comparison_plan.json`. This is a concrete plan for discussion, not an executable experimental-validation pipeline or a laboratory protocol.

## Prediction to test

Can the well-mixed model, constrained using designated calibration wells, predict viable target counts in a withheld initial-effector-count condition without refitting encounter, effective killing or separation parameters?

The first candidate holds target population, volume, CAR construct and observation conditions fixed while changing initial effector count. An illustrative computational comparison is 200 targets with 20 versus 40 effectors over 120 min. These numbers come from our synthetic demonstration; the experimental assay settings and operating conditions require independent justification. The laboratory must select feasible existing conditions and an appropriate horizon.

A change in effector count is an assay input, not a selective intervention on encounter beta, antigen recognition or cytotoxic capacity. It changes available-pair opportunities and occupancy through the model. It cannot on its own identify the absolute recognition/killing decomposition.

## Three gates before a validation claim

1. **Observability and model scope.** Obtain one representative calibration acquisition and its controls. Establish whether contact duration, target fate and absolute viable counts can be measured with adequate uncertainty. Quantify baseline death, target growth, effector expansion/loss and unresolved multiple contacts over the planned horizon. If they materially affect the chosen precision, extend the model or shorten the valid horizon before fitting. No generic biological-negligibility threshold is assumed.
2. **Discrimination before new observations.** Fit or constrain all admissible encounter/effective-killing explanations using calibration data only, carrying parameter uncertainty. Simulate candidate held-out conditions. Choose a comparison only if the predictions of interest differ more than the agreed measurement/biological uncertainty and scientific relevance threshold. More effectors do not guarantee useful discrimination. If candidate hypotheses remain indistinguishable, request another observable or condition rather than claim that this experiment identifies the mechanism.
3. **Freeze and predict.** Freeze condition/well assignments, parameter constraints, observation model, horizon, endpoints, uncertainty method and acceptance criteria before looking at held-out outcomes. Save hashes of code, calibration data and prediction artifacts. Predict every assigned held-out well without refitting to its outcomes. Initial counts, volume and population measurements are permitted validation inputs, documented beforehand; they are not target outcomes to fit.

The exact k*q symmetry is not a pair of hypotheses this design can discriminate. Work with effective contact-killing hazards unless independent functional data anchor recognition. A good held-out prediction checks transport of the chosen model, not proof that its proposed biological mechanism is unique.

## Calibration and validation units

The initial candidate is within-assay transfer to a new effector-count condition. Whole wells are assigned; cells or timepoints within one well are not independent train/test samples. Keep all fragments/tracks from a well together. Record target sample, effector donor, preparation batch, CAR construct and imaging batch.

Using the same donor across different calibration and held-out conditions is allowed for this specific paired-condition test, but does not establish generalization to a new donor or patient. That stronger claim requires a separate donor/sample-level holdout. Choose the number of independent biological units from pilot variability and a declared precision target; do not invent a sample size from synthetic Monte Carlo intervals.

Calibration and held-out outcomes should be kept in separately labeled files or access paths. If we inspect held-out outcomes while modifying the model, those data become development data and a new independent validation set is required.

## Minimum data request

| Item | Required information | Why |
|---|---|---|
| Assay table | Well ID, condition, donor/sample/batch IDs, construct, initial target/effector counts, volume and uncertainty | Define inputs, exposure and replicate structure |
| Viability observations | Absolute counts or a documented observation function, acquisition times, uncertainty, background controls | Compare the predicted population with the measured quantity |
| Contact subset | Cell identities, contact definition, start/end bounds, tracking confidence, losses and unresolved multiplets | Constrain encounter and separation/effective killing |
| Target fate | Marker definition, last-negative/first-positive bounds, loss-to-follow-up and whether identity is retained | Separate death evidence from signal loss |
| Antigen measurements | CD19 values, units, controls, target identity or explicitly unpaired population distribution | Describe heterogeneity without assuming a q conversion |
| Scope controls | Growth, background death and effector-count evolution over the assay window | Decide whether fixed populations are adequate |

This is a request for a small representative pilot plus metadata, not a requirement to produce a large dataset immediately. Raw image processing, uncertainty-aware contact fitting and experimental CD19-to-recognition calibration are not implemented yet. The existing exact-event likelihood tool applies to fully observed synthetic histories only.

## Observation and censoring rules

Do not replace an interval-censored event by its midpoint and call it exact. Distinguish observed death-marker onset from the model death transition; quantify or bound their lag. A track disappearing from the field is not automatically death. An encounter still ongoing at recording end contributes censored exposure, not an observed separation. A zero detected-contact count is not proof of no contact when tracking is incomplete.

A suitable observation model must map latent simulations to the actual assay signals. Relative fluorescence is not an absolute viable count without a justified mapping. Unpaired cytometry cannot label the same imaged cells retrospectively; compare aggregate distributions when identities are unavailable. Model q classes must not be called clinical CD19-positive/negative classes without a defined and validated measurement relationship.

## Endpoints and acceptance

Primary: viable target count at a single predeclared horizon, in absolute cells. Secondary: the predeclared time series, contact summaries and initial-class survivor composition when measurable. Include an appropriate simple count-only comparator fitted on the same calibration data, with its specification fixed before held-out evaluation. Compare errors and predictive uncertainty, not only visual curve resemblance.

A validation-ready plan must fill all null fields in the JSON companion: horizon/schedule, replicate definition, well assignments, a scientifically relevant discrimination margin, maximum acceptable primary-count error, uncertainty method, code/data hashes and scope-control decisions. These quantities require experimental pilot precision and cannot be justified from our synthetic study alone. The current status deliberately remains draft.

Report per-well residuals, aggregate primary error under the declared replicate structure, and predictive-interval performance with uncertainty. Assess whether performance is informative relative to the comparator and planned precision. Do not equate a broad interval containing one point with validation. Report all assigned wells and deviations; any post-hoc model changes start a new evaluation stage.

## What would be a useful result?

A successful result would show a reproducible held-out prediction at the declared precision, using experimentally constrained effective rates. A failed result is useful if it identifies a specific missing observable or invalid scope assumption. Neither result alone diagnoses clinical CAR-T failure, establishes long-term relapse control, or validates type-1/type-2 immune coordination/metabolic mechanisms.

Current readiness: verified simulator, traceable synthetic input/output, event diagnostics and controlled synthetic study are available. Experimental data, observation model, laboratory agreement and frozen experimental acceptance criteria remain pending. The first conversation with the team can now focus on whether this precise comparison is observable and useful in their assays.
