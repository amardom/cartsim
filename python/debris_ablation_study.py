"""Mechanical ablation audit: retain slow-clearing debris but remove its exclusion."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
from attack_clearance_study import execute as execute_normal
from study_support import write_csv
from study_support import bootstrap_mean_ci
from convergence import METRICS, TOLERANCES, read_case
from telemetry_study import DIAGNOSTICS, TARGETS, validate_budget

RATES=(1.0,4.0)
DTS=(.025,.0125)
AUDIT_KEYS=("time_min","alive","mean_center_depth_um","max_center_depth_um","max_center_depth_ever_um",*DIAGNOSTICS)

def check_identity(observed,expected,keys=AUDIT_KEYS):
    if len(observed)!=len(expected):raise ValueError("Observation schedule changed")
    for a,b in zip(observed,expected):
        for key in keys:
            if abs(a[key]-b[key])>1e-8:raise ValueError(f"Expected dynamic identity failed for {key}")

def execute_ghost(exe,out,reference,rate,seed,dt):
    folder=out/f"pass_through_rate_{rate}_seed_{seed}_dt_{dt}"
    command=[str(exe),str(folder),"--seed",str(seed),"--dt",str(dt),"--duration","30",
             "--hold","2","--shrink","4","--attack-rate",str(rate),"--no-frames","--pass-through-debris"]
    result=subprocess.run(command,capture_output=True,text=True)
    (out/(folder.name+".log")).write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(f"Failed case: {folder}")
    rows,runtime=read_case(folder,30)
    meta=dict(line.split("=",1) for line in (folder/"run.txt").read_text().splitlines())
    for key,expected in (("debris_blocks",0),("hold_min",2),("shrink_min",4),
                         ("attack_rate_per_min",rate),("seed",seed),("dt_min",dt)):
        if float(meta[key])!=expected:raise ValueError("Incorrect ablation metadata")
    immediate,_=read_case(reference/f"immediate_rate_{rate}_seed_{seed}_dt_{dt}",30)
    check_identity(rows,immediate)
    for row in rows:
        validate_budget(row)
        if row["blocked_dead_min"]>1e-10:raise ValueError("Traversable debris caused recorded blocking")
    if immediate[-1]["alive"]<389 and not any(row["dead_volume_um3"]>0 for row in rows):
        raise ValueError("Ablation accidentally removed dead volume")
    with (folder/"cart_telemetry.csv").open() as f:individual=list(csv.DictReader(f))
    with (reference/f"immediate_rate_{rate}_seed_{seed}_dt_{dt}"/"cart_telemetry.csv").open() as f:old=list(csv.DictReader(f))
    if len(individual)!=24 or len(old)!=24:raise ValueError("Incorrect CAR-T cohort")
    by_id={row["cell_id"]:row for row in old}
    for row in individual:
        if row["cell_id"] not in by_id:raise ValueError("CAR-T identity changed")
        for key in DIAGNOSTICS:
            if abs(float(row[key])-float(by_id[row["cell_id"]][key]))>1e-8:
                raise ValueError("Individual telemetry identity failed")
    return ("pass_through",rate,seed,dt),(rows,runtime)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path);parser.add_argument("output",type=Path)
    parser.add_argument("--executable",required=True,type=Path)
    parser.add_argument("--workers",type=int,default=4)
    args=parser.parse_args()
    if args.workers<1:parser.error("Need >=1 worker")
    reference=args.reference.resolve(strict=True);old=json.loads((reference/"manifest.json").read_text())
    if old["status"]!="complete":raise ValueError("Reference incomplete")
    exe=args.executable.resolve(strict=True);out=args.output.resolve();out.mkdir(exist_ok=False)
    seeds=old["seeds"];root=Path(__file__).resolve().parents[1]
    hashes={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest()
        for pattern in ("src/*.cpp","include/cartffront/*.hpp","python/*.py","tests/*.*","CMakeLists.txt") for f in root.glob(pattern)}
    manifest={"status":"running","reference":str(reference),"reference_sha256":hashlib.sha256((reference/"manifest.json").read_bytes()).hexdigest(),
        "source_sha256":hashes,"executable_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),
        "rates":RATES,"dt":DTS,"seeds":seeds,"workers":args.workers,
        "intervention":"Only disable collision exclusion of dead cells; slow clearance law retained",
        "preregistered_expectation":"Live histories and CAR-T motion equal immediate removal because exclusion is the only debris feedback in this model",
        "interpretation":"Structural identity audit, not independent biological evidence or additive causal mediation"}
    mp=out/"manifest.json";mp.write_text(json.dumps(manifest,indent=2));cases={}
    try:
        for regime in ("immediate","delayed"):
            for rate in RATES:
                for seed in seeds:
                    for dt in DTS:
                        cases[regime,rate,seed,dt]=read_case(reference/f"{regime}_rate_{rate}_seed_{seed}_dt_{dt}",30)
        # Verify default code path on eight representative original cases with
        # the new binary; old curves are retained as immutable reference data.
        for regime in ("immediate","delayed"):
            for rate in RATES:
                for dt in DTS:
                    key,value=execute_normal(exe,out,regime,rate,seeds[0],dt)
                    check_identity(value[0],cases[key][0],tuple(value[0][0]))
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(execute_ghost,exe,out,reference,rate,seed,dt)
                for rate in RATES for seed in seeds for dt in DTS]
            for count,f in enumerate(as_completed(futures),1):
                key,value=f.result();cases[key]=value
                if count%32==0:print(f"Audited {count}/{len(futures)} ablation cases",flush=True)
        summaries=[];effects=[];controls=[]
        selected=(*METRICS,"live_contact_min","blocked_dead_min","resident_min","depth_time_um_min")
        for regime in ("immediate","delayed","pass_through"):
            for rate in RATES:
                for dt in DTS:
                    row={"regime":regime,"rate":rate,"dt":dt,"n":len(seeds)}
                    for m in selected:
                        x=[cases[regime,rate,s,dt][0][-1][m] for s in seeds]
                        row[m+"_mean"]=statistics.fmean(x);row[m+"_sd"]=statistics.stdev(x)
                    summaries.append(row)
        for rate in RATES:
            for m in selected:
                for a,b in (("pass_through","delayed"),("pass_through","immediate")):
                    diff=[cases[a,rate,s,DTS[-1]][0][-1][m]-cases[b,rate,s,DTS[-1]][0][-1][m] for s in seeds]
                    lo,hi=bootstrap_mean_ci(diff)
                    effects.append({"contrast":a+"-"+b,"rate":rate,"metric":m,"paired_mean":statistics.fmean(diff),"ci95_low":lo,"ci95_high":hi})
                diff=[(cases["pass_through",rate,s,DTS[0]][0][-1][m]-cases["delayed",rate,s,DTS[0]][0][-1][m])-
                      (cases["pass_through",rate,s,DTS[1]][0][-1][m]-cases["delayed",rate,s,DTS[1]][0][-1][m]) for s in seeds]
                lo,hi=bootstrap_mean_ci(diff);target=TOLERANCES[m] if m in TOLERANCES else TARGETS[m]
                controls.append({"rate":rate,"metric":m,"paired_mean":statistics.fmean(diff),"ci95_low":lo,"ci95_high":hi,
                    "target":target,"inside_target":lo>-target and hi<target})
        write_csv(out/"summary.csv",summaries);write_csv(out/"effects.csv",effects);write_csv(out/"numerical_controls.csv",controls)
        text=["# Debris-exclusion ablation audit","",f"{len(futures)} new pass-through cases plus eight default-path regression runs; reference contains 256 cases.",
            "", "All observed live-cell histories, spatial metrics and CAR-T telemetry match immediate removal within 1e-8 at every output time. Dead cells retain the delayed clearance law and nonzero volume. This identity was predicted from model structure before execution.",
            "", "Finest dt=.0125 min; population averages at 30 min:","", "| regime | rate | alive | retained dead volume um3 | blocked by dead min | residence min | depth*time um*min |",
            "|---|---|---|---|---|---|---|"]
        for row in summaries:
            if row["dt"]==DTS[-1]:text.append(f"| {row['regime']} | {row['rate']} | {row['alive_mean']:.4f} | {row['dead_volume_um3_mean']:.4f} | {row['blocked_dead_min_mean']:.4f} | {row['resident_min_mean']:.4f} | {row['depth_time_um_min_mean']:.4f} |")
        failed=[row for row in controls if not row["inside_target"]]
        text += ["",f"Ablation-effect numerical checks outside exploratory targets: {len(failed)}."]
        text += [str(row) for row in failed]
        text += ["", "Dead-cell trajectories and death times are endogenous: the same clearance rules are retained, not the original solid-arm schedule of death events. Changed access changes later encounters and deaths. Altered residence is downstream of the mechanical intervention and is not a separate fixed mediator in this audit.",
            "", "Conclusion limited to the implemented causal graph: debris influences efficacy through its exclusion geometry; disabling it recovers the immediate-arm live dynamics by construction. This is useful implementation/mechanism verification, not new experimental support for actual gastric tumors, a real treatment proposal, or a measured biological mediation fraction.",
            "", "Remaining scientific work: robustness to contact behavior and architecture, parameter constraints, and an independent experimental prediction. No CLDN18.2-specific calibration yet."]
        (out/"report.md").write_text("\n".join(text)+"\n")
        manifest["status"]="complete";manifest["numerical_checks_outside_target"]=len(failed)
    except Exception as exc:
        manifest["status"]="failed";manifest["error"]=str(exc);raise
    finally:mp.write_text(json.dumps(manifest,indent=2))
    print((out/"report.md").read_text())
if __name__=="__main__":main()
