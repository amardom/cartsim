# First real-data annotation pilot

Completed. This is a technical observability/development exercise using BEHAV3D CART-ALL Exp28, not a calibrated model comparison or an expert ground-truth dataset.

## Fixed data subset and source labels

Six consecutive stored timepoints 0–5 span 0–14.2358 min, with true acquisition timestamps. All four signal channels were read at stored level zero in the same fixed crop: z[0:30], y[0:256], x[0:256]. The 24 uint16 arrays have shape 30x256x256. No killing event was selected to make a result look favorable.

Shallow embedded Imaris metadata connects the object CD4Tcell to source channel 0 and CD8Tcell to channel 1, both with tracking enabled. The object Leukemia uses derived channel 6 with tracking disabled. The map is exported in data/cd19/behav3d_embedded_channel_map.json. These are processing labels, not independent confirmation of dye identity, segmentation correctness or target identity. They resolve a source-provenance question but do not justify calling every channel-2 signal object a leukemic target.

## What was annotated

A convenience sample comprises one relatively isolated channel-0 signal object (C0_A) and two channel-2 signal objects (C2_B and C2_C). Starting positions were selected for a technical review, not randomly, and are not representative population samples. Coordinates, timestamps, detector status, reviewer provenance and uncertainty labels are exported in behav3d_annotation_pilot.csv. All rows are explicitly unusable for biological model fitting at this stage.

Automatic proposals use 3D Gaussian smoothing (sigma 1 voxel), fixed intensity threshold, connected components of 30–3000 voxels and centroid association within 12 voxels. A competing-candidate distance margin below 3 voxels is flagged. This simple nearest-centroid proposal is not a validated general tracker and may re-associate after gaps. The original proposals are preserved separately from revised proposals and visual review.

The assistant inspected XY and XZ maximum-projection crops, rather than claiming expert cell typing or exhaustive slice-level review:

- C0_A: the signal remains visible in frames 1–3, although the initial 3000-intensity detector misses it. That failure is not evidence of CAR-T loss. A revised 2000 threshold recovers proposals in all six frames with visually consistent signal continuity.
- C2_B: the proposed association is visually consistent across the six crop views. It remains an unresolved signal-object identity, not a confirmed leukemic cell.
- C2_C: neighboring signals make the association uncertain; later frames are flagged identity_ambiguous rather than accepted as a confirmed trajectory.

The threshold change was made after viewing the same sequence. These frames are now development data and cannot count as independent validation of detector accuracy. Three objects cannot establish sensitivity, specificity, tracking accuracy or biological mechanism.

## What this changes for the model bridge

Real observation failure is now concrete: a visible object can be missed by a threshold, while a detected object can have an ambiguous identity. Neither missing detection nor an apparent neighbor is automatically effector loss, target death or contact. The simulator's exact-history estimator must not ingest these proposals as complete biological event histories.

No contact or death was confirmed in this pilot. That means none was annotated with sufficient evidence; it does not imply no event occurred. Marker timing, cell type and 3D surface relations need a separate uncertainty-aware annotation protocol. Stored snapshots are separated by roughly three minutes, leaving potential short events unobserved.

## Artifacts and checks

Tracked small artifacts: embedded channel map, 18-row reviewed annotation table, issue registry and pilot manifest under data/cd19. Raw volumes, baseline/revised proposals, original processing metadata and read-only exploration scripts remain under ignored raw/results directories. Image displays use fixed per-object/channel scales only for review; analysis arrays remain unchanged.

Source SHA-256, all 24 array shapes/dtypes, coordinate bounds, unique object/frame keys and timestamp ordering passed consistency checks. Contact/death columns remain not_assessed. This is annotation/data-integrity verification, not biological validation. No C++ model, rates or synthetic results changed.

## Next bounded step

Use the source T-cell tracks as an independent processing comparison on an explicitly NEW consecutive window or region, with manual uncertainty-aware review and no threshold retuning after evaluation. For target identity, inspect how derived channel 6 was produced before linking channel-2 objects to leukemia. Quantitative contact/death fitting remains gated on those checks; do not add biological mechanisms to compensate for tracking errors.
