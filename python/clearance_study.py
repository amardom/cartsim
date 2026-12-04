"""Paired immediate-vs-delayed clearance study with temporal-refinement controls."""
from study_support import write_csv
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
from study_support import bootstrap_mean_ci
from convergence import DTS, METRICS, TOLERANCES, read_case

REGIMES = {"immediate": (0.0, 0.0), "delayed": (2.0, 4.0)}

def paired_difference(left, right):
    if set(left) != set(right) or len(left) < 2:
        raise ValueError("Contrasts require matching seed IDs and >=2 seeds")
    return [left[s] - right[s] for s in sorted(left)]

def contrast(label, metric, values, dt, fine=""):
    lo, hi = bootstrap_mean_ci(values)
    return {"contrast": label, "dt": dt, "fine_dt": fine, "metric": metric,
            "paired_mean": statistics.fmean(values), "ci95_low": lo, "ci95_high": hi,
            "mean_absolute_paired": statistics.fmean(abs(v) for v in values),
            "exploratory_tolerance": TOLERANCES[metric],
            "interval_inside_tolerance": -TOLERANCES[metric] < lo and hi < TOLERANCES[metric]}

def execute(exe, output, regime, seed, dt):
    hold, shrink = REGIMES[regime]
    folder = output / f"{regime}_seed_{seed}_dt_{dt}"
    command = [str(exe), str(folder), "--seed", str(seed), "--dt", str(dt),
               "--duration", "30", "--hold", str(hold), "--shrink", str(shrink), "--no-frames"]
    result = subprocess.run(command, capture_output=True, text=True)
    (output / (folder.name + ".log")).write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f"Failed case: {folder}")
    rows, runtime = read_case(folder, 30)
    meta = dict(line.split("=", 1) for line in (folder / "run.txt").read_text().splitlines())
    if float(meta["hold_min"]) != hold or float(meta["shrink_min"]) != shrink:
        raise ValueError("Wrong clearance metadata")
    if regime == "immediate" and any(r["dead"] != 0 or r["dead_volume_um3"] != 0 for r in rows):
        raise ValueError("Immediate removal retained dead material")
    return (regime, seed, dt), (rows, runtime)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--executable", required=True, type=Path)
    parser.add_argument("--seeds", default=32, type=int)
    parser.add_argument("--workers", default=2, type=int)
    args = parser.parse_args()
    if args.seeds < 2 or args.workers < 1:
        parser.error("Need >=2 seeds and >=1 worker")
    exe = args.executable.resolve(strict=True)
    output = args.output.resolve(); output.mkdir(exist_ok=False)
    root = Path(__file__).resolve().parents[1]
    seeds = list(range(1000, 1000 + args.seeds))
    hashes = {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
              for pattern in ("src/*.cpp", "include/cartffront/*.hpp", "python/*.py", "tests/*.*", "CMakeLists.txt")
              for f in root.glob(pattern)}
    manifest = {"status": "running", "regimes_hold_shrink_minutes": REGIMES,
                "seeds": seeds, "dt_minutes": DTS, "duration_min": 30,
                "workers": args.workers, "source_sha256": hashes,
                "executable_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
                "exploratory_numerical_tolerances": TOLERANCES,
                "contrast_sign": "delayed minus immediate",
                "inference": "paired-seed percentile bootstrap, 4000 resamples, pointwise exploratory 95% CI",
                "scope": "constant attack rate=1/min; no claim about saturation versus killing speed"}
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    cases = {}
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(execute, exe, output, regime, seed, dt)
                       for regime in REGIMES for seed in seeds for dt in DTS]
            for count, future in enumerate(as_completed(futures), 1):
                key, value = future.result(); cases[key] = value
                if count % 24 == 0:
                    print(f"Completed {count}/{len(futures)}", flush=True)
        summaries = []
        for regime in REGIMES:
            for dt in DTS:
                row = {"regime": regime, "dt": dt, "n": len(seeds),
                       "runtime_s_mean": statistics.fmean(cases[regime,s,dt][1] for s in seeds)}
                for metric in METRICS:
                    values = [cases[regime,s,dt][0][-1][metric] for s in seeds]
                    row[metric + "_mean"] = statistics.fmean(values)
                    row[metric + "_sd"] = statistics.stdev(values)
                summaries.append(row)
        write_csv(output / "summary.csv", summaries)
        effects = []
        numerical = []
        effect_samples = {}
        for dt in DTS:
            for metric in METRICS:
                delayed = {s: cases["delayed",s,dt][0][-1][metric] for s in seeds}
                immediate = {s: cases["immediate",s,dt][0][-1][metric] for s in seeds}
                values = paired_difference(delayed, immediate)
                effect_samples[dt,metric] = dict(zip(sorted(seeds), values))
                effects.append(contrast("delayed-immediate", metric, values, dt))
        for coarse, fine in ((.1,.05),(.05,.025),(.1,.025)):
            for metric in METRICS:
                for regime in REGIMES:
                    a = {s: cases[regime,s,coarse][0][-1][metric] for s in seeds}
                    b = {s: cases[regime,s,fine][0][-1][metric] for s in seeds}
                    numerical.append(contrast(regime+":coarse-fine", metric,
                        paired_difference(a,b), coarse, fine))
                numerical.append(contrast("clearance_effect:coarse-fine", metric,
                    paired_difference(effect_samples[coarse,metric],effect_samples[fine,metric]),coarse,fine))
        write_csv(output / "effects.csv", effects)
        write_csv(output / "numerical_controls.csv", numerical)
        curve_rows = []
        for regime in REGIMES:
            for dt in DTS:
                for time in range(31):
                    rows = [min(cases[regime,s,dt][0], key=lambda r: abs(r["time_min"]-time)) for s in seeds]
                    if any(abs(r["time_min"]-time)>1e-10 for r in rows):
                        raise ValueError("Missing common-grid time")
                    row = {"regime":regime,"dt":dt,"time_min":time}
                    row.update({m:statistics.fmean(r[m] for r in rows) for m in METRICS})
                    curve_rows.append(row)
        write_csv(output / "mean_curves.csv", curve_rows)
        report = ["# Clearance pilot", "", "Immediate removal: hold=0, shrink=0 min. Delayed removal: hold=2, shrink=4 min.",
                  f"{len(seeds)} paired seeds at each of three timesteps; 30-minute horizon; constant attack rate=1/min.",
                  "", "| regime | dt min | alive | retained dead volume um3 | mean center depth um | maximum center depth um |",
                  "|---|---|---|---|---|---|"]
        for r in summaries:
            report.append(f"| {r['regime']} | {r['dt']} | {r['alive_mean']:.3f} | {r['dead_volume_um3_mean']:.3f} | {r['mean_center_depth_um_mean']:.3f} | {r['max_center_depth_um_mean']:.3f} |")
        report += ["", "Final-time effects, delayed minus immediate. Paired exploratory bootstrap intervals; not simultaneous confidence bands.",
                   "", "| dt | metric | mean effect | 95% interval |", "|---|---|---|---|"]
        for r in effects:
            report.append(f"| {r['dt']} | {r['metric']} | {r['paired_mean']:.4f} | [{r['ci95_low']:.4f}, {r['ci95_high']:.4f}] |")
        report += ["", "Numerical control: refinement from dt=.05 to .025. Includes the change in the clearance effect itself.",
                   "", "| contrast | metric | mean difference | 95% interval | inside numerical tolerance |",
                   "|---|---|---|---|---|"]
        for r in numerical:
            if r["dt"] == .05:
                report.append(f"| {r['contrast']} | {r['metric']} | {r['paired_mean']:.4f} | [{r['ci95_low']:.4f}, {r['ci95_high']:.4f}] | {r['interval_inside_tolerance']} |")
        report += ["", "Center depth is max(0, 50 - radius of CAR-T center relative to the initial tumor origin). Means include exterior cells as zeros. These are penetration proxies, not connected-path or core-eradication measurements.",
                   "", "A retained-dead-volume difference is a manipulation check, not independent evidence of improved efficacy. Bootstrap targets refer to numerical mean differences and are not biological significance thresholds.",
                   "", "This experiment tests sensitivity to the clearance law at one killing rate. Demonstrating that clearance limits the benefit of faster killing requires a clearance-by-killing-rate factorial study. The current synthetic, cubic, mechanically fixed tissue is not calibrated to CLDN18.2; no clinical conclusion follows.",
                   "", "All raw cases, logs, hashes, summaries, common-time curves and numerical controls are retained. Finite-grid stability does not prove asymptotic convergence."]
        (output / "report.md").write_text("\n".join(report)+"\n")
        manifest["status"] = "complete"
    except Exception as exc:
        manifest["status"] = "failed"; manifest["error"] = str(exc)
        raise
    finally:
        manifest_path.write_text(json.dumps(manifest, indent=2))
    print((output / "report.md").read_text())
if __name__ == "__main__":
    main()
