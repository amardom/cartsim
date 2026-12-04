# One-switch search-boundary sensitivity

Same data, controls and reporter equations. Earlier/finer switches: 2..46h every 2h. Rate upper bound audited to .6/h at the selected time; local rate spacing halved to .00125/h in +/- .01/h neighborhoods. Selection uses 0-48h only.

| Donor | Control | Stage | k before / after (1/h) | Switch (h) | Later log-RMSE |
|---|---|---|---:|---:|---:|
| ND4 | constant | reference | 0.00000 / 0.03750 | 8 | 0.2357 |
| ND4 | constant | expanded_time | 0.00000 / 0.08750 | 12 | 0.0917 |
| ND4 | constant | wide_rate_at_selected_time | 0.00000 / 0.08750 | 12 | 0.0917 |
| ND4 | constant | fine_local_rate | 0.00000 / 0.08625 | 12 | 0.0849 |
| ND4 | adaptation | reference | 0.00000 / 0.11000 | 16 | 0.0959 |
| ND4 | adaptation | expanded_time | 0.00000 / 0.09500 | 14 | 0.0862 |
| ND4 | adaptation | wide_rate_at_selected_time | 0.00000 / 0.09500 | 14 | 0.0862 |
| ND4 | adaptation | fine_local_rate | 0.00000 / 0.09375 | 14 | 0.0796 |
| ND5 | constant | reference | 0.01500 / 0.10500 | 8 | 0.2018 |
| ND5 | constant | expanded_time | 0.01500 / 0.10500 | 8 | 0.2018 |
| ND5 | constant | wide_rate_at_selected_time | 0.01500 / 0.10500 | 8 | 0.2018 |
| ND5 | constant | fine_local_rate | 0.01625 / 0.10500 | 8 | 0.2054 |
| ND5 | adaptation | reference | 0.00000 / 0.10500 | 8 | 0.1980 |
| ND5 | adaptation | expanded_time | 0.00000 / 0.10500 | 8 | 0.1980 |
| ND5 | adaptation | wide_rate_at_selected_time | 0.00000 / 0.10500 | 8 | 0.1980 |
| ND5 | adaptation | fine_local_rate | 0.00000 / 0.10500 | 8 | 0.1980 |

Final local fits still improve over constant-rate baseline: 4/4.
Final expanded-time boundary hits: 0/4; zero initial rates: 3/4; local neighborhood edge hits: 3/4.

These are optimization sensitivity diagnostics, not biological validation. More search flexibility guarantees non-increasing training loss, not better future prediction. Report later errors even when they worsen. Physical-zero bounds, sparse persistence choices and local search prevent an identifiability or global convergence claim.

Do not add mechanisms or tune search settings further to improve the already inspected later curves. Retain this as a bounded descriptive analysis and seek independent measurements before spatial parameter transfer.
