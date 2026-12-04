# Fixed-detector evaluation on a new real-image window

Completed. The frozen plan is data/cd19/new_window_annotation_plan.json. Development frames 0–5 were excluded from the new evaluation pixels; parameters and final development centroids were saved before reading frames 6–11. This is an adjacent-window check in one acquisition, not independent biological validation.

## What was fixed and checked

Same stored crop z[0:30], y[0:256], x[0:256]; channels 0 and 2. Six evaluation times span 17.1007–31.3632 min. Thresholds remain channel 0=2000 and channel 2=5000, Gaussian sigma=1, component size 30–3000 voxels, maximum centroid step 12 voxels and ambiguity margin 3 voxels. No post-evaluation threshold tuning occurred.

The extracted signal-proposal helper has four synthetic tests: known centroid/component size, missing/ambiguous association, visible low signal missed by a threshold and invalid-input rejection. These verify algorithm rules, not real-image accuracy.

## Comparison with embedded Imaris processing

The source CD4Tcell object provides SurfaceModel, SurfaceModelInfo, SurfaceTimeOffset and Track tables. Object IDs were linked through the original TrackObject/Track tables, with time IDs and surface counts checked. Imaris centroids are physical world coordinates. Our voxel centroids were transformed using `ExtMin+(voxel+.5)*extent/valid_dimensions`, with axes explicitly reversed from zyx to xyz. This uses embedded/resampled image geometry, not an independently verified optical calibration.

C0_A has a candidate in all six new frames. Its nearest source surface belongs consistently to track 1000000009. The centroid discrepancies range from 0.188 to 0.574 um (median approximately 0.362 um). Small agreement with this processing reference is encouraging for this object but is not sub-voxel localization accuracy against ground truth. Both segmentations use the same images and may share errors.

The isolated C2_B association is visually consistent in XY/XZ crops but remains an unresolved signal-object identity. C2_C retains the identity ambiguity inherited from the development region; detecting it later does not retrospectively confirm its original identity. All reviewed rows remain unusable for biological parameter fitting.

No population-wide sensitivity/specificity, tracking accuracy, contact duration or death timing is claimed from three convenience objects. No confirmed contacts/deaths were annotated; that is not evidence that none occurred.

## Channel Leukemia: what is and is not resolved

The embedded object named Leukemia uses source channel 6 and has tracking disabled. The channel's Description is unspecified; the inspected channel/group attributes and available README do not provide a reproducible construction formula. Consequently, neither a channel-2 object nor a derived-channel-6 object is automatically a verified individual leukemic target. No subtraction/masking formula has been guessed from intensity similarities.

Until construction and identity are documented or independently annotated, target-specific killing/escape rates remain gated. This limitation does not prevent inspection of T-cell motion but prevents treating provisional signal-object tracks as complete target event histories.

## Important timestamp semantics

The Imaris Time table has fields named Birth and Death. Their Birth values divided by 10^9 match all 480 frame elapsed timestamps. These are frame time intervals, NOT observed cellular birth/death events. They must not be used to estimate proliferation or cytotoxicity. This correspondence was checked against the separate TimeInfo timestamp strings.

## Artifacts and next step

Tracked: frozen plan, embedded channel map, 18-row reviewed reserved-window CSV and summary manifest under data/cd19. Raw volumes/Imaris tables and exploratory scripts remain ignored raw/results evidence. Plan, module, source-array and reviewed-annotation SHA-256 records are retained.

Next: establish target identity and a reproducible relation between signal channels and target/death markers, using documented source processing or an independently annotated small dataset. The observation-to-model bridge remains incomplete; the biological simulator was not recalibrated or modified to compensate for detector behavior.
