# BEHAV3D ALL: bounded readiness decision

## Decision

Keep Exp28 as a technical image ingestion and tracking benchmark. Do not use the currently reviewed annotations to fit target-specific contact or killing rates. Stop further threshold tuning for this acquisition until the missing provenance or independently reviewed target annotations are available.

This is a limitation of the evidence inspected, not proof that the full acquisition cannot support such an analysis. No biological death event has been confirmed in our reviewed sample; that does not establish absence of death in the experiment.

## Evidence checked

- Source: https://zenodo.org/records/8328441 and https://doi.org/10.5061/dryad.3n5tb2rp6.
- Protocol: https://doi.org/10.1038/s41596-024-00972-6. Step 38 describes channel arithmetic, gives an organoid example and requires adaptation to the experimental configuration. Its example equation cannot establish the actual ALL channel construction.
- Embedded processing labels associate CD4Tcell with source channel 0, CD8Tcell with channel 1, and Leukemia with derived channel 6 (zero-based). These labels are processing provenance, not independent ground truth.
- The Leukemia surface creation parameters disable tracking. No ready longitudinal target identities have been established by this inspection.
- Channel 6 has no specified description. Scene/Data and Scene8/Data contain 79,538 and 70,436 bytes of serialized scene content, respectively. A printable-text provenance search recovered channel display and segmentation settings, but no arithmetic equation. DataSetEvents is empty. This search does not prove that no provenance exists elsewhere or in an undecoded field.
- The shared live-cell signal alone does not distinguish leukemia cells from CAR-T cells. A loss of live intensity alone is not a confirmed target death.
- The reviewed early windows and sparse later overview images have not yielded a continuously identified leukemia target with an attributable death-marker transition. The fixed new-window tracking check supports technical continuity for one CD4-labelled signal object; it does not validate target killing.
- Final range cache size: 161,330,151 bytes. The complete 24,283,034,599-byte source was not downloaded or checksum-verified. This is a bounded partial-file inspection.

## Minimum evidence needed to reopen biological fitting

1. The exact ALL-specific channel construction and preprocessing (input channels, coefficients, clipping/masking, software version), or an independent target-specific label.
2. Reviewed target masks and identities across consecutive 3D frames, including merges, exits and uncertain identities.
3. At least one target-specific death-marker transition with an operational onset definition and temporal uncertainty, reviewed in 3D. Marker onset is not automatically the instant of CAR-T killing.
4. For contact-conditioned rates: reviewed CAR-T/target contacts, a distance or surface-contact definition, and treatment of sampling gaps, censoring and other possible causes of death.

These items can be requested from a collaborating group. No contact has been sent. More compute does not resolve missing identity or measurement provenance.

## Next useful increment

Prepare a small real-data handoff example: target identity/masks, effector identity, timestamps, contact intervals, death-marker onset intervals and explicit uncertainty/censoring. Keep fitting disabled unless the required evidence passes intake checks. Do not add biological mechanisms to compensate for unverified observations.

## Reproduction

See the existing acquisition and reserved-window review documents. The final metadata check and its JSON report are retained under the ignored raw acquisition directory. No simulator or inference code changed in this step.
