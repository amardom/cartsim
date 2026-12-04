# Controlled synthetic encounter/killing study

Fixed before execution. This implements the factorial design in cd19_first_assay.md; all parameters are synthetic.

Four populations of 200 targets: all q=1, all q=.25, 20 q=0/rest q=1, and 100 q=0/rest q=1. Fixed 20 effectors, volume 10^6 cubic micrometres, separation 1/min, horizon 120 min, sample interval 1 min. Encounter beta is 1000 times {.25,1,4}; killing scale is {.25,1,4}/min. Production seeds are 2000–2031, independent of engineering seeds. Total: 1152 factorial cases; zero-rate controls were verified separately in the engineering pilot and tests.

Primary contrast: additional kills from k=1 to 4, computed as alive(k=1)-alive(k=4), for each initial population/encounter level. Secondary contrast: additional kills from beta multiplier 1 to 4 for each population/k. Also report the same paired changes in recognizable survivors and survivors with/without any encounter. These are descriptive exposure groups, not biological mechanism labels. Positive values mean fewer surviving cells in the perturbed condition. No clinical failure threshold is imposed.

Use 4000 paired bootstrap resamples of whole seed blocks, fixed random seed 12345, to form pointwise exploratory 95% intervals. Cells are not independent replicates. These intervals describe Monte Carlo uncertainty conditional on this model, not biological uncertainty; there is no multiple-comparison correction or seed-count adaptation. Paired random streams can diverge after events; individual trajectories need not be monotone.

All cases undergo event replay, class/total reconciliation and configuration/recognition checks. Six essential output hashes, engine/source identity and immutable per-case checkpoints support verified reuse. Reject changed/corrupted output on resume. Retain interrupted attempts. Check exact distributional symmetry through matched reference q=1,k=1 versus weak q=.25,k=4 trajectories. This is an imposed model identity, not biological validation.

No integration timestep is used by the event sampler. Existing pair/population master-equation checks remain the numerical basis; this does not remove uncertainty about biology or observation errors. No new C++ rules, proliferation, exhaustion or relapse mechanism are added in this study.

The analysis must report the entire design regardless of sign. Preserve synthetic assumptions and the k*q identifiability limit in the figure/report. Measure runtime but do not call a four-worker run an HPC scaling benchmark.

## Completed results

All 1152 cases and all 96 expected trajectory-equivalence pairs passed. At baseline encounters, increasing k from 1 to 4/min yields 31.469 additional kills [29.188,33.812] for all q=1 and 67.969 [65.625,70.312] for all q=.25. These are finite synthetic contrasts, not predicted clinical treatment benefits.

At fourfold encounter intensity, the all-q=1 increase yields only 2.219 [1.656,2.812] additional kills. Interpret this alongside absolute residual counts: mean alive falls from 2.375 to .15625 of 200 targets. A small incremental benefit here reflects proximity to complete elimination, not evidence of a new resistance mechanism or a general plateau. Fixed q=0 populations have imposed survivor floors and must not be compared as if their maximum killable populations were equal.

The raw endpoint means, 96 paired contrasts and figure are saved in results/cd19_controlled_study_20261028. The audit independently recomputed survivor classifications from final target/event files and all 96 bootstrap intervals without importing campaign analysis; 6912 essential-file hashes and engine/source identities passed. The audit script is retained alongside its JSON evidence.

Four-worker simulation, validation and analysis took about 71 s on this run. This is not a scaling or performance benchmark. All 157 GoogleTest and 92 Python tests passed; release build and git diff --check passed. Three new Python cases verify contrast direction/design completeness and checkpoint reuse/corruption rejection. No C++ rules changed.

The next scientific requirement is a specified held-out experimental comparison with measured contact/death uncertainty and independently constrained recognition or effective killing. More synthetic sweeps cannot resolve the exact k*q ambiguity.
