"""Fixed-workload local process-scaling benchmark; no rendering or calibration."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import time

from spatial_dose_study import CONDITIONS, inspect
from study_support import atomic_json, digest
from validate_coculture import require

ORDERS = ((1, 2, 4), (2, 4, 1), (4, 1, 2))
ARMS = ("dose_200_retained", "dose_200_loss")
THREAD_ENV = {name: "1" for name in
              ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
               "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")}

def scientific_hashes(folder):
    """Compare every CSV byte and all run metadata except measured runtime."""
    hashes = {p.name: digest(p) for p in sorted(folder.glob("*.csv"))}
    require(bool(hashes), "Missing case CSV evidence")
    metadata = dict(line.split("=", 1) for line in (folder / "run.txt").read_text().splitlines())
    metadata.pop("runtime_seconds", None)
    return {"csv_sha256": hashes, "metadata": metadata}

def run_batch(exe, out, cases, workers, duration, env):
    """Timer includes scheduling, subprocess startup, solver and CSV IO; not audit."""
    out.mkdir()

    def execute(case):
        condition, seed = case
        settings = CONDITIONS[condition]
        folder = out / f"{condition}_{seed}"
        command = [str(exe), str(folder), str(seed), str(settings["division"]),
                   str(settings["loss"]), "0.05", str(duration), "0", "v2", "200"]
        started = time.perf_counter()
        proc = subprocess.run(command, capture_output=True, env=env)
        elapsed = time.perf_counter() - started
        (out / (folder.name + ".log")).write_bytes(proc.stdout + proc.stderr)
        require(proc.returncode == 0, "Engine failed: " + str(folder))
        return {"condition": condition, "seed": seed, "wall_seconds": elapsed}

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(execute, cases))
    wall = time.perf_counter() - start
    # Sequential audit intentionally starts after the performance timer stops.
    evidence = {}
    for row in rows:
        folder = out / f"{row['condition']}_{row['seed']}"
        inspect(folder, row["condition"], row["seed"], .05, duration)
        evidence[folder.name] = scientific_hashes(folder)
    return {"workers": workers, "wall_seconds": wall, "cases": rows}, evidence

def summarize(batches, count):
    require(len(batches) == 9, "Need all nine complete benchmark batches")
    pairs = {(r["repeat"], r["workers"]) for r in batches}
    require(pairs == {(i, w) for i in range(3) for w in (1, 2, 4)},
            "Missing or duplicate benchmark batch")
    require(all(r["wall_seconds"] > 0 for r in batches), "Invalid wall time")
    baseline = {r["repeat"]: r["wall_seconds"] for r in batches if r["workers"] == 1}
    result = []
    for workers in (1, 2, 4):
        selected = [r for r in batches if r["workers"] == workers]
        times = [r["wall_seconds"] for r in selected]
        speedups = [baseline[r["repeat"]] / r["wall_seconds"] for r in selected]
        result.append({"workers": workers, "wall_seconds": times,
                       "median_wall_seconds": statistics.median(times),
                       "cases_per_second": [count / t for t in times],
                       "paired_speedups": speedups,
                       "median_paired_speedup": statistics.median(speedups),
                       "median_parallel_efficiency": statistics.median(speedups) / workers})
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--executable", type=Path, required=True)
    args = parser.parse_args()
    exe = args.executable.resolve(strict=True)
    out = args.output.resolve()
    root = Path(__file__).resolve().parents[1]
    allowed = sorted(os.sched_getaffinity(0))
    require(len(allowed) >= 4, "Benchmark requires at least four available logical CPUs")
    # Restrict this coordinator and its children to four available logical CPUs.
    # Logical CPUs may share physical cores; topology is recorded, not assumed.
    os.sched_setaffinity(0, allowed[:4])
    env = dict(os.environ, **THREAD_ENV)
    cases = [(c, s) for s in range(7600, 7612) for c in ARMS]
    sources = [root / "CMakeLists.txt", *sorted(root.glob("src/*.cpp")),
               *sorted(root.glob("include/cartffront/*.hpp")), *sorted(root.glob("python/*.py"))]
    identity = {"engine_sha256": digest(exe),
                "sources": {str(p.relative_to(root)): digest(p) for p in sources}}
    out.mkdir(parents=True, exist_ok=False)
    manifest = {"status": "running", "schema": "parallel_benchmark_v1",
                "identity": identity, "duration_min": 720, "dt_min": .05,
                "cases": cases, "orders": ORDERS, "thread_environment": THREAD_ENV,
                "platform": platform.platform(), "python": platform.python_version(),
                "available_cpu_affinity": allowed, "benchmark_affinity": allowed[:4],
                "cpuinfo": Path("/proc/cpuinfo").read_text(),
                "lscpu": subprocess.run(["lscpu"], capture_output=True, text=True, check=True).stdout,
                "build_cache": (exe.parent / "CMakeCache.txt").read_text(),
                "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    require("CMAKE_BUILD_TYPE:STRING=Release" in manifest["build_cache"], "Use a Release build")
    atomic_json(out / "manifest.json", manifest)
    try:
        # Untimed full-length warmup for both arms; distinct seed labels.
        run_batch(exe, out / "warmup", [(c, 7599) for c in ARMS], 1, 720, env)
        batches, reference = [], None
        for repeat, order in enumerate(ORDERS):
            for workers in order:
                batch, evidence = run_batch(exe, out / f"repeat_{repeat}_workers_{workers}",
                                            cases, workers, 720, env)
                require(reference is None or evidence == reference,
                        "Scientific outputs changed with process count or repetition")
                if reference is None:
                    reference = evidence
                batch["repeat"] = repeat
                batches.append(batch)
                atomic_json(out / "batches.json", batches)
                print(f"Audited repeat {repeat + 1}, workers {workers}", flush=True)
        require(digest(exe) == identity["engine_sha256"] and all(
            digest(root / p) == h for p, h in identity["sources"].items()),
            "Executable or sources changed during benchmark")
        atomic_json(out / "evidence.json", reference)
        summary = summarize(batches, len(cases))
        atomic_json(out / "summary.json", summary)
        lines = ["# Local fixed-workload process scaling", "",
                 "24 identical synthetic cases per batch; three rotated repeats. All cases audited.",
                 "CSV bytes and scientific run metadata match across every timed batch.", "",
                 "| Processes | Median seconds | Median paired speedup | Efficiency |",
                 "|---:|---:|---:|---:|"]
        for row in summary:
            lines.append(f"| {row['workers']} | {row['median_wall_seconds']:.3f} | "
                         f"{row['median_paired_speedup']:.3f} | {row['median_parallel_efficiency']:.3f} |")
        lines += ["", "Times include process startup, scheduling and output IO, excluding validation.",
                  "Raw timings and paired ratios are in summary.json and batches.json.",
                  "Warm filesystem caches; no cache flushing. Three repeats are descriptive, not confidence intervals.",
                  "Four logical CPUs may not be four physical cores. Other host/WSL load and thermal effects remain possible.",
                  "This workload does not establish cluster scaling, numerical convergence or biological validity."]
        (out / "report.md").write_text("\n".join(lines) + "\n")
        manifest.update(status="complete", audited_timed_cases=216, identical_outputs=True,
                        artifacts={p: digest(out / p) for p in
                                   ("batches.json", "summary.json", "evidence.json", "report.md")})
        atomic_json(out / "manifest.json", manifest)
    except BaseException as error:
        manifest.update(status="failed", error=str(error))
        atomic_json(out / "manifest.json", manifest)
        raise

if __name__ == "__main__":
    main()
