"""Test whether the clearance-by-killing interaction survives a releasable contact rule."""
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
from clearance_study import REGIMES, paired_difference
from study_support import bootstrap_mean_ci
from convergence import METRICS, TOLERANCES, read_case
from telemetry_study import DIAGNOSTICS, TARGETS, validate_budget
from debris_ablation_study import check_identity

RATES=(1.0,4.0)
DTS=(.025,.0125)
DETACH_RATE=1.0
REFRACTORY=.5

def interaction_samples(immediate_low,immediate_high,delayed_low,delayed_high):
    a=paired_difference(immediate_low,immediate_high)
    b=paired_difference(delayed_low,delayed_high)
    if set(immediate_low)!=set(delayed_low):raise ValueError("Unmatched cross-regime seeds")
    return [x-y for x,y in zip(a,b)]

def estimate(values):
    lo,hi=bootstrap_mean_ci(values)
    return {"paired_mean":statistics.fmean(values),"ci95_low":lo,"ci95_high":hi}

def validate_release_cohort(counts):
    if not counts or any(v<0 or v!=int(v) for v in counts):
        raise ValueError("Invalid cohort release counts")
    # Zero is a valid realization. Require that the alternative is exercised
    # somewhere in this ensemble, not in every individual stochastic case.
    if sum(counts)==0:raise ValueError("No releases across entire condition")

