"""Resumable fixed-design spatial campaigns (Linux/WSL, single coordinator)."""
from study_support import atomic_json, coordinator_lock, digest
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import itertools
import json
import math
from pathlib import Path
import signal
import statistics
import time
from spatial_recognition_study import MAPS, RATES, DTS, REGIMES, execute, inspect_case, analyze
from study_support import write_csv
from study_support import bootstrap_mean_ci

FILES=('counts.csv','cart_telemetry.csv','initial_tumor.vtp','recognition_map.csv','final_tumor.csv','run.txt')

def case_name(case):
    layout,regime,rate,seed,dt=case
    return f'{layout}_{regime}_rate_{rate}_seed_{seed}_dt_{dt}'

def load_checkpoint(out,case):
    path=out/'checkpoints'/(case_name(case)+'.json')
    if not path.exists():return None
    checkpoint=json.loads(path.read_text())
    if checkpoint['case']!=list(case):raise ValueError('Checkpoint case mismatch')
    folder=(out/checkpoint['folder']).resolve()
    if not folder.is_relative_to((out/'attempts').resolve()):raise ValueError('Checkpoint path escaped attempts')
    if set(checkpoint['sha256'])!=set(FILES):raise ValueError('Incomplete output hash list')
    if any(digest(folder/name)!=checkpoint['sha256'][name] for name in FILES):
        raise ValueError(f'Changed or corrupt checkpoint outputs: {case_name(case)}')
    validated=inspect_case(folder,*case)
    if validated!=checkpoint['result']:raise ValueError('Checkpoint result disagrees with outputs')
    return validated

def run_attempt(exe,out,case):
    parent=out/'attempts'/case_name(case)
    parent.mkdir(parents=True,exist_ok=True)
    # Never overwrite an interrupted or failed attempt.
    attempt=parent/f'attempt_{len(list(parent.iterdir()))+1:06d}'
    attempt.mkdir(exist_ok=False)
    result=execute(exe,attempt,*case)
    folder=attempt/case_name(case)
    atomic_json(out/'checkpoints'/(case_name(case)+'.json'),dict(case=list(case),
        folder=str(folder.relative_to(out)),result=result,
        sha256={name:digest(folder/name) for name in FILES}))
    return result

def complete_report(out,rows,seeds):
    rows.sort(key=lambda r:(r['layout'],r['regime'],r['rate'],r['seed'],r['dt']))
    interactions,numerical,controls=analyze(rows,seeds)
    write_csv(out/'cases.csv',rows);write_csv(out/'interactions.csv',interactions)
    write_csv(out/'numerical_pairs.csv',numerical);write_csv(out/'numerical_screen.csv',controls)
    summaries=[]
    for layout in MAPS:
        values=[r['interaction_killed_cells'] for r in interactions if r['layout']==layout]
        lo,hi=bootstrap_mean_ci(values)
        summaries.append(dict(layout=layout,n=len(values),mean=statistics.fmean(values),ci95_low=lo,ci95_high=hi))
    write_csv(out/'interaction_summary.csv',summaries)
    arm_controls=[]
    keyed={(r['layout'],r['regime'],r['rate'],r['seed'],r['dt']):r for r in rows}
    for layout,regime,rate in itertools.product(MAPS,REGIMES,RATES):
        diff=[keyed[layout,regime,rate,s,DTS[0]]['positive_killed']-
              keyed[layout,regime,rate,s,DTS[1]]['positive_killed'] for s in seeds]
        lo,hi=bootstrap_mean_ci(diff)
        arm_controls.append(dict(layout=layout,regime=regime,rate=rate,mean=statistics.fmean(diff),
            ci95_low=lo,ci95_high=hi,inside_one_cell=(-1<lo and hi<1)))
    write_csv(out/'arm_numerical_controls.csv',arm_controls)
    report=['# Resumable spatial campaign','',f'{len(rows)} verified cases; {len(seeds)} paired replicate blocks.',
        '', 'Primary interaction: faster-killing benefit (rate 1 to 4) under immediate clearance minus that under delayed clearance; units: killed positive cells.',
        '', '| Map | Mean | Exploratory paired bootstrap 95% interval |','|---|---:|---:|']
    for row in summaries:report.append(f"| {row['layout']} | {row['mean']:.3f} | [{row['ci95_low']:.3f}, {row['ci95_high']:.3f}] |")
    failures=sum(not r['inside_one_cell'] for r in arm_controls)
    report+=['',f'Per-arm numerical intervals outside the declared +/-1-cell target: {failures}/{len(arm_controls)}.',
        'See numerical_screen.csv for the primary interaction refinement screen.',
        '', 'Intervals resample paired replicate blocks, not cells or timesteps. They are pointwise, exploratory, and unreliable as population precision estimates with very few blocks. No equivalence or convergence certification.',
        '', 'Synthetic mechanism study, not a reproduction or validation of GSU fluorescence data. Central positive-target denominators vary by map and may be zero. Live blocking includes positive and negative targets.']
    (out/'report.md').write_text('\n'.join(report)+'\n')
    return dict(arm_numerical_checks_outside_target=failures,
                interaction_screen_pass=all(r['planning_screen_pass'] for r in controls))

