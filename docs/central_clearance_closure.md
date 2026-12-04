# Temporal verification closure: fixed next refinement

Before launching this stage, the remaining failure is the absolute killed count at scale .25, rate 4/min: dt .00625 minus .003125 gives mean -.4375 and paired bootstrap interval [-1.125, 0]. The existing strict acceptance rule is -1 < lower and upper < 1 cells.

This stage fixes dt .003125 versus .0015625 min across the entire original 5-scale, 2-rate, 16-block design. It reuses/revalidates 160 existing cases and computes 160 new cases. Same engine, geometry seeds, trajectory seeds, physical parameters, horizon and 4000 paired bootstrap replicates. No added seed blocks, tolerance changes, selective-arm acceptance or replacement of historical results. All 20 numerical controls are evaluated together.

The extra halving is motivated by the observed failure and is explicitly a new verification stage. It is not evidence of general asymptotic convergence. If a control fails, retain the result as a limitation rather than claiming resolution. Biological validation remains separate.

```sh
python3 python/clearance_frontier_refinement.py results/central_clearance_refined_20261028 results/central_clearance_closure_20261028 --executable build-release/cartffront --workers 4 --coarse-dt .003125 --fine-dt .0015625
```

## Completed result

All 160 new simulations completed and all 20 controls passed. The original failing arm has coarse-minus-fine mean -0.0625 cells and paired bootstrap interval [-0.1875, 0], compared with [-1.125, 0] previously. Fifteen paired endpoint counts match exactly and one differs by one cell. The most extreme interval endpoint among the 20 controls is 0.75 cells, strictly within the unchanged +/-1 target.

At dt .0015625 min, immediate-removal incremental benefit is 26.8125 cells and the 6-min law gives 6.9375 cells; attenuation is 19.875 [14.6875, 25.0625]. The descriptive lost-benefit fraction is 74.13%. Historical refined values were 26.9375, 6.9375 and 20.0 respectively. The mechanistic conclusion is unchanged. Total unique simulations across four time steps: 640.

This closes the declared finite-step numerical exception on this fixed design; it does not prove convergence for all observables, parameters or geometries, or provide biological validation. The original 19/20 report and video remain historical outputs at dt .003125; no rendered values are silently replaced.

Validation: 130 GoogleTest and 73 Python tests passed; release build and whitespace checks passed. No C++ implementation changed. See [the full closure results](central_clearance_closure_results.md).

Independent audit passed: all 640 unique simulations across the four steps, 3840 essential-file hashes, raw final-state counts, final-time budgets, geometry pairing and all bootstrap statistics reproduced without importing the campaign analysis. Script and JSON evidence are stored in results/central_clearance_closure_20261028/audit_closure.py and independent_audit.json.
