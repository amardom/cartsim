# Effective target recognition: implementation and verification

## Implemented rule

Each `TumorCell` carries immutable dimensionless recognition `q` in [0,1].
The default is 1. During attackable contact the effective death-event hazard is

`lambda_effective(t) = attack_rate_per_min * q_target(t)`.

The existing exponential clock accumulates `q * contact_minutes`, retaining its
residual exposure and independent RNG stream across target switches. Returned
event times are physical minutes; competition with detachment therefore uses
`reference_wait / q` for attack and an unscaled physical detachment clock.
This is a memoryless hazard construction, not accumulation of intracellular damage.

- q=1: reference-positive normalization, preserving previous simulation dynamics.
- q=0: idealized antigen-null control. The cell is skipped as an attack target;
  attack and contact-release clocks are not advanced for that unrecognized cell.
  Ordinary motility and swept-sphere exclusion remain active. A touching positive
  target can still be selected even if a null cell appears earlier in the array.
- 0<q<1: effective hazard modulation. This is an uncalibrated modeling assumption,
  not antigen copies per cell, an accessibility measurement or a fitted Hill law.

Recognition does not change radius, clearance, or state transitions after death.
Null cells could still be marked dead by a separate externally implemented cause;
we have not added spontaneous/background death or inferred it from GFP ratios.
All positive q values retain the existing contact engagement rule. q=0 switches
to ordinary motility: behavior near zero is not a smooth antigen-dependent binding
model, and recognition-dependent adhesion/detachment is not implemented.

## Configuration and traceability

The CLI accepts `--recognition Q`, applying a uniform coefficient to all tumor
cells, and records it with `recognition_model=effective_contact_hazard_multiplier`
in `run.txt`. `calibrated=false` remains explicit. Heterogeneous populations are supported by the C++ per-cell constructor and tested.
The subsequent [spatial-map increment](recognition_maps.md) adds controlled CLI
assignments and per-cell CSV export. Measured antigen maps and antigen-colored
rendering are not implemented.

```sh
./build/cartffront results/new_null_control --geometry irregular --duration 10 --dt .025 --attack-rate 4 --detach-rate 1 --recognition 0 --no-frames
./build/cartffront results/new_positive_control --geometry irregular --duration 10 --dt .025 --attack-rate 4 --detach-rate 1 --recognition 1 --no-frames
```

## Verification

Twelve new GoogleTest cases in `tests/recognition_test.cpp` check finite coefficient
bounds, null exposure and RNG preservation, inverse event-time scaling, integrated
hazard across target switches, contact-partition invariance with fractional q,
null survival and exclusion, ordinary null-contact motility, mixed touching target
selection, positive defaults, analytic fixed-contact survival across three timesteps,
analytic competing-event probabilities, and CLI validation. Some related checks
share a test case. Full suite: **114 GoogleTest and 30 Python tests passed**.

Before editing C++, two reference runs were captured using the pre-change binary
(engine at commit 71cacbd): irregular geometry seed 2026, dynamic seed 42,
10 min, dt=.025 min, attack rate 4/min, release rate 0 or 1/min, default clearance
and 24 CAR-T cells. After the edit, explicit q=1 reproduced `counts.csv`,
`cart_telemetry.csv`, and `initial_tumor.vtp` byte for byte for both runs. Runtime
and metadata are intentionally not compared byte for byte.

An additional q=0 run with release rate 1/min retained all 389 live tumor cells,
zero deaths/removals, zero attackable-contact time and zero detachments. It recorded
24.17759685565171 CAR-T-min blocked by live geometry, with exactly 240 CAR-T-min
accounted over the 10-min run. This checks exclusion remains active; it does not
estimate real antigen-null tumor behavior. Local run artifacts and test log are
in ignored `results/recognition_reference_20261028/`, including `verification.json`.

## Relationship to experimental evidence

The [gastric GSU benchmark](cldn18_gastric_benchmark.md) motivates an antigen-null
control. These code checks verify the proposed rules; the q=0 outcome is imposed
by construction and must not be presented as independent experimental validation.
No experimental GFP trajectory has been fitted or reproduced by this increment.
The published 98-hour assay still needs a reporter observation model and an assay
geometry/time-horizon model before comparison with our short spatial simulations.

Next useful scientific increment: controlled heterogeneous recognition maps, with
fixed geometry and paired random seeds, to separate resistant-cell spatial blocking
from delayed clearance of killed positive cells. Such runs would be synthetic
mechanism experiments, pending independent measurements of recognition and clearance.
