# Video 1 code: idealized A/B antigen coverage in a 3D patch

Status: full 192-case synthetic study and encoded video completed. See [results and numerical limits](antigen_coverage_results.md). The earlier smoke PNG remains a technical check only.

## Question and limits

For the same heterogeneous target population and effector dose, what changes when recognition targets A, B or either label? This is a synthetic fixed-antigen coverage experiment in the context of possible pediatric CAR-T research. A and B are abstract binary functional labels, not measured CD19/CD22 abundance. Ideal OR is not a model of an engineered dual-CAR product, its signaling, toxicity, manufacturing or metabolic cost.

No antigen loss, adaptive resistance, growth, treatment-induced phenotype switching, immune coordination, rechallenge or relapse is represented. Cells not eliminated can have insufficient access or no recognized label; survival is not itself evidence of acquired resistance. No novelty or experimental predictive accuracy is claimed.

## Implemented rules

Each of 200 static target cells has one fixed profile: A-only, B-only, both or neither. Antigen assignment is shuffled by a separate map seed and persisted with target IDs. The map is identical across the three strategies. The ideal recognition coefficient is binary: q=A, q=B, or q=max(A,B). Double positives receive the same contact-killing hazard as any recognized single positive; OR does not add two hazards.

A target with q=0 remains a collision obstacle but is skipped as an attack target. The inherited physical model does not bind to these targets; their geometric collisions are not antigen-mediated synapses. Multiple effectors may attack one recognized target; effector-effector exclusion is absent. No antigen-dependent adhesion kinetics is added. Labels are not calibrated densities.

All strategies share target/effector positions for each seed, 20 effectors, speed 6 um/min, persistence 2 min, attack scale 1/contact-min, release hazard 1/contact-min, refractory movement 0.1 min and dead-volume hold/shrink 2/4 min. The jittered lattice and open domain retain the prior spatial demo limitations. Matched random streams do not force equal subsequent trajectories once recognition changes deaths/geometry. The OR strategy is not assumed to win every paired stochastic run.

## Fixed full design (now completed)

- Strategies A, B and OR; 16 paired seeds 7300–7315, map seed = seed+100000.
- Mixtures in class order A-only, B-only, both, neither: balanced=(50,50,50,50); overlap-rich=(25,25,125,25).
- Duration 120 min; dt=0.05 and 0.025 min; four external C++ processes by default: 192 cases.
- Full geometry snapshots for the predetermined first seed at dt=0.05 in each mixture/strategy.
- Surviving counts by class, total survival, recognized live-contact time, dead-obstacle time and outside-box count.
- Paired OR-versus-single contrasts are reported separately by mixture and timestep, with pointwise whole-seed Monte Carlo bootstrap intervals. Changing the mixture changes several class counts, not just one independently controlled biological factor. No dose advantage, unknown functional costs or biological uncertainty is inferred.

Source/executable hashes and the design are saved before simulation. The code checks antigen assignment matching, initial VTP equality, exact recognition logic, class ceilings, double-negative survival, conserved counts and geometry. It preserves failed status instead of labeling partial campaigns complete. There is no resume mode; output directories must be new.

## Reproduction when ready

```sh
cmake --build build -j 4
ctest --test-dir build --output-on-failure
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/antigen_patch_campaign.py results/new_antigen_study --executable build/antigen_patch_demo --workers 4
python3 python/render_antigen_patch.py results/new_antigen_study results/new_antigen_video --mixture balanced
```

The second mixture may be rendered separately; it must not be selected for a preferred apparent effect. Full design results and timestep sensitivity should be reviewed before interpreting or presenting the video. The renderer requires a complete study manifest for video generation and checks recorded hashes for displayed source files and cohort count curves.

For a technical check only:

```sh
python3 python/antigen_patch_campaign.py results/new_antigen_smoke --executable build/antigen_patch_demo --smoke
python3 python/render_antigen_patch.py results/new_antigen_smoke results/new_antigen_preview --preview
```

Smoke means three two-minute cases, one seed, the balanced mixture and dt=0.05. Its preview is explicitly labelled TECHNICAL PREVIEW ONLY. The renderer rejects attempts to make a scientific video from a smoke manifest. No MP4 was generated during the code-only implementation step; the subsequent full-study video is separate.

## Files and visuals

C++ dual_antigen.hpp/.cpp implements binary profiles, deterministic seeded assignment and recognition. Spatial patch initialization now accepts an optional 200-value q table; empty input retains previous q=1 behavior. antigen_patch_demo writes antigen_map.csv, per-class counts, final targets, run metadata, a completion marker and optional VTP/PVD positions. The map labels do not change over time.

validate_antigen_patch.py independently audits maps, series, endpoints, per-class survival, exposure budgets and exported geometry. antigen_patch_campaign.py coordinates paired cases and records summaries/contrasts. render_antigen_patch.py reuses the existing VTK scene and actual position trails; live target colors denote antigen profile, gold denotes effectors and coral denotes dead cells. Front transparency is cosmetic. Off-screen and outside-box counts remain explicit; plots include all targets. Bars show mean survival fractions within each initial class; an absent class has no bar. Video rendering samples stored states without interpolating trajectories.

## Completed verification

Six new GoogleTests cover the full recognition truth table and no double-positive boost, reproducible exact class counts, backward-compatible default behavior and geometry, invalid q tables, double-negative survival while other targets can die, and identical A/OR dynamics when B is absent. Six new Python tests cover map semantics, actual small-run exports, impossible class survival, prohibited unrecognized death and invalid CLI rejection.

Build and all 180 GoogleTest / 136 Python tests pass. The three smoke cases and their 27 VTP snapshots pass independent validation. The subsequent full study completed all 192 cases and 2,886 exported VTP frames. Saved file hashes, class/overall means and paired Monte Carlo intervals were independently checked. The balanced-mixture video uses the predetermined first seed, 7300, with 16-run curves and per-class survival fractions. The 1920x1080 MP4 has 301 frames at 12 fps (25.083 seconds); complete decoding passed.

## Pipeline hardening update

The [integration checks](pipeline_integration_tests.md) add a shared evidence contract before reporting or creating render output. For an end-to-end technical check, use campaign --verification, report --verification and renderer --preview. The short technical mode cannot generate a scientific video. The original full study and video remain unchanged.
