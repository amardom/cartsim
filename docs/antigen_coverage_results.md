# Full synthetic A/B/OR coverage study

Completed. This report evaluates the design fixed in docs/antigen_coverage_video.md. Abstract fixed antigen labels; no calibrated CD19/CD22 biology, actual dual-CAR product or clinical relapse model.

192 cases: two mixtures, three strategies, 16 paired seeds and two timesteps. First seed 7300 and balanced mixture were selected for the video before this campaign. Both mixture results are retained.

## Final survival by initial antigen class

| Mixture | dt | Strategy | Mean alive | A-only | B-only | Both | Neither |
|---|---:|---|---:|---:|---:|---:|---:|
| balanced | 0.05 | A | 172.000 | 36.812 | 50.000 | 35.188 | 50.000 |
| balanced | 0.05 | B | 171.000 | 50.000 | 35.062 | 35.938 | 50.000 |
| balanced | 0.05 | OR | 154.625 | 34.875 | 35.125 | 34.625 | 50.000 |
| balanced | 0.025 | A | 172.500 | 37.000 | 50.000 | 35.500 | 50.000 |
| balanced | 0.025 | B | 170.938 | 50.000 | 35.125 | 35.812 | 50.000 |
| balanced | 0.025 | OR | 154.938 | 35.375 | 34.625 | 34.938 | 50.000 |
| overlap_rich | 0.05 | A | 155.812 | 17.750 | 25.000 | 88.062 | 25.000 |
| overlap_rich | 0.05 | B | 154.438 | 25.000 | 17.500 | 86.938 | 25.000 |
| overlap_rich | 0.05 | OR | 146.438 | 17.875 | 17.625 | 85.938 | 25.000 |
| overlap_rich | 0.025 | A | 154.438 | 17.812 | 25.000 | 86.625 | 25.000 |
| overlap_rich | 0.025 | B | 154.812 | 25.000 | 17.500 | 87.312 | 25.000 |
| overlap_rich | 0.025 | OR | 147.000 | 17.750 | 18.000 | 86.250 | 25.000 |

## Paired elimination contrast

Positive values mean additional elimination with ideal OR, relative to the named single-label strategy. Intervals describe seed-level Monte Carlo variation only, not biological uncertainty.

| Mixture | dt | Versus | Mean additional elimination | Pointwise 95% MC interval |
|---|---:|---|---:|---:|
| balanced | 0.05 | A | 17.375 | [13.875, 21.125] |
| balanced | 0.05 | B | 16.375 | [14.062, 18.688] |
| balanced | 0.025 | A | 17.562 | [14.062, 21.062] |
| balanced | 0.025 | B | 16.000 | [13.625, 18.375] |
| overlap_rich | 0.05 | A | 9.375 | [6.438, 12.875] |
| overlap_rich | 0.05 | B | 8.000 | [5.750, 10.250] |
| overlap_rich | 0.025 | A | 7.438 | [4.312, 11.062] |
| overlap_rich | 0.025 | B | 7.812 | [6.000, 9.750] |

## Timestep diagnostic

| Mixture | Strategy | Fine minus coarse mean alive | Mean absolute paired change | Largest paired change |
|---|---|---:|---:|---:|
| balanced | A | 0.500 | 1.375 | 5 |
| balanced | B | -0.062 | 0.688 | 5 |
| balanced | OR | 0.312 | 1.688 | 4 |
| overlap_rich | A | -1.375 | 2.250 | 7 |
| overlap_rich | B | 0.375 | 1.750 | 6 |
| overlap_rich | OR | 0.562 | 1.812 | 6 |

This is a two-step finite diagnostic, not asymptotic convergence certification. No numerical acceptance threshold was prespecified for this new experiment. Paired contrast values at both timesteps should be inspected before drawing small-effect conclusions.

## Interpretation limits

Recognizing either label broadens the eligible target set by construction. A positive contrast quantifies a conditional consequence of that idealized rule; it does not discover a new biological mechanism or establish that a real dual-CAR product is superior. Double positives receive no extra attack hazard. Antigen-negative cells remain mechanical obstacles, and pre-existing heterogeneity is not treatment-induced antigen loss. Antigen labels are stable, q is binary and no antigen-specific adhesion or product fitness cost is modeled.

Static target geometry, open-boundary effector departure, finite horizon and stochastic trajectory divergence also influence outcomes. Multiple effectors may attack one target; effector-effector exclusion is absent. The video shows one realization with cohort means and per-class fractions, not average trajectories. Source data and assumptions must accompany any presentation.

## Independent verification

All 192 output audits completed; 3852 recorded source-file hashes were rechecked. All final overall/class means and paired differences/4000-resample bootstrap intervals were independently recomputed from saved outputs. 2886 exported VTP frames passed the campaign identity, state, class-count and collision checks.

Source manifests are unchanged. New report artifacts record their hashes separately. Existing previous videos were not overwritten.
