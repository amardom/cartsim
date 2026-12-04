"""Central spatial question: finite killing-rate benefit across prescribed clearance laws."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
import csv,hashlib,itertools,json,math,statistics,subprocess,time
from pathlib import Path
from study_support import atomic_json, coordinator_lock, digest
from study_support import write_csv
from study_support import bootstrap_mean_ci
from convergence import read_case
from spatial_recognition_study import cohort_endpoints,read_csv
from telemetry_study import validate_budget

SCALES=(0.,.25,.5,1.,2.)
RATES=(1.,4.)
DTS=(.0125,.00625)
ESSENTIAL=('counts.csv','cart_telemetry.csv','initial_tumor.vtp','recognition_map.csv','final_tumor.csv','run.txt')

def estimate(values):
    low,high=bootstrap_mean_ci(values)
    return dict(mean=statistics.fmean(values),ci95_low=low,ci95_high=high)

def inspect(folder,scale,rate,seed,dt):
    rows,runtime=read_case(folder,30)
    for row in rows:validate_budget(row)
    meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
    if meta['geometry']!='irregular' or meta['recognition_map']!='uniform' or meta['calibrated']!='false':
        raise ValueError('Incorrect model configuration')
    for key,expected in [('geometry_seed',100000+seed),('seed',seed),('dt_min',dt),('duration_min',30),
                         ('attack_rate_per_min',rate),('hold_min',2*scale),('shrink_min',4*scale),
                         ('detach_rate_per_min',1),('refractory_min',.5),('recognition',1),('negative_count',0),('debris_blocks',1)]:
        if float(meta[key])!=expected:raise ValueError('Incorrect case metadata: '+key)
    endpoints=cohort_endpoints(read_csv(folder/'recognition_map.csv'),read_csv(folder/'final_tumor.csv'))
    if endpoints['positive_initial']!=389 or endpoints['negative_initial']!=0:
        raise ValueError('Wrong recognition cohort')
    if endpoints['positive_killed']!=389-rows[-1]['alive']:raise ValueError('Endpoint/count mismatch')
    if scale==0 and any(r['dead_volume_um3']!=0 or r['blocked_dead_min']>1e-10 for r in rows):
        raise ValueError('Immediate removal retained debris blocking')
    return dict(scale=scale,full_removal_min=6*scale,rate=rate,seed=seed,dt=dt,runtime_seconds=runtime,
        geometry_sha256=digest(folder/'initial_tumor.vtp'),assignment_sha256=digest(folder/'recognition_map.csv'),
        blocked_dead_min=rows[-1]['blocked_dead_min'],blocked_live_min=rows[-1]['blocked_live_min'],**endpoints)

def execute(exe,out,case):
    scale,rate,seed,dt=case
    parent=out/'cases'/f'scale_{scale}_rate_{rate}_seed_{seed}_dt_{dt}'
    parent.mkdir(parents=True,exist_ok=True);checkpoint=parent/'complete.json'
    if checkpoint.exists():
        record=json.loads(checkpoint.read_text());folder=(parent/record['attempt']).resolve()
        if not folder.is_relative_to(parent.resolve()):raise ValueError('Invalid checkpoint path')
        if set(record['sha256'])!=set(ESSENTIAL) or any(digest(folder/f)!=record['sha256'][f] for f in ESSENTIAL):
            raise ValueError('Changed or corrupted case outputs')
        result=inspect(folder,*case)
        if result!=record['result']:raise ValueError('Checkpoint scientific result changed')
        return result
    attempts=sorted(parent.glob('attempt_*'))
    folder=parent/f'attempt_{len(attempts)+1:06d}'
    command=[str(exe),str(folder),'--geometry','irregular','--geometry-seed',str(100000+seed),
        '--seed',str(seed),'--dt',str(dt),'--duration','30','--attack-rate',str(rate),
        '--hold',str(2*scale),'--shrink',str(4*scale),'--detach-rate','1','--refractory','.5',
        '--recognition','1','--no-frames']
    process=subprocess.run(command,capture_output=True,text=True)
    (parent/(folder.name+'.log')).write_text(process.stdout+process.stderr)
    if process.returncode:raise RuntimeError('Case failed: '+str(folder))
    result=inspect(folder,*case)
    atomic_json(checkpoint,dict(attempt=folder.name,result=result,sha256={f:digest(folder/f) for f in ESSENTIAL}))
    return result

def analyze(rows,seeds,dts=None):
    dts=DTS if dts is None else tuple(dts)
    if len(dts)!=2 or not all(math.isfinite(dt) for dt in dts) or not dts[0]>dts[1]>0:
        raise ValueError('Need ordered finite coarse/fine timesteps')
    expected=set(itertools.product(SCALES,RATES,seeds,dts))
    keyed={(r['scale'],r['rate'],r['seed'],r['dt']):r for r in rows}
    if len(keyed)!=len(rows) or set(keyed)!=expected:raise ValueError('Incomplete or duplicate design')
    for seed in seeds:
        selected=[r for r in rows if r['seed']==seed]
        if len({r['geometry_sha256'] for r in selected})!=1 or len({r['assignment_sha256'] for r in selected})!=1:
            raise ValueError('Unpaired initial geometry or recognition')
    get=lambda scale,rate,seed,dt:keyed[scale,rate,seed,dt]['positive_killed']
    gain=lambda scale,seed,dt:get(scale,4.,seed,dt)-get(scale,1.,seed,dt)
    contrasts=[];numeric=[];pairs=[]
    for scale in SCALES:
        for dt in dts:
            gains=[gain(scale,s,dt) for s in seeds]
            lost=[gain(0.,s,dt)-gain(scale,s,dt) for s in seeds]
            baseline=statistics.fmean(gain(0.,s,dt) for s in seeds)
            contrasts.append(dict(scale=scale,full_removal_min=6*scale,dt=dt,
                gain_mean=statistics.fmean(gains),**{'gain_'+k:v for k,v in estimate(gains).items() if k!='mean'},
                attenuation_mean=statistics.fmean(lost),**{'attenuation_'+k:v for k,v in estimate(lost).items() if k!='mean'},
                fraction_baseline_gain_lost=(statistics.fmean(lost)/baseline if baseline>0 else None)))
            for seed,g,l in zip(seeds,gains,lost):pairs.append(dict(scale=scale,seed=seed,dt=dt,gain=g,attenuation=l))
        for label,values in [('gain',[gain(scale,s,dts[0])-gain(scale,s,dts[1]) for s in seeds]),
            ('attenuation',[(gain(0.,s,dts[0])-gain(scale,s,dts[0]))-(gain(0.,s,dts[1])-gain(scale,s,dts[1])) for s in seeds])]:
            row=dict(scale=scale,contrast=label,rate='',**estimate(values),target_cells=1.)
            row['inside_target']=-1<row['ci95_low'] and row['ci95_high']<1;numeric.append(row)
        for rate in RATES:
            diff=[get(scale,rate,s,dts[0])-get(scale,rate,s,dts[1]) for s in seeds]
            row=dict(scale=scale,contrast='killed_in_arm',rate=rate,**estimate(diff),target_cells=1.)
            row['inside_target']=-1<row['ci95_low'] and row['ci95_high']<1;numeric.append(row)
    return contrasts,numeric,pairs

def plot(contrasts,numeric,path,dts=None):
    dts=DTS if dts is None else tuple(dts)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(12,4.7))
    for dt,color,style in [(dts[0],'#999999','--'),(dts[1],'#1261a0','-')]:
        selected=[r for r in contrasts if r['dt']==dt]
        x=[r['full_removal_min'] for r in selected]
        for axis,metric,title in [(axes[0],'gain','Benefit of contact killing rate 1 to 4 /min'),
                                 (axes[1],'attenuation','Benefit lost relative to immediate removal')]:
            y=[r[metric+'_mean'] for r in selected]
            axis.errorbar(x,y,yerr=[[r[metric+'_mean']-r[metric+'_ci95_low'] for r in selected],
                [r[metric+'_ci95_high']-r[metric+'_mean'] for r in selected]],color=color,linestyle=style,
                marker='o',capsize=3,label=f'dt={dt} min')
            axis.set(title=title,xlabel='Prescribed time until full cell removal (min)',ylabel='Tumor cells at 30 min')
            axis.axhline(0,color='black',linewidth=.8);axis.grid(alpha=.2)
            axis.legend(fontsize=8)
    failed={r['scale'] for r in numeric if not r['inside_target']}
    for axis,metric in [(axes[0],'gain'),(axes[1],'attenuation')]:
        values=[r for r in contrasts if r['dt']==dts[-1] and r['scale'] in failed]
        if values:axis.scatter([r['full_removal_min'] for r in values],[r[metric+'_mean'] for r in values],s=150,facecolors='none',edgecolors='red',label='Numerical target missed')
    for axis in axes:axis.legend(fontsize=8)
    fig.suptitle('Central question: does retained dead-cell volume limit faster killing?')
    fig.text(.5,.025,'Synthetic irregular geometry; all targets recognizable; fixed 30-min horizon. Paired pointwise bootstrap intervals. Full removal time is not measured channel-opening time.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.075,1,.94));fig.savefig(path,dpi=180);plt.close(fig)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--executable',type=Path,required=True)
    parser.add_argument('--seeds',type=int,default=16);parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--resume',action='store_true');args=parser.parse_args()
    if args.seeds<2 or args.workers<1:parser.error('Need >=2 paired blocks and >=1 worker')
    exe=args.executable.resolve(strict=True);out=args.output.resolve()
    if not args.resume:out.mkdir(parents=True,exist_ok=False)
    elif not (out/'manifest.json').exists():raise ValueError('No existing campaign')
    seeds=list(range(1000,1000+args.seeds));root=Path(__file__).resolve().parents[1]
    identity=json.loads(json.dumps(dict(seeds=seeds,scales=SCALES,rates=RATES,dts=DTS,
        engine_sha256=digest(exe),source_sha256={str(p.relative_to(root)):digest(p) for pattern in
            ('python/*.py','src/*.cpp','include/cartffront/*.hpp','CMakeLists.txt') for p in root.glob(pattern)})))
    with coordinator_lock(out):
        mp=out/'manifest.json'
        if args.resume and json.loads(mp.read_text())['identity']!=identity:raise ValueError('Campaign source or design changed')
        manifest=dict(identity=identity,status='running',workers=args.workers,calibrated=False,
            primary='Paired benefit K(rate4)-K(rate1) across prescribed clearance laws at 30min',
            attenuation='Gain immediate minus gain delayed; finite contrast, not an asymptotic plateau',
            clearance='hold=2*scale min, linear volume shrink=4*scale min; no actual pore-opening time asserted',
            controls='All targets q=1, 389 cells, independent irregular geometry per seed; release 1/min, cooldown .5min',
            uncertainty='4000 paired block bootstrap resamples, pointwise exploratory 95% intervals',
            numerical_target='Entire paired 95% interval within +/-1 killed cell for each arm, benefit and attenuation',
            stop_rule='Fixed seed count and design; no sample-size adaptation to significance')
        atomic_json(mp,manifest);started=time.monotonic();rows=[]
        try:
            cases=list(itertools.product(SCALES,RATES,seeds,DTS))
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                futures=[pool.submit(execute,exe,out,case) for case in cases]
                for n,future in enumerate(as_completed(futures),1):
                    rows.append(future.result())
                    if n%32==0:print(f'Verified {n}/{len(cases)} cases',flush=True)
            rows.sort(key=lambda r:(r['scale'],r['rate'],r['seed'],r['dt']))
            contrasts,numeric,pairs=analyze(rows,seeds)
            for name,values in [('cases',rows),('contrasts',contrasts),('numerical_controls',numeric),('paired_effects',pairs)]:write_csv(out/(name+'.csv'),values)
            plot(contrasts,numeric,out/'central_question.png')
            failures=[r for r in numeric if not r['inside_target']]
            report=['# Central spatial clearance question','',f'{len(rows)} cases; {len(seeds)} paired blocks; {args.workers} workers; 30-min horizon. All cells recognizable, no fitted GSU parameters.',
                '', '| Full removal time (min) | Mean extra kills, rate 1 to 4 | Paired 95% interval | Mean gain lost vs immediate | Paired 95% interval |',
                '|---|---:|---:|---:|---:|']
            for r in contrasts:
                if r['dt']==DTS[-1]:report.append(f"| {r['full_removal_min']:g} | {r['gain_mean']:.3f} | [{r['gain_ci95_low']:.3f}, {r['gain_ci95_high']:.3f}] | {r['attenuation_mean']:.3f} | [{r['attenuation_ci95_low']:.3f}, {r['attenuation_ci95_high']:.3f}] |")
            report+=['',f'Numerical controls outside the declared target: {len(failures)}/{len(numeric)}.']
            report += [str(r) for r in failures]
            report+=['', 'Intervals resample paired geometry/dynamic-seed blocks, not cells or timesteps. Exploratory, pointwise, no multiplicity adjustment. Geometry and dynamic variation are jointly sampled, not separately decomposed.',
                '', 'Full removal time is a prescribed law parameter; partial shrinkage can open routes earlier and removal need not yield a traversable global channel. No threshold or plateau inferred beyond tested settings. The horizon is fixed, so conclusions are finite-time effects.',
                '', 'Rigid spheres, no rearrangement or deformation, no calibrated antigen/migration/death/clearance parameters. This is the computational mechanism answer under those assumptions, not gastric clinical validation. Numerical failure limits quantitative interpretation, even if the campaign completed.']
            (out/'report.md').write_text('\n'.join(report)+'\n')
            manifest.update(status='complete',case_count=len(rows),numerical_checks_outside_target=len(failures),wall_seconds=time.monotonic()-started)
        except BaseException as exc:manifest.update(status='failed',error=str(exc));raise
        finally:atomic_json(mp,manifest)
        print((out/'report.md').read_text())

if __name__=='__main__':main()
