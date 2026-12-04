# Per-target recognition input

Implemented increment. This adds an explicit input interface, not a biological mapping from CD19 signal to recognition.

## Strict interchange table

```csv
target_id,source_id,recognition,cd19_value,cd19_unit
0,cell_A,0,,
1,cell_B,0.25,1500,relative_MFI
2,cell_C,1,,
```

`target_id` must be unique and cover 0 through N-1. Rows may appear in any order and are sorted by ID before simulation, preserving seed-level reproducibility under row reordering. `source_id` is a unique external cell identifier. It and a nonempty measurement unit use only ASCII letters, digits, underscore, period, colon or hyphen. This strict five-column format has no CSV quoting or extra columns; raw instrument exports must be normalized separately. CRLF line endings are accepted. A header-only table represents an empty population.

`recognition` is explicitly supplied, finite and in [0,1]. `cd19_value` and `cd19_unit` are optional together; a supplied value must be finite and nonnegative. These fields are archived metadata and do not change the simulation. Missing measurements are not converted to zero. Recognition zero does not assert an instrument-negative classification. Measured CD19, effective recognition and cytotoxic scale remain distinct quantities; no automatic conversion, threshold or calibration is implemented.

The caller must justify any mapping used to produce recognition values, including uncertainty and assay/construct dependence. The example above and `data/cd19/synthetic_targets.csv` are synthetic format examples, not patient data.

## Usage and provenance

```sh
./build-release/coculture_demo results/new_table_case --target-table data/cd19/synthetic_targets.csv --effectors 2 --beta 1000000 --duration 120
python3 python/validate_coculture.py results/new_table_case
```

`--target-table` conflicts with explicit `--targets`, `--null-count` and `--recognition`; conflicting configurations are rejected rather than silently overridden. Table size supplies the target count. Parsing and validation occur before creating the output folder.

Schema `coculture_v2` always archives the normalized effective population as `input_targets.csv`, including generated populations. Final target/event IDs link through this table to source IDs and measured metadata. `assignment=per_target_table` identifies imported populations; `null_count` then counts actual q=0 rows. The run.txt uniform `recognition` scalar is unused in table mode; per-cell values in the archive are authoritative. All runs remain calibrated=false.

The independent Python replay validator supports historical v1 runs and v2 tables. It checks ID completeness, source uniqueness, recognition values, metadata units and final-state consistency; six files are hashed for v2. A valid measurement edit cannot be detected as corruption without a trusted prior manifest/hash: retain those hashes externally. Replay is an internal-consistency audit, not proof of experimental provenance.

## Verification and limits

Three new GoogleTest cases exercise table parsing, row canonicalization, separation of signal and recognition, invalid/duplicate IDs, duplicate source IDs, missing units and mutually exclusive options. Two new Python integration cases verify full-run invariance under row reordering, identical events/counts when only measured signal changes, recognition-archive corruption detection, and invalid-input rejection before creating output.

The separate synthetic smoke case uses six targets spanning q=0,.1,.25,.5,1,1; it checks the complete table-to-events-to-audit route. No inference about ALL is made. The population model still has the structural k*q ambiguity and lacks proliferation, effector dynamics and a biological observation model.

Next useful step: specify independent constraints on recognition and killing, plus a held-out observation comparison, before a production mechanism-attribution campaign. Do not infer those factors separately from total viability alone.

Completed checks: release build, 157 GoogleTest cases and 78 Python tests passed; git diff --check passed. The active smoke run replayed 224 events, with 5 killed and the q=0 target alive. These outcomes are synthetic checks, not biological evidence. All 28 historical v1 pilot runs were revalidated with the updated validator.
