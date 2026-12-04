# Wang 2026 public CAR-T/NALM6 imaging acquisition

## Obtained, not just described

Source: Wang et al., Scientific Data 13:439 (2026), https://doi.org/10.1038/s41597-026-06829-9. Dataset: https://doi.org/10.57760/sciencedb.19235 (ScienceDB V1). The repository's Croissant metadata marks it PUBLIC with a CC BY 4.0 dataset license. The article license is separate.

This data descriptor releases imaging underlying the Wang 2024 work whose raw images were previously described as available on request. A direct public download of a matched image/prediction pair was completed. The matched public files were acquired without authentication.

The repository reports 21,499,776,368,379 bytes (about 21.5 TB decimal). Its public inventory contains thirteen top-level acquisitions: ten donor-labelled acquisitions hd1 through hd10 and three with ds treatment suffixes. These are folder labels, not yet a reconciled biological sample sheet. Searches also exposed HDF5 image/prediction files, small analysis CSVs, a wide-field selection workbook and acquisition comments. Search responses are capped at 200 results, so a search is not a complete manifest.

## Acquired sample

- Acquisition: v09_6_40_120_0-6_hd10, region MIP_ROI_9, basename 05099.
- 05099.h5: 68,420,728 bytes, dataset raw, uint16, shape [3,174,256,256].
- 05099_predictions.h5: 66,227 bytes, dataset predictions, uint8, shape [174,256,256], observed values 0-4.
- Spatial dimensions agree. Both repository MD5 checksums matched; SHA256 values and exact public download URLs are frozen in data/cd19/wang2026/initial_acquisition.json.
- Mask class counts for labels 0/1/2/3/4: 11,273,051 / 10,189 / 139 / 81,127 / 38,758. These are voxels, not cell counts.
- The image has nonzero contrast in regions assigned to different cell classes; a nonzero mask alone was not accepted as proof of observable biology.

The sample is a technical format/observability pilot, selected from the public file listing before examining its biological outcome. It is not an independently sampled donor cohort, an annotated killing event or a calibrated experiment. A standalone volume cannot establish a target death time, contact duration or negative/censored fate.

Local acquired images are in data/raw/wang2026/sample_hd10_roi9/ and remain excluded from Git. The versioned acquisition JSON contains metadata and checksums only; no large images are tracked. Existing source audits and file-list responses remain in results/expanded_cart_data_audit_20261031/.

## What the new release changes

The article documents CAR-T/CD19 against NALM6, 3D images, a target membrane label, CAR-T actin, a death marker and compartment segmentations. These provide a plausible route to constructing target-resolved contact/marker histories, instead of inferring rates from publication means alone. This route is now backed by actual readable source material.

Temporal resolution must not be described simply as continuous 2.5-second imaging for five hours. The methods describe short bursts of six volumes at 2.5-second cadence separated by roughly ten-minute recovery/scan cycles, with alternation of the 561/637 markers. Exact per-volume timestamps and channel mapping must be reconstructed before measuring exposure. The basename 05099 is not itself an elapsed time in minutes.

## Next bounded pilot

1. Inventory one complete ROI time series with original filenames, sizes and repository checksums. Download only that ROI and needed channel/timing metadata.
2. Establish spatial calibration, axis order, channel alternation and actual time mapping from acquisition files and original reconstruction code. Preserve gaps.
3. Review target/effector identity, contacts and target-specific marker changes across the series, including unresolved cases. Do not convert segmentation disappearance into death.
4. Only if observation quality is adequate, construct a linked event table with donor/acquisition/ROI/cell identities, uncertainty brackets and censoring. Then freeze a donor-separated calibration/evaluation design.

No new model mechanisms or parameter calibration were introduced by this acquisition. The material has been obtained for an observability pilot; readiness for biological fitting is explicitly false until the listed checks pass.

## Re-download this small sample

```sh
mkdir -p data/raw/wang2026/new_sample
curl -L 'https://china.scidb.cn/download?fileId=0d5becaf9f99f3cbc46926cb1d9d7c3c' -o data/raw/wang2026/new_sample/05099.h5
curl -L 'https://china.scidb.cn/download?fileId=5ec6b76526b7736d89d62b1caa5c9424' -o data/raw/wang2026/new_sample/05099_predictions.h5
```

Verify both size and checksum against the versioned JSON before reading downloaded data. For this inspection only, h5py 3.12.1 was installed without dependencies into the ignored build-data-tools directory; the simulator requirements were unchanged.

## Follow-up audit

The bounded pilot was expanded to a complete 132-mask and 132-frame 405-nm XY series, original intensity volumes and byte-range acquisition metadata. Remaining transfers and missing biological metadata are tracked separately. See [the calibration decision](wang2026_calibration_decision.md) for measured gaps, channel/axis checks, published count/rate discrepancies and the explicit no-go for fitting at this stage. Use the versioned pilot downloader and timing extractor described there; the single-volume sample above is no longer the only acquired evidence.
