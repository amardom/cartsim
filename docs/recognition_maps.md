# Controlled spatial recognition maps

`make_recognition_map` returns coefficients in the original geometry/ID order;
it never moves cells or changes their radii. Assignments are synthetic and
currently binary (zero versus the reference-positive coefficient).

- `uniform` (default): every cell receives `--recognition` (default 1).
- `dispersed`: a uniform random subset of exactly N negative cells, sampled
  without replacement. This is random mixing, not enforced spatial separation.
- `core`: the N centers nearest the origin receive recognition zero.
- `shell`: the N farthest centers receive recognition zero. This is an outer
  radial selection, not a guaranteed continuous or impermeable cell layer.

Core/shell ties are resolved by original index (cell ID); their assignments do
not depend on the map seed. Random mixing uses a separate RNG namespace seeded
by `--map-seed`. Repeatability is for the same build/environment; standard-library
shuffle implementations can differ. Geometry and dynamic seeds remain separate.

## Configuration and exported assignment

```sh
./build/cartffront results/new_shell --geometry irregular --recognition-map shell --negative-count 117 --map-seed 123 --recognition 1 --no-frames
```

Use a new output directory each time. The same command with `dispersed` or `core`
preserves the count and geometry. N is an integer count, avoiding fraction-rounding
differences. Count must not exceed the actual geometry size. Uniform mode requires
N=0 and preserves the old all-negative `--recognition 0` control. Spatial modes
require positive reference recognition so that exactly N targets are null.

Every run writes `recognition_map.csv` containing original cell ID, center in um,
radius in um and initial recognition, including cells subsequently killed/removed.
`run.txt` records layout, map seed, requested N, actual negative/positive counts,
reference coefficient and `calibrated=false`. `initial_tumor.vtp` retains its
geometry-only format so geometries can be compared byte for byte. Existing frame
renderers do not color antigen status yet; use the assignment CSV for analysis.

## Verification

Seven new GoogleTest cases cover matched counts with unchanged irregular geometry,
radial ordering, radial tie resolution, seed reproducibility and independence,
uniform/empty/all-negative endpoints, invalid assignments/geometry, and CLI input.
**121 GoogleTest and 30 Python tests pass.**

An executable-level check generated all three maps on geometry seed 2026 with
389 tumor cells: each has exactly 117 negative and 272 positive cells. Initial
VTP geometry files match byte for byte, exported IDs retain their original order,
and radial ordering was independently verified from exported coordinates. This
count is a test fixture, not a measured gastric-cancer prevalence. A default
10-minute run also reproduced previous counts, per-CAR telemetry and initial
geometry byte for byte. Artifacts: ignored `results/recognition_maps_20261028/`.

This increment prepares matched experimental conditions, not an efficacy result.
The next study must predefine readouts for surviving positive cells (including a
fixed initial central region), clearances, paired seeds and numerical tolerances.
Random mixtures need multiple map realizations; one seed is not representative.
Do not claim an impermeable antigen-null shell without measuring accessible paths.
Biological calibration and validation remain separate requirements.
