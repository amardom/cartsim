# Historical gastric reporter studies

These seven tools preserve the CLDN18.2 / GSU analysis chain. They are not imported by the active CD19 or 3D-patch workflows, and their parameters are not ALL calibration. Tests remain in the main test suite.

Run from the repository root, for example:

```sh
python3 python/archive/gastric/gsu_control_growth.py data/cldn18_gsu_birocchi_2025/observations.csv results/new_gsu_audit
python3 -m unittest discover -s tests -p 'test_gsu_*.py'
```

Direct scripts and `PYTHONPATH=python python3 -m archive.gastric.gsu_control_growth` are supported. Existing output directories are not overwritten. Source-file hashes change after relocation; use new output directories and do not bypass old manifest checks. To reproduce a historical source-hash-locked refinement, use its original committed revision (67e1436) and original outputs. Existing results, raw data and source manifests have not been rewritten.
