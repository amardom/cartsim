# Spatial residual regrowth: mechanism pilot and 3D counterpart

This is a separate synthetic spatial experiment, not a calibrated spatial reconstruction of the earlier well-mixed cohort. The videos are complementary views of model capability. Differences between them do not isolate a causal spatial effect: the effective encounter model and illustrative growth/loss rates differ.

## Implemented mechanism

`SpatialRegrowth` wraps the existing synthetic open 3D patch: 200 radius-5-um targets and 20 radius-3-um effectors, speed 6 um/min, persistence 2 min, attack rate 1/contact-minute, contact-release rate 1/contact-minute and 0.1-minute refractory period. Recognition stays at one. No target injection, antigen evolution, effector expansion, immune exhaustion or measured CD19-density conversion is used.

Each live-at-start target that survives a step attempts division with probability `1-exp(-g*dt)`. At most one daughter is permitted per parent per step; newborns cannot divide immediately. A full-size daughter is placed 10.0000001 um from its fixed parent in the first collision-free of 32 isotropic trials. The daughter inherits recognition and founder identity. Positions are checked against all extant target/debris spheres and living effectors. Failed placement suppresses this attempt and is counted. Parents never move to accommodate a birth. Sequential attempts use stable parent-ID order; this and the finite direction search are model approximations, not a mechanical equilibrium solver.

This effective full-size birth rule increases occupied volume instantaneously. It does not model growth through a cell cycle, volume-conserving cytokinesis, pushing, tissue mechanics or mobile leukemia cells. Birth restriction by crowding is an assumed rule, not a measured marrow effect.

Effector loss times are sampled from independent exponential clocks. Combat is split at loss times; lost effectors stop moving/attacking and are removed from the active geometry. A retained effector can still leave the initial patch or camera view. Neither departure is labelled cell loss. CAR-T–CAR-T exclusion and exclusive target binding remain absent.

Combat, clearance and births use first-order operator splitting. Deaths win over births in a step. Debris holds its volume for 2 min and shrinks linearly in volume over 4 min. With growth/loss disabled, the wrapper preserves the legacy trajectories exactly. Resource caps fail explicitly, without becoming biological carrying capacities.

## Fixed pilot

Four seeds (7300–7303), two timesteps (0.10 and 0.05 min), four factorial conditions and 720 minutes give 32 runs. Growth and effector-loss rates, when enabled, are both log(2)/120 per minute. Conditions are retained/growth, loss/growth, loss/no-growth and retained/no-growth. These are assumed rates. Four seeds and two timesteps provide a numerical pilot, not demonstrated convergence or a statistical biological study. Both timesteps remain visible in the report/video, even if they disagree.

Seed 7300 and dt=0.05 were fixed for visualization before the pilot. Frames export actual computed positions every 2 min; the video uses every second frame. Curves show all four seeds for both timesteps. No path is selected for a dramatic response. No initial response is a distinct outcome: a trajectory that only grows is not described as relapse after remission.

The same illustrative response/rebound thresholds as the well-mixed classifier are applied to the solver count grid: at most 25% of initial burden, then at least 50% sustained for 20 min. They are not clinical response, MRD or relapse criteria.

## Verification and provenance

Twelve added GoogleTests cover zero-rate compatibility, lineage/recognition inheritance, no immediate daughter cascade, dead/empty populations, collision-free birth placement, crowding inhibition, irreversible loss, caps, reproducibility and analytic one-step birth/loss probabilities. Eight added Python tests cover independent audit and corrupted evidence; five renderer tests cover guards, lost/offscreen effectors and numeric labels. The auditor checks event/count accounting, lineage, parent viability, daughter placement against historical target/debris geometry, endpoint states, and all exported frame identities/radii/target–target and target–effector gaps. It does not independently reconstruct every attack contact or motion segment between exports.

A 1e-7-minute boundary tolerance handles floating-point accumulation at the exact six-minute clearance endpoint. Within that window either dead or removed is accepted; radius is checked through volume fraction. This tolerance does not admit overlaps or resurrection of a living target. Debug and Release outputs were byte-identical for an eight-minute technical case. The initial unoptimized pilot was stopped, preserved and replaced after correcting this audit-boundary treatment; no scientific parameters or seeds were changed.

The optimized pilot records source/executable hashes, failed logs and complete-case audits. The renderer re-audits all 32 cases and checks summary/evidence consistency before producing a video. Outputs are under ignored `results/`. No fit to patient or experimental observations is claimed.

```bash
python3 python/spatial_regrowth_study.py results/spatial_regrowth_pilot_release_20261029 --executable build-spatial-release/spatial_regrowth_demo --workers 4
python3 python/render_spatial_regrowth.py results/spatial_regrowth_pilot_release_20261029 results/spatial_regrowth_3d_video_20261029
```

## Visual conventions

Teal spheres are surviving original targets; violet spheres are descendants. Brief violet parent–daughter links indicate lineage, not movement. Coral spheres are dead targets undergoing the specified clearance. Gold spheres/trails show computed CAR-T positions. Front-side targets are made translucent for visibility without changing physics. The initial placement box is a reference, not a boundary. Effectors outside the 135-um display radius are counted explicitly. A fixed camera scale and the same camera motion apply to every panel. The fourth factorial condition appears in the population curves, with three conditions shown spatially.
