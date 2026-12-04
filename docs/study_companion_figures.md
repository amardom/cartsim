# Scientific companion figures

Two standalone PNG figures accompany the corresponding synthetic videos. They are independent deliverables, not a combined slide deck or delivery package. `plot_study_companion.py` verifies the complete underlying study before plotting and saves a figure manifest with source/data/image hashes and exact numerical summaries. No simulation or video was modified.

## Antigen coverage

`antigen_residual_cohort.png` asks what remains after broader antigen targeting. It represents the completed 192-case design: both fixed compositions, A/B/ideal OR, 16 paired seeds and dt=0.05/0.025 min. Mean curves use the same policy colours as the video; solid lines and 10–90% seed bands use dt=0.05, dashed lines dt=0.025. Bands describe seed variation, not confidence intervals.

Stacked bars partition mean survivors at 120 min into uncovered and recognizable groups. The coloured labels give surviving recognizable cells over the initially eligible population, avoiding misleading absolute comparisons between the 100-cell and 150-cell eligible groups. Paired contrast panels show individual dt=0.05 seed differences and mean/pointwise Monte Carlo bootstrap intervals at both steps. The two compositions change several class counts, so they do not isolate one biological factor. Eligible survival alone does not establish which encounter/attack/horizon mechanism limits elimination. No real-product or patient prediction is implied.

## Response and regrowth

`response_regrowth_cohort.png` asks whether an initial response persists when effectors are lost. Eight panels show 20/80/200/400 initial effectors with retention or loss: all eight fine-step trajectories and the means at dt=0.05 and 0.10 min. The reference conditions shown in the video retain their teal/pink/blue colours. The logarithmic count transform includes zero, and response/rebound thresholds are marked.

The figure represents 128 primary runs in the curves and explicitly describes the 16 no-growth controls. The E=200 loss callout refers to seven of eight paired seed labels classifying as response/regrowth at both timesteps; this is not pathwise convergence. Residual cases remain horizon-censored. Captions note timestep disagreements, Monte Carlo uncertainty, open-domain escape, the full-size birth approximation and absent CAR-T–CAR-T exclusion. Rates and outcomes are synthetic, with no clinical dose recommendation.

## Export

Both images are 3200 x 2000 PNGs (200 dpi), individually checked for legibility and layout. They retain all cases in the stated summaries; no favourable trajectories were selected. The original studies passed independent evidence checks again. The project build and all 221 core GoogleTests pass; no C++ model code changed.

```bash
python3 python/plot_study_companion.py antigen results/antigen_coverage_study_20261029 results/antigen_companion_image_20261030
python3 python/plot_study_companion.py regrowth results/spatial_dose_persistence_20261030 results/regrowth_companion_image_20261030
```
