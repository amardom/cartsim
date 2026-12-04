# Residual regrowth: code-first synthetic relapse scenario

The prepared question is whether surviving target cells can regrow after an initial reduction when effective CAR-T numbers decline. This is a conditional mechanism experiment, not a calibrated explanation or prediction of clinical relapse. No tumor cells are injected. Previously implemented external rechallenge is a different experiment.

`python/residual_regrowth_study.py` uses the existing exact stochastic coculture engine. It retains target proliferation and irreversible effector loss. Effector expansion is disabled: the current constant expansion rate is not antigen-driven. Recognition remains fixed at one; antigen escape, exhaustion, marrow anatomy and patient pharmacokinetics are not represented.

## Frozen illustrative design

Each case starts with 200 targets and 20 effectors in 1,000,000 cubic micrometres. Encounter coefficient is 5,000 cubic micrometres/minute, killing and separation rates are both 1/minute. Target proliferation is log(2)/60 per minute. Conditions retain effectors, or apply effector-loss rates log(2)/120 and log(2)/60 per minute. A fourth control combines the faster effector loss with zero target proliferation. These are assumed rates, not pediatric ALL estimates.

The full prepared design contains four conditions and 32 fixed seeds (12000–12031), each observed for 720 minutes. Cases run independently in parallel. A 100,000-target resource cap causes an explicit failed case; it is not biological saturation. Runtime and cluster scaling have not been benchmarked for this campaign.

## Outcome definition

Classification uses the exact right-continuous target-count path reconstructed from events, rather than sampled plotting frames. Initial response means a reduction to at most 25% of starting burden. Regrowth requires a subsequent return to at least 50% continuously for 20 minutes. These illustrative thresholds are not clinical response, MRD or relapse criteria.

All runs remain in the accounting: no initial response, extinction without regrowth, residual targets without observed regrowth, or regrowth after response. The summary reports all-run fractions and a separately labelled fraction among responders. Extinction is absorbing without external intervention. Runs ending with residual cells and no confirmed regrowth are right-censored. A later extinction does not erase an earlier qualifying regrowth episode.

## Verification and execution

The technical mode runs eight four-minute cases; it verifies plumbing and cannot establish the proposed long-term mechanism. Seventeen new Python tests exercise the classifier, temporal thresholds, extinction, denominators, audited execution, tampered output, changed executables, resume and preserved failed-attempt logs.

From the repository root:

```bash
python3 python/residual_regrowth_study.py results/residual_regrowth_verification --executable build/coculture_demo --workers 4 --verification
```

Omit `--verification` only to launch the full fixed study. Add `--resume` to revalidate and reuse completed cases. Source, executable and design hashes must match. Failed attempts remain recorded; retry starts a new case attempt from time zero, not a saved simulation timestep. This increment does not run the full study or select an attractive trajectory.

## Future video contract

Title: **RELAPSE SCENARIO — REGROWTH FROM RESIDUAL CELLS**.

Subtitle: **Synthetic mechanism experiment, not a prediction of clinical relapse. No tumor-cell injection.**

These labels are stored in campaign metadata. The subsequent cohort renderer and completed study are documented below and in cd19_residual_regrowth_results.md. Spatial proliferation was absent at this code-first stage. The subsequent verified mechanism and separate 3D pilot are documented in cd19_spatial_regrowth.md; they do not reconstruct this well-mixed cohort spatially. All conditions and outcomes must be reported before choosing an illustrative example.

## Cohort video renderer

`python/render_residual_regrowth.py` independently replays every completed case, compares checkpoints and the aggregate summary, and rejects verification or incomplete studies. Its output shows all 32 seeds per condition through median curves and 10–90% pointwise bands (not confidence intervals). Outcome counts use exact event-path classifications, while displayed count curves use one-minute samples. These are well-mixed counts; the video contains no spatial reconstruction. The renderer preserves evidence hashes and its own source hash.

```bash
python3 python/render_residual_regrowth.py results/residual_regrowth_full_20261029 results/residual_regrowth_video_20261029
```