def execute(exe,out,regime,rate,seed,dt):
    hold,shrink=REGIMES[regime]
    folder=out/f"releasable_{regime}_rate_{rate}_seed_{seed}_dt_{dt}"
    command=[str(exe),str(folder),"--seed",str(seed),"--dt",str(dt),"--duration","30",
             "--hold",str(hold),"--shrink",str(shrink),"--attack-rate",str(rate),
             "--detach-rate",str(DETACH_RATE),"--refractory",str(REFRACTORY),"--no-frames"]
    if folder.exists():
        if not (folder/"run.txt").exists():raise ValueError(f"Incomplete existing case: {folder}")
    else:
        result=subprocess.run(command,capture_output=True,text=True)
        (out/(folder.name+".log")).write_text(result.stdout+result.stderr)
        if result.returncode:raise RuntimeError(f"Case failed: {folder}")
    rows,runtime=read_case(folder,30)
    meta=dict(line.split("=",1) for line in (folder/"run.txt").read_text().splitlines())
    for key,value in (("detach_rate_per_min",DETACH_RATE),("refractory_min",REFRACTORY),
                      ("attack_rate_per_min",rate),("hold_min",hold),("shrink_min",shrink),("debris_blocks",1)):
        if float(meta[key])!=value:raise ValueError("Incorrect contact-rule metadata")
    for row in rows:
        validate_budget(row)
        if row["detachments"]<0 or row["detachments"]!=int(row["detachments"]):
            raise ValueError("Invalid release counter")
        if regime=="immediate" and (row["dead_volume_um3"]!=0 or row["blocked_dead_min"]>1e-10):
            raise ValueError("Dead material in immediate arm")
    with (folder/"cart_telemetry.csv").open() as f:
        individuals=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    if len(individuals)!=24:raise ValueError("Incorrect cohort")
    for individual in individuals:validate_budget(individual,n_cart=1)
    for key in (*DIAGNOSTICS,"detachments"):
        if abs(sum(row[key] for row in individuals)-rows[-1][key])>1e-7:
            raise ValueError("Individual/population diagnostic mismatch")
    return ("releasable",regime,rate,seed,dt),(rows,runtime)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path);parser.add_argument("output",type=Path)
    parser.add_argument("--executable",type=Path,required=True)
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--resume",action="store_true",help="Revalidate and analyze a failed attempt without overwriting cases")
    args=parser.parse_args()
    if args.workers<1:parser.error("Need >=1 worker")
    exe=args.executable.resolve(strict=True);reference=args.reference.resolve(strict=True)
    old=json.loads((reference/"manifest.json").read_text())
    if old["status"]!="complete":raise ValueError("Reference incomplete")
    seeds=old["seeds"];out=args.output.resolve()
    previous=None
    if args.resume:
        previous=json.loads((out/"manifest.json").read_text())
        if previous["status"]!="failed" or previous["executable_sha256"]!=hashlib.sha256(exe.read_bytes()).hexdigest():
            raise ValueError("Resume requires failed attempt with unchanged executable")
        if previous["seeds"]!=seeds or previous["rates"]!=list(RATES) or previous["dt"]!=list(DTS):
            raise ValueError("Resume configuration mismatch")
        number=1
        while (out/f"manifest_failed_attempt_{number}.json").exists():number+=1
        (out/f"manifest_failed_attempt_{number}.json").write_bytes((out/"manifest.json").read_bytes())
    else:out.mkdir(exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    hashes={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest()
        for pattern in ("src/*.cpp","include/cartffront/*.hpp","python/*.py","tests/*.*","CMakeLists.txt") for f in root.glob(pattern)}
    manifest={"status":"running","reference":str(reference),"reference_sha256":hashlib.sha256((reference/"manifest.json").read_bytes()).hexdigest(),
        "source_sha256":hashes,"executable_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),
        "seeds":seeds,"rates":RATES,"dt":DTS,"workers":args.workers,
        "detach_rate_per_min":DETACH_RATE,"refractory_minutes":REFRACTORY,
        "primary":"Alive-cell benefit of attack rate 1->4 in immediate minus delayed; compare contact rules",
        "alternative":"Independent Poisson release; isotropic reorientation on release; .5-min movement-only refractory period",
        "splitting":"Kill commits at step end; release within step and movement during cooldown; arrivals recognized at movement-subinterval endpoints",
        "inference":"Paired pointwise exploratory bootstrap 95% intervals; fixed synthetic geometry"}
    if previous:
        manifest["resumed_after_error"]=previous.get("error")
        manifest["previous_manifest_sha256"]=hashlib.sha256((out/"manifest.json").read_bytes()).hexdigest()
        manifest["reuse_completed_cases"]=True
    mp=out/"manifest.json";mp.write_text(json.dumps(manifest,indent=2));cases={}
    try:
        for regime in REGIMES:
            for rate in RATES:
                for seed in seeds:
                    for dt in DTS:
                        rows,runtime=read_case(reference/f"{regime}_rate_{rate}_seed_{seed}_dt_{dt}",30)
                        for row in rows:row["detachments"]=0.0
                        cases["locked",regime,rate,seed,dt]=(rows,runtime)
        for regime in REGIMES:
            for rate in RATES:
                for dt in DTS:
                    key=(regime,rate,seeds[0],dt)
                    existing=out/f"{regime}_rate_{rate}_seed_{seeds[0]}_dt_{dt}"
                    if existing.exists():value=read_case(existing,30)
                    else:key,value=execute_normal(exe,out,regime,rate,seeds[0],dt)
                    original=cases[("locked",*key)][0]
                    check_identity(value[0],original,tuple(original[0]))
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(execute,exe,out,r,k,s,dt)
                     for r in REGIMES for k in RATES for s in seeds for dt in DTS]
            for n,f in enumerate(as_completed(futures),1):
                key,value=f.result();cases[key]=value
                if n%32==0:print(f"Verified {n}/{len(futures)} releasable-contact cases",flush=True)
        for regime in REGIMES:
            for rate in RATES:
                for dt in DTS:
                    validate_release_cohort([cases["releasable",regime,rate,s,dt][0][-1]["detachments"] for s in seeds])
        summaries=[];gains=[];interactions=[];numerical=[]
        diagnostics=("live_contact_min","blocked_dead_min","resident_min","depth_time_um_min","detachments")
        selected=(*METRICS,*diagnostics)
        for rule in ("locked","releasable"):
            for regime in REGIMES:
                for rate in RATES:
                    for dt in DTS:
                        row={"contact_rule":rule,"regime":regime,"rate":rate,"dt":dt,"n":len(seeds)}
                        for metric in selected:
                            values=[cases[rule,regime,rate,s,dt][0][-1][metric] for s in seeds]
                            row[metric+"_mean"]=statistics.fmean(values);row[metric+"_sd"]=statistics.stdev(values)
                        summaries.append(row)
                    if rule=="releasable":
                        for metric in selected:
                            diff=[cases[rule,regime,rate,s,DTS[0]][0][-1][metric]-cases[rule,regime,rate,s,DTS[1]][0][-1][metric] for s in seeds]
                            target=TOLERANCES[metric] if metric in TOLERANCES else TARGETS.get(metric,2.0)
                            row={"contrast":regime,"rate":rate,"metric":metric,**estimate(diff),"target":target}
                            row["inside_target"]=row["ci95_low"]>-target and row["ci95_high"]<target;numerical.append(row)
            for dt in DTS:
                for regime in REGIMES:
                    diff=[cases[rule,regime,1.,s,dt][0][-1]["alive"]-cases[rule,regime,4.,s,dt][0][-1]["alive"] for s in seeds]
                    gains.append({"contact_rule":rule,"regime":regime,"dt":dt,**estimate(diff)})
                get=lambda regime,rate:{s:cases[rule,regime,rate,s,dt][0][-1]["alive"] for s in seeds}
                samples=interaction_samples(get("immediate",1.),get("immediate",4.),get("delayed",1.),get("delayed",4.))
                interactions.append({"contact_rule":rule,"dt":dt,**estimate(samples)})
        samples_by_rule={}
        for rule in ("locked","releasable"):
            by_dt={}
            for dt in DTS:
                get=lambda regime,rate:{s:cases[rule,regime,rate,s,dt][0][-1]["alive"] for s in seeds}
                by_dt[dt]=interaction_samples(get("immediate",1.),get("immediate",4.),get("delayed",1.),get("delayed",4.))
            samples_by_rule[rule]=by_dt
        diff=[a-b for a,b in zip(samples_by_rule["releasable"][DTS[0]],samples_by_rule["releasable"][DTS[1]])]
        row={"contrast":"releasable interaction:coarse-fine","rate":"1->4","metric":"alive",**estimate(diff),"target":1.0}
        row["inside_target"]=row["ci95_low"]>-1 and row["ci95_high"]<1;numerical.append(row)
        shift=estimate([a-b for a,b in zip(samples_by_rule["releasable"][DTS[-1]],samples_by_rule["locked"][DTS[-1]])])
        write_csv(out/"summary.csv",summaries);write_csv(out/"gains.csv",gains)
        write_csv(out/"interactions.csv",interactions);write_csv(out/"numerical_controls.csv",numerical)
        (out/"interaction_shift.json").write_text(json.dumps(shift,indent=2))
        failed=[row for row in numerical if not row["inside_target"]]
        report=["# Robustness to contact release","",f"{len(futures)} new alternative-contact cases plus eight baseline regression controls; 32 paired seeds, two clearance arms, attack rates 1 and 4/min, dt .025/.0125 min.",
            "", "Alternative: detach hazard 1/min during live contact, isotropic reorientation on release, .5-min no-attack refractory period. These are illustrative modeling choices, not fitted biology.",
            "", "Finest dt=.0125, means at 30 min:","", "| contact | clearance | attack rate | alive | contact min | dead-block min | residence min | releases |","|---|---|---|---|---|---|---|---|"]
        for row in summaries:
            if row["dt"]==DTS[-1]:report.append(f"| {row['contact_rule']} | {row['regime']} | {row['rate']} | {row['alive_mean']:.4f} | {row['live_contact_min_mean']:.4f} | {row['blocked_dead_min_mean']:.4f} | {row['resident_min_mean']:.4f} | {row['detachments_mean']:.4f} |")
        report += ["", "Benefit of attack 1->4 (additional killed cells), finest step:"]
        for row in gains:
            if row["dt"]==DTS[-1]:report.append(str(row))
        report += ["", "Primary interaction = benefit immediate minus benefit delayed:"]
        report += [str(row) for row in interactions]
        report += ["", "Change in finest-step primary interaction, alternative minus original:",str(shift),"",f"Exploratory numerical checks outside targets: {len(failed)}."]
        report += [str(row) for row in failed]
        report += ["", "Intervals are paired, pointwise and exploratory. All time modes and per-CAR-T aggregates are checked; detachments confirm the alternative is actually exercised. The new rule bundles detachment, reorientation and a refractory interval: it is one coherent alternative, not a claim that detach rate alone caused the change. Architecture and biological parameters remain unvalidated for CLDN18.2."]
        (out/"report.md").write_text("\n".join(report)+"\n")
        manifest["status"]="complete";manifest["numerical_checks_outside_target"]=len(failed)
    except Exception as exc:
        manifest["status"]="failed";manifest["error"]=str(exc);raise
    finally:mp.write_text(json.dumps(manifest,indent=2))
    print((out/"report.md").read_text())
if __name__=="__main__":main()
