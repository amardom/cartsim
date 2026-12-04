# Python module organization

## Simulation and analysis

Campaign coordination, scientific classification, independent validators and image-data extraction live in `python/`. Domain-independent `study_support.py` provides hashing, atomic JSON writes, coordinator locking, CSV output and bootstrap mean intervals.

## Visualization

`python/visualization/` contains the implementations for figures, 3D scenes, video rendering and progressive playback. Imports between these modules are relative.

The small `python/render_*.py`, `python/plot_*.py` and `python/progressive_video.py` files preserve the existing command-line entry points and imports. Presentation implementations should be edited in `visualization/`.

```sh
python3 python/render_antigen_patch.py --help
python3 python/render_spatial_dose.py --help
python3 python/plot_study_companion.py --help
```

Render manifests hash the implementation and its shared sources. Campaign source identities remain tied to the source revision used for each run.

## Earlier gastric studies

CLDN18.2 / GSU tools live in `python/archive/gastric/`. Their data, reports and tests remain available. Older spatial campaigns retain their existing paths because other analyses share their model-specific helpers. Reproducing a hash-locked historical campaign requires its original source revision.
