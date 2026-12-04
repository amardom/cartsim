# Wang CAR-T/NALM6 calibration: acquisition and identifiability decision

**Biological calibration readiness: false.** The bounded public acquisition is complete: 528 pilot files, 80 endpoint-survey images, six original intensity volumes and 88 original K-camera burst endpoint records. Zero reviewed, linked target-death events have been established. These are separate completion states.

This decision concerns calibration of measured experimental quantities, not software verification. No biological rates or simulator defaults were fitted during this audit.

## Sources actually inspected

| Source | Material obtained | Decision |
| --- | --- | --- |
| Majzner 2020, doi:10.1158/2159-8290.CD-19-0945 | Original supplementary DOCX and embedded S10 raster; approximate published outcome means | Useful outcome reproduction; no linked contact times, well identities or independent event data. Not absolute-rate calibration. |
| Rezvan 2024, doi:10.1038/s43018-024-00768-3 | Original source-data workbooks | Seeking/contact/death columns include separately sorted observations without linking well IDs. Joining by row would create false event histories. |
| Wang 2024, doi:10.1038/s41467-024-51039-9 | Original source-data workbook, cell features and group outcome totals | Supports aggregate comparisons; the linked event table has not been obtained. |
| Wang 2026, doi:10.1038/s41597-026-06829-9; dataset doi:10.57760/sciencedb.19235 | Public file inventories, original HDF5 image/mask pair, complete pilot prediction series and complete 405-nm XY series, additional projections and original TIFF timing fragments | Strongest available route to image-derived observations. Raw access is real; event observability and cohort reconciliation remain unresolved. |

The Wang source-data workbook reports 330 baseline and 89 dasatinib-treated cells across its groups. Its Figure 5g columns 7, 8 and 9 have reported rates that differ from the displayed killed/total ratio by more than 1e-4 (well beyond the displayed rounding). These are retained separately in `data/cd19/wang2026/published_group_count_audit.csv`, with exact workbook cells and SHA256 provenance. No denominator or rate was silently corrected. Those 419 cells must be reconciled with the much larger public ROI inventory before treating every directory as an included independent experiment. Folder suffixes are not a biological sample sheet. Healthy-donor CAR-T against the NALM6 cell line is not validation in a pediatric patient cohort.

## What the pilot establishes

The pilot is acquisition v09_6_40_120_0-6_hd10, ROI9. It was selected before outcome inspection and is now a technical development example, not unseen evaluation data.

- The complete inventory contains 132 volumes: 22 bursts of six, not the generic 120-volume description in the article. Each projection directory has the same volume IDs. The initial local transfer plan contained 924 small files: 132 semantic prediction masks and six sets of 132 projections. The versioned bounded manifest retains all 528 files needed for joint XY marker/mask review: 132 masks plus three complete XY channels. The excluded XZ set is optional review material; no time point was filtered. The original expanded manifest and its SHA256 are retained for audit. Original reconstructed intensity volumes are separately available; one matched volume was obtained. Full original intensity series acquisition is not claimed.
- Repository MD5 and byte count are checked for every accepted file. `python/acquire_wang_pilot.py --audit-only` reports the current exact state. Partial download is never marked complete.
- For original volume 05099, `raw[0].max(axis=0).T` exactly equals its published 405-nm XY TIFF. Without the transpose, it does not. This validates one channel/volume's orientation, not every registration or every channel.
- All 132 405-nm projections and 132 prediction masks were inspected quantitatively. Only two frames exceeded the exploratory intensity screen of 600 (12 and 2 pixels); this threshold is a technical screen, **not** a death classifier. The original analysis uses 3D smoothing and a different threshold; maximum-intensity pixels cannot reproduce that rule.
- The two bright features are not sufficient evidence of sustained nuclear uptake by a specific target. Projection overlap loses depth. Prediction maps can contain multiple target regions; they are semantic classes, not persistent individual cell IDs. No target death event or negative survival outcome was assigned from this review.
- The complete XY pilot is now acquired: all 132 files in each of the 405/488/561 projection channels plus all 132 prediction masks (528 files, each size/MD5 checked). The additional 396 XZ projections in the initial expanded plan were not acquired; they are optional review material, not missing raw volumes. Original intensity QC covers four ROI9 volumes and two ROI4 volumes; the full intensity series has not been obtained.
- The first and last target-membrane-phase 405-nm projections were acquired and checked for all 40 hd10 ROIs (80 images). This is an endpoint observability survey, not 40 reviewed killing histories.
- Original TIFF index maps cover 633,600 real planes. Reserved zero-filled slots in the final file are excluded, while genuine frame zero with a positive image offset is retained. This rule has dedicated regression tests.
- Retrieved original K-camera metadata give first pilot volume 00055 start/end at 141.41590/143.79560 s. The first four burst starts are 141.41590, 743.35830, 1345.77354, 1947.97673 s. Successive separations are 601.94240, 602.41524 and 602.20319 s. Filename numbers are not elapsed minutes. All 88 first/last-volume endpoint records across 22 bursts were subsequently recovered and replayed exactly by the versioned extractor with networking disabled. The complete pilot spans 17,443.89335 s (4.84553 h); 22 burst envelopes sum to 323.58905 s (1.855% of that span, including the sixth tubulin volume and inter-volume dead time). Inter-burst unobserved gaps range from 586.61638 to 1,785.44575 s. The last four cycle spacings are about 30 minutes, not ten. Individual intermediate-volume endpoints are not all recovered; do not substitute nominal cadence for their timestamps.
- Timing follows the original reconstruction layout: first zero-based plane `(volume-1)*120`, ROI `((volume-1)//6)%40`. The original H-camera reader also applies a one-plane offset. K-plane timing is not an independently verified exact timestamp for every 405/488 voxel.
- The sixth long-wavelength volume is tubulin; it must not be treated as a target membrane image. Microscope optical resolution (320 nm) is not voxel spacing. Published magnification and GUI defaults give a nominal scale, but the actual per-acquisition reconstruction configuration is still needed.

