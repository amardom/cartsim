# Exploratory GSU control-model comparison

Both candidates train on 0-48h, including baseline. Evaluation uses all 25 later measurements, 50-98h. Signal is normalized per source well; no donor pooling during fitting.

| Genotype | Donor | Constant evaluation log-RMSE | Adaptation evaluation log-RMSE | Wells improved / 3 | Mean tau (h) |
|---|---|---:|---:|---:|---:|
| WT | ND4 | 0.1941 | 0.0984 | 3/3 | 6.42 |
| WT | ND5 | 0.1817 | 0.0917 | 3/3 | 5.67 |
| MesoKO | ND4 | 0.1301 | 0.1682 | 0/3 | 5.42 |
| MesoKO | ND5 | 0.1868 | 0.1616 | 3/3 | 7.58 |
| CLDN18.2KO | ND4 | 0.1142 | 0.2169 | 0/3 | 3.75 |
| CLDN18.2KO | ND5 | 0.1176 | 0.2417 | 0/3 | 5.08 |

Adaptation grid-upper-bound solutions: 0/18 wells. Full training profiles and endpoint ratios are exported.

Smaller training loss is expected for a nested model with an extra parameter; only temporal extrapolation provides a useful comparison here. The evaluation is exploratory because these curves were already inspected. Same-well future times are not independent biological validation.

Mean log-RMSE is the mean of 3 well-level errors per donor/genotype. No confidence intervals or significance claims. Improvement does not prove cellular adaptation or identify a proliferation rate: fluorescence/background dynamics can also alter the curve.

Do not select a universal winner from an average over heterogeneous genotypes or force a treated-arm calibration. Inspect each donor/genotype and boundary behavior. No CAR-T spatial experiment has been reproduced.
