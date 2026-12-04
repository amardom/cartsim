"""Refine only the changed contact rule after initial numerical targets failed."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import statistics
from contact_robustness_study import execute, estimate, interaction_samples, RATES
from study_support import write_csv
from clearance_study import REGIMES
from convergence import METRICS, TOLERANCES, read_case
from telemetry_study import TARGETS

COARSE=.0125
FINE=.00625

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path);parser.add_argument("output",type=Path)
    parser.add_argument("--executable",type=Path,required=True)
    parser.add_argument("--workers",type=int,default=4)
    args=parser.parse_args()
    if args.workers<1:parser.error("Need >=1 worker")
    ref=args.reference.resolve(strict=True);old=json.loads((ref/"manifest.json").read_text())
    exe=args.executable.resolve(strict=True)
    if old["status"]!="complete" or old["executable_sha256"]!=hashlib.sha256(exe.read_bytes()).hexdigest():
        raise ValueError("Require complete reference and unchanged executable")
    seeds=old["seeds"];out=args.output.resolve();out.mkdir(exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    manifest={"status":"running","reference":str(ref),"reference_sha256":hashlib.sha256((ref/"manifest.json").read_bytes()).hexdigest(),
        "executable_sha256":old["executable_sha256"],"source_sha256":{str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest()
            for pattern in ("src/*.cpp","include/cartffront/*.hpp","python/*.py","tests/*.*","CMakeLists.txt") for f in root.glob(pattern)},
        "seeds":seeds,"dt_coarse":COARSE,"dt_fine":FINE,"workers":args.workers,
        "reason":"Six initial numerical controls failed, including primary interaction",
        "primary":"Alive-cell benefit 1->4 in immediate minus delayed under contact release"}
    mp=out/"manifest.json";mp.write_text(json.dumps(manifest,indent=2));cases={}
    try:
        for regime in REGIMES:
            for rate in RATES:
                for seed in seeds:
                    cases["releasable",regime,rate,seed,COARSE]=read_case(ref/f"releasable_{regime}_rate_{rate}_seed_{seed}_dt_{COARSE}",30)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(execute,exe,out,r,k,s,FINE) for r in REGIMES for k in RATES for s in seeds]
            for n,f in enumerate(as_completed(futures),1):
                key,value=f.result();cases[key]=value
                if n%32==0:print(f"Refined {n}/{len(futures)} contact cases",flush=True)
        selected=(*METRICS,"live_contact_min","blocked_dead_min","resident_min","depth_time_um_min","detachments")
        summaries=[];controls=[];gains=[];interactions=[];by_dt={}
        for regime in REGIMES:
            for rate in RATES:
                for dt in (COARSE,FINE):
                    row={"contact_rule":"releasable","regime":regime,"rate":rate,"dt":dt,"n":len(seeds)}
                    for m in selected:
                        v=[cases["releasable",regime,rate,s,dt][0][-1][m] for s in seeds]
                        row[m+"_mean"]=statistics.fmean(v);row[m+"_sd"]=statistics.stdev(v)
                    summaries.append(row)
                for m in selected:
                    diff=[cases["releasable",regime,rate,s,COARSE][0][-1][m]-cases["releasable",regime,rate,s,FINE][0][-1][m] for s in seeds]
                    target=TOLERANCES[m] if m in TOLERANCES else TARGETS.get(m,2.)
                    row={"contrast":regime,"rate":rate,"metric":m,**estimate(diff),"target":target}
                    row["inside_target"]=row["ci95_low"]>-target and row["ci95_high"]<target;controls.append(row)
        for dt in (COARSE,FINE):
            for regime in REGIMES:
                diff=[cases["releasable",regime,1.,s,dt][0][-1]["alive"]-cases["releasable",regime,4.,s,dt][0][-1]["alive"] for s in seeds]
                gains.append({"contact_rule":"releasable","regime":regime,"dt":dt,**estimate(diff)})
            get=lambda regime,rate:{s:cases["releasable",regime,rate,s,dt][0][-1]["alive"] for s in seeds}
            by_dt[dt]=interaction_samples(get("immediate",1.),get("immediate",4.),get("delayed",1.),get("delayed",4.))
            interactions.append({"contact_rule":"releasable","dt":dt,**estimate(by_dt[dt])})
        diff=[a-b for a,b in zip(by_dt[COARSE],by_dt[FINE])]
        primary={"contrast":"interaction:coarse-fine","rate":"1->4","metric":"alive",**estimate(diff),"target":1.0}
        primary["inside_target"]=primary["ci95_low"]>-1 and primary["ci95_high"]<1;controls.append(primary)
        write_csv(out/"summary.csv",summaries);write_csv(out/"gains.csv",gains)
        write_csv(out/"interactions.csv",interactions);write_csv(out/"numerical_controls.csv",controls)
        failures=[row for row in controls if not row["inside_target"]]
        report=["# Contact-rule refinement","",f"{len(futures)} additional runs; 32 paired seeds; unchanged binary; dt=.0125 vs .00625 min.",
            "", "Finest-step additional killed cells from attack 1->4:"]
        report += [str(row) for row in gains if row["dt"]==FINE]
        report += ["", "Finest-step primary interaction:",str(interactions[-1]),"", "Primary numerical control:",str(primary),
                   "",f"Numerical checks outside exploratory targets: {len(failures)}."]
        report += [str(row) for row in failures]
        report += ["", "The original contact rule was previously checked at .025/.0125; this refinement covers the alternative, not a common .00625 sweep of both rules. Do not present an exact finest-step cross-rule effect from unequal grids. Primary sign/interval robustness can be assessed within each rule at its verified resolution.",
            "", "Fixed synthetic architecture, independent detachment 1/min, isotropic release reorientation, .5-min refractory interval; all illustrative. No biological or CLDN18.2 validation."]
        (out/"report.md").write_text("\n".join(report)+"\n")
        manifest["status"]="complete";manifest["primary_numerical_target_met"]=primary["inside_target"]
        manifest["numerical_checks_outside_target"]=len(failures)
    except Exception as exc:
        manifest["status"]="failed";manifest["error"]=str(exc);raise
    finally:mp.write_text(json.dumps(manifest,indent=2))
    print((out/"report.md").read_text())
if __name__=="__main__":main()
