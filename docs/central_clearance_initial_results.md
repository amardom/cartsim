# Central spatial clearance question

320 cases; 16 paired blocks; 4 workers; 30-min horizon. All cells recognizable, no fitted GSU parameters.

| Full removal time (min) | Mean extra kills, rate 1 to 4 | Paired 95% interval | Mean gain lost vs immediate | Paired 95% interval |
|---|---:|---:|---:|---:|
| 0 | 26.875 | [20.250, 33.688] | 0.000 | [0.000, 0.000] |
| 1.5 | 17.750 | [13.625, 22.438] | 9.125 | [5.750, 12.500] |
| 3 | 10.688 | [8.000, 13.625] | 16.188 | [11.875, 20.375] |
| 6 | 7.000 | [5.438, 8.688] | 19.875 | [14.625, 25.188] |
| 12 | 5.312 | [3.938, 6.812] | 21.562 | [15.750, 27.562] |

Numerical controls outside the declared target: 6/20.
{'scale': 0.0, 'contrast': 'gain', 'rate': '', 'mean': 0.1875, 'ci95_low': -0.5, 'ci95_high': 1.1875, 'target_cells': 1.0, 'inside_target': False}
{'scale': 0.0, 'contrast': 'killed_in_arm', 'rate': 4.0, 'mean': 0.1875, 'ci95_low': -0.5, 'ci95_high': 1.1875, 'target_cells': 1.0, 'inside_target': False}
{'scale': 0.25, 'contrast': 'attenuation', 'rate': '', 'mean': 0.4375, 'ci95_low': -0.375, 'ci95_high': 1.4375, 'target_cells': 1.0, 'inside_target': False}
{'scale': 0.5, 'contrast': 'attenuation', 'rate': '', 'mean': 0.0, 'ci95_low': -0.75, 'ci95_high': 1.0625, 'target_cells': 1.0, 'inside_target': False}
{'scale': 1.0, 'contrast': 'attenuation', 'rate': '', 'mean': 0.25, 'ci95_low': -0.5, 'ci95_high': 1.25, 'target_cells': 1.0, 'inside_target': False}
{'scale': 2.0, 'contrast': 'attenuation', 'rate': '', 'mean': 0.125, 'ci95_low': -0.5625, 'ci95_high': 1.125, 'target_cells': 1.0, 'inside_target': False}

Intervals resample paired geometry/dynamic-seed blocks, not cells or timesteps. Exploratory, pointwise, no multiplicity adjustment. Geometry and dynamic variation are jointly sampled, not separately decomposed.

Full removal time is a prescribed law parameter; partial shrinkage can open routes earlier and removal need not yield a traversable global channel. No threshold or plateau inferred beyond tested settings. The horizon is fixed, so conclusions are finite-time effects.

Rigid spheres, no rearrangement or deformation, no calibrated antigen/migration/death/clearance parameters. This is the computational mechanism answer under those assumptions, not gastric clinical validation. Numerical failure limits quantitative interpretation, even if the campaign completed.
