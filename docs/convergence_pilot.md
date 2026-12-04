# Pilot decision

Use dt = 0.05 min provisionally for the current 30-minute, 389-tumor-cell / 24-CAR-T prototype with hold=2 min and shrink=4 min. The CLI default remains 0.1 min for backwards compatibility; pass --dt 0.05 explicitly.

32 paired seeds per step; 96 runs. All final-time pointwise bootstrap intervals fit the exploratory tolerances declared before running. Relative to dt=0.025, dt=0.05 has +0.1875 living cells on average (95% paired bootstrap interval [0, 0.375]), +48.78 um3 retained dead volume, -0.0153 um mean center depth, and -0.0916 um maximum center depth. Mean runtime is 0.449 vs 0.874 seconds without frames.

Refinement changes results measurably; the pilot supports practical finite-step stability for these observables and this regime, not exact convergence. No calibrated biological prediction follows.

Maximum absolute differences between ensemble mean curves on the common integer-minute grid (dt=0.05 minus dt=0.025):

- alive: 0.3125 at t=27 min.
- dead_volume_um3: 74.9605 at t=17 min.
- mean_center_depth_um: 0.0155519 at t=29 min.
- max_center_depth_um: 0.251453 at t=22 min.

Time-curve differences above are descriptive and have no simultaneous confidence band. Dead-volume means are not monotone with refinement. Further work: a finer reference and more seeds if small treatment effects are sought; repeat the pilot after changing clearance regimes or mechanics; quantify confidence bands across time before claiming trajectory-level equivalence.

Verification: 55 GoogleTest tests, including fixed-contact analytic survival at three timesteps; 3 Python analysis tests; manual CLI integration checks for non-divisible duration, PVD timestamps, full-width seed, existing-output protection, and invalid options.

Raw results, source/executable hashes, run logs, bootstrap summaries, and common-grid curves: results/convergence_001/.
