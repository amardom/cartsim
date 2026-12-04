# Synthetic 3D CD19-context target patch

Completed. A computational demonstration of an idealized encounter/elimination experiment. This is not calibrated ALL biology, marrow anatomy, a mobile leukemia model or a clinical response prediction. The cytotoxicity rules are generic effective rules; calling the demo CD19-context does not add molecular CD19 mechanisms.

## What changed

The new spatial_patch_demo executable uses the existing tested motility, swept-sphere collision, attack/release and dead-cell clearance kernels. Only a new initial-condition generator and output driver were added to C++; existing simulation executables retain their behavior. Positions in this video are computed model states, unlike the preceding schematic video.

200 static target spheres (radius 5 um) occupy a jittered 5x5x8 lattice with 16 um spacing. Each coordinate is jittered by at most 0.8 um. Twenty radius-3 um CAR-T start without overlaps in a 90x90x138 um box. The same seed gives identical initial target and effector positions in all scenarios. Targets stay fixed and do not form a mechanically cohesive tumor; no physical tumor breakup is modeled. Death opens space only through the specified excluded-volume reduction.

The domain is unbounded. The initial box is a placement/reference region, not a vessel or reflecting wall. Effectors may leave and return, remain in all simulation outputs, and are counted outside the initial box. There is no influx or artificial reinjection. Retention and field escape therefore contribute to outcomes.

## Predetermined conditions

| Condition | CAR-T speed (um/min) | Attack scale (/contact min) |
|---|---:|---:|
| Reference | 6 | 1 |
| Reduced motility | 1.5 | 1 |
| Lower effective elimination | 6 | 0.25 |

All cases use persistence 2 min, effective q=1, release hazard 1/contact-min and refractory movement interval 0.1 min. Dead targets keep their original volume for 2 min and then lose excluded volume linearly over 4 min. These are illustrative assumptions, not fitted death or efferocytosis parameters. No baseline death, growth, exhaustion, changing antigen, matrix or other cell types are included. Reduced speed is an intervention on motility, not a specified fourfold reduction in encounter rate; contacts emerge from geometry and movement.

Compared with the well-mixed demo, the spatial kernel has different binding assumptions: each effector attacks at most one touching target, but multiple effectors can attack the same target. Effector-effector exclusion is absent after initialization. The two demos are not quantitative equivalents and their endpoint counts must not be interpreted as an isolated effect of adding space.

## Results and numerical diagnostic

48 cases: three conditions x eight paired seeds (7300–7307) x two integration steps (0.05 and 0.025 min), four independent external C++ processes at a time. Designs and executable/source hashes were saved before execution. Video and headline summaries use dt=0.05 min; all conditions use the fixed first seed 7300 for the visual realization. No parameter, initial condition or seed was chosen after inspecting outcomes.

| Condition | Mean alive at 120 min | Mean live contact (CAR-T min) | Mean outside initial box /20 | Mean absolute paired endpoint change on dt halving |
|---|---:|---:|---:|---:|
| Reference | 138.125 | 63.854 | 17.000 | 1.250 |
| Reduced motility | 165.750 | 33.798 | 9.875 | 0.375 |
| Lower elimination | 160.375 | 151.262 | 17.250 | 0.875 |

The observed coarse/fine mean endpoint differences are 0, 0.125 and 0.625 target cells (fine minus coarse). Maximum absolute paired difference is 3 cells. This limited two-step, eight-seed diagnostic does not establish an asymptotic convergence order or global numerical accuracy. The original kernel uses first-order splitting, geometry frozen at step start and deaths committed at step end. Multiple attacks on one target are not independent target deaths. Further refinement is needed before interpreting small effects.

The reduced-motility and lower-elimination conditions both leave more viable targets, but show substantially different accumulated contact exposure. This is a synthetic conditional example, not proof that observations identify mechanisms under realistic tracking/marker errors. High final outside-box counts also show why an experimentally justified boundary and retention model would matter. No comparison of dead-cell clearance laws was performed here, so the figures do not establish a causal benefit from faster clearance.

## Verification

171 GoogleTest pass, including five new tests for initial non-overlap/counts over several seeds, intervention-matched geometry, no killing at zero attack, no killing without movement/initial contact, and invalid input rejection. All 122 Python tests pass, including five new audit tests for conservation, irreversibility, exposure budget and missing rows.

All 48 runs passed completion, timestamp, population conservation and contact-budget checks. All 1,443 exported frames (481 per displayed condition) passed checks for finite positions, stable IDs, stationary target centers, irreversible target states, no reappearance, count consistency and effector-target non-overlap. Effector-effector overlaps are not rejected because that interaction is absent from the kernel. The audit records hashes for every output.

## Video interpretation

VTK sphere glyphs, PBR materials, three lights, slow parallel-camera orbit and exported CAR-T trail segments. Pale teal targets are alive; coral dead targets shrink with simulated radius; gold spheres are CAR-T. A fixed frontal hemisphere is made semi-transparent only for visibility. The initial box wireframe is a reference, not a collision boundary.

The display shows targets plus CAR-T centers within 100 um of the origin; off-screen CAR-T are counted explicitly. Whole-run curves include all cells. The upper panels are single realizations, while the lower curves average eight realizations. Exported states are at 0.25 min intervals; the video displays every second state (0.5 min), without trajectory interpolation. Brief contacts can occur between displayed frames. Planned playback is 12 fps with one-second endpoint holds, approximately 22 seconds at 1920x1080.

## Reproduction

```sh
cmake --build build -j 4
ctest --test-dir build --output-on-failure
python3 python/spatial_patch_campaign.py results/new_spatial_campaign --executable build/spatial_patch_demo
python3 python/render_spatial_patch.py results/new_spatial_campaign results/new_spatial_video
```

Use new output directories. complete.txt is the authoritative run completion marker; run.txt stores the initialization metadata and its initial running status. Campaign manifest status must be complete before rendering. No resume mode is implemented.

## Next discriminating experiment

Before extending this into a marrow model, establish experimental target motion, field boundaries, effector retention and contact/marker observation uncertainty. A subsequent controlled clearance-law comparison can test the geometric opening mechanism while holding initialization and attack rules fixed. The present deliverable supplies a spatial demonstration, not a validated explanation of pediatric treatment failure.
