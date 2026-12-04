"""Paired architecture-family robustness study with fixed global cell volume."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import xml.etree.ElementTree as ET
from contact_robustness_study import RATES,interaction_samples,estimate,validate_release_cohort
from study_support import write_csv
from clearance_study import REGIMES
from convergence import METRICS,TOLERANCES,read_case
from telemetry_study import DIAGNOSTICS,TARGETS,validate_budget
from debris_ablation_study import check_identity
DTS=(.0125,.00625)

def inspect_geometry(path):
    piece=ET.parse(path).find("./PolyData/Piece")
    xyz=list(map(float,piece.find("./Points/DataArray").text.split()))
    points=list(zip(xyz[::3],xyz[1::3],xyz[2::3]))
    if len(points)!=389:raise ValueError("Cell count mismatch")
    radius=list(map(float,piece.find('./PointData/DataArray[@Name="radius_um"]').text.split()))
    if len(radius)!=389 or any(r!=5 for r in radius):raise ValueError("Cell radius mismatch")
    if any(math.dist(q,(0,0,0))+5>50+1e-10 for q in points):raise ValueError("Cell outside envelope")
    nearest=[float("inf")]*389
    for i in range(389):
        for j in range(i):
            d=math.dist(points[i],points[j])
            if d<10-1e-10:raise ValueError("Initial overlap")
            nearest[i]=min(nearest[i],d);nearest[j]=min(nearest[j],d)
    centroid=[statistics.fmean(q[k] for q in points) for k in range(3)]
    return {"geometry_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"min_separation_um":min(nearest),
            "nearest_mean_um":statistics.fmean(nearest),"nearest_sd_um":statistics.stdev(nearest),
            "centroid_offset_um":math.dist(centroid,(0,0,0)),"volume_fraction":389*(5/50)**3}

def run(exe,out,regime,rate,seed,dt):
    folder=out/f"irregular_{regime}_rate_{rate}_seed_{seed}_dt_{dt}"
    hold,shrink=REGIMES[regime];geometry_seed=100000+seed
    command=[str(exe),str(folder),"--geometry","irregular","--geometry-seed",str(geometry_seed),
        "--seed",str(seed),"--dt",str(dt),"--duration","30","--hold",str(hold),"--shrink",str(shrink),
        "--attack-rate",str(rate),"--detach-rate","1","--refractory",".5","--no-frames"]
    result=subprocess.run(command,capture_output=True,text=True)
    (out/(folder.name+".log")).write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(f"Case failed: {folder}")
    rows,runtime=read_case(folder,30)
    meta=dict(line.split("=",1) for line in (folder/"run.txt").read_text().splitlines())
    if meta["geometry"]!="irregular" or int(meta["geometry_seed"])!=geometry_seed:
        raise ValueError("Architecture metadata mismatch")
    for key,value in (("attack_rate_per_min",rate),("hold_min",hold),("shrink_min",shrink),
                      ("detach_rate_per_min",1),("refractory_min",.5),("dt_min",dt),("seed",seed)):
        if float(meta[key])!=value:raise ValueError("Incorrect case metadata")
    for row in rows:
        validate_budget(row)
        if regime=="immediate" and (row["dead_volume_um3"]!=0 or row["blocked_dead_min"]>1e-10):raise ValueError("Immediate arm retained dead obstruction")
    geometry=inspect_geometry(folder/"initial_tumor.vtp")
    return ("irregular",regime,rate,seed,dt),(rows,runtime),geometry

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path);parser.add_argument("output",type=Path)
    parser.add_argument("--executable",type=Path,required=True);parser.add_argument("--workers",type=int,default=4)
    args=parser.parse_args()
    if args.workers<1:parser.error("Need >=1 worker")
    ref=args.reference.resolve(strict=True);old=json.loads((ref/"manifest.json").read_text())
    if old["status"]!="complete":raise ValueError("Reference incomplete")
    coarse_ref=Path(old["reference"]);exe=args.executable.resolve(strict=True)
    seeds=old["seeds"];out=args.output.resolve();out.mkdir(exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    hashes={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest()
        for pattern in ("src/*.cpp","include/cartffront/*.hpp","python/*.py","tests/*.*","CMakeLists.txt") for f in root.glob(pattern)}
    manifest={"status":"running","reference":str(ref),"reference_sha256":hashlib.sha256((ref/"manifest.json").read_bytes()).hexdigest(),
        "source_sha256":hashes,"executable_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),"seeds":seeds,"dt":DTS,"rates":RATES,
        "geometry_seed_rule":"100000 + motility_seed; geometry stream independent of dynamic streams",
        "geometry":"FCC thinning + 200 hard-sphere MC sweeps; no equilibrium or biological fidelity claim",
        "matched":"389 cells, radius 5 um, envelope 50 um, volume fraction .389; identical irregular geometry within each seed across conditions",
        "primary":"Whether alive-cell benefit 1->4 immediate minus delayed persists in irregular architecture",
        "numerical_targets":"Same exploratory mean-difference targets as prior pilots; interaction <1 cell",
        "contact":"detach 1/min, refractory .5 min; original contact model not varied in this pilot"}
    mp=out/"manifest.json";mp.write_text(json.dumps(manifest,indent=2));cases={};geometry_rows=[]
    try:
        for r in REGIMES:
            for k in RATES:
                for s in seeds:
                    for dt in DTS:
                        folder=(ref if dt==DTS[-1] else coarse_ref)/f"releasable_{r}_rate_{k}_seed_{s}_dt_{dt}"
                        cases["cubic",r,k,s,dt]=read_case(folder,30)
        # Recheck eight unchanged cubic cases with the new executable.
        for r in REGIMES:
            for k in RATES:
                for dt in DTS:
                    folder=out/f"cubic_regression_{r}_rate_{k}_dt_{dt}";hold,shrink=REGIMES[r]
                    command=[str(exe),str(folder),"--seed",str(seeds[0]),"--dt",str(dt),"--duration","30", "--hold",str(hold),"--shrink",str(shrink),"--attack-rate",str(k),"--detach-rate","1","--refractory",".5","--no-frames"]
                    subprocess.run(command,check=True,stdout=subprocess.DEVNULL)
                    rows,_=read_case(folder,30);original=cases["cubic",r,k,seeds[0],dt][0]
                    check_identity(rows,original,tuple(original[0]))
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(run,exe,out,r,k,s,dt) for r in REGIMES for k in RATES for s in seeds for dt in DTS]
            for n,f in enumerate(as_completed(futures),1):
                key,value,geometry=f.result();cases[key]=value
                geometry_rows.append({"regime":key[1],"rate":key[2],"seed":key[3],"dt":key[4],**geometry})
                if n%32==0:print(f"Verified {n}/{len(futures)} irregular-architecture cases",flush=True)
        for s in seeds:
            if len({r["geometry_sha256"] for r in geometry_rows if r["seed"]==s})!=1:raise ValueError("Geometry changed across paired conditions")
        if len({r["geometry_sha256"] for r in geometry_rows})!=len(seeds):raise ValueError("Architecture realizations not distinct")
        for r in REGIMES:
            for k in RATES:
                for dt in DTS:validate_release_cohort([cases["irregular",r,k,s,dt][0][-1]["detachments"] for s in seeds])
        selected=(*METRICS,"live_contact_min","blocked_dead_min","resident_min","depth_time_um_min","detachments")
        summaries=[];numerical=[];gains=[];interactions=[];interaction_values={}
        for arch in ("cubic","irregular"):
            for r in REGIMES:
                for k in RATES:
                    for dt in DTS:
                        row={"architecture":arch,"regime":r,"rate":k,"dt":dt,"n":len(seeds)}
                        for m in selected:
                            x=[cases[arch,r,k,s,dt][0][-1][m] for s in seeds]
                            row[m+"_mean"]=statistics.fmean(x);row[m+"_sd"]=statistics.stdev(x)
                        summaries.append(row)
                    if arch=="irregular":
                        for m in selected:
                            diff=[cases[arch,r,k,s,DTS[0]][0][-1][m]-cases[arch,r,k,s,DTS[1]][0][-1][m] for s in seeds]
                            target=TOLERANCES[m] if m in TOLERANCES else TARGETS.get(m,2.)
                            row={"contrast":r,"rate":k,"metric":m,**estimate(diff),"target":target}
                            row["inside_target"]=row["ci95_low"]>-target and row["ci95_high"]<target;numerical.append(row)
            for dt in DTS:
                for r in REGIMES:
                    diff=[cases[arch,r,1.,s,dt][0][-1]["alive"]-cases[arch,r,4.,s,dt][0][-1]["alive"] for s in seeds]
                    gains.append({"architecture":arch,"regime":r,"dt":dt,**estimate(diff)})
                get=lambda regime,rate:{s:cases[arch,regime,rate,s,dt][0][-1]["alive"] for s in seeds}
                samples=interaction_samples(get("immediate",1.),get("immediate",4.),get("delayed",1.),get("delayed",4.))
                interaction_values[arch,dt]=samples
                interactions.append({"architecture":arch,"dt":dt,**estimate(samples)})
        diff=[a-b for a,b in zip(interaction_values["irregular",DTS[0]],interaction_values["irregular",DTS[1]])]
        row={"contrast":"irregular interaction:coarse-fine","rate":"1->4","metric":"alive",**estimate(diff),"target":1.}
        row["inside_target"]=row["ci95_low"]>-1 and row["ci95_high"]<1;numerical.append(row)
        shift=estimate([a-b for a,b in zip(interaction_values["irregular",DTS[-1]],interaction_values["cubic",DTS[-1]])])
        write_csv(out/"summary.csv",summaries);write_csv(out/"geometry_checks.csv",geometry_rows)
        write_csv(out/"gains.csv",gains);write_csv(out/"interactions.csv",interactions);write_csv(out/"numerical_controls.csv",numerical)
        (out/"architecture_interaction_shift.json").write_text(json.dumps(shift,indent=2))
        failed=[r for r in numerical if not r["inside_target"]]
        report=["# Architecture-family robustness","",f"{len(futures)} new cases plus eight cubic regressions; 32 paired dynamic seeds, 32 independent irregular geometries; dt .0125/.00625; 30 min.",
            "", "Same count/radius/envelope/global volume fraction; packing family changes spatial organization. Irregular initialization uses FCC thinning and 200 hard-sphere MC sweeps, not a tissue reconstruction or certified equilibrium ensemble.",
            "", "Finest-step benefits of attack 1->4:"]
        report += [str(r) for r in gains if r["dt"]==DTS[-1]]
        report += ["", "Primary interactions:"]+[str(r) for r in interactions]
        report += ["", "Finest-step change in interaction, irregular minus cubic:",str(shift),"",f"Exploratory numerical checks outside targets: {len(failed)}."]
        report += [str(r) for r in failed]
        report += ["", "Intervals are paired, pointwise and exploratory. Geometry seeds and dynamic seeds are independently namespaced but paired at the replicate level. Geometry matching is global; radial profiles, centroid offsets and pore structure are allowed to differ. No claim that irregular packing is biologically superior or that the result covers all architectures. No CLDN18.2 calibration."]
        (out/"report.md").write_text("\n".join(report)+"\n")
        manifest["status"]="complete";manifest["numerical_checks_outside_target"]=len(failed)
    except Exception as exc:
        manifest["status"]="failed";manifest["error"]=str(exc);raise
    finally:mp.write_text(json.dumps(manifest,indent=2))
    print((out/"report.md").read_text())
if __name__=="__main__":main()
