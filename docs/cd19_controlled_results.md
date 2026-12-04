# Controlled synthetic CD19 comparison

1152 cases, 32 paired seeds; all outputs replay-validated.

| Profile | Fixed encounter multiplier | Additional kills from k=1 to 4 | Paired 95% interval |
|---|---:|---:|---:|
| reference | 0.25 | 24.156 | [22.625, 25.781] |
| reference | 1 | 31.469 | [29.188, 33.812] |
| reference | 4 | 2.219 | [1.656, 2.812] |
| weak_recognition | 0.25 | 27.969 | [26.406, 29.562] |
| weak_recognition | 1 | 67.969 | [65.625, 70.312] |
| weak_recognition | 4 | 48.031 | [45.906, 50.188] |
| null10 | 0.25 | 22.062 | [19.906, 24.094] |
| null10 | 1 | 28.906 | [27.031, 30.875] |
| null10 | 4 | 3.281 | [2.531, 4.000] |
| null50 | 0.25 | 12.312 | [10.562, 14.062] |
| null50 | 1 | 16.406 | [14.594, 18.281] |
| null50 | 4 | 3.531 | [2.781, 4.281] |

Pointwise exploratory Monte Carlo intervals, conditional on synthetic model assumptions. No clinical interpretation or biological calibration.

Residual targets with contacts are not diagnosed as antigen escape or exhaustion. The k*q ambiguity remains; 96 matched trajectory-equivalence checks passed.
Four-worker runtime includes validation and analysis, not an HPC scaling benchmark. The production cohort was fixed before running.

See cd19_controlled_study.md for residual-count ceiling interpretation and independent audit evidence.
