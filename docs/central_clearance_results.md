# Central clearance question: additional temporal refinement

16 unchanged paired blocks, 160 new dt=.003125 min cases and 160 revalidated dt=.00625 cases. Original 320-case results preserved.

| Full removal time (min) | Mean extra kills, rate 1 to 4 | Paired 95% interval | Mean gain lost vs immediate | Paired 95% interval |
|---|---:|---:|---:|---:|
| 0 | 26.938 | [20.312, 33.688] | 0.000 | [0.000, 0.000] |
| 1.5 | 18.000 | [13.875, 22.688] | 8.938 | [5.562, 12.250] |
| 3 | 10.688 | [8.000, 13.625] | 16.250 | [11.938, 20.438] |
| 6 | 6.938 | [5.438, 8.625] | 20.000 | [14.750, 25.375] |
| 12 | 5.312 | [3.938, 6.812] | 21.625 | [15.812, 27.562] |

Numerical checks outside the unchanged +/-1-cell interval target: 1/20.
{'scale': 0.25, 'contrast': 'killed_in_arm', 'rate': 4.0, 'mean': -0.4375, 'ci95_low': -1.125, 'ci95_high': 0.0, 'target_cells': 1.0, 'inside_target': False}

Fixed 30-min horizon; all targets recognizable. Prescribed full removal time is not observed pore-opening time. Rates are per minute of contact. Intervals are paired, pointwise Monte Carlo bootstrap intervals conditional on synthetic model assumptions, not biological uncertainty.

An additional finite refinement checks the declared target; it is not a general convergence proof. Any residual failure remains explicit. No seed-count increase or tolerance relaxation. No GSU fluorescence parameter enters the spatial model.

The question addressed is reduction of a finite 1-to-4 contact-rate benefit by persistent excluded volume. No asymptotic plateau, clinical threshold or validated gastric clearance is established.

## Visualization

The video renders exported simulation states with VTK sphere glyphs, three lights, PBR shading, depth peeling, antialiasing and a synchronized slow orbital camera. Output: 1920 x 1080, H.264, 24 fps; 601 distinct states and endpoint holds give 671 frames (27.96 s).

Reproduce from the repository root with VTK, NumPy, Pillow and ffmpeg installed:

```sh
python3 python/render_pi_video.py results/pi_video_20261028/immediate_smooth results/pi_video_20261028/retained_smooth /path/to/new_video.mp4
```

Both runs use irregular geometry, geometry seed 101000, trajectory seed 1000, dt 0.003125 min, 30 min duration, attack rate 4/min, detach rate 1/min, refractory period 0.5 min, frame stride 16. Immediate removal is compared with 2 min holding plus 4 min volume contraction. Seed 1000 is the first predefined campaign seed; it was not selected for visual effect.

The fixed frontal hemisphere is translucent only for visualization. Rendered CAR-T centers are restricted to radius 65 micrometres; excluded cells are counted in the overlay. Whole-run metrics include every cell. A 20 micrometre scale is displayed.

The case curves show cumulative tumor deaths in these two runs. The separate campaign panel shows the mean incremental benefit of increasing attack rate from 1 to 4/min across 16 seed blocks: 26.9375 versus 6.9375 additional deaths. These are different contrasts. The campaign report records the remaining numerical tolerance exception in one absolute-count arm.

Both exported trajectories passed validate_demo.py over all 601 frames. Counts are byte-identical to the matching campaign runs. The renderer also checks matched times, geometry, paired parameters and alive/dead frame counts before encoding. Video metadata records the source paths and output SHA-256.

This is a synthetic mechanistic simulation, without biological calibration or experimental validation. Rendering quality does not establish biological accuracy.
