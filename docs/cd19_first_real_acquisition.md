# First real CD19/ALL acquisition: technical intake

Completed inspection. Decision: select BEHAV3D CART-ALL Exp28 for an initial image-ingestion and annotation pilot. Do not yet use it to estimate biological killing, encounter, growth or effector-loss rates.

Sources: [BEHAV3D dataset](https://zenodo.org/records/8328441), its README and the inspected IMS file. The public description identifies a human CAR-T/ALL coculture. Do not transfer metadata from the separate breast-organoid/TEG dataset or its repository demos to this ALL example.

## What was actually opened

The remote IMS is 24,283,034,599 bytes. Exact bounded HTTP 206 range requests opened it as HDF5 without downloading the full file. The complete partial cache totals 77,856,768 bytes (about 74.25 MiB), including metadata from an abandoned deep Imaris-scene traversal. The initial 64-MiB inspection budget stopped that traversal; the subsequent explicit 96-MiB cap allowed a bounded image extraction. The full-file checksum was not verified. Local evidence, extracted arrays and fetched blocks have SHA-256 records; those are not a full-source integrity claim.

Inspected data comprise three reduced-level 3D volumes at stored indices 0,20,40 (elapsed 0,56.9333,114.0365 min), all seven channels, and a native STORED-level crop at t=0, z[0:30], y[0:256], x[0:256], four signal channels. The crop is a fixed corner quadrant, not a selected killing event. Stored images can already be resampled/processed; this is not a claim of native optical resolution. Maximum projections were visually inspected; no segmentation, tracking or cell counts were inferred from these projections.

## Acquisition metadata

- 480 recorded timepoints, 23.4899 h from first to last timestamp.
- Inter-stack intervals: min 166.732 s, median 175.600 s, max 190.810 s. Use actual timestamps, not a uniform three-minute assumption.
- Valid image dimensions in embedded metadata: Z=30, Y=X=512. HDF5 storage pads Z to 32 at level zero; do not count padding as tissue volume.
- Level-zero shape: 32x512x512 uint16, gzip chunks 8x256x256; reduced levels are also present.
- Seven stored channel names: Cyan, Green, Yellow, Magenta, Masked Cyan, Masked Green, Leukemia.
- Embedded extent unit is micrometres, with approximate field width 466 um and axial extent 27.2942 um. Sampling/resampling metadata is not a measured PSF or an independently validated physical calibration.

## Discrepancies and observation limits

The filename and repository label mention LSM880, while embedded source metadata reports Leica LIF and TCS SP8. The README enumerates four dye channels, but the archive contains seven channel groups and embedded Image.NumberOfChannels remains 4. Cyan/Green labels and emission metadata do not establish the README's CD4/CD8 ordering. Keep source claims separate and verify the channel-to-cell-type map before annotation.

The README describes T-cell labels and live/dead dyes, not calibrated per-cell CD19 density. Derived masks and a channel named Leukemia are not independent ground truth. A nuclear/live dye does not necessarily resolve target surfaces, and shared live/dead signals require target identity to attribute a death.

A roughly three-minute stack interval can miss encounters shorter than the interval; it cannot support the simulator's exact-event likelihood without an observation model. First-positive death dye gives an interval and marker-specific event, not an exact killing time. The shallow axial field and lateral boundaries also allow loss from view. Disappearance is not automatically death or effector loss.

This is one acquisition inspected at three times, with one high-detail spatial crop. It does not supply verified independent donors, initial absolute effector-to-target counts, no-effector growth controls, effector-survival controls or held-out conditions. These must be established from acquisition documentation/additional data before fitting the dynamic coculture model.

## Concrete next extraction pilot

1. Resolve the four signal channels and processing provenance using the ALL-specific source documentation and embedded segmentation settings; do not guess from colors.
2. Select a fixed small 3D region and consecutive frames, retaining timestamps and boundary exclusions. Manually annotate a small set of cell identities and marker transitions with uncertainty to test observability.
3. Determine whether a target can be distinguished from each T-cell subtype, whether tracking is stable, and whether contact can be operationally defined at the available resolution/cadence.
4. Only then choose an observation model and extraction algorithm. If contact timing is under-resolved, use interval/censoring-aware comparisons or population endpoints rather than inventing complete histories.

Deliverable now available: 480 normalized timestamp rows, a selection/readiness JSON, metadata, 25 extracted volumetric arrays, visual previews and partial-cache hashes. Raw/derived images remain under ignored data/raw; the small selection registry and timestamp table are tracked inputs. No model parameters or clinical conclusions were produced.

No C++ implementation changed; no simulator rerun is needed for this read-only data intake.

Verification: 297 cached block hashes, all 25 array dimensions/dtypes/value ranges, evidence-file hashes and all 480 strictly increasing timestamp rows passed. Source timestamps do not state a timezone; elapsed times retain their differences without assigning UTC. This does not verify the full remote-file checksum.
