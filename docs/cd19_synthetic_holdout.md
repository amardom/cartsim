# Synthetic calibration-to-holdout rehearsal

Design fixed before execution. This is an automated within-model rehearsal, not independent biological validation or human-blinded research.

Calibration: 16 synthetic wells, seeds 3000–3015, 20 effectors. Known target recognition: 20 q=0, 40 q=.1, 40 q=.25, 50 q=.5 and 50 q=1. Volume 10^6 cubic micrometres, 120 min; full event histories. Generating beta=1000, k=1/min, separation=1/min are reserved for the generator; fitting pools event counts and integrated exposures, without reading these rates as estimates.

Held-out condition: 40 effectors, same known population/volume/horizon. Sixteen new synthetic wells, seeds 5000–5015, are generated only after predictions and a freeze record have been saved. No fitting or parameter changes after reveal. These wells test condition transfer with new stochastic realizations, not new donors or biological replicates.

Prediction: 128 resamples of the 16 whole calibration wells with replacement, retaining their joint event/exposure statistics. Fit all three rates on each resample; simulate two trajectories per draw, seeds 4000–4255. This 256-trajectory mixture approximates calibration sampling uncertainty plus stochastic outcome variation. It is a finite bootstrap approximation, not guaranteed coverage or biological uncertainty. The main estimate pools all calibration wells. Comparator: constant mean calibration endpoint, frozen before reveal.

Primary endpoint: alive targets at 120 min. Predeclared engineering acceptance: held-out mean absolute error of the frozen ensemble mean <=15 cells. This is an illustrative software-rehearsal threshold, not an experimental precision target. Also report signed mean error, comparator MAE and per-well inclusion in the central empirical 95% predictive interval. No seed-count increase, refit or choice of best observed condition. No hypothesis of superiority over the comparator is imposed.

Stages: generate/audit calibration; estimate; simulate/audit predictions; save immutable prediction+input hashes; then generate/audit held-out outcomes; verify freeze hash and score. Preserve stage/failure status. No experimental observation errors, growth or effector dynamics in this increment. Known q deliberately removes the k*q ambiguity for this rehearsal only.

## Completed rehearsal

All 288 trajectories (16 calibration, 256 prediction, 16 held-out) were replay-validated. The frozen ensemble predicts 80.000 living targets at 120 min, with empirical central predictive interval [68,93]. Held-out mean is 81.125, MAE is 4.000 cells and the fixed calibration-mean comparator has MAE 37.688. Fifteen of 16 held-out endpoints lie within the interval. The predeclared engineering MAE limit of 15 cells is met; this is not an experimental validation criterion.

Prediction, fit, input, executable and source hashes were checked after reveal. All 1728 essential output hashes passed, and held-out endpoint scoring was independently recomputed from final target tables. The unchanged freeze record was saved in code order before held-out generation. This procedural separation is not independent human blinding.

Artifacts: results/cd19_synthetic_holdout_20261029 contains calibration_fit.json, frozen_prediction.json, evaluation.json, audit.json, report.md and each trajectory's auditable files. No missing contacts, marker lag, biological variability or observation model mismatch is included yet. The next increment should deliberately challenge the perfect-observation assumption while preserving the held-out separation.

Completed code checks: release build, all 157 GoogleTest and 95 Python tests, and git diff --check passed. Three new Python tests check pooled estimation, frozen prediction scoring and zero-event boundary estimates. No C++ model rules changed.