Local review artifacts are under `results/wang_calibration_acquisition_20261031/`, including `pilot_mask_marker_qc.json`, `pilot_marker_review.png`, timing audits and transfer logs. Large data remain in ignored `data/raw/`; metadata and checksums alone are versioned.

### Follow-up 3D check and configuration search

The second technical example (hd10/ROI4) was selected after observing a broad change in endpoint projection signal and is explicitly outcome-conditioned method development, not an unbiased calibration case. Original intensity and prediction files were acquired for volumes 00025 and 05069. A source-like 3D Gaussian/threshold/morphology screen finds no marker component initially and 14,495 marker voxels finally. In the final volume all those voxels are assigned semantic background, while target nuclear labels shrink from 17,189 to 86 voxels and effector nuclear labels from 20,984 to 12. This does not establish which original cell died or when. It shows why directly intersecting the supplied nuclear masks with a death threshold is insufficient; stable identities and reviewed intensity annotations are needed. The reimplementation rounds smoothed intensities to uint16, uses source sigma/threshold/support and component criteria, and is technical QC, not a validated replacement for the complete authors' analysis.

Explicit public searches for `config` and `.mat` found U-Net inference `test_config.yaml` files but no saved acquisition geometry in the returned results. One 735-byte ROI9 YAML was downloaded and MD5-verified: it describes the network, predictors and loaders, with no voxel spacing, magnification, registration or acquisition timing. Search results are capped and do not prove absence throughout the entire deposit. No claim that this inference YAML supplies the missing microscope configuration is made.

## What can be estimated, and what cannot yet

| Quantity | Required observation | Present status |
| --- | --- | --- |
| Observed short-burst CAR-T displacement | Stable identities, calibrated voxel geometry, exact frame windows, localization uncertainty | Candidate; geometry and tracking QC unresolved. It describes confined microchambers, not free tissue penetration. |
| Contact persistence at observed visits | Target/effector identities, membrane masks and distance tolerance | Candidate after tracking and registration review. Ten-minute gaps must stay unobserved. |
| Target-specific contact-to-SYTOX onset | Linked contacts, target nuclear marker onset brackets, observation end, negative/censored pairs and controls | No audited event table yet. An effective marker endpoint must be named explicitly. |
| Intrinsic killing hazard per minute of contact | Contact exposure history and separation of lethal commitment from dye-detection delay | Not identified by the current observations. A contact at both ends of a ten-minute gap does not prove continuous contact. |
| Cell removal / opening of space after death | Validated target death plus subsequent physical volume persistence with stable identity | Not established; segmentation shrinkage/disappearance alone is insufficient. |
| Target proliferation / long-term regrowth | Untreated and treated longitudinal target counts over growth timescales | Not supplied by this short microchamber assay. |
| Antigen-density threshold, CD19 loss, multi-antigen coverage | Quantitative per-cell antigen measurements, relevant CAR constructs, longitudinal escape data | Not supplied by the membrane label or these single-target images. |
| Tissue-scale exclusion, marrow niches, clinical relapse | Appropriate tissue/patient measurements and independent outcome data | Outside this assay's calibration scope. |

No amount of cluster time removes these observation gaps. A model can be fit under assumptions about unobserved intervals, but sensitivity to those assumptions must then be reported. That would not be direct measurement of intrinsic contact killing.

## Completion gates before fitting

1. Reconcile acquisition/donor/ROI identities with the 419 analyzed cells and retain exclusions, initial multiplicity, controls and non-killing pairs.
2. Verify actual voxel scale, axes, channel offsets and channel alternation using the saved acquisition/reconstruction configuration.
3. Obtain or independently annotate linked target/effector tracks, observed contact intervals, target/effector-specific marker onset brackets, recording end and censoring. Preserve unknown states across gaps. Review positive, negative and ambiguous cases; do not infer death from disappearing masks.
4. Define the estimand: contact-to-marker dynamics unless independent evidence resolves lethal commitment and marker delay. If intrinsic hazards are required, obtain continuous recordings or defensible externally checked information about gap exposure.
5. Freeze segmentation/QC and model/likelihood before inference; split by donor, never random volumes. Exclude the inspected hd10 pilot from claims of unseen validation. Test recovery/identifiability with the actual sampling schedule before fitting real data.
6. Fit only parameters supported by these observations, quantify uncertainty including donor variation, and evaluate predictions on held-out donors. Do not call a fit to the calibration endpoints independent validation.

A linked event table and the acquisition configuration are required to resolve the remaining fitting gates. The requirements above specify cell identities, contacts, marker-onset intervals, censoring and spatial calibration.

## Acquisition checks and resumption

```sh
python3 python/acquire_wang_pilot.py --audit-only
python3 python/acquire_wang_pilot.py --max-files 20
python3 python/extract_wang_pilot_timing.py results/wang_calibration_acquisition_20261031 --burst-ends
python3 -m unittest discover -s tests -p 'test_wang_*.py' -v
```

Transfers are sequential, bounded by the frozen manifest, checked by size and MD5, and atomically published. A rate-limit response stops the downloader immediately and is reported as `rate_limited`; it does not silently skip a file. Resume later from the verified cache. A complete small-file pilot still does not satisfy the biological fitting gates above.
