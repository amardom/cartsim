# Synthetic encounter and elimination demonstration

Completed. This is a same-model simulation and estimation demonstration, not experimental validation or a clinical failure classifier.

## Fixed design

128 trajectories: four scenarios, 32 paired seeds each (7300–7331), four concurrent external C++ processes. Every trajectory has 200 targets, 20 effectors, volume 1,000,000 um3, duration 120 min, sampling 1 min and separation rate 1/contact-min. All populations and rates are assumed. No proliferation, baseline death, effector loss/expansion, exhaustion, antigen evolution, spatial structure or marker delay is represented. This well-mixed demo does not visualize a spatial marrow microenvironment.

The four configurations (beta in um3/min, k in /contact-min, uniform unitless q) are reference (1000,1,1), fewer encounters (250,1,1), lower effective elimination (1000,0.25,1) and recognition-equivalent (1000,1,0.25). They were fixed before the successful campaign.

## Estimation and results

The analysis receives exact identities and all event histories. It pools M / integral(E_free*N_free/V dt) to estimate beta and D / contact-pair-minutes to estimate the uniform effective elimination hazard h=k*q. The latter estimate does not receive the generating q or k. Source metadata and generating values are used separately for execution checks and plotting reference values. Rates are not estimated from target counts alone. No held-out prediction or blinded mechanism-classification accuracy is assessed here.

| Scenario | Estimated beta (95% MC interval) | Estimated h (95% MC interval) | Mean targets alive at 120 min |
|---|---:|---:|---:|
| reference | 1014.57 [995.82, 1033.02] | 0.9977 [0.9649, 1.0292] | 64.00 |
| fewer_encounters | 247.12 [239.51, 254.72] | 1.0017 [0.9558, 1.0500] | 149.31 |
| lower_effective_elimination | 1012.98 [991.28, 1035.77] | 0.2511 [0.2387, 0.2642] | 130.94 |
| recognition_equivalent | 1012.98 [991.28, 1035.77] | 0.2511 [0.2387, 0.2642] | 130.94 |

Intervals are pointwise percentile intervals from 2,000 whole-run bootstrap resamples, fixed seed 9102. They describe Monte Carlo variation across simulated runs, not donor heterogeneity, model uncertainty or confidence in a biological explanation. The trajectory bands are 10–90% run ranges, not confidence intervals. No parameter or seed was adjusted after seeing the results.

All 128 outputs passed independent event replay and final-state checks. The equivalent pair passed 96 exact file-hash comparisons across events, counts and effector outputs (32 seeds × 3 files). These matches illustrate the model identity k*q, not biological equivalence. More trajectories or compute cannot resolve this structural ambiguity. Independent functional constraints are needed to interpret k and q separately; CD19 fluorescence is not q.

## Interpretation and experimental requirements

Under an explicit constant-rate, well-mixed model with complete observations, the software can separate reduced encounter intensity from reduced effective elimination during observed contact. We can quantify stochastic variability and demonstrate a remaining recognition/killing ambiguity. With experimental data we would first establish target identity, contact definition, marker timing and censoring, then develop and verify the matching observation model before fitting or making held-out predictions. We cannot claim the only remaining task is access to data or compute.

## Reproduce

```sh
python3 python/cd19_collaboration_demo.py results/my_new_demo --executable build/coculture_demo --workers 4
```

The output directory must be new. manifest.json freezes design, source and executable hashes before execution and records output hashes on completion. runs.json retains counts, integrated exposures, curves and source hashes; summary.json retains pooled estimates and intervals. The demo has no resume mode; incomplete results must not be presented as complete.

Figures: mechanism_demo.png and identifiability_demo.png in results/cd19_collaboration_demo_20261029_v2.

Checks: C++ build and 166 GoogleTest passed; all 117 Python tests passed, including four new tests for pooling exposures, absent exposure, impossible events and incomplete/duplicate cohorts. No C++ code changed.
