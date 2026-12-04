# One-switch effective death-hazard comparison

Same WT GSU donor means, fixed UTD growth laws and reporter assumptions. Fit 0-48h; evaluate 50-98h without refitting. Exploratory: these curves were already inspected.

| Donor | Control | k before / after (1/h) | Switch (h) | Constant evaluation log-RMSE | Switching evaluation log-RMSE |
|---|---|---:|---:|---:|---:|
| ND4 | constant | 0.0000 / 0.0375 | 8 | 0.422 | 0.236 |
| ND4 | adaptation | 0.0000 / 0.1100 | 16 | 0.297 | 0.096 |
| ND5 | constant | 0.0150 / 0.1050 | 8 | 0.350 | 0.202 |
| ND5 | adaptation | 0.0000 / 0.1050 | 8 | 0.415 | 0.198 |

Later-error improvements: 4/4 donor/control combinations. Selected time-refinement screens passed: 4/4.

Switch optima at search edges: 3/4. Inspect all parameter-boundary flags in summary.csv.

Smaller training loss is expected for the larger nested model; it is not evidence of biological validity. Even consistent later improvement would support only a descriptive change of effective activity under the chosen observation assumptions.

No contact killing rate, exhaustion mechanism, reporter persistence or physical clearance is calibrated. If improvement is inconsistent, close this bounded constant-versus-one-switch comparison without adding further mechanisms merely to chase the curve.
