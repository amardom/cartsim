# Optional effector loss: synthetic sensitivity

Design fixed before implementation. Each living effector is lost irreversibly at constant rate mu/min, independent of its occupancy. Loss frees its engaged target without killing it. Stable effector IDs remain stored; free, engaged and lost time partition the initial effector time budget. This is a lumped numerical disappearance mechanism, not exhaustion, metabolic impairment or type-1/type-2 biology.

Default mu=0 must reproduce pre-change fixed-population and proliferating-target outputs. No effector birth/expansion or functional attenuation is added. The no-contact loss process has Binomial(E0,exp(-mu*t)) survivors; use this analytic control plus exclusivity, release without target death, irreversible loss and output-cadence checks.

Sensitivity design: fixed 16 paired seeds 9000–9015, 200 initial targets (20 null), 20 initial effectors, volume 10^6, beta=1000, k=1, delta=1, 120 min. Target division g=0 or log(2)/120; effector loss mu=0 or log(2)/120 (illustrative 120-min loss half-life). Total 64 cases. Compare residual alive targets, living effectors and the paired loss effect within each target-growth law, with pointwise 95% Monte Carlo intervals. No clinical rates, independent biological validation or seed adaptation.

Positive loss uses a new output schema; old inference tools must reject it until their dynamic-risk-set likelihood is extended. Target growth and effector loss remain mechanistic hypotheses to constrain with assay-specific cell-count controls.

## Implemented output contract

Use `coculture_demo --loss MU` (per living-effector minute), optionally with `--division G`. Positive loss uses schema coculture_v4 / well_mixed_birth_loss_population. counts.csv includes living/lost effector counts and lost-time accounting; effectors.csv retains stable IDs, alive flags and free/engaged/lost times. Loss events carry the effector ID and its current target ID when occupied, blank otherwise. Division/lineage fields are retained even when g=0. Loss never emits a target death or ordinary separation.

The growth-aware replay validator now supports v3 and v4; fixed-population inference/observation tools still reject v4. No loss-aware parameter fitting has been added. Any claim about persistence in experimental data needs longitudinal viable-effector observations and their observation errors. A fitted disappearance rate would not by itself identify exhaustion, metabolism or immune coordination.

## Completed fixed sensitivity study

The 64 audited cases give these mean residual target counts at 120 min: fixed targets/stable effectors 80.688; fixed targets/effector loss 101.688; target growth/stable effectors 161.938; target growth/effector loss 220.562. Living effector means in the loss conditions are 9.812 and 10.125, respectively, versus initial 20. Rates are synthetic and not inferred from ALL. More than 200 living targets is possible because births are tracked.

Paired increases caused by adding the prescribed loss rule are 21.000 [16.938,24.500] cells without target growth and 58.625 [48.812,68.812] with growth. These quantify behavior of the selected model/parameters, not clinical resistance. Both cell populations need assay-specific constraints before interpreting the residual burden.

The explicit zero-loss output files match pre-change fixed and growth references byte for byte. All 64 cases passed dynamic-state/lineage/time replay; an audit checked 384 output hashes, source/engine identity and independently recomputed paired intervals from final targets.

Reproduction:

```sh
python3 python/coculture_loss_study.py results/new_loss_study --executable build-release/coculture_demo
python3 python/validate_coculture_growth.py results/new_loss_study/growth1_loss1_seed9000
```

Next priority is a combined synthetic fit/predict test with measured/known target-growth and effector-survival controls, rather than adding more unconstrained molecular mechanisms. Old fixed-population estimates cannot silently be reused for dynamic populations.

Completed checks: release build, 166 GoogleTest cases (4 new), 105 Python tests (2 new integration cases), and git diff --check passed. No compiler warnings remain from the edited increment.
