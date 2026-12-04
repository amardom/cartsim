# Spatial dose and persistence: complete synthetic study

All 144 predeclared cases completed and passed independent audits. No scientific rates, seeds, geometry or criteria were changed to obtain a desired trajectory. No trajectory or dose has been selected for a video.

Response: ≤50 targets; rebound: ≥100 sustained for 20 minutes; initial burden 200. These are computational thresholds, not clinical criteria.

| Condition | dt (min) | No response | Extinction | Residual/censored | Response then regrowth | Mean final burden |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| dose_20_retained | 0.10 | 8/8 | 0/8 | 0/8 | 0/8 | 2135.50 |
| dose_20_retained | 0.05 | 8/8 | 0/8 | 0/8 | 0/8 | 2124.75 |
| dose_20_loss | 0.10 | 8/8 | 0/8 | 0/8 | 0/8 | 2247.62 |
| dose_20_loss | 0.05 | 8/8 | 0/8 | 0/8 | 0/8 | 2231.62 |
| dose_80_retained | 0.10 | 8/8 | 0/8 | 0/8 | 0/8 | 1059.00 |
| dose_80_retained | 0.05 | 8/8 | 0/8 | 0/8 | 0/8 | 1096.88 |
| dose_80_loss | 0.10 | 8/8 | 0/8 | 0/8 | 0/8 | 1520.50 |
| dose_80_loss | 0.05 | 8/8 | 0/8 | 0/8 | 0/8 | 1531.88 |
| dose_200_retained | 0.10 | 0/8 | 1/8 | 6/8 | 1/8 | 35.12 |
| dose_200_retained | 0.05 | 0/8 | 0/8 | 8/8 | 0/8 | 48.75 |
| dose_200_loss | 0.10 | 0/8 | 0/8 | 1/8 | 7/8 | 322.50 |
| dose_200_loss | 0.05 | 0/8 | 0/8 | 0/8 | 8/8 | 271.00 |
| dose_400_retained | 0.10 | 0/8 | 8/8 | 0/8 | 0/8 | 0.00 |
| dose_400_retained | 0.05 | 0/8 | 8/8 | 0/8 | 0/8 | 0.00 |
| dose_400_loss | 0.10 | 0/8 | 7/8 | 1/8 | 0/8 | 1.62 |
| dose_400_loss | 0.05 | 0/8 | 7/8 | 1/8 | 0/8 | 5.00 |
| dose_400_loss_no_growth | 0.10 | 0/8 | 8/8 | 0/8 | 0/8 | 0.00 |
| dose_400_loss_no_growth | 0.05 | 0/8 | 8/8 | 0/8 | 0/8 | 0.00 |

| Condition | Same outcome at both timesteps | Regrowth at both timesteps | Mean fine-minus-coarse final burden |
| --- | ---: | ---: | ---: |
| dose_20_retained | 8/8 | 0/8 | -10.75 |
| dose_20_loss | 8/8 | 0/8 | -16.00 |
| dose_80_retained | 8/8 | 0/8 | 37.88 |
| dose_80_loss | 8/8 | 0/8 | 11.38 |
| dose_200_retained | 6/8 | 0/8 | 13.62 |
| dose_200_loss | 7/8 | 7/8 | -51.50 |
| dose_400_retained | 8/8 | 0/8 | 0.00 |
| dose_400_loss | 6/8 | 0/8 | 3.38 |
| dose_400_loss_no_growth | 8/8 | 0/8 | 0.00 |

Some seed/condition pairs show response followed by regrowth at both tested timesteps. This establishes that the implemented spatial assumptions can generate the signature without cell injection. It does not establish pathwise convergence, a clinical relapse mechanism or an optimal dose.

Eight seeds provide broad Monte Carlo uncertainty. Reported fractions describe model runs, not patients. Initial placements are coupled by nested effector prefixes; timestep paths do not share full common-random-number coupling. Retained effectors can leave the open domain. High-dose motion neglects CAR-T–CAR-T exclusion, and changing dose also changes birth-placement constraints. Instantaneous full-size births and fixed parents remain effective geometric rules. No antigen evolution, clinical calibration or efficacy prediction is claimed.

The no-growth control is an accounting/mechanism control, not an experimental treatment arm. Both success and failure outcomes remain in the denominators. Incomplete cases would prevent this report from being produced.

## Artifacts and verification

The complete report and figures are generated under `results/spatial_dose_report_20261030/`; the campaign and checkpoints are under `results/spatial_dose_persistence_20261030/`. The report re-audits every case, verifies source hashes and checks aggregate and initial-geometry pairing evidence. See [predeclared design and limitations](cd19_spatial_dose_study.md).

All 221 GoogleTest and 225 Python tests passed. The C++ suite also passed AddressSanitizer and UndefinedBehaviorSanitizer, with a separate audited eight-minute high-dose CLI run. Twelve legacy output files remained byte-identical. Historical coverage percentages have not been recomputed for this increment. No new video or trajectory selection accompanies this report.
