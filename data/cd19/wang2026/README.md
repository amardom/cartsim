# Wang CAR-T/NALM6 acquisition audit

Primary sources: https://doi.org/10.1038/s41597-026-06829-9 and public ScienceDB V1 https://doi.org/10.57760/sciencedb.19235. Dataset license reported by repository metadata: CC BY 4.0; article license is separate.

Start with `calibration_readiness.json` and `../../../docs/wang2026_calibration_decision.md`. They explicitly distinguish acquired files from a reviewed event table and from biological calibration.

`pilot_roi_manifest.json` fixes all 132 time points in three XY projection channels plus prediction masks (528 files). The original expanded transfer plan remains in ignored local results; its hash and the non-outcome-based scope change are recorded in the versioned manifest. `original_tiff_manifest.json` supplies immutable file IDs for bounded timing reads. `pilot_burst_endpoint_timing.json` preserves original metadata offsets/hashes, not interpolated timestamps. These are K-camera observations; camera registration and actual voxel calibration remain unresolved.

`published_group_count_audit.csv` is a descriptive transcription/arithmetic check, not calibrated outcomes. Its provenance JSON names source workbook cells and checksum. `source_code_snapshot.json` records commit-verified originals; extracted GUI helpers are tied to the verified app archive rather than falsely declared standalone commit matches.

The endpoint survey and 3D QC tables are technical observations with unassigned cell fates. The second ROI was selected after signal review and cannot be treated as unbiased evaluation. No simulated biological rate was fitted from these files. Raw images and large exploration outputs remain ignored by Git.
