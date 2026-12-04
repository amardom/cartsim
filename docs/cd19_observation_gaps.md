# Predetermined missing-observation windows: synthetic stress test

Fixed before execution. This is the first observation-imperfection increment, not arbitrary missing-contact fitting.

Use the previous 16 calibration histories and known q. In each 10-min period, retain its first fraction f of time, with f=1,.5,.1,.01,.001,0. Windows are nested, predetermined independently of events, and not selected to improve estimates. At each retained window start, observe the full alive/occupied state, then all events through its end. Lost windows are omitted entirely; no exposure or event count from a gap enters estimation. Exact states at window starts are a strong explicit observation assumption.

The observation generator can see the complete synthetic source to emulate a camera; the estimator receives only the saved observation object. The model is Markovian with constant rates, so conditional likelihood uses retained-window state/event exposure only. No interpolation, midpoints, zero-filling of missing contacts or estimation of events inside gaps is performed. This design does not cover missed events within a retained window, uncertain marker timing or informative tracking loss.

Pool retained counts/exposures across 16 wells. At each nonzero exposure level, bootstrap whole observed wells 64 times and simulate two trajectories per rate draw (128 predictions) at the previous held-out 40-effector condition. If any required exposure is absent, report unavailable rather than invent a parameter or drop inconvenient bootstrap draws. Zero observed events with positive exposure remain boundary estimates and can predict poorly. No exposure levels or seeds are added after results.

Freeze all level predictions before loading the previous held-out endpoints. Those endpoints have already been viewed in the earlier rehearsal: this is a retrospective stress evaluation, not a new independent blind validation. Reuse only as a diagnostic; the fixed design must not be tuned against them. Report MAE, mean error, predictive interval inclusion and the previous illustrative 15-cell engineering limit. A single cohort cannot establish a universal minimum observation fraction.

The zero-visibility control must explicitly fail identifiability. Tests must verify equality with full-history exposures at f=1, exact inclusion of ongoing contacts at window boundaries, omission of gap events, invalid snapshot rejection and absence of fabricated zero-rate estimates when exposure is zero. No C++ rules change.

## Completed stress test

Visible fractions 1,.5,.1,.01,.001 give predictive MAEs 4.012,5.342,4.024,21.359,58.727 cells respectively in the fixed previously seen holdout cohort. Zero visibility reports unavailable. The .01 and .001 cases exceed the predeclared 15-cell engineering limit. The .001 case still includes 15/16 outcomes in its wide [68,200] interval despite its poor mean prediction: interval inclusion alone is inadequate evidence of useful precision.

These outcomes do not determine a universal observation requirement. The window phases, constant-rate model, known q and exact boundary snapshots favor this particular estimator. More visibility need not yield monotonically better finite-sample error. No arbitrary missed-contact, marker-delay or informative-loss robustness is established.

All 96 saved observation files were revalidated. All five fitted point estimates were recomputed from observation-only payloads. All 3840 predictive-output hashes passed, frozen predictions remained unchanged, and evaluation metrics were independently recomputed from final target counts. The post-run snapshot-consistency hardening and original execution source are both recorded in audit.json; saved observations and fits are unchanged.

The next distinct challenge is missing events inside an otherwise observed segment or interval-censored event timing. Neither is equivalent to removing whole windows with fully known boundary states. Those cases need a new likelihood/observation model; do not reuse this estimator unchanged.

Code checks: release build, 157 GoogleTest and 101 Python tests passed; git diff --check passed. Six new Python cases verify window exposure, censoring, gaps, invalid/adjacent snapshots and full-visibility agreement with complete histories. No C++ rules changed.
