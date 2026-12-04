# Local independent-case parallel benchmark

Prepared protocol; no full performance run has been performed.

Question: how much does the same spatial workload accelerate with 1, 2 and 4 solver processes on this machine?

## Fixed protocol

- 24 cases: seeds 7600–7611, each with E=200 retained/loss; existing synthetic rates, dt=0.05 min and 720-min horizon. No frames or rendering.
- All nine batches use exactly the same cases in the same interleaved order. Three repeat blocks rotate process counts: 1/2/4, 2/4/1, 4/1/2. This reduces order confounding without eliminating host noise.
- Two full-length untimed warmup cases (one per arm, seed 7599). Total 218 solver executions, including 216 timed cases. Outputs are retained, so allow disk space for nine copies of the cohort.
- Restrict coordinator and descendants to the same four available logical CPUs. Record affinity, CPU topology, OS, Python, build cache, source and executable hashes. Four logical CPUs can share physical cores; this is not automatically a four-physical-core measurement.
- Set common library thread limits to one per solver process. No internal solver parallelism is added.
- Wall clock includes queueing, subprocess startup, solver computation, CSV output and log writing. Independent audits and hashes are outside the timer. This is campaign throughput, not isolated kernel performance or plotting performance.
- Every case must pass the existing independent spatial audit. All CSV bytes and run metadata (except runtime_seconds) must match across all nine batches. A mismatch or failure prevents a complete report.
- Report raw batch/per-case wall times, throughput, per-repeat serial/parallel speedup and efficiency, plus medians. Three repeats are descriptive; no confidence intervals or extrapolation to 40 cores.
- Filesystem caches remain warm. No privileged cache flushing, host load control or temperature control is attempted. Close other compute-heavy work and keep power settings stable. WSL shares resources with Windows.

## Prepare and run later

From the repository root, with the quickstart Python environment activated:

```sh
cmake -S . -B build-benchmark-release -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
cmake --build build-benchmark-release --target spatial_regrowth_demo -j 4
python3 python/parallel_benchmark.py results/parallel_benchmark_1 --executable build-benchmark-release/spatial_regrowth_demo
```

The last command starts the full benchmark; preparation and tests do not run it. Choose a new output directory each time. No resume: interrupted/failed timing runs must be repeated in a new directory to preserve the fixed protocol and cache/order interpretation. Existing evidence is retained.

Read report.md only with a complete manifest.json. batches.json contains all raw measurements; summary.json contains derived ratios; evidence.json freezes matching scientific outputs. Build and validation time are excluded. The recorded build cache identifies the declared Release configuration; the executable hash freezes the measured binary, without claiming a reproducible toolchain attestation.

This is a synthetic performance experiment. It cannot certify biological validity, timestep convergence, clinical response prediction or cluster scaling. Short test batches check audit/determinism and failure handling, not performance.
