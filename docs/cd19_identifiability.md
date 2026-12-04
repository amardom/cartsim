# What observations can explain incomplete elimination?

Completed model-analysis increment. This addresses the identifiability of the current synthetic model. It does not identify clinical relapse mechanisms, establish novelty, or validate an ALL assay.

## Exact structural limitation

For target i, the killing hazard during an encounter is h_i=k*q_i. Replacing every q_i by c*q_i and k by k/c leaves every transition rate unchanged, provided recognition remains in [0,1] and rates are valid. Encounter and separation rules are independent of q in this model. Consequently, the complete stochastic process has the same distribution under that transformation: total counts, individual outcomes, contacts and death times cannot resolve the absolute k/q split.

This is stronger than ambiguity of an endpoint curve. Additional complete imaging alone cannot solve this particular structural confounding. An independent functional constraint on recognition or killing is required; measured CD19 intensity by itself is not a known q. Alternatively, report effective contact-killing hazards without attributing them separately to antigen recognition and intrinsic killing capacity.

## Implemented complete-history diagnostics

```sh
python3 python/coculture_identifiability.py results/cd19_table_active_smoke_20261028
```

The script validates outputs first, then independently integrates:

- A=integral E_free(t)*N_free(t)/V dt, the encounter opportunity exposure.
- B=integral number_of_engaged_pairs(t) dt, contact exposure in pair-minutes.
- W=integral sum_over_engaged_targets q_i dt, recognition-weighted exposure.

Event-free intervals and the censored tail at the final horizon are included. Target depletion and exclusive occupancy change A after each event.

For a fully observed path with M encounters, S separations and D killings, the log likelihood, including event-channel factors, is

`M log(beta) - beta*A - M log(V) + S log(delta) - delta*B + D log(k) - k*W + sum_over_kill_events log(q_i)`.

Zero-rate channels with observed events have log likelihood minus infinity. Terms with zero event count contribute zero. Conditional on known q and complete histories, maximum-likelihood rate estimates are beta=M/A, delta=S/B, k=D/W when the corresponding exposure is positive. No exposure yields an undefined estimate, not an estimated rate of zero. Positive exposure with zero events yields a boundary estimate of zero, not evidence that the true rate is exactly zero.

These are conditional finite-sample point estimates, with no uncertainty intervals or robustness to missing events yet. They need not equal generating values in a short realization. The script is not an experimental-data fitter and must not silently treat missed contacts, delayed death markers or loss of tracking as exact model events.

## Concrete data requirements

| Data | What it constrains | Remaining limitation |
|---|---|---|
| Initial counts, volume, timestamps and viable counts over time | Population trajectory and assay exposure | Does not uniquely assign encounter, recognition or killing causes |
| Full effector/target identities and encounter histories | Available-pair exposure and encounter intensity | Requires an operational contact definition and tracking completeness |
| Encounter termination and target-resolved death timing | Separation and effective killing during encounters | Marker delay and missed events need an observation model |
| CD19 measurement with units, controls and sample identity | Measured antigen distribution | Does not supply effective q automatically |
| Independent functional calibration or controlled intervention | Can constrain the k/q decomposition | Must justify what the intervention changes; no selective manipulation is assumed |
| New sample/donor/condition withheld from calibration | Predictive comparison | Distinct cells from one well are not biological replicates |

Before using real data, assess baseline death, proliferation and effector expansion/loss over the observation horizon. If these matter, the current fixed-population model is inadequate and must be extended. Persistent CD19-positive disease, antigen modulation, exhaustion, lineage switching and clinical relapse are not yet represented by specific mechanisms.

## Verified synthetic example

The six-target smoke path has 112 encounters, 107 separations and 5 killings. Estimated rates from that single complete history differ from generating rates, as expected with finite stochastic data. Under q->q/2 and k->2*k, log likelihood changes by approximately -5.7e-14, consistent with floating-point rounding around exact symmetry. This is a model identity, not a discovered biological mechanism.

Five Python tests check hand-computed integrated exposures including depletion/censoring, the likelihood symmetry, undefined zero-exposure estimates, conditional likelihood maxima and rejection of invalid event histories. No C++ model changes are required for this increment.

## Focus for the collaboration demonstration

Ask which observed residual population is compatible with limited encounter exposure versus low effective killing during encounters, and whether independent antigen/functional data can discriminate the remaining explanations. Present competing hypotheses and prediction requirements, not a diagnosis of why a specific child's therapy failed.

Next increment: summarize effective killing and exposure by initial target class, then specify a held-out assay comparison with an explicit observation contract. Multi-antigen rescue should follow a verified CD19-only comparison and laboratory selection of feasible targets/constructs. Type-1/type-2 coordination and metabolic mechanisms require additional experimental constraints, not relabeling an abstract rate.

Completed verification: release build and all 157 GoogleTest / 83 Python tests passed. git diff --check passed. The synthetic report records source-output hashes. No experimental fit or production campaign was performed.
