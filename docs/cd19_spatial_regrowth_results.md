# Spatial regrowth pilot: observed results

All 32 fixed cases completed and passed accounting, lineage and exported-geometry audits. Every case was classified as no initial response under the illustrative 75% reduction threshold. This pilot shows incomplete elimination and outgrowth, not remission followed by relapse. No paths were selected or parameters adjusted after seeing results.

| Condition | Mean final targets, dt 0.10 | Mean final targets, dt 0.05 | Max mean-curve difference |
| --- | ---: | ---: | ---: |
| retained_growth | 2115.75 | 2112.25 | 28.75 targets |
| loss_growth | 2235.25 | 2241.25 | 25.75 targets |
| loss_no_growth | 147.25 | 146.00 | 2.75 targets |
| retained_no_growth | 124.25 | 117.00 | 8.00 targets |

Curves include all four seeds per condition. The maximum difference compares the two mean curves at shared observation times. Similar means for the growth arms do not demonstrate timestep convergence. The retained/no-growth arm differs more proportionally; four seeds cannot separate discretization error from Monte Carlo variation. A third timestep, larger cohorts and stronger random coupling would be needed for a convergence study.

| Condition, dt 0.05 | Mean live CAR-T | Mean outside initial box | Mean attempted births | Mean blocked births |
| --- | ---: | ---: | ---: | ---: |
| retained_growth | 20.00 | 20.00 | 3814.25 | 1784.50 |
| loss_growth | 0.00 | 0.00 | 4035.75 | 1924.50 |
| loss_no_growth | 0.00 | 0.00 | 0.00 | 0.00 |
| retained_no_growth | 20.00 | 19.75 | 0.00 | 0.00 |

Retained CAR-T can move out of the initial patch in this open-domain model. Their persistence is not equivalent to continued local access. This is a conditional property of the model and geometry, not evidence that escape causes clinical relapse. Loss of CAR-T and departure from the displayed area are tracked separately. The number of inhibited birth attempts also shows that the spatial extension is not merely a visualization of a well-mixed count curve.

The earlier well-mixed video remains unchanged and has a different illustrative parameter/encounter model. These results cannot quantify a causal spatial effect relative to that cohort. The 3D counterpart is a separate mechanism pilot. Initial target recognition is uniform and fixed; this experiment does not address antigen escape or establish a CD19-specific relapse mechanism.

The initial unoptimized attempt and failed render previews remain preserved. The optimized full pilot used the same scientific settings and seeds; only the build and clearance-boundary audit handling changed. The eight-minute Debug/Release comparison was byte-identical.
