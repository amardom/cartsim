# Conditional WT GSU treated-signal profiles

UTD control parameters fixed using 0-48h; CAR mean-signal fits trained 0-48h and evaluated 50-98h. Two donors, no replicate-column pairing.

| Donor | Control law | Best grid k (1/h) | Decay (1/h) | Dead brightness | Train log-RMSE | Evaluation log-RMSE | Conditional k range (1/h) |
|---|---|---:|---:|---:|---:|---:|---:|
| ND4 | constant | 0.0600 | 0.030 | 1.0 | 0.067 | 0.422 | [0.0250, 0.3000] |
| ND4 | adaptation | 0.0575 | 0.030 | 1.0 | 0.103 | 0.297 | [0.0250, 0.3000] |
| ND5 | constant | 0.0375 | 0.300 | 1.0 | 0.050 | 0.350 | [0.0325, 0.3000] |
| ND5 | adaptation | 0.0450 | 0.100 | 1.0 | 0.065 | 0.415 | [0.0325, 0.3000] |

The conditional range optimizes k separately for every assumed persistence scenario, including poorly fitting scenarios. It is not a confidence interval or a set of equally adequate explanations. Full grid losses and a descriptive 5% relative-SSE neighborhood are exported.

Numerical refinement screens passed: 4/4. Grid-boundary flags are in summary.csv; boundary solutions must not be interpreted as identified parameters.

A fitted signal curve is not a reproduction by the spatial simulator. Effective k includes all unmodeled encounters/activity and cannot calibrate contact killing or physical clearance. No CAR counts, E:T response, activation lag or proliferation of CAR-T is modeled.

Inspect early residuals and late extrapolation before interpreting any death rate. Retaining a good control fit does not ensure a constant treated death hazard is adequate. Reporter persistence assumptions and control-law discrepancy remain explicit.
