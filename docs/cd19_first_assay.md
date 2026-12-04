# CD19: first incomplete-elimination assay

The [single-pair kernel](cd19_pair_kernel.md), [population kernel](cd19_population_kernel.md) and [assay runner](cd19_runner_pilot.md) implement this design. The [completed controlled study](cd19_controlled_results.md) reports its synthetic results.

## Question

In an idealized coculture with a fixed number of CAR-T effectors, how do encounter frequency, effective CD19 recognition and killing capacity during contact change the number and composition of surviving targets at a fixed horizon?

The aim is to distinguish incomplete-elimination regimes inside a minimal model and identify observations that distinguish competing explanations. A total viability curve alone cannot assign a patient failure mechanism. A second antigen follows verification of CD19-only behavior.

The clinical distinction between relapse with retained CD19, antigen loss and lineage switch motivates the study question. Synthetic parameter values are specified independently of the cited clinical data:

- Lamble et al., Blood Advances (2023): https://doi.org/10.1182/bloodadvances.2022007423

## Proposed well-mixed population model

A continuous-time event-driven process, with no integration timestep. Output cadence must not change events. Do not transfer gastric geometry, clearance laws or GSU rates.

Each target has a persistent ID, alive/killed state and fixed effective recognition q19 in [0,1]. Each effector is free or engaged. Each target and effector belongs to at most one encounter. An encounter is a physical opportunity, not a demonstrated synapse.

Every free effector–target pair encounters at rate beta/V; total encounter rate is beta*E_free*N_free/V, with uniform choice among available pairs. beta has units of volume/minute. During an encounter, killing at k*q19 competes with separation at delta (rates per minute). Killing releases the effector and removes the target from the living pool; separation releases both. No refractory period is included initially.

q19=0 targets can occupy encounters without killing. This differs explicitly from the old spatial target-engagement rule. Detachment is independent of recognition in this first hypothesis. q19 is not cytometry intensity, antigen copies or a clinical positivity threshold; a measured-antigen-to-recognition function requires experimental constraints. k is an effective cytotoxic scale, not a molecular model of exhaustion, metabolism or cross-type immune coordination.

Excluded initially: marrow structure, 3D migration, debris barriers, baseline death, target proliferation, effector expansion/loss, antigen modulation, exhaustion, metabolism and lineage switching. Without growth and longitudinal validation we predict neither relapse nor clinical MRD.

## Fixed synthetic design

Verify small controls before launching any campaign. Illustrative baseline: 200 targets, 20 effectors, V=10^6 cubic micrometres, beta=1000 cubic micrometres/min, delta=1/min, horizon 120 min. These values define the synthetic demonstration.

Factors: encounter multipliers .25,1,4; k=.25,1,4/min; four populations with the same total count: all q=1; all q=.25; 10% q=0 and the rest q=1; 50% q=0 and the rest q=1. Fractions are exact, with assignments retained for paired comparisons. Additional controls: beta=0, k=0, all q=0 and zero effectors.

Proposed production cohort: 32 seeds 2000–2031, giving 1152 factorial cases plus controls. Engineering pilot seeds 1900–1903 are separate. Any redesign after the pilot is documented before production. Do not increase n to obtain a desired outcome. Paired seeds do not guarantee perfect noise cancellation after trajectories diverge.

## Outputs and contrasts

Primary endpoint: living count at 120 min by initial recognition class and total. Secondary outputs: survival time series, encounters and contact time by class, kills, separations and effector-time budgets. Preserve initial class labels after death.

Predeclared contrasts: survivor change when k rises from 1 to 4/min at each population/encounter rate; survivor change when beta rises from baseline to four times baseline at each population/k. Report both with Monte Carlo uncertainty; impose no arbitrary clinical failure threshold or trajectory-level monotonicity. Resample complete simulations, not individual cells as independent replicates.

Survival of q=0 targets is imposed by construction and provides neither novelty nor experimental validation. The quantitative interest is interaction with unproductive encounters and finite effector capacity, plus limits on mechanism identification from aggregate endpoints.

## Acceptance gates

- Exact target/effector conservation, exclusive occupancy, irreversible death, monotone time, finite nonnegative rates and bounded recognition.
- No encounters for beta=0 or zero effectors; no killing for k=0 or all q=0; deaths cannot exceed initially recognizable targets.
- Analytic initially engaged pair: P(killing before separation and t)=h/(h+delta)*(1-exp(-(h+delta)*t)), h=k*q. Handle zero total rate separately. Fix probability tolerances/sample counts before execution.
- Independent master-equation reference including repeated encounters, rather than reimplementing the sampler as its own oracle.
- Reproducible seed/configuration; output cadence leaves events/endpoints unchanged; explicit units and independent streams.
- Unproductive q=0 occupancy and effector-time accounting summing to E*T.
- GoogleTest with each C++ increment; build, CTest and applicable Python tests pass.
- Add auditable output/checkpoints and verified resume after the kernel is established. Parallelize cases first, profile and measure performance before claiming HPC scaling.

## Experimental bridge

Minimum assay metadata: initial target/effector counts, volume, timestamps, viability counts, donor/sample/batch identity. Separating encounter from killing needs target-resolved contacts and death markers with timing uncertainty. Recognition needs CD19 measurements plus functional controls constraining measurement-to-q mapping. Cytometry alone does not determine beta or k.

Agree an observation function and errors before fitting. Assess baseline death and proliferation: if non-negligible, extend the model before interpretation. Reserve an independent condition/sample/donor for prediction; cells within a well are not biological replicates.

Roadmap: single-pair kernel and analytic GoogleTest; population exclusivity and heterogeneous CD19; auditable output and campaign; then a second antigen with joint expression and explicit receptor logic. The existing software foundation does not make all these extensions already available.
