# Progressive playback from real solver states

The progressive editions remove the parked opening and the abrupt piecewise speed changes in the previous montage. Each moving video frame uses a different real exported solver state. There is no interpolation of positions, cell states or counts, and no optical-flow synthesis. Only the presentation clock, camera/time sampling and display opacity are eased.

## Denser export without changing frozen studies

`prepare_progressive_video_frames.py` leaves the original model sources, root CMake configuration, studies and original executables untouched. It snapshots the two original drivers, adds the tested `video_export.hpp` output predicate in isolated generated copies, and changes only the response export stride to a quarter-minute. The generated drivers link the existing Release core library. Source snapshots, compiler command/version, helper-header hash, library hash and generated binary hashes are recorded.

Both exports retain every solver step (0.05 min) through 60 min and quarter-minute states thereafter. All original core outputs must remain byte-identical. The three antigen cases also reproduce all 1,443 previously exported snapshots. An additional check confirms all 1,083 prior response snapshots remain byte-identical. The new dense geometry/state sequences pass the existing independent auditors. No rates, dose, seed, antigen labels, response definitions or selection rule are changed.

## Progressive presentation clocks

A monotone C1 PCHIP clock passes through these (video seconds, simulation minutes) knots:

- Response/regrowth: (0,0), (10,20), (19,60), (30,480), (42,720).
- Antigen coverage: (0,0), (9,20), (27,120).

The nearest real exported state is selected at each 12-fps movie time. Rendering refuses a grid too sparse to advance to a distinct state in every motion frame. Simulation-time quantization is at most 0.125 min; the actual displayed source time is used for all counters and badges. No initial frame is held. Only the final conclusion has a three-second reading hold.

The response edition has 540 frames (45 s); the antigen edition has 360 frames (30 s), both 1920 x 1080. Cameras and trail windows depend on physical simulation time, not snapshot index. This prevents denser exports from changing apparent trail length or accelerating camera rotation early. Response CAR-T/trail opacity follows a smoothstep from its reduced opening opacity to its normal value by 60 min. This is explicitly a viewing aid, not a biological state.

Each output retains presentation-source snapshots and hashes. Full decoding passed for both MP4s, and all twelve encoded frames of their first second are distinct. The original movies are preserved separately. No combined viewer or delivery bundle is created.

## Verification

Current build organization: the root CMake configuration now includes the five export tests, so the usual build and CTest commands run all 226 C++ tests. The standalone commands below remain optional. This organization change modifies `CMakeLists.txt`, which is part of frozen campaign identities. Existing dose-study evidence intentionally rejects the changed checkout; audit it with its original source revision (for the completed campaign, commit `d79ec59`). Do not edit recorded hashes to bypass that check. New campaigns use the current configuration and new output directories. The paragraphs below retain the original verification context.

The existing 221 core GoogleTests pass. Five extra GoogleTests for the export predicate run in a separate small CMake project so the root CMake hash of the frozen campaigns is preserved. All 251 Python tests pass, including advancing first frames, monotone unique source indices, timing knots, refusal of sparse grids, causal trail history, opacity easing and unchanged original outputs.

```bash
cmake -S tests/video_export -B build-video-export-tests
cmake --build build-video-export-tests
ctest --test-dir build-video-export-tests --output-on-failure
python3 python/prepare_progressive_video_frames.py results/spatial_dose_persistence_20261030 results/antigen_coverage_study_20261029 results/progressive_video_sources_20261030
python3 python/render_spatial_dose.py results/spatial_dose_persistence_20261030 results/progressive_video_sources_20261030/dose results/response_progressive_video_20261030 --progressive
python3 python/render_antigen_patch.py results/antigen_coverage_study_20261029 results/antigen_progressive_video_20261030 --progressive-sources results/progressive_video_sources_20261030/antigen
```
