# Spatial recognition feasibility pilot

## Question and fixed design

In a synthetic CLDN18.2-recognition model of a gastric microtumor, does the spatial
arrangement of antigen-null cells change how delayed clearance limits the benefit
of faster contact killing? This is a computational therapy-mechanism study,
not an experimental therapy comparison or a patient-response prediction.

The primary endpoint is the number of initially positive cells killed by 30 min,
including dead and already removed cells. The paired primary interaction is:

`I = [K(immediate, rate4)-K(immediate, rate1)]
   - [K(delayed, rate4)-K(delayed, rate1)]`.

Positive I means the benefit of faster attack is smaller with delayed clearance.
All maps start with 272 positive and 117 antigen-null cells. A killed-positive
fraction uses the fixed 272 denominator. Each geometry has 389 radius-5 um cells
inside a 50 um envelope. These values and the null fraction are synthetic fixtures.

Factors: three maps (dispersed/core/shell), two clearance laws (immediate 0+0 min
versus hold 2 + shrink 4 min), two reference contact hazards (1 and 4/min), and two
timesteps (.0125 and .00625 min). Four paired replicate blocks (1000–1003) give
96 runs. Release rate is 1/min, refractory time .5 min. Motility and initial CAR-T
count remain at the established demo values. No biological parameters are fitted.

Within a block, geometry seed is `100000 + block ID`, map seed is `200000 + block
ID`, and dynamic seed is the block ID, in independent RNG namespaces. Geometry
is shared across all conditions; each map is identical across rate, clearance and
timestep. Independent blocks vary geometry, random-map realization and dynamics
together: this pilot does not separately estimate their variance components.

## Secondary endpoints and interpretation

- Initially central positives: centers within 25 um of the origin at t=0.
  Denominators depend on map. If no central positives exist, their killed fraction
  is undefined (blank in CSV), not zero. Central fractions are descriptive and
  cannot be interpreted as comparisons of identical target cohorts across maps.
- Population time blocked by live and dead cells. Live blocking includes both
  positive and null targets: it cannot alone attribute blocking to negative cells.
- Exact endpoint identities and recognition are exported, including removed cells,
  to avoid survival bias caused by rendering only remaining cells.

Four blocks are a feasibility pilot. Do not use this size to claim population
precision, a biological threshold, novelty or equivalence between architectures.
The initial numerical screen checks whether the absolute paired mean change in I
on halving dt is below one killed cell per map, and reports the largest individual
change. This is a planning screen, not a certification of temporal convergence;
larger cohorts and per-arm controls are needed before a scientific conclusion.

## Execution and audit

```sh
cmake --build build-release -j 2
python3 python/spatial_recognition_study.py results/new_spatial_pilot --executable build-release/cartffront --workers 4 --seeds 4
```

Four workers launch independent single-threaded simulator processes. They are not
CPU-pinned. New output directories protect existing results. Each campaign writes
the source and executable hashes, exact seeds, factor definitions, case logs,
runtime, validation status, case endpoints, paired interactions and numerical screen.
Failures produce a failed manifest rather than a completed report. The original pilot script is a fresh-run launcher. The subsequent
[budgeted coordinator](resumable_campaigns.md) adds verified reuse and retry in the
same campaign, retaining failed attempts.

The importer checks whole-run cell conservation, irreversible states, person-time
budget, matched geometries/maps, antigen-null survival, endpoint consistency and
recorded experimental parameters. The endpoint exporter has GoogleTest coverage;
Python tests check removed-target accounting, zero denominators and incomplete data.

## Preparing the proposed four-core, approximately 12-hour run

The local pilot measures throughput and produces a rough same-host capacity
projection. A 12-hour/four-worker run is a reasonable future budget for a preliminary
**model** report, but elapsed runtime is not a scientific acceptance criterion.
Before that run:

1. Inspect the pilot and define the final parameter ranges, number of independent
   blocks, primary contrasts and numerical checks before spending the budget.
2. Add checkpoint/resume and explicit case/time limits; reserve room for failures
   and refinement. Benchmark the actual target host and estimate storage from case
   sizes. The pilot's throughput is not guaranteed for larger tumors or richer biology.
3. Generate a report containing assumptions, outcomes, uncertainty, numerical limits
   and provenance. Clearly distinguish a synthetic mechanism result from validated
   evidence about CLDN18.2 therapy.

No half-day execution is launched by this increment. Adapting maps, hazards and
clearance is already inexpensive. Changes of therapy or introduction of infusion,
proliferation, exhaustion or a new antigen mechanism require explicit model changes,
data and corresponding verification. The current modularity facilitates that work
without establishing biological validity in advance.

Infrastructure update: the subsequent [resumable coordinator](resumable_campaigns.md)
now implements case-level checkpoints, soft dispatch budgets and complete-design
reports. It remains necessary to fix the scientific design and storage budget
before a half-day allocation; measured-data calibration is still separate.
