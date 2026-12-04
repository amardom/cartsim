# Majzner CAR-T/NALM6 microwell reproduction

## Scope and exploratory comparison

Reproduce the published mean fractions in supplementary Figure 10b/c using the existing engine's continuous-time exponential clocks in a one-contact assay adapter. This is a reproduction of approximate publication summaries under an explicit observation approximation, not a reconstruction of the experimental trajectories or an independent biological validation.

Source: [Majzner et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7939454/), [official supplement](https://aacr.figshare.com/articles/journal_contribution/Supplementary_Data_from_Tuning_the_Antigen_Density_Requirement_for_CAR_T-cell_Activity/22535654). The supplement contains one DOCX with CAR component sequences and supplementary Figures 1-10; no event-level table or raw movie was present in this item. The methods' [Zenodo DOI](https://zenodo.org/records/3492186) is TrackPy software, not experimental data.

The comparison was defined after inspecting the published figures, before fitting/running the virtual assay. It is exploratory, not preregistered. It uses all three plotted constructs and both endpoint summaries, without selecting favorable replicates.

## Actual experimental protocol

CAR-T cells and NALM6-GFP cells are seeded in 50-micrometre square microwells; wells containing one of each are analyzed. Imaging is every 10 minutes for 10-12 hours. A conjugate requires proximity of approximately 1.5 cell radii for at least six consecutive frames. PI influx is the death readout. The paper distinguishes tumor death, abortive interactions and T-cell death. Six experiments use two distinct T-cell donors.

- S10b: fraction of lytic conjugates.
- S10c: among nonlytic conjugates, fraction resulting in T-cell death.
- Figure 7b: pooled time to PI influx among lytic conjugates, with reported counts 502/579/426. These are not denominators for S10b/c, and are not used to invent binomial counts.

The public supplement allows reading approximate means, but does not supply event histories, denominators, replicate/donor mapping, contact-start uncertainty or PI-delay calibration. We retain only the means and explicit image-reading bounds. Overlapping points are not turned into fabricated raw replicates.

## Implemented adapter and equations

An initially contacting pair has three independent effective constant hazards: target death k, detachment d and effector death l. The existing AttackClock implements each channel with a separate stream namespace. Stop at the first outcome; any event after the observation horizon is censored. There is no recontact, proliferation, antigen evolution or invented CD19 density conversion.

For a long observation window, p=P(target death)=k/(k+d+l). Among the remaining outcomes, q=P(effector death|nonlytic)=l/(d+l). These probabilities are unchanged by multiplying all hazards by the same positive constant. Therefore these summaries identify ratios, not absolute physical rates. A baseline total hazard of 1/model minute fixes a numerical gauge; simulated event times must not be presented as measured PI timings.

Two comparisons are executed:

1. **Shared nonkill ratio:** calibrate d/l from the CD28z S10c mean. Keep d and l fixed across constructs, fitting each k to that construct's S10b mean. S10c for the other two constructs is then a cross-observable check within the same experiments. In the terminal-outcome limit, q must be identical for all three constructs, regardless of k.
2. **Construct-specific ratio:** fit p and q for each construct. This is a saturated two-ratio calibration reference, so reproducing the six input means is expected by construction. It must not be described as prediction accuracy or validation.

Each of six computational conditions runs 30,000 independent virtual wells by default, seed ranges fixed in the script. The horizon is 50/(k+d+l), with unresolved-event probability exp(-50). Any observed censoring is rejected for this terminal-outcome comparison. Simulated CSV identities, times, category counts and theoretical probabilities are checked. Existing simulator defaults and videos are untouched.

The predicted probabilities are checked against exact competing-risk laws. Plotted model intervals are conservative pointwise 95% Hoeffding Monte Carlo bounds only. Black observation bars are pixel-reading bounds. Neither includes biological variability, experimental selection uncertainty or uncertainty in the calibrated means. They cannot supply significance tests for differences between CAR constructs.

## Observation-model limitations

The adapter starts at a qualified contact and compares terminal outcome categories. It does not reproduce the six-frame eligibility filter, variable remaining observation time, repeated interaction histories or delayed PI appearance. Unresolved experimental contacts may contribute to the nonlytic denominator, whereas the terminal approximation neglects them. These assumptions require raw-data checking; fitted ratios are APPARENT outcome ratios of the selected cohort, not validated intrinsic cell hazards.

The two-donor structure and unknown per-experiment denominators prevent a proper donor-held-out analysis from these plots. In particular, mean(q) across six experiments is not generally the same as a pooled event-count ratio. This reproduction targets the published unweighted summaries as summaries; it does not infer a homogeneous cellular population or perform a pooled raw-data likelihood fit.

## Reproduce

From the repository root with quickstart Python dependencies activated:

```sh
mkdir -p data/raw/majzner2020
curl -L https://ndownloader.figshare.com/files/39998930 -o data/raw/majzner2020/supplement.docx
cmake -S . -B build-majzner-release -DCMAKE_BUILD_TYPE=Release
cmake --build build-majzner-release -j 4
python3 python/majzner_microwell_reproduction.py results/majzner_microwell_1 --executable build-majzner-release/microwell_demo --supplement data/raw/majzner2020/supplement.docx
```

Use a new result directory; overwriting and resume are deliberately unsupported for this small experiment. Source DOCX/EMF/bitmap and code/data/executable hashes are checked. Only read report.md/comparison.png with a complete manifest and matching artifact hashes. Raw source files, simulations and figures are ignored by Git; only small digitized summaries, provenance, code and tests are versioned.

## Next evidence needed for mechanistic calibration

Obtain target/effector-resolved contact histories, all terminal and unresolved outcomes with denominators, donor/experiment identities, actual timestamps and eligibility rules, plus a defensible PI observation model. Then estimate absolute rates only where identifiable and evaluate independent donor/experimental conditions. The present comparison does not calibrate spatial motility, antigen-density response, tumor growth, clinical persistence or relapse.

## Completed comparison

All six computational conditions completed: 180,000 virtual wells, all CSV identities/times/categories audited, no censoring, and full waiting-time CDFs checked against the normalized exponential law. Source DOCX, EMF and native embedded bitmap hashes matched; all six digitized fill edges matched the original image.

| Construct | Published lytic mean (approx.) | Published T-death/nonlytic mean (approx.) | Shared-ratio simulated T-death/nonlytic | Construct-specific simulated T-death/nonlytic |
|---|---:|---:|---:|---:|
| CD28z | 0.6327 | 0.1297 | 0.1281 | 0.1372 |
| 4-1BBz | 0.5673 | 0.0703 | 0.1295 | 0.0709 |
| CD28H/T-4-1BBz | 0.6082 | 0.0453 | 0.1296 | 0.0453 |

Digitization bounds are approximately +/-0.0163 for lytic fractions and +/-0.00625 for conditional T-cell death, arising from two native pixels. They exclude biological variation. Simulation sampling error is reported separately, using the actual virtual denominators.

Changing killing alone while sharing detachment and effector-death hazards predicts a common conditional T-death fraction near 0.130. It misses the other two plotted means by about 0.059 and 0.084 (5.9 and 8.4 percentage points). This is a mismatch of the selected point summaries under the assumed terminal observation model, not a statistically established rejection of a biological mechanism. The construct-specific ratio fit reproduces the input means within simulation/reading allowances; it is calibration agreement by construction.

The result is useful because it separates a trivially flexible fit from a restricted, falsifiable cross-observable relationship. It does not identify whether the experimental differences arise from intrinsic effector survival, contact dynamics, selection, marker timing or another missing process.

Local evidence: results/majzner_microwell_20261031/manifest.json, cases.json, report.md, comparison.png, source_panels.png and six per-well CSV files. The original supplement inventory and acquisition attempts remain in results/majzner_source_audit_20261031/. Original trajectories were unavailable in the inspected supplement.

Verification passed 239 C++ and 277 Python tests, including six new GoogleTests and seven new Python cases. The six new C++ cases also passed AddressSanitizer/UndefinedBehaviorSanitizer with leak detection and halt-on-UB. Final verification rehashed all frozen sources and output artifacts and independently re-audited all 180,000 exported virtual wells.
