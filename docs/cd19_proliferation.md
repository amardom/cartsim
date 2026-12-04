# Synthetic target-proliferation sensitivity

Design fixed before implementation. Add constant division rate g per living target per minute, default zero. A division adds one free daughter with the parent's immutable recognition and founder ID; the parent retains its ID and any ongoing effector contact. This is a memoryless net +1 birth abstraction, not a mechanical cell-cycle model. Both free and engaged living targets divide at g. No carrying capacity, cell-cycle age, antigen mutation or effector expansion is included.

Record parent, founder and birth time for every daughter, plus division events and cumulative births. Conservation becomes initial targets + births = alive + killed. Daughter measurements are not copied as if experimentally measured; only model recognition is inherited. A configurable resource cap must fail explicitly before exceeding storage, never clamp growth as a biological carrying capacity.

Verification: zero growth reproduces the prior event trajectory/output; pure birth without effectors matches E[N]=N0 exp(g*t) and Var[N]=N0 exp(g*t)(exp(g*t)-1); lineage/event consistency, inherited recognition, occupied-parent division, output-cadence invariance and cap rejection have tests.

Predeclared small sensitivity study: 16 paired seeds 8000–8015, 200 initial targets, 20 effectors, 20 null targets, baseline beta=1000, kill=1, detach=1, volume=10^6 and horizon 120 min. Compare g=0, log(2)/240, log(2)/120 per minute: illustrative infinite/240/120-min pure-birth doubling times, not ALL estimates. Compare alive-count changes with paired pointwise 95% Monte Carlo intervals; also report births/kills and lineage-resolved null descendants. Positive growth need not increase a particular paired trajectory's final alive count because event sequences diverge. No clinical threshold or selective seed expansion.

Existing inference/observation tools for fixed populations must reject positive-growth output until their likelihood and exposure accounting are extended. This increment adds a growth-aware replay validator, not growth-aware parameter inference or clinical relapse prediction.

## Implemented API and outputs

`coculture_demo --division G --max-targets N` enables optional growth. The default rate is zero and defaults preserve the prior schema/trajectory. Positive growth uses coculture_v3 / well_mixed_birth_population, with an appended births count, division events carrying parent/child IDs, and final target parent/founder/birth-time fields. input_targets.csv archives initial cells only; daughter recognition is inherited model state, not a copied experimental measurement. The cap bounds total stored target records, including dead targets, and fails incomplete when reached.

The dedicated `python/validate_coculture_growth.py` reconstructs every daughter and verifies lineage, occupancy, inherited recognition, irreversible killing, counts and effector time budgets. Fixed-population validators and inference tools deliberately reject v3. No growth-aware fitting or missing-observation analysis is implemented.

Reproduce the finite comparison:

```sh
python3 python/coculture_growth_study.py results/new_growth_study --executable build-release/coculture_demo
```

## Completed synthetic results

Across the 16 paired seeds, mean alive at 120 min is 80.625 without division, 117.812 with illustrative pure-birth doubling time 240 min, and 168.625 with doubling time 120 min. Mean changes versus no division are 37.188 [31.125,43.375] and 88.000 [79.812,95.250] cells. Mean killed simultaneously rises from 119.375 to 137.938 and 160.625. These finite comparisons show why cumulative killing alone does not determine residual burden when targets divide. They do not estimate leukemia growth, clinical relapse or treatment efficacy.

The pre-change six-file output reference and explicit zero-division run match byte for byte in this local build. All 48 cases passed event/lineage replay; 288 output hashes passed audit, and paired intervals were independently recomputed from final target counts. Prior same-model prediction experiments were fixed-population checks; this extension does not retroactively validate them for proliferating populations.

A proliferation control measured under the actual assay conditions is now an explicit required input before interpreting long-horizon residual counts. Model growth is memoryless and independent of recognition/contact state; those assumptions need experimental scrutiny, as does the omission of effector expansion/loss.

Completed checks: release build, 162 GoogleTest cases (5 new), 103 Python tests (2 new integration cases) and git diff --check passed. Build warnings introduced during editing were corrected before final verification.
