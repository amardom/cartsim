# What remains after broader antigen targeting?

This standalone 3D video asks which cells remain alive when recognition expands from antigen A or B alone to ideal recognition of either label.

## What the viewer sees

The three panels use the same initial target map, geometry, effector dose and attack scale. Cell colours represent fixed A-only, B-only, double-positive and double-negative profiles. The live-cell counters separate:

- **Uncovered survivors:** cells with no recognised label under that panel's policy.
- **Recognizable survivors:** eligible cells still alive at the displayed time.

Each counter gives the surviving number over the initial number in that recognition group. A and B each initially recognise 100 cells in the balanced mixture; OR recognises 150. Thus a larger absolute number of recognizable survivors under OR must not be mistaken for a worse within-group elimination rate. Empty eligible groups are labelled rather than divided by zero.

The 3D positions and large counters show the predetermined seed 7300. The curves and lower-right table use all 16 seeds at dt=0.05 min. The table gives surviving recognized cells over initial eligible cells and the associated survival percentage. The full underlying study retains 192 cases, two mixtures and two timesteps; it is unchanged. The movie presents the balanced mixture fixed for the original visualization, not a newly selected favourable replicate.

## Data-supported takeaway

At 120 minutes, the balanced-mixture OR mean has 154.625 live cells: 50 uncovered and 104.625 recognizable survivors out of 150 initially eligible cells (69.75% survival within that group). A and B retain means of 172 and 171 total cells, respectively. These are whole-seed Monte Carlo summaries under assumed rules, not patient probabilities.

**Broader recognition helps; recognizable tumor cells still survive.**

The survivor partition does not identify why eligible cells remain alive. Insufficient encounters, incomplete contact-mediated elimination, departure from the open patch and the finite horizon can all matter. No individual mechanism is inferred solely from these counts. Eligibility is binary and fixed, not a measured antigen density. There is no antigen evolution, target proliferation, acquired resistance or relapse in this experiment; ideal OR is not a calibrated engineered dual-CAR product.

## Presentation and verification

The opening frame is held for three seconds. Subsequent samples through 20 simulated minutes use two output frames per source; later samples retain the original cadence. The final takeaway remains visible for four seconds. At 12 fps this gives 363 frames, or 30.25 seconds, in 1920 x 1080. The time shown is always simulation time. No trajectories are interpolated. Translucency remains a viewing aid and does not change state or physics.

`render_antigen_patch.py` retains the existing mode guards: scientific video output requires the complete study; smoke and verification data can only produce labelled previews. It independently checks the full campaign before rendering, preserves its source data and writes a new render manifest with source/data/video hashes and the final recognition-group partition. Existing earlier videos are not overwritten.

Eight additional Python tests check policy-specific grouping, OR denominators, missing classes, invalid counts, unchanged source arrays, total timeline and later playback cadence. All 221 GoogleTest and 243 Python tests passed. No C++ model code changed for this revision.

```bash
python3 python/render_antigen_patch.py results/antigen_coverage_study_20261029 results/antigen_residual_video_20261030
```
