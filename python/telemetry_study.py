"""Passive diagnostics for primary rate 1->4 interaction, with trajectory regression."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
from attack_clearance_study import execute
from study_support import write_csv
from clearance_study import REGIMES, paired_difference
from study_support import bootstrap_mean_ci
from convergence import METRICS, read_case

RATES=(1.0,4.0)
DTS=(.025,.0125)
TIME_BUDGET=("live_contact_min","moving_min","blocked_live_min","blocked_dead_min","idle_min")
DIAGNOSTICS=(*TIME_BUDGET,"resident_min","depth_time_um_min","entries","exits")
# Exploratory mean-difference targets, declared before the diagnostics pilot.
# Population person-minutes (24 cells), depth*time (um*min), and crossing counts.
TARGETS={m:2.0 for m in DIAGNOSTICS}
TARGETS.update(depth_time_um_min=10.0,entries=1.0,exits=1.0)

def validate_budget(row, duration=30, n_cart=24):
    if not all(math.isfinite(row[m]) and row[m]>=-1e-9 for m in DIAGNOSTICS):
        raise ValueError("Invalid diagnostics")
    time=row.get("time_min",duration)
    if abs(sum(row[m] for m in TIME_BUDGET)-n_cart*time)>1e-7:
        raise ValueError("Person-time budget not conserved")
    if not -1e-9<=row["resident_min"]<=n_cart*time+1e-7:
        raise ValueError("Invalid residence")
    if row["depth_time_um_min"]>50*row["resident_min"]+1e-6:
        raise ValueError("Depth integral exceeds geometric bound")
    if not -1e-8<=row["entries"]-row["exits"]<=n_cart+1e-8:
        raise ValueError("Entry/exit balance invalid for initially exterior cells")

def verify_case(reference,folder,regime,rate,seed,dt,rows):
    baseline,_=read_case(reference/f"{regime}_rate_{rate}_seed_{seed}_dt_{dt}",30)
    if len(rows)!=len(baseline):raise ValueError("Changed observation schedule")
    for row,old in zip(rows,baseline):
        validate_budget(row)
        for key in ("alive","dead","removed"):
            if row[key]!=old[key]:raise ValueError("Instrumentation changed tumor outcomes")
        for key in ("time_min","dead_volume_um3","mean_center_depth_um","max_center_depth_um","max_center_depth_ever_um"):
            if abs(row[key]-old[key])>1e-8:raise ValueError("Instrumentation changed trajectories or geometry")
    with (folder/"cart_telemetry.csv").open() as f:
        individuals=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    if len(individuals)!=24 or len({row["cell_id"] for row in individuals})!=24:
        raise ValueError("Wrong individual identities")
    for individual in individuals:validate_budget(individual,n_cart=1)
    for key in DIAGNOSTICS:
        if abs(sum(row[key] for row in individuals)-rows[-1][key])>1e-7:
            raise ValueError("Individual and population diagnostics disagree")
    if regime=="immediate" and any(row["blocked_dead_min"]>1e-10 for row in rows):
        raise ValueError("Debris blocking with immediate clearance")

def run(exe,out,reference,regime,rate,seed,dt):
    key,value=execute(exe,out,regime,rate,seed,dt)
    folder=out/f"{regime}_rate_{rate}_seed_{seed}_dt_{dt}"
    verify_case(reference,folder,regime,rate,seed,dt,value[0])
    return key,value

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path);parser.add_argument("output",type=Path)
    parser.add_argument("--executable",type=Path,required=True)
    parser.add_argument("--workers",type=int,default=4)
    args=parser.parse_args()
    if args.workers<1:parser.error("Need >=1 worker")
    exe=args.executable.resolve(strict=True);reference=args.reference.resolve(strict=True)
    old=json.loads((reference/"manifest.json").read_text())
    if old["status"]!="complete":raise ValueError("Reference study incomplete")
    seeds=old["seeds"];out=args.output.resolve();out.mkdir(exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    hashes={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest()
            for pattern in ("src/*.cpp","include/cartffront/*.hpp","python/*.py","tests/*.*","CMakeLists.txt")
            for f in root.glob(pattern)}
    manifest={"status":"running","reference":str(reference),"reference_sha256":hashlib.sha256((reference/"manifest.json").read_bytes()).hexdigest(),
        "source_sha256":hashes,"executable_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),
        "seeds":seeds,"rates":RATES,"dt":DTS,"workers":args.workers,
        "diagnostic_targets":TARGETS,"units":"Population person-minutes, cumulative um*min, cumulative crossings",
        "regression":"All base metrics checked at every output time against pre-instrumentation campaign",
        "scope":"Passive diagnostics; associations do not identify causal mediation"}
    mp=out/"manifest.json";mp.write_text(json.dumps(manifest,indent=2));cases={}
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(run,exe,out,reference,r,k,s,dt)
                     for r in REGIMES for k in RATES for s in seeds for dt in DTS]
            for n,f in enumerate(as_completed(futures),1):
                key,value=f.result();cases[key]=value
                if n%32==0:print(f"Verified {n}/{len(futures)}",flush=True)
        summaries=[];numerical=[];effects=[]
        for r in REGIMES:
            for k in RATES:
                for dt in DTS:
                    row={"regime":r,"rate":k,"dt":dt,"n":len(seeds)}
                    for metric in (*METRICS,*DIAGNOSTICS):
                        values=[cases[r,k,s,dt][0][-1][metric] for s in seeds]
                        row[metric+"_mean"]=statistics.fmean(values)
                        row[metric+"_sd"]=statistics.stdev(values)
                    summaries.append(row)
                for metric in DIAGNOSTICS:
                    diff=[cases[r,k,s,DTS[0]][0][-1][metric]-cases[r,k,s,DTS[1]][0][-1][metric] for s in seeds]
                    lo,hi=bootstrap_mean_ci(diff)
                    numerical.append({"regime":r,"rate":k,"metric":metric,"paired_mean":statistics.fmean(diff),
                        "ci95_low":lo,"ci95_high":hi,"target":TARGETS[metric],
                        "inside_target":lo>-TARGETS[metric] and hi<TARGETS[metric]})
        for k in RATES:
            for metric in DIAGNOSTICS:
                diff=[cases["delayed",k,s,DTS[-1]][0][-1][metric]-cases["immediate",k,s,DTS[-1]][0][-1][metric] for s in seeds]
                lo,hi=bootstrap_mean_ci(diff)
                effects.append({"rate":k,"metric":metric,"delayed_minus_immediate":statistics.fmean(diff),"ci95_low":lo,"ci95_high":hi})
        write_csv(out/"summary.csv",summaries);write_csv(out/"numerical_controls.csv",numerical)
        write_csv(out/"diagnostic_effects.csv",effects)
        report=["# Passive diagnostics pilot","",f"{len(futures)} cases. All base time series match the previous factorial campaign. No changed dynamics detected.",
            "", "All minutes below are cumulative population person-minutes across 24 CAR-T over 30 min (total budget 720).", "", "Finest step .0125 min:",
            "", "| regime | rate | live contact | blocked by dead | blocked by live | moving | residence | depth*time | entries | exits |",
            "|---|---|---|---|---|---|---|---|---|---|"]
        for row in summaries:
            if row["dt"]==DTS[-1]:report.append(f"| {row['regime']} | {row['rate']} | {row['live_contact_min_mean']:.3f} | {row['blocked_dead_min_mean']:.3f} | {row['blocked_live_min_mean']:.3f} | {row['moving_min_mean']:.3f} | {row['resident_min_mean']:.3f} | {row['depth_time_um_min_mean']:.3f} | {row['entries_mean']:.3f} | {row['exits_mean']:.3f} |")
        report += ["", "Delayed minus immediate diagnostics, paired pointwise bootstrap 95% intervals:"]
        for row in effects:
            if row["metric"] in ("live_contact_min","blocked_dead_min","resident_min","depth_time_um_min"):
                report.append(f"- rate {row['rate']}, {row['metric']}: {row['delayed_minus_immediate']:.4f} [{row['ci95_low']:.4f}, {row['ci95_high']:.4f}].")
        failed=[row for row in numerical if not row["inside_target"]]
        report += ["",f"Diagnostic numerical checks outside exploratory targets: {len(failed)}."]
        report += [str(row) for row in failed]
        report += ["", "Blocked duration is the untraveled remainder of each straight run, attributed to its first collision obstacle. Simultaneous obstacle ties use existing stable order; no time is double counted. Live-contact time includes the whole engaged split step; it is not inferred from motion. Blocked-live time is mainly pre-engagement motion within the arrival step.",
            "", "Residence and depth*time use analytic integration along actual straight paths, including stationary periods. Center boundary at initial radius 50 um is outside. Contact with a surface cell can occur with the CAR-T center outside that boundary, so live-contact time need not be contained within residence time. Crossings count center entries/exits, including a pass through the sphere in one segment.",
            "", "These diagnostics distinguish recorded modes of behavior but do not establish the causal share of efficacy loss. Causal attribution requires controlled changes to debris exclusion/contact behavior. The initial sphere is a measurement envelope, not the evolving live-tumor surface. Model remains synthetic and uncalibrated to CLDN18.2."]
        (out/"report.md").write_text("\n".join(report)+"\n")
        manifest["status"]="complete";manifest["diagnostic_checks_outside_target"]=len(failed)
    except Exception as exc:
        manifest["status"]="failed";manifest["error"]=str(exc);raise
    finally:mp.write_text(json.dumps(manifest,indent=2))
    print((out/"report.md").read_text())
if __name__=="__main__":main()
