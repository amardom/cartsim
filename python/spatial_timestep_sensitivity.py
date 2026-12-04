"""Small predeclared timestep-sensitivity study; no model changes or pass threshold."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import math
from pathlib import Path
import statistics
import subprocess

from residual_regrowth_study import OUTCOMES
from spatial_dose_study import CONDITIONS as DOSE_CONDITIONS, CRITERIA, burden_path, inspect
from study_support import atomic_json, bootstrap_mean_ci, coordinator_lock, digest
from validate_coculture import read, require

CONDITIONS = ("dose_200_retained", "dose_200_loss")
SEEDS = tuple(range(7500, 7508))
DTS = (.1, .05, .025)
METRICS = ("final_alive", "time_mean_alive", "nadir")
REFINEMENTS = ((.1, .05), (.05, .025), (.1, .025))

def time_mean_burden(times, counts):
    """Exact integral of the right-continuous event path, divided by its horizon."""
    require(len(times) == len(counts) and len(times) >= 2 and times[0] == 0,
            "Invalid burden path")
    require(all(math.isfinite(t) for t in times)
            and all(b > a for a, b in zip(times, times[1:]))
            and all(math.isfinite(n) and n >= 0 for n in counts), "Invalid burden path")
    return math.fsum((b - a) * n for a, b, n in zip(times, times[1:], counts)) / times[-1]

def read_case(folder, condition, seed, dt, duration):
    result = inspect(folder, condition, seed, dt, duration)
    times, counts = burden_path(read(folder / "events.csv"), duration)
    result["metrics"] = {
        "final_alive": counts[-1],
        "time_mean_alive": time_mean_burden(times, counts),
        "nadir": result["classification"]["nadir"],
    }
    return result

def check_geometry(folders, seeds):
    for seed in seeds:
        reference = None
        for condition in CONDITIONS:
            for dt in DTS:
                folder = folders[condition, seed, dt]
                geometry = (read(folder / "lineages.csv")[:200],
                            read(folder / "initial_effectors.csv"))
                if reference is None:
                    reference = geometry
                require(geometry == reference, "Initial geometry changed across timestep/condition")

def summarize(rows, seeds):
    keys = [(r["condition"], r["seed"], r["dt"]) for r in rows]
    expected = {(c, s, dt) for c in CONDITIONS for s in seeds for dt in DTS}
    require(len(seeds) >= 2 and len(set(seeds)) == len(seeds), "Need distinct seed replicates")
    require(len(keys) == len(expected) and set(keys) == expected, "Missing/duplicate sensitivity cases")
    lookup = dict(zip(keys, rows))
    groups, contrasts, classifications = [], [], []
    for condition in CONDITIONS:
        for dt in DTS:
            group = [lookup[condition, s, dt] for s in seeds]
            outcomes = {name: 0 for name in OUTCOMES}
            for row in group:
                outcome = row["classification"]["outcome"]
                require(outcome in outcomes, "Unknown outcome")
                outcomes[outcome] += 1
            metrics = {}
            for name in METRICS:
                values = [r["metrics"][name] for r in group]
                require(all(math.isfinite(v) and v >= 0 for v in values), "Invalid metric")
                metrics[name] = {"mean": statistics.fmean(values), "seed_sd": statistics.stdev(values)}
            groups.append({"condition": condition, "dt": dt, "runs": len(seeds),
                           "metrics": metrics, "outcome_counts": outcomes})
        for coarse, fine in REFINEMENTS:
            pairs = [(s, lookup[condition, s, coarse], lookup[condition, s, fine]) for s in seeds]
            for name in METRICS:
                differences = [a["metrics"][name] - b["metrics"][name] for _, a, b in pairs]
                contrasts.append({"condition": condition, "coarse_dt": coarse, "fine_dt": fine,
                                  "metric": name, "coarse_minus_fine": differences,
                                  "mean_difference": statistics.fmean(differences),
                                  "pointwise_mc_ci95": list(bootstrap_mean_ci(differences))})
            matrix = {a: {b: 0 for b in OUTCOMES} for a in OUTCOMES}
            changed = []
            for seed, a, b in pairs:
                left, right = a["classification"]["outcome"], b["classification"]["outcome"]
                matrix[left][right] += 1
                if left != right:
                    changed.append({"seed": seed, "coarse": left, "fine": right})
            classifications.append({"condition": condition, "coarse_dt": coarse, "fine_dt": fine,
                                    "agreement_runs": len(seeds) - len(changed), "runs": len(seeds),
                                    "transition_counts": matrix, "changed": changed})
    return {"groups": groups, "contrasts": contrasts, "classifications": classifications}

def write_report(out, summary, mode, duration):
    lines = ["# " + ("TECHNICAL VERIFICATION" if mode == "verification" else "Timestep sensitivity"),
             "", f"Synthetic spatial regrowth; horizon {duration:g} min. No biological calibration.",
             "", "Three timesteps: 0.1, 0.05 and 0.025 min. Rates, geometry and criteria are fixed.",
             "Mean burden is the exact integral of committed-event burden divided by the horizon.",
             "", "## Ensemble summaries", "",
             "| Condition | dt (min) | Seeds | Final alive mean (SD) | Time-mean alive | Mean nadir | Outcome counts |",
             "|---|---:|---:|---:|---:|---:|---|"]
    for row in summary["groups"]:
        m = row["metrics"]
        outcomes = "; ".join(f"{k}: {v}" for k, v in row["outcome_counts"].items() if v)
        lines.append(f"| {row['condition']} | {row['dt']} | {row['runs']} | "
                     f"{m['final_alive']['mean']:.3f} ({m['final_alive']['seed_sd']:.3f}) | "
                     f"{m['time_mean_alive']['mean']:.3f} | {m['nadir']['mean']:.3f} | {outcomes} |")
    lines += ["", "## Coarse minus fine ensemble contrasts", "",
              "Intervals are pointwise 95% seed-tuple bootstrap Monte Carlo intervals (4,000 resamples).",
              "They do not include biological uncertainty and are not simultaneous intervals.", "",
              "| Condition | dt refinement | Metric (cells) | Mean difference | MC interval |",
              "|---|---|---|---:|---|"]
    for row in summary["contrasts"]:
        lo, hi = row["pointwise_mc_ci95"]
        lines.append(f"| {row['condition']} | {row['coarse_dt']} to {row['fine_dt']} | "
                     f"{row['metric']} | {row['mean_difference']:.3f} | [{lo:.3f}, {hi:.3f}] |")
    lines += ["", "## Classification sensitivity", "",
              "| Condition | dt refinement | Same outcome | Changed seed labels |",
              "|---|---|---:|---|"]
    for row in summary["classifications"]:
        changed = ", ".join(str(r["seed"]) for r in row["changed"]) or "none"
        lines.append(f"| {row['condition']} | {row['coarse_dt']} to {row['fine_dt']} | "
                     f"{row['agreement_runs']}/{row['runs']} | {changed} |")
    lines += ["", "## Interpretation limits", "",
              "- Descriptive sensitivity study, with no arbitrary pass/fail threshold or inferred convergence order.",
              "- Seed labels are paired, but changing dt changes draw consumption; paths are not fully coupled.",
              "- Eight study seeds give broad Monte Carlo uncertainty. The finest step is not ground truth.",
              "- Classification disagreement may combine numerical and stochastic variation; the transition matrix is in summary.json.",
              "- Counts use all runs; no initial response and horizon-censored residuals are retained.",
              "- Response <=50 targets, then rebound >=100 for 20 min are computational, not clinical criteria.",
              "- Open domain, fixed-parent full-size births and absent effector-effector exclusion remain model assumptions."]
    if mode == "verification":
        lines += ["", "Short technical data only: this horizon cannot assess the 720-minute scientific question."]
    (out / "report.md").write_text("\n".join(lines) + "\n")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--executable", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--verification", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    require(args.workers > 0, "Need positive workers")
    root = Path(__file__).resolve().parents[1]
    exe, out = args.executable.resolve(strict=True), args.output.resolve()
    seeds = list(SEEDS[:2] if args.verification else SEEDS)
    mode, duration = ("verification", 4.) if args.verification else ("study", 720.)
    source_names = ("spatial_timestep_sensitivity.py", "spatial_dose_study.py",
                    "validate_spatial_regrowth.py", "validate_demo.py", "validate_coculture.py",
                    "residual_regrowth_study.py", "study_support.py")
    sources = [*sorted(root.glob("src/*.cpp")), *sorted(root.glob("include/cartffront/*.hpp")),
               root / "CMakeLists.txt", *[root / "python" / name for name in source_names]]
    identity = {"schema": "spatial_timestep_sensitivity_v1", "mode": mode, "seeds": seeds,
                "dts": list(DTS), "duration_min": duration, "criteria": CRITERIA,
                "conditions": {c: DOSE_CONDITIONS[c] for c in CONDITIONS},
                "metrics": list(METRICS), "bootstrap_resamples": 4000,
                "engine_sha256": digest(exe),
                "sources": {str(p.relative_to(root)): digest(p) for p in sources}}
    if not args.resume:
        out.mkdir(parents=True, exist_ok=False)
    with coordinator_lock(out):
        manifest_path = out / "manifest.json"
        if args.resume:
            require(json.loads(manifest_path.read_text())["identity"] == identity,
                    "Cannot resume changed design, executable or sources")
        manifest = {"status": "running", "identity": identity, "workers": args.workers,
                    "synthetic": True, "calibrated": False, "threshold": None}
        atomic_json(manifest_path, manifest)
        (out / "cases").mkdir(exist_ok=True)

        def execute(case):
            condition, seed, dt = case
            parent = out / "cases" / f"{condition}_{seed}_dt{dt}"
            parent.mkdir(exist_ok=True)
            checkpoint = parent / "complete.json"
            if checkpoint.exists():
                previous = json.loads(checkpoint.read_text())
                folder = parent / previous["attempt"]
                require(folder.parent == parent and folder.name.startswith("attempt_")
                        and folder.name[8:].isdigit(), "Invalid checkpoint path")
                current = read_case(folder, condition, seed, dt, duration)
                require(current == previous["result"], "Changed completed evidence")
                return current, folder
            indices = [int(p.name[8:]) for p in parent.glob("attempt_*")
                       if p.is_dir() and p.name[8:].isdigit()]
            folder = parent / f"attempt_{max(indices, default=0) + 1:06d}"
            settings = DOSE_CONDITIONS[condition]
            command = [str(exe), str(folder), str(seed), str(settings["division"]),
                       str(settings["loss"]), str(dt), str(duration), "0", "v2", str(settings["effectors"])]
            proc = subprocess.run(command, capture_output=True, text=True)
            (parent / (folder.name + ".log")).write_text(proc.stdout + proc.stderr)
            require(proc.returncode == 0, "Sensitivity case failed: " + str(folder))
            current = read_case(folder, condition, seed, dt, duration)
            atomic_json(checkpoint, {"attempt": folder.name, "result": current})
            return current, folder

        try:
            cases = [(c, s, dt) for c in CONDITIONS for s in seeds for dt in DTS]
            rows, folders = [], {}
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                tasks = {pool.submit(execute, case): case for case in cases}
                for future in as_completed(tasks):
                    result, folder = future.result()
                    rows.append(result)
                    folders[tasks[future]] = folder
                    print(f"Audited {len(rows)}/{len(cases)}", flush=True)
            check_geometry(folders, seeds)
            rows.sort(key=lambda r: (r["condition"], r["seed"], r["dt"]))
            summary = summarize(rows, seeds)
            atomic_json(out / "cases.json", rows)
            atomic_json(out / "summary.json", summary)
            write_report(out, summary, mode, duration)
            manifest.update(status="complete", verified_cases=len(rows), initial_geometry_identical=True,
                            artifacts={name: digest(out / name) for name in ("cases.json", "summary.json", "report.md")})
            atomic_json(manifest_path, manifest)
        except BaseException as error:
            manifest.update(status="failed", error=str(error))
            atomic_json(manifest_path, manifest)
            raise

if __name__ == "__main__":
    main()
