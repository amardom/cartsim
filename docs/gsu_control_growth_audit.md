# GSU control-signal audit

UTD wells only. Exponential baseline-anchored signal fit; not a calibrated tumor growth law.

| Genotype | Donor | Early g (1/h), mean of 3 wells | Full g (1/h) | Predicted/observed signal at 98h, early fit |
|---|---|---:|---:|---:|
| WT | ND4 | 0.01846 | 0.02441 | 0.636 |
| WT | ND5 | 0.01912 | 0.02458 | 0.666 |
| MesoKO | ND4 | 0.02132 | 0.02642 | 0.745 |
| MesoKO | ND5 | 0.01935 | 0.02615 | 0.606 |
| CLDN18.2KO | ND4 | 0.02127 | 0.02362 | 1.000 |
| CLDN18.2KO | ND5 | 0.02013 | 0.02354 | 0.915 |

An endpoint ratio of 1 indicates exact endpoint prediction; deviations diagnose failure of constant effective growth over the full horizon. Ratios above 1 mean overprediction. No pass threshold or statistical confidence is asserted.

The nonspatial observation model is dL/dt=(g-k)L; dD/dt=kL-delta*D; F=L+eta*D. UTD initialization L=1,D=0 and k=0 gives F=exp(g*t), independent of eta and delta: controls cannot estimate reporter persistence.

Assuming constant per-live-cell brightness and negligible background permits interpretation of g as effective net live growth. Those assumptions have not been validated. CAR killing rates, reporter decay and physical clearance have not been fitted.

Next: decide whether control curvature warrants a different growth/observation law before interpreting any treated-arm fit. Do not silently set reporter decay equal to dead-volume clearance.
