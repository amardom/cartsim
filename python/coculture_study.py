"""Fixed-design synthetic encounter/killing campaign with verified resume."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import itertools
import json
from pathlib import Path
import statistics
import subprocess
import time
from study_support import atomic_json, coordinator_lock, digest
from study_support import bootstrap_mean_ci
from study_support import write_csv
from coculture_classes import analyze as inspect_classes
from validate_coculture import read, require

PROFILES = {'reference': (1.,0), 'weak_recognition': (.25,0),
            'null10': (1.,20), 'null50': (1.,100)}
BETAS = (.25,1.,4.)
KILLS = (.25,1.,4.)
SEEDS = tuple(range(2000,2032))
METRICS = ('alive','recognizable_alive','survivor_never_encountered','survivor_encountered')

def case_name(case):
    profile,beta,kill,seed=case
    return f'{profile}_beta{beta}_kill{kill}_seed{seed}'

def inspect(folder, case):
    profile,beta,kill,seed=case
    q,nulls=PROFILES[profile]
    report=inspect_classes(folder)
    meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
    for key,value in dict(seed=seed,targets=200,effectors=20,null_count=nulls,recognition=q,
                          beta_um3_per_min=1000*beta,volume_um3=1000000,
                          kill_per_contact_min=kill,detach_per_contact_min=1,duration_min=120,sample_min=1).items():
        require(float(meta[key])==value,'Case configuration changed: '+key)
    require(meta['assignment']=='first_null_count_ids_then_uniform','Wrong assignment')
    expected=[0. if i<nulls else q for i in range(200)]
    require([row['recognition'] for row in report['per_target']]==expected,'Wrong target population')
    rows=report['classes']
    result=dict(profile=profile,beta=beta,kill=kill,seed=seed,
                alive=sum(r['alive'] for r in rows),recognizable_alive=sum(r['alive'] for r in rows if r['initial_recognition']>0),
                survivor_never_encountered=sum(r['survivor_never_encountered'] for r in rows),
                survivor_encountered=sum(r['survivor_encountered'] for r in rows),
                contact_min=sum(r['contact_min'] for r in rows),hashes=report['source_hashes'])
    require(sum(r['alive'] for r in rows if r['initial_recognition']==0)==nulls,'Null survival control failed')
    require(result['alive']==result['survivor_never_encountered']+result['survivor_encountered'],'Residual classes do not partition')
    return result

def execute(exe,out,case):
    parent=out/'cases'/case_name(case);parent.mkdir(parents=True,exist_ok=True)
    checkpoint=parent/'complete.json'
    if checkpoint.exists():
        old=json.loads(checkpoint.read_text());folder=(parent/old['attempt']).resolve()
        require(folder.is_relative_to(parent.resolve()),'Checkpoint path escaped')
        current=inspect(folder,case)
        require(current==old['result'],'Checkpoint outputs/result changed')
        return current
    attempt=parent/f'attempt_{len(list(parent.glob("attempt_*")))+1:06d}'
    profile,beta,kill,seed=case;q,nulls=PROFILES[profile]
    process=subprocess.run([str(exe),str(attempt),'--seed',str(seed),'--recognition',str(q),
        '--null-count',str(nulls),'--beta',str(1000*beta),'--kill',str(kill)],capture_output=True,text=True)
    (parent/(attempt.name+'.log')).write_text(process.stdout+process.stderr)
    if process.returncode:raise RuntimeError('Simulation failed: '+str(attempt))
    result=inspect(attempt,case)
    atomic_json(checkpoint,dict(attempt=attempt.name,result=result))
    return result

def estimate(values):
    low,high=bootstrap_mean_ci(values)
    return dict(mean=statistics.fmean(values),ci95_low=low,ci95_high=high)

def analyze(rows,seeds):
    expected=set(itertools.product(PROFILES,BETAS,KILLS,seeds))
    keyed={(r['profile'],r['beta'],r['kill'],r['seed']):r for r in rows}
    require(len(keyed)==len(rows) and set(keyed)==expected,'Incomplete/duplicate design')
    contrasts=[]
    for profile in PROFILES:
        for label,levels in [('kill_1_to_4',BETAS),('beta_1_to_4',KILLS)]:
            for level in levels:
                for metric in METRICS:
                    values=[]
                    for seed in seeds:
                        low=(profile,level,1.,seed) if label=='kill_1_to_4' else (profile,1.,level,seed)
                        high=(profile,level,4.,seed) if label=='kill_1_to_4' else (profile,4.,level,seed)
                        values.append(keyed[low][metric]-keyed[high][metric])
                    contrasts.append(dict(profile=profile,contrast=label,fixed_level=level,metric=metric,**estimate(values)))
    return contrasts

def plot(contrasts,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(12,4.7),layout='constrained')
    for ax,label,xlabel in zip(axes,('kill_1_to_4','beta_1_to_4'),('Encounter multiplier','Killing scale (/contact min)')):
        for profile in PROFILES:
            rows=[r for r in contrasts if r['contrast']==label and r['metric']=='alive' and r['profile']==profile]
            rows.sort(key=lambda r:r['fixed_level'])
            ax.errorbar([r['fixed_level'] for r in rows],[r['mean'] for r in rows],
                yerr=[[r['mean']-r['ci95_low'] for r in rows],[r['ci95_high']-r['mean'] for r in rows]],marker='o',capsize=3,label=profile)
        ax.axhline(0,color='grey',lw=.7);ax.set_xscale('log',base=4);ax.set_xticks([.25,1,4],['0.25','1','4'])
        ax.set_xlabel(xlabel);ax.set_ylabel('Additional targets killed at 120 min');ax.grid(alpha=.2)
    axes[0].set_title('Increase killing scale: 1 to 4/min');axes[1].set_title('Increase encounter intensity: 1 to 4')
    axes[0].legend(fontsize=8)
    fig.suptitle('Synthetic CD19 coculture: 32 paired seed blocks\nPointwise 95% Monte Carlo intervals; no biological calibration')
    fig.savefig(out/'controlled_comparison.png',dpi=180);plt.close(fig)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--executable',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=4);parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    if args.workers<1:parser.error('Need at least one worker')
    exe=args.executable.resolve(strict=True);out=args.output.resolve();root=Path(__file__).resolve().parents[1]
    sources=[*root.glob('src/coculture*.cpp'),*root.glob('include/cartffront/coculture*.hpp'),root/'CMakeLists.txt',
        *[root/'python'/name for name in ('coculture_study.py', 'coculture_classes.py', 'coculture_identifiability.py', 'validate_coculture.py', 'study_support.py')]]
    identity=dict(engine_sha256=digest(exe),sources={str(p.relative_to(root)):digest(p) for p in sources},
        seeds=list(SEEDS),profiles=PROFILES,betas=BETAS,kills=KILLS)
    # JSON round trip normalizes tuples for resume equality.
    identity=json.loads(json.dumps(identity))
    if not args.resume:out.mkdir(parents=True,exist_ok=False)
    with coordinator_lock(out):
        mp=out/'manifest.json'
        if args.resume:require(json.loads(mp.read_text())['identity']==identity,'Campaign source/design/engine changed')
        manifest=dict(identity=identity,status='running',workers=args.workers,calibrated=False)
        atomic_json(mp,manifest);started=time.monotonic()
        try:
            cases=list(itertools.product(PROFILES,BETAS,KILLS,SEEDS));rows=[]
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                futures=[pool.submit(execute,exe,out,case) for case in cases]
                for n,future in enumerate(as_completed(futures),1):
                    rows.append(future.result())
                    if n%192==0:print(f'Verified {n}/{len(cases)} cases',flush=True)
            rows.sort(key=lambda r:(r['profile'],r['beta'],r['kill'],r['seed']))
            contrasts=analyze(rows,SEEDS)
            keyed={(r['profile'],r['beta'],r['kill'],r['seed']):r for r in rows}
            for beta,seed in itertools.product(BETAS,SEEDS):
                a=keyed['reference',beta,1.,seed];b=keyed['weak_recognition',beta,4.,seed]
                for name in ('events.csv','counts.csv','effectors.csv'):require(a['hashes'][name]==b['hashes'][name],'k*q symmetry failed')
            write_csv(out/'cases.csv',[{k:v for k,v in row.items() if k!='hashes'} for row in rows])
            write_csv(out/'contrasts.csv',contrasts);plot(contrasts,out)
            lines=['# Controlled synthetic CD19 comparison','',f'{len(rows)} cases, 32 paired seeds; all outputs replay-validated.','',
                '| Profile | Fixed encounter multiplier | Additional kills from k=1 to 4 | Paired 95% interval |','|---|---:|---:|---:|']
            for row in contrasts:
                if row['contrast']=='kill_1_to_4' and row['metric']=='alive':
                    lines.append(f"| {row['profile']} | {row['fixed_level']:g} | {row['mean']:.3f} | [{row['ci95_low']:.3f}, {row['ci95_high']:.3f}] |")
            lines+=['','Pointwise exploratory Monte Carlo intervals, conditional on synthetic model assumptions. No clinical interpretation or biological calibration.','',
                    'Residual targets with contacts are not diagnosed as antigen escape or exhaustion. The k*q ambiguity remains; 96 matched trajectory-equivalence checks passed.',
                    'Four-worker runtime includes validation and analysis, not an HPC scaling benchmark. The production cohort was fixed before running.']
            (out/'report.md').write_text('\n'.join(lines)+'\n')
            manifest.update(status='complete',validated_cases=len(rows),symmetry_pairs=96,wall_seconds=time.monotonic()-started)
        except BaseException as exc:manifest.update(status='failed',error=str(exc));raise
        finally:atomic_json(mp,manifest)
        print((out/'report.md').read_text())

if __name__=='__main__':main()
