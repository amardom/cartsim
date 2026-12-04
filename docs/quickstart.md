# Clean Ubuntu / WSL quickstart

This workflow targets Ubuntu 24.04 with Python 3.12 (including Ubuntu under WSL). It installs the resolved Python package set from `requirements.txt`. Native Windows, other operating systems and other Python versions have not been verified by this check. Model assumptions and scientific limitations are described in the [scientific scope](research_scope.md).

## 1. System tools

From an Ubuntu shell with package-install permission:

```sh
sudo apt update
sudo apt install -y git build-essential cmake libgtest-dev python3-venv ffmpeg fonts-dejavu-core libgl1 libegl1 libegl-mesa0 libgl1-mesa-dri
```

The renderer uses DejaVu fonts at their Ubuntu paths. The pinned VTK package supports the off-screen workflow checked here with the existing Mesa/EGL libraries. System packages above are required separately from Python; CMake does not download GoogleTest.

Clone the repository or open an existing checkout:

```sh
git clone https://github.com/amardom/cartffront_sucio.git
cd cartffront_sucio
```

Run every command below from the repository root. Do not copy old build directories or results into a fresh checkout.

## 2. Isolated Python dependencies

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

Use a fresh `.venv`; if that path already contains another environment, choose a new path and activate it instead.

`requirements.txt` pins the complete resolved Python dependency set, including transitive dependencies. It is a version pin, not a wheel/hash lock or a container image. Changing platform, compiler, graphics drivers or system packages can still affect reproducibility. Do not use `--system-site-packages` for this check.

## 3. Compile and run the full verification

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug
cmake --build build -j 4
ctest --test-dir build --output-on-failure

cmake -S . -B build-release -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
cmake --build build-release --target coculture_demo -j 4
python -m unittest discover -s tests -p 'test_*.py'
```

The latest recorded verification passed 239 C++ tests and 296 Python tests. Some integration tests look specifically for `build-release/coculture_demo`; omitting that build can produce a passing run with skipped tests. Check the final unittest summary for skips. The Debug build provides the other executable paths used by integration tests.

## 4. Technical antigen-coverage example

Use new output directories. Existing paths are refused to preserve evidence.

```sh
python python/antigen_patch_campaign.py results/quickstart_antigen --executable build/antigen_patch_demo --verification --workers 2
python python/report_antigen_coverage.py results/quickstart_antigen --verification
python python/render_antigen_patch.py results/quickstart_antigen results/quickstart_antigen_preview --preview
```

This runs 24 one-minute technical cases: two compositions, A/B/OR, two seeds and two timesteps. The campaign audits every case and pairing. The report is labelled technical verification; the renderer writes a labelled `preview.png` and a manifest, not a scientific movie. Inspect `results/quickstart_antigen/report/` and `results/quickstart_antigen_preview/`.

## 5. Technical dose/persistence example

```sh
python python/spatial_dose_study.py results/quickstart_dose --executable build/spatial_regrowth_demo --verification --workers 2
python python/spatial_dose_study.py results/quickstart_dose --executable build/spatial_regrowth_demo --verification --workers 2 --resume
```

This runs 18 four-minute technical cases: nine conditions (including the no-growth control), one seed and two timesteps. Completion includes independent case audits and checks of initial geometry/nested effector placement. Resume re-audits completed evidence and requires the same source, executable and design. Inspect `manifest.json`, `cases.json`, `summary.json` and per-case checkpoints.

A scientific dose report or companion figure must reject this technical dataset. Four minutes cannot answer the response/regrowth question; these runs verify the pipeline only. The full scientific experiments remain 192 antigen cases and 144 dose/persistence cases with their documented horizons.

## Full videos and figures

Use the full [antigen campaign](antigen_coverage_video.md#reproduction-when-ready) and [dose/persistence campaign](cd19_spatial_dose_study.md#implementation-and-reproducibility), then follow [progressive playback](progressive_video_playback.md#verification) and [companion figure export](study_companion_figures.md#export). Full scientific outputs require full campaigns and fresh output folders. Progressive rendering also needs the separately documented `build-spatial-release/libcartffront_core.a`; the short workflow does not build that library or regenerate the final movies.

Source-locked historical campaigns must be audited with their original source revision; do not rewrite hashes or change their mode to make current code accept them. Tests and technical previews do not establish biological validity, convergence or clinical predictions.
