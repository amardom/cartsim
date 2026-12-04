"""Small paired-seed convergence pilot. Run from any directory; outputs never overwritten."""
from study_support import bootstrap_mean_ci
import argparse
import concurrent.futures
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess

DTS = (0.1, 0.05, 0.025)
METRICS = ("alive", "dead_volume_um3", "mean_center_depth_um", "max_center_depth_um")
# Exploratory precision targets declared before executing the campaign.
TOLERANCES = {"alive": 1.0, "dead_volume_um3": 4 / 3 * math.pi * 125,
              "mean_center_depth_um": 1.0, "max_center_depth_um": 1.0}

def read_case(folder, duration):
    with (folder / "counts.csv").open() as f:
        rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
    if not rows or abs(rows[-1]["time_min"] - duration) > 1e-10:
        raise ValueError("Incorrect final horizon")
    for i, row in enumerate(rows):
        if not all(math.isfinite(v) for v in row.values()):
            raise ValueError("Nonfinite output")
        if any(row[k] < 0 for k in ("alive", "dead", "removed", "dead_volume_um3")):
            raise ValueError("Negative count or volume")
        if sum(row[k] for k in ("alive", "dead", "removed")) != 389:
            raise ValueError("Cell count not conserved")
        if i and (row["time_min"] <= rows[i-1]["time_min"] or
                  row["alive"] > rows[i-1]["alive"] or row["removed"] < rows[i-1]["removed"]):
            raise ValueError("Invalid time or irreversible-state sequence")
    meta = dict(line.split("=", 1) for line in (folder / "run.txt").read_text().splitlines())
    return rows, float(meta["runtime_seconds"])

def execute_case(executable, output, seed, dt, duration):
    folder = output / f"seed_{seed}_dt_{dt}"
    command = [str(executable), str(folder), "--dt", str(dt), "--seed", str(seed),
               "--duration", str(duration), "--no-frames"]
    result = subprocess.run(command, capture_output=True, text=True)
    (output / f"{folder.name}.log").write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f"Case failed: {folder}; see log")
    rows, runtime = read_case(folder, duration)
    return seed, dt, rows, runtime

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=32)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.seeds < 2 or args.workers < 1:
        parser.error("Need >=2 seeds and >=1 worker")
    executable = args.executable.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    root = Path(__file__).resolve().parents[1]
    source_hashes = {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
                     for pattern in ("src/*.cpp", "include/cartffront/*.hpp", "python/*.py", "CMakeLists.txt")
                     for f in root.glob(pattern)}
    seeds = list(range(1000, 1000 + args.seeds))
    manifest = {"status": "running", "seeds": seeds, "dt_minutes": DTS,
                "duration_minutes": 30, "workers": args.workers,
                "tolerances": TOLERANCES, "source_sha256": source_hashes,
                "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest(),
                "inference": "paired seed bootstrap, 4000 resamples; pointwise exploratory 95% intervals"}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    cases = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        tasks = [pool.submit(execute_case, executable, output, s, dt, 30)
                 for s in seeds for dt in DTS]
        for completed, task in enumerate(concurrent.futures.as_completed(tasks), 1):
            s, dt, rows, runtime = task.result()
            cases[s, dt] = rows, runtime
            if completed % 12 == 0:
                print(f"Completed {completed}/{len(tasks)}", flush=True)
    summaries = []
    for dt in DTS:
        row = {"dt_min": dt, "n": len(seeds),
               "mean_runtime_s": statistics.fmean(cases[s, dt][1] for s in seeds)}
        for metric in METRICS:
            values = [cases[s, dt][0][-1][metric] for s in seeds]
            row[metric + "_mean"] = statistics.fmean(values)
            row[metric + "_seed_sd"] = statistics.stdev(values)
        summaries.append(row)
    with (output / "summary.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=summaries[0]); w.writeheader(); w.writerows(summaries)
    comparisons = []
    # Report both adjacent refinements as well as coarse vs finest.
    for coarse, fine in ((.1, .05), (.05, .025), (.1, .025)):
        for metric in METRICS:
            differences = [cases[s, coarse][0][-1][metric] - cases[s, fine][0][-1][metric]
                           for s in seeds]
            low, high = bootstrap_mean_ci(differences)
            comparisons.append({"coarse_dt": coarse, "fine_dt": fine, "metric": metric,
                "mean_paired_difference": statistics.fmean(differences),
                "ci95_low": low, "ci95_high": high,
                "mean_absolute_paired_difference": statistics.fmean(abs(x) for x in differences),
                "exploratory_tolerance": TOLERANCES[metric],
                "interval_inside_tolerance": low > -TOLERANCES[metric] and high < TOLERANCES[metric]})
    with (output / "paired_differences.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=comparisons[0]); w.writeheader(); w.writerows(comparisons)
    text = ["# Temporal convergence pilot", "", f"{len(seeds)} paired seeds per dt; 30-minute horizon.",
            "", "Final-time comparisons; differences are coarse minus fine. Bootstrap intervals are exploratory, pointwise, and do not establish convergence to an exact solution.",
            "", "| dt | alive mean | dead volume um3 | mean center depth um | max center depth um | runtime s |",
            "|---|---|---|---|---|---|"]
    for r in summaries:
        text.append(f"| {r['dt_min']} | {r['alive_mean']:.3f} | {r['dead_volume_um3_mean']:.3f} | {r['mean_center_depth_um_mean']:.3f} | {r['max_center_depth_um_mean']:.3f} | {r['mean_runtime_s']:.3f} |")
    text += ["", "| coarse / fine | metric | paired mean difference | 95% bootstrap interval | inside exploratory tolerance |",
             "|---|---|---|---|---|"]
    for r in comparisons:
        text.append(f"| {r['coarse_dt']} / {r['fine_dt']} | {r['metric']} | {r['mean_paired_difference']:.4f} | [{r['ci95_low']:.4f}, {r['ci95_high']:.4f}] | {r['interval_inside_tolerance']} |")
    text += ["", "Depth = max(0, 50 - CAR-T center distance to initial origin), in um. Mean includes all 24 CAR-T, with zeros outside. Maximum is an instantaneous final-time statistic, not historical penetration. Neither statistic measures connected traversability.",
             "", "See summary.csv for between-seed standard deviations and paired_differences.csv for absolute paired differences. Same seeds reduce noise but interacting trajectories need not stay coupled after different target selections.",
             "", "No calibrated CLDN18.2 biology. Runtime includes CSV output and initialization, excludes frame generation, and reflects concurrent local execution; it is not a cluster benchmark."]
    (output / "report.md").write_text("\n".join(text) + "\n")
    # Common integer-minute observation grid, without interpolating count jumps.
    with (output / "mean_curves.csv").open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["dt_min", "time_min", *METRICS])
        for dt in DTS:
            for t in range(31):
                rows = [min(cases[s, dt][0], key=lambda r: abs(r["time_min"]-t)) for s in seeds]
                if any(abs(r["time_min"]-t)>1e-10 for r in rows):
                    raise ValueError("Common observation time missing")
                w.writerow([dt, t, *(statistics.fmean(r[m] for r in rows) for m in METRICS)])
    manifest["status"] = "complete"
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print((output / "report.md").read_text())

if __name__ == "__main__":
    main()
