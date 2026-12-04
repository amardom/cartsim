# Spatial response/regrowth video

The video illustrates three conditions from the completed 144-case dose/persistence study: E=200 retained, E=200 with loss, and E=400 retained as an extinction reference. They are synthetic assumed-rate cases, not clinical treatment comparisons. The full study and no-growth control remain in the accompanying [results report](cd19_spatial_dose_results.md).

## Disclosed selection

This is an outcome-conditioned illustration, chosen after the cohort was analysed. It is not presented as an unselected random replicate. The fixed rule is the lowest numeric seed with E200-loss regrowth at both timesteps, E200-retained residual disease at the fine timestep, and E400-retained extinction at both timesteps. Seed 7400 qualifies first. The frame-source manifest records the complete eligible-seed list and the rule. No scientific parameters, geometry or response thresholds were adjusted for the video.

At the fine timestep the selected E200-loss case responds at about 18.7 minutes, reaches a nadir of 11 live targets, and confirms sustained regrowth at about 671.65 minutes, ending with 146 targets. Its retained counterpart ends with 31 targets and remains censored without confirmed regrowth by 720 minutes; this is not a claim of cure. The E400-retained reference reaches extinction at about 44.35 minutes.

For context, all eight fine-timestep E200-loss cases show response/regrowth, and seven of the eight seed pairs do so at both tested timesteps. All eight fine E200-retained cases remain residual/censored. All eight E400-retained cases reach extinction at both timesteps. Those cohort frequencies are shown alongside the animation. The eight-run means at both timesteps and the illustrated fine-timestep path appear below each panel. Means are not used to classify response.

## Verified frame reruns

`prepare_spatial_dose_video.py` re-audits all 144 original cases and checks the original executable hash. Three deterministic reruns export computed positions every two minutes at dt=0.05. All seven original evidence files per case must remain byte-identical, including counts, events, lineage, initial placement and metadata (21 file comparisons total). Exported frame geometry is independently audited and classifications must match. The source manifest records full hashes and failure status; original campaign data is not overwritten.

`render_spatial_dose.py` verifies the cohort and frame sources again. `GrowthScene` supports the actual 200/400 effector identities, including trajectories above the original twenty cells. Effectors outside the 135-um display radius are hidden and explicitly counted. A common parallel camera scale of 145 um keeps that display sphere within every viewport. Front-side targets are partly transparent for visibility without changing physics. Violet links indicate parent–daughter lineage, not cell movement.

## Playback

The video changes playback speed to make the initial response, residual interval and late regrowth readable. Simulation time and the variable-speed label remain visible. It uses exported frames from 0–60 min every 2 min, 66–480 every 6 min, and 482–720 every 2 min, with extra start/end holds. There is no invented spatial interpolation. At 12 fps the specified playback has 421 frames (about 35.08 seconds), 1920 x 1080 resolution.

Stage badges use the exact independently audited event-path classification times. The regrowth badge appears only after the sustained-20-minute criterion is confirmed; residual cases are never labelled extinction. Response/rebound thresholds are computational definitions (50 and 100 live targets out of 200), not clinical remission/relapse criteria.

```bash
python3 python/prepare_spatial_dose_video.py results/spatial_dose_persistence_20261030 results/spatial_dose_video_sources_20261030 --executable build-spatial-release/spatial_regrowth_demo
python3 python/render_spatial_dose.py results/spatial_dose_persistence_20261030 results/spatial_dose_video_sources_20261030 results/spatial_response_regrowth_video_20261030
```

Eight added Python tests cover seed selection, both-timestep qualification, failure without a qualifying illustration, unchanged core evidence, monotone playback/duration, stage confirmation, censoring and trails for effectors above ID 20. The original edition passed 221 GoogleTest and 233 Python tests. No C++ model code changed for this visualization. Historical coverage figures have not been remeasured.

## Revised opening for legibility

The slower-opening edition preserves the same 221 exported source indices, all cell positions/radii/identities, trajectories, counts, cohort frequencies and selection rule. The first frame is held for 3 s. Subsequent two-minute snapshots through 20 min are held for 0.75 s each; snapshots from 22–60 min for 5/12 s each. Playback after 60 min is unchanged. The revised timeline has 533 frames at 12 fps (44.4167 s). The original 421-frame, 35.0833-s MP4 remains separately preserved.

Early CAR-T surface opacity is 0.35 and trail opacity 0.08 through 20 min, to reduce occlusion of targets and death events. Both increase gradually to the original surface opacity 1.0 and trail opacity 0.35 by 60 min. No cell is filtered out by this change; physical sphere radii and the existing explicit outside-view cutoff are unchanged. The labels identify translucency as a viewing aid, not a biological state. Target transparency retains its original display rule.

Two additional Python tests verify unchanged later timing, total duration, restoration of the original style and preservation of geometry/counts when opacity changes. The complete suite passes 221 GoogleTest and 235 Python tests. The shared renderer exposes actor references without changing its default appearance. The revised MP4 is saved under `results/spatial_response_slow_opening_20261030/`; all original source data and the earlier video remain intact.

```bash
python3 python/render_spatial_dose.py results/spatial_dose_persistence_20261030 results/spatial_dose_video_sources_20261030 results/spatial_response_slow_opening_20261030
```
