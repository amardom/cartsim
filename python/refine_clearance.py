"""Add a finer clearance pilot using exactly the reference executable and seeds."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import statistics
from study_support import write_csv
from clearance_study import REGIMES, METRICS, execute, paired_difference, contrast
from convergence import read_case

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--executable",type=Path,required=True)
    args=parser.parse_args()
    ref=args.reference.resolve(strict=True)
    old=json.loads((ref/"manifest.json").read_text())
    exe=args.executable.resolve(strict=True)
    if old["status"]!="complete" or hashlib.sha256(exe.read_bytes()).hexdigest()!=old["executable_sha256"]:
        raise ValueError("Reference must be complete and executable unchanged")
    seeds=old["seeds"]
    coarse=.025; fine=.0125
    out=args.output.resolve();out.mkdir(exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    manifest={"status":"running","reference":str(ref),"seeds":seeds,"dt":fine,
              "reference_dt":coarse,"reason":"dt=.05 failed exploratory alive-cell numerical tolerance",
              "executable_sha256":old["executable_sha256"],"workers":2,
              "analysis_sha256":{str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest()
                  for f in (root/"python").glob("*.py")}}
    mp=out/"manifest.json";mp.write_text(json.dumps(manifest,indent=2))
    cases={}
    try:
        for regime in REGIMES:
            for seed in seeds:
                cases[regime,seed,coarse]=read_case(ref/f"{regime}_seed_{seed}_dt_{coarse}",30)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(execute,exe,out,r,s,fine) for r in REGIMES for s in seeds]
            for n,f in enumerate(as_completed(futures),1):
                key,value=f.result();cases[key]=value
                if n%16==0:print(f"Refined {n}/{len(futures)}",flush=True)
        summaries=[];effects=[];controls=[]
        for dt in (coarse,fine):
            for regime in REGIMES:
                row={"regime":regime,"dt":dt,"n":len(seeds)}
                for m in METRICS:
                    values=[cases[regime,s,dt][0][-1][m] for s in seeds]
                    row[m+"_mean"]=statistics.fmean(values)
                    row[m+"_sd"]=statistics.stdev(values)
                summaries.append(row)
            for m in METRICS:
                diff=paired_difference({s:cases["delayed",s,dt][0][-1][m] for s in seeds},
                                       {s:cases["immediate",s,dt][0][-1][m] for s in seeds})
                effects.append(contrast("delayed-immediate",m,diff,dt))
        for m in METRICS:
            for regime in REGIMES:
                diff=paired_difference({s:cases[regime,s,coarse][0][-1][m] for s in seeds},
                                       {s:cases[regime,s,fine][0][-1][m] for s in seeds})
                controls.append(contrast(regime+":coarse-fine",m,diff,coarse,fine))
            effect={dt:{s:cases["delayed",s,dt][0][-1][m]-cases["immediate",s,dt][0][-1][m]
                        for s in seeds} for dt in (coarse,fine)}
            controls.append(contrast("clearance_effect:coarse-fine",m,
                paired_difference(effect[coarse],effect[fine]),coarse,fine))
        write_csv(out/"summary.csv",summaries);write_csv(out/"effects.csv",effects)
        write_csv(out/"numerical_controls.csv",controls)
        report=["# Clearance refinement", "", "32 paired seeds; dt=.025 vs .0125 min; 30-minute horizon. Same executable as the reference campaign.",
                "", "| regime | dt | alive mean | mean center depth um | max center depth um |",
                "|---|---|---|---|---|"]
        for r in summaries:
            report.append(f"| {r['regime']} | {r['dt']} | {r['alive_mean']:.4f} | {r['mean_center_depth_um_mean']:.4f} | {r['max_center_depth_um_mean']:.4f} |")
        report += ["", "| contrast | metric | mean | 95% paired bootstrap interval | inside numerical tolerance |",
                   "|---|---|---|---|---|"]
        for r in controls:
            report.append(f"| {r['contrast']} | {r['metric']} | {r['paired_mean']:.4f} | [{r['ci95_low']:.4f}, {r['ci95_high']:.4f}] | {r['interval_inside_tolerance']} |")
        report += ["", "Finest-step clearance effects (delayed minus immediate):"]
        for r in effects:
            if r["dt"]==fine:
                report.append(f"- {r['metric']}: {r['paired_mean']:.4f} [{r['ci95_low']:.4f}, {r['ci95_high']:.4f}].")
        report += ["", "Intervals are exploratory and pointwise. Numerical tolerance checks concern mean differences, not individual trajectories or biological significance. This controls finite-step sensitivity; it does not prove asymptotic convergence. The model is synthetic, fixed-mechanics, constant-hazard cytotoxicity, not CLDN18.2 calibrated."]
        (out/"report.md").write_text("\n".join(report)+"\n")
        manifest["status"]="complete"
    except Exception as exc:
        manifest["status"]="failed";manifest["error"]=str(exc);raise
    finally:mp.write_text(json.dumps(manifest,indent=2))
    print((out/"report.md").read_text())
if __name__=="__main__":main()