def run_campaign(out,exe,seeds,workers=4,max_cases=None,wall_seconds=None,resume=False):
    if workers<1 or len(seeds)<2 or len(set(seeds))!=len(seeds):raise ValueError('Invalid workers or seeds')
    if max_cases is not None and max_cases<0:raise ValueError('Invalid case budget')
    if wall_seconds is not None and (not math.isfinite(wall_seconds) or wall_seconds<0):
        raise ValueError('Invalid wall budget')
    out=out.resolve();exe=exe.resolve(strict=True)
    if resume:
        if not (out/'manifest.json').is_file():raise ValueError('No campaign to resume')
    else:out.mkdir(parents=True,exist_ok=False)
    with coordinator_lock(out):
        root=Path(__file__).resolve().parents[1]
        identity=dict(version=1,seeds=seeds,design=dict(maps=MAPS,rates=RATES,dts=DTS,
            regimes=REGIMES,duration_min=30,negative_count=117),executable_sha256=digest(exe),
            source_sha256={str(p.relative_to(root)):digest(p) for pattern in
                ('python/*.py','src/*.cpp','include/cartffront/*.hpp','CMakeLists.txt') for p in root.glob(pattern)})
        # JSON-normalize tuples to support exact identity checks on resume.
        identity=json.loads(json.dumps(identity))
        mp=out/'manifest.json'
        manifest=json.loads(mp.read_text()) if resume else dict(identity=identity,sessions=[])
        if manifest['identity']!=identity:raise ValueError('Executable, source or design changed; use a new campaign')
        (out/'attempts').mkdir(exist_ok=True);(out/'checkpoints').mkdir(exist_ok=True)
        cases=list(itertools.product(MAPS,REGIMES,RATES,seeds,DTS));rows=[];pending=[]
        try:
            for case in cases:
                result=load_checkpoint(out,case)
                if result is None:pending.append(case)
                else:rows.append(result)
        except Exception as exc:
            manifest.update(status='verification_failed',error=str(exc))
            atomic_json(mp,manifest)
            raise
        stop=[False];previous={}
        for sig in (signal.SIGINT,signal.SIGTERM):
            previous[sig]=signal.signal(sig,lambda *_:stop.__setitem__(0,True))
        started=time.monotonic();deadline=started+wall_seconds if wall_seconds is not None else float('inf')
        session=dict(workers=workers,max_new_cases=max_cases,wall_seconds=wall_seconds,
                     reused_cases=len(rows),started_cases=0)
        manifest['sessions'].append(session);manifest.update(status='running',verified_cases=len(rows),total_cases=len(cases))
        manifest.pop('error',None)
        atomic_json(mp,manifest)
        error=None
        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                active={};position=0
                while position<len(pending) or active:
                    while (position<len(pending) and len(active)<workers and not stop[0]
                           and time.monotonic()<deadline and
                           (max_cases is None or session['started_cases']<max_cases)):
                        case=pending[position];position+=1
                        active[pool.submit(run_attempt,exe,out,case)]=case
                        session['started_cases']+=1
                    if not active:break
                    done,_=wait(active,timeout=.2,return_when=FIRST_COMPLETED)
                    for future in done:
                        active.pop(future)
                        try:rows.append(future.result())
                        except Exception as exc:error=exc;stop[0]=True
                    manifest['verified_cases']=len(rows);atomic_json(mp,manifest)
            if error:raise error
            if len(rows)==len(cases):
                manifest.update(complete_report(out,rows,seeds));manifest['status']='complete'
                (out/'progress.md').write_text(f'# Campaign complete\n\nAll {len(rows)} cases verified. See report.md.\n')
            else:
                manifest['status']='paused'
                (out/'progress.md').write_text(f"# Campaign paused\n\n{len(rows)}/{len(cases)} verified cases. No incomplete-design scientific report generated. Resume with the same source, executable and seed count.\n")
        except BaseException as exc:
            manifest.update(status='failed',error=str(exc));raise
        finally:
            session['wall_elapsed_seconds']=time.monotonic()-started
            session['signal_stop_requested']=stop[0]
            manifest['verified_cases']=len(rows);atomic_json(mp,manifest)
            for sig,handler in previous.items():signal.signal(sig,handler)
        return manifest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--executable',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=4);parser.add_argument('--seeds',type=int,default=4)
    parser.add_argument('--max-cases',type=int);parser.add_argument('--wall-seconds',type=float)
    parser.add_argument('--resume',action='store_true');args=parser.parse_args()
    if args.seeds<2:parser.error('Need at least two paired seed blocks')
    manifest=run_campaign(args.output,args.executable,list(range(1000,1000+args.seeds)),
        args.workers,args.max_cases,args.wall_seconds,args.resume)
    print(json.dumps({k:manifest[k] for k in ('status','verified_cases','total_cases')},indent=2))

if __name__=='__main__':main()
