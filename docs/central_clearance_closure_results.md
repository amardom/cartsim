# Central clearance question: additional temporal refinement

16 unchanged paired blocks, 160 new dt=0.0015625 min cases and 160 revalidated dt=0.003125 cases. Previous campaigns preserved.

| Full removal time (min) | Mean extra kills, rate 1 to 4 | Paired 95% interval | Mean gain lost vs immediate | Paired 95% interval |
|---|---:|---:|---:|---:|
| 0 | 26.812 | [20.312, 33.375] | 0.000 | [0.000, 0.000] |
| 1.5 | 18.188 | [14.062, 22.812] | 8.625 | [5.125, 11.938] |
| 3 | 10.812 | [8.125, 13.688] | 16.000 | [11.688, 20.188] |
| 6 | 6.938 | [5.438, 8.625] | 19.875 | [14.688, 25.062] |
| 12 | 5.250 | [3.875, 6.688] | 21.562 | [15.875, 27.375] |

Numerical checks outside the unchanged +/-1-cell interval target: 0/20.

Fixed 30-min horizon; all targets recognizable. Prescribed full removal time is not observed pore-opening time. Rates are per minute of contact. Intervals are paired, pointwise Monte Carlo bootstrap intervals conditional on synthetic model assumptions, not biological uncertainty.

An additional finite refinement checks the declared target; it is not a general convergence proof. Any residual failure remains explicit. No seed-count increase or tolerance relaxation. No GSU fluorescence parameter enters the spatial model.

The question addressed is reduction of a finite 1-to-4 contact-rate benefit by persistent excluded volume. No asymptotic plateau, clinical threshold or validated gastric clearance is established.
