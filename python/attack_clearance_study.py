"""Factorial clearance-by-killing-rate pilot with paired interaction contrasts."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
from study_support import write_csv
from clearance_study import REGIMES, paired_difference, contrast
from convergence import METRICS, read_case

RATES=(.25,1.0,4.0)
DTS=(.025,.0125)

def benefit(low_rate, high_rate, metric):
    # Positive means improvement: fewer live tumor cells or deeper CAR-T.
    if metric=="alive":return paired_difference(low_rate,high_rate)
    if metric in ("mean_center_depth_um","max_center_depth_um"):
        return paired_difference(high_rate,low_rate)
    raise ValueError("Dead volume is not an efficacy benefit")

def execute(exe,output,regime,rate,seed,dt):
    hold,shrink=REGIMES[regime]
    folder=output/f"{regime}_rate_{rate}_seed_{seed}_dt_{dt}"
    command=[str(exe),str(folder),"--seed",str(seed),"--dt",str(dt),"--duration","30",
             "--hold",str(hold),"--shrink",str(shrink),"--attack-rate",str(rate),"--no-frames"]
    result=subprocess.run(command,capture_output=True,text=True)
    (output/(folder.name+".log")).write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(f"Case failed: {folder}")
    rows,runtime=read_case(folder,30)
    meta=dict(line.split("=",1) for line in (folder/"run.txt").read_text().splitlines())
    for name,expected in (("seed",seed),("dt_min",dt),("hold_min",hold),
                          ("shrink_min",shrink),("attack_rate_per_min",rate)):
        if float(meta[name])!=expected:raise ValueError("Run metadata mismatch")
    if regime=="immediate" and any(r["dead"]!=0 or r["dead_volume_um3"]!=0 for r in rows):
        raise ValueError("Immediate removal retained dead material")
    return (regime,rate,seed,dt),(rows,runtime)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--executable",type=Path,required=True)
    parser.add_argument("--seeds",type=int,default=32)
    parser.add_argument("--workers",type=int,default=4)
    args=parser.parse_args()
    if args.seeds<2 or args.workers<1:parser.error("Need >=2 seeds and >=1 worker")
    exe=args.executable.resolve(strict=True);out=args.output.resolve();out.mkdir(exist_ok=False)
    root=Path(__file__).resolve().parents[1];seeds=list(range(1000,1000+args.seeds))
    hashes={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest()
            for pattern in ("src/*.cpp","include/cartffront/*.hpp","python/*.py","tests/*.*","CMakeLists.txt")
            for f in root.glob(pattern)}
    manifest={"status":"running","rates_per_min":RATES,"dt_min":DTS,"seeds":seeds,
              "regimes_hold_shrink_min":REGIMES,"duration_min":30,"workers":args.workers,
              "source_sha256":hashes,"executable_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),
              "primary_outcome":"alive tumor cells at 30 min",
              "primary_interaction":"benefit of rate 1->4 in immediate minus benefit in delayed",
              "secondary_interaction":"benefit of rate .25->1 in immediate minus benefit in delayed",
              "bootstrap":"paired seed, 4000 resamples, pointwise exploratory 95% intervals",
              "numerical_targets":"1 living cell, one initial-cell volume of dead material, 1 um center-depth; exploratory",
              "hypothesis":"Persistent debris attenuates benefit of faster killing; sign not assumed in analysis"}
    mp=out/"manifest.json";mp.write_text(json.dumps(manifest,indent=2));cases={}
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(execute,exe,out,r,k,s,dt)
                     for r in REGIMES for k in RATES for s in seeds for dt in DTS]
            for n,future in enumerate(as_completed(futures),1):
                key,value=future.result();cases[key]=value
                if n%32==0:print(f"Completed {n}/{len(futures)}",flush=True)
        summaries=[];numerical=[];gains=[];interactions=[];interaction_values={}
        def values(r,k,dt,m):return {s:cases[r,k,s,dt][0][-1][m] for s in seeds}
        for r in REGIMES:
            for k in RATES:
                for dt in DTS:
                    row={"regime":r,"attack_rate_per_min":k,"dt":dt,"n":len(seeds),
                         "runtime_s_mean":statistics.fmean(cases[r,k,s,dt][1] for s in seeds)}
                    for m in METRICS:
                        x=list(values(r,k,dt,m).values())
                        row[m+"_mean"]=statistics.fmean(x);row[m+"_sd"]=statistics.stdev(x)
                    summaries.append(row)
                for m in METRICS:
                    row=contrast(r+":coarse-fine",m,paired_difference(values(r,k,DTS[0],m),values(r,k,DTS[1],m)),*DTS)
                    row["attack_rate_per_min"]=k;numerical.append(row)
        for low,high in zip(RATES[:-1],RATES[1:]):
            for dt in DTS:
                for m in ("alive","mean_center_depth_um","max_center_depth_um"):
                    seed_gains={}
                    for r in REGIMES:
                        b=benefit(values(r,low,dt,m),values(r,high,dt,m),m)
                        seed_gains[r]=dict(zip(sorted(seeds),b))
                        row=contrast(r+":benefit",m,b,dt);row.update(low_rate=low,high_rate=high);gains.append(row)
                    diff=paired_difference(seed_gains["immediate"],seed_gains["delayed"])
                    interaction_values[low,high,dt,m]=dict(zip(sorted(seeds),diff))
                    row=contrast("benefit_immediate-benefit_delayed",m,diff,dt)
                    row.update(low_rate=low,high_rate=high);interactions.append(row)
        interaction_controls=[]
        for low,high in zip(RATES[:-1],RATES[1:]):
            for m in ("alive","mean_center_depth_um","max_center_depth_um"):
                diff=paired_difference(interaction_values[low,high,DTS[0],m],interaction_values[low,high,DTS[1],m])
                row=contrast("interaction:coarse-fine",m,diff,*DTS)
                row.update(low_rate=low,high_rate=high);interaction_controls.append(row)
        write_csv(out/"summary.csv",summaries);write_csv(out/"numerical_controls.csv",numerical)
        write_csv(out/"gains.csv",gains);write_csv(out/"interactions.csv",interactions)
        write_csv(out/"interaction_numerical_controls.csv",interaction_controls)
        curves=[]
        for r in REGIMES:
            for k in RATES:
                for t in range(31):
                    rows=[min(cases[r,k,s,DTS[-1]][0],key=lambda row:abs(row["time_min"]-t)) for s in seeds]
                    if any(abs(row["time_min"]-t)>1e-10 for row in rows):raise ValueError("Common time missing")
                    row={"regime":r,"rate":k,"time_min":t}
                    row.update({m:statistics.fmean(a[m] for a in rows) for m in METRICS});curves.append(row)
        write_csv(out/"mean_curves.csv",curves)
        report=["# Attack-rate by clearance pilot","",f"{len(futures)} runs: 32 paired seeds, two regimes, three killing rates, two timesteps. Horizon 30 min.",
                "", "Benefits are fewer live tumor cells or increased center depth. Positive interaction = greater benefit of faster killing under immediate removal.",
                "", "Finest dt=.0125 min:","", "| regime | rate /min | alive mean | mean depth um | max depth um |", "|---|---|---|---|---|"]
        for r in summaries:
            if r["dt"]==DTS[-1]:report.append(f"| {r['regime']} | {r['attack_rate_per_min']} | {r['alive_mean']:.4f} | {r['mean_center_depth_um_mean']:.4f} | {r['max_center_depth_um_mean']:.4f} |")
        report += ["", "Finest-step gains in tumor cells killed (same as reduction in live cells):", "", "| regime | rate change | mean gain | 95% paired bootstrap interval |", "|---|---|---|---|"]
        for r in gains:
            if r["dt"]==DTS[-1] and r["metric"]=="alive":report.append(f"| {r['contrast']} | {r['low_rate']} -> {r['high_rate']} | {r['paired_mean']:.4f} | [{r['ci95_low']:.4f}, {r['ci95_high']:.4f}] |")
        report += ["", "Finest-step paired interactions:","", "| rate change | metric | mean interaction | 95% interval |", "|---|---|---|---|"]
        for r in interactions:
            if r["dt"]==DTS[-1]:report.append(f"| {r['low_rate']} -> {r['high_rate']} | {r['metric']} | {r['paired_mean']:.4f} | [{r['ci95_low']:.4f}, {r['ci95_high']:.4f}] |")
        failures=[r for r in numerical+interaction_controls if not r["interval_inside_tolerance"]]
        report += ["",f"Exploratory numerical checks outside tolerance: {len(failures)}."]
        for r in failures:report.append(str(r))
        report += ["", "Paired pointwise exploratory bootstrap intervals; no multiplicity correction or biological thresholds. The primary contrast was the alive-cell interaction for rate 1->4. A finite rate range cannot establish an asymptotic plateau. Initial geometry is synthetic and rigid, all targets equally recognizable, no exhaustion, proliferation, or antigen specificity. No clinical inference or validation for CLDN18.2.",
                   "", "Common streams across rates preserve exponential hazard draws but paths and target histories can diverge. Numerical controls compare dt=.025 to .0125 for all conditions and for interaction estimates themselves. See CSV files and manifest for full results and provenance."]
        (out/"report.md").write_text("\n".join(report)+"\n")
        manifest["status"]="complete";manifest["numerical_checks_outside_tolerance"]=len(failures)
    except Exception as exc:
        manifest["status"]="failed";manifest["error"]=str(exc);raise
    finally:mp.write_text(json.dumps(manifest,indent=2))
    print((out/"report.md").read_text())
if __name__=="__main__":main()
