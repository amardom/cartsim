# Dynamic-population fit/predict/reveal rehearsal

Design fixed before execution. Synthetic same-model test with exact histories and known q; not experimental or clinical validation.

Estimate target division from eight no-effector controls (seeds 10000–10007), effector loss from eight no-target controls (11000–11007), and encounter/killing/separation from 16 cocultures (12000–12015, 20 initial effectors). Each target-containing assay starts with 200 cells, 20 q=0/rest q=1; volume 10^6 cubic micrometres, horizon 120 min. Effector-only controls start with 20 effectors. Controls retain the same constant per-cell rates as cocultures by construction, an assumption to test experimentally.

Generating beta=1000, killing=1/min, separation=1/min, target division=log(2)/120/min and effector loss=log(2)/120/min belong to the generator only. The estimator uses counts/exposures from the relevant calibration strata. Growth exposure is integral N_alive dt, loss exposure integral E_alive dt; encounter exposure uses free LIVING effectors and free living targets, and contact killing uses q-weighted occupied time. Include censored tails and daughter lineages.

Fit pooled point rates, then 64 stratified bootstrap resamples of whole wells independently within each of the three control/calibration strata. Simulate two trajectories per draw at 40 initial effectors (128 predictions, seeds 13000–13127). Freeze prediction/input/code hashes before generating 16 new held-out cocultures (14000–14015). Evaluate alive target counts and living effector counts; no refitting. Target-count MAE <=15 is a predeclared illustrative engineering check, not an experimental precision target. Report interval inclusion without interpreting 16 simulations as a coverage guarantee.

Known q removes recognition-scale ambiguity only here. Missing observations, nonlinear density regulation, antigen evolution, effector expansion and contact-dependent changes in growth/loss remain absent. Successful transfer checks this pipeline under the specified model, not whether biological control rates actually transfer to coculture.

## Completed rehearsal

All 176 trajectories passed replay validation: 8 growth controls, 8 survival controls, 16 cocultures, 128 predictive trajectories and 16 withheld outcomes. Frozen mean viable-target prediction is 111.547 with empirical predictive interval [89,143]. Held-out mean is 116.312 and MAE 11.631 cells; 15/16 endpoints lie in the interval. The predeclared illustrative <=15-cell engineering check passes.

Frozen living-effector prediction is 20.711, interval [14,27]; held-out mean is 18.438 and MAE 3.793. These small same-model samples do not establish interval calibration or new-donor generalization. More than 200 viable targets would be possible because births are explicit.

An audit verified all 1056 essential output hashes and engine/source identities. It independently recovered target/effector control risk integrals from event times, contact durations from open encounter episodes, all five pooled rates and held-out scoring. Frozen predictions remained unchanged. The original prediction record is stored before held-out generation in program order, not independent human blinding.

Artifacts: results/cd19_dynamic_holdout_20261029 contains fit.json, frozen_prediction.json, evaluation.json, audit.json and each audited trajectory. No uncertain-event or interval-censored fitting was performed; the earlier fixed-population missing-window estimator is not automatically valid for these dynamic populations.

Next requirement: test whether growth/survival controls transfer to coculture and choose a real observable/held-out condition with the experimental team. Further synthetic rehearsal cannot establish that transfer assumption biologically.

Completed checks: release build, 166 GoogleTest and 109 Python tests passed; git diff --check passed. Four new Python tests verify living risk sets, censored exposure, control-stratum estimation, zero-exposure handling and exclusion of lost effectors. No C++ rule changed in this increment.
