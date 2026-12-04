# Second 3D video: post-death volume persistence

This is a controlled synthetic comparison, not a biological clearance measurement or a clinical CAR-T failure explanation. The previous three-condition video is retained unchanged.

## Fixed question and design

Does changing only the excluded-volume law after target death change target elimination and CAR-T time blocked by dead cells?

The 200 static targets, 20 CAR-T, open domain, initial positions per seed, motility speed 6 um/min, persistence 2 min, attack scale 1/contact-min, recognition q=1, release hazard 1/contact-min and refractory interval 0.1 min are held fixed. Only the pair (hold, shrink) changes: immediate (0,0), reference (2,4), persistent (20,40) minutes. Volume stays constant during hold, then decreases linearly during shrink; radius follows the cube root of volume. These assumptions are not measured apoptosis/efferocytosis times.

96 cases: 3 laws x 16 paired seeds (7300–7315) x two integration steps (0.05, 0.025 min), with four external C++ processes. All conditions, seeds and comparisons were saved before this campaign. Some seeds and the reference condition were previously inspected; this is an exploratory controlled comparison, not an independent blinded validation. Geometry is a jittered lattice, not anatomical marrow.

Seed 7300, the predetermined first seed, supplies the displayed trajectories. No visually preferred seed was selected. The video plots 16-run means while the upper panels show that single realization. Matched seeds provide matched random streams, not identical subsequent paths once geometry differs.

## Results

| Law | Mean alive, dt=0.05 | Mean blocked by dead cells (CAR-T min) | Mean alive, dt=0.025 |
|---|---:|---:|---:|
| Immediate removal | 135.812 | 0.000 | 136.250 |
| Reference (2 + 4 min) | 136.688 | 165.949 | 137.062 |
| Persistent (20 + 40 min) | 141.062 | 411.316 | 140.875 |

Positive differences below mean more target elimination with immediate removal.

| Comparator | dt (min) | Additional kills with immediate removal | Pointwise 95% Monte Carlo interval |
|---|---:|---:|---:|
| reference | 0.05 | 0.875 | [-4.250, 6.000] |
| persistent | 0.05 | 5.250 | [-0.750, 10.875] |
| reference | 0.025 | 0.812 | [-4.500, 5.812] |
| persistent | 0.025 | 4.625 | [-1.500, 10.062] |

All survival contrast intervals include zero at both timesteps: this sample does not establish a direction of the mean elimination effect. Increased blocking is clear, but increased final survival is unresolved. A wide interval including zero is not evidence that the effect is absent.

Intervals use 4,000 paired whole-seed bootstrap resamples (fixed bootstrap seed 12345). They quantify simulation sampling only, not biological variation, model uncertainty or universal clearance benefits. The two timestep results are reported separately. This limited refinement diagnostic does not prove asymptotic convergence; interpret effects comparable to timestep sensitivity cautiously.

The domain remains open: altered geometry may change retention as well as access. Whole-domain population counts include all CAR-T even when they leave the initial box or the displayed radius. This comparison measures the total effect of the assumed clearance law within this model, not a boundary-independent effect in marrow. Holding and shrink times are varied together, so their separate effects are not identified.

## Verification

The existing spatial patch driver accepts optional HOLD_MIN SHRINK_MIN arguments; original defaults remain (2,4). Three new GoogleTests check matched initialization/motion when no deaths occur, post-death volume changes and unchanged first killing time/victim before clearance can affect trajectories. All 174 GoogleTest and 125 Python tests pass. Three new Python tests verify paired contrast signs, cohort completeness and separate timestep comparisons.

All 96 runs passed completion, population, time, contact-exposure and blocked-time checks. Immediate removal has exactly zero dead-obstacle blocking. All 1,443 exported frames passed identity, geometry, irreversible-state, counts and effector-target non-overlap checks. The three initial visual frames are byte-identical. 16 reference count files are byte-identical to the prior spatial campaign, confirming backward-compatible default behavior on those cases.

The core remains first-order split with start-of-step geometry and end-of-step deaths. Targets do not move, CAR-T do not exclude one another, and multiple effectors may attack one target. Death removes cells only through the specified volume law; no mechanical tumor breakup is modeled.

## Video

The renderer reuses the previous VTK sphere materials, lighting, orbit and actual exported trails. Pale teal targets are alive, coral targets are dead and gold spheres are CAR-T. Frontal live targets are semi-transparent for visibility only. The viewer radius is 100 um; off-screen CAR-T are counted. No trajectory interpolation is added. Half-minute model snapshots are shown at 12 fps with endpoint holds, approximately 25 seconds in 1080p. Short contacts can occur between frames.

```sh
cmake --build build -j 4
ctest --test-dir build --output-on-failure
python3 python/clearance_patch_campaign.py results/new_clearance --executable build/spatial_patch_demo
python3 python/report_clearance_patch.py results/new_clearance
python3 python/render_clearance_patch.py results/new_clearance results/new_clearance_video
```

Choose new output directories. Campaign manifests record source/executable hashes and complete status; audit.json records source output hashes. The video manifest records hashes of the video, renderer, shared renderer and campaign manifest.
