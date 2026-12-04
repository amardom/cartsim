# Residual regrowth: synthetic cohort results

All 128 fixed cases completed and passed independent replay. Rates, seeds and outcome thresholds were frozen before execution. No targets were externally added, no effector expansion was used, and no trajectory was selected for presentation.

| Condition | No initial response | Extinction without regrowth | Residual / censored | Response then regrowth |
| --- | ---: | ---: | ---: | ---: |
| retained_effectors | 0 | 32 | 0 | 0 |
| moderate_effector_loss | 2 | 3 | 5 | 22 |
| fast_effector_loss | 18 | 0 | 0 | 14 |
| no_target_growth | 0 | 2 | 30 | 0 |

Each row includes all 32 seeds. These are outcomes under assumed constant rates, not clinical relapse probabilities. Faster effector loss can prevent initial response rather than produce response followed by regrowth. The no-growth control cannot regrow; preserved effectors eliminate all targets in this particular parameter setting. The results verify that these mechanisms produce different simulated histories; they do not establish which mechanism occurs in patients.

The video shows all runs through medians and pointwise 10–90% bands, with outcome counts from exact event paths. Different runs can determine a median at different times; the median curve is not an individual cell history. No spatial trajectories are reconstructed. Full machine-readable provenance remains in the campaign and render manifests under ignored local results.
