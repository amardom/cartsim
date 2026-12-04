"""Synthetic collaboration demo using complete histories; no biological calibration."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from study_support import digest
from coculture_identifiability import history_statistics
from validate_coculture import validate, read, require

SCENARIOS={'reference':(1000.,1.,1.),'fewer_encounters':(250.,1.,1.),
           'lower_effective_elimination':(1000.,.25,1.),'recognition_equivalent':(1000.,1.,.25)}
SEEDS=list(range(7300,7332))

def pool_rates(rows):
    """Estimate from observed counts/exposures only; q and generating rates are not inputs."""
    result={}
    for name,count,exposure in [('beta_um3_per_min','encounters','encounter_exposure'),
                                ('effective_elimination_per_contact_min','deaths','contact_min')]:
        numerator=sum(r[count] for r in rows);denominator=sum(r[exposure] for r in rows)
        require(denominator>=0 and numerator>=0,'Negative count/exposure')
        require(denominator>0 or numerator==0,'Events without exposure')
        result[name]=numerator/denominator if denominator>0 else None
    return result

def summarize(rows,seeds):
    expected={(s,seed) for s in SCENARIOS for seed in seeds}
    require(len(rows)==len(expected) and {(r['scenario'],r['seed']) for r in rows}==expected,'Incomplete or duplicate design')
    output={}
    for scenario in SCENARIOS:
        group=sorted((r for r in rows if r['scenario']==scenario),key=lambda r:r['seed'])
        point=pool_rates(group);rng=np.random.default_rng(9102)
        draws=[pool_rates([group[i] for i in rng.integers(0,len(group),len(group))]) for _ in range(2000)]
        intervals={}
        for name in point:
            values=[d[name] for d in draws]
            require(all(v is not None for v in values),'Bootstrap has missing exposure; do not drop draws')
            intervals[name]=[float(x) for x in np.quantile(values,[.025,.975])]
        output[scenario]={'rates':point,'pointwise_mc_ci95':intervals,
            'mean_alive_120_min':float(np.mean([r['alive'] for r in group])),
            'mean_survivors_never_encountered':float(np.mean([r['survivor_never_encountered'] for r in group]))}
    return output

def execute(exe,out,case):
    scenario,seed=case;beta,kill,q=SCENARIOS[scenario];folder=out/'cases'/f'{scenario}_{seed}'
    process=subprocess.run([str(exe),str(folder),'--seed',str(seed),'--beta',str(beta),'--kill',str(kill),'--recognition',str(q)],capture_output=True,text=True)
    require(process.returncode==0,process.stdout+process.stderr)
    audit=validate(folder);meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
    for key,value in {'targets':200,'effectors':20,'volume_um3':1000000,'duration_min':120,'sample_min':1,'detach_per_contact_min':1,'null_count':0,'seed':seed,'beta_um3_per_min':beta,'kill_per_contact_min':kill,'recognition':q}.items():
        require(float(meta[key])==value,'Unexpected simulation setting: '+key)
    events=read(folder/'events.csv')
    # Uniform unit q in this diagnostic intentionally estimates h=D/B without supplying true q.
    stats=history_statistics([1.]*200,20,1000000,120,events)
    survivors=[r for r in stats['per_target'] if r['alive']]
    counts=read(folder/'counts.csv')
    return dict(scenario=scenario,seed=seed,encounters=stats['counts']['encounter'],deaths=stats['counts']['killing'],
        encounter_exposure=stats['encounter_exposure'],contact_min=stats['contact_exposure_min'],
        alive=len(survivors),survivor_never_encountered=sum(r['encounters']==0 for r in survivors),
        time_min=[float(r['time_min']) for r in counts],alive_curve=[int(r['alive']) for r in counts],hashes=audit['hashes'])

def plot(rows,summary,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    names=list(SCENARIOS)[:3];labels=['Reference','Fewer encounters','Lower effective elimination'];colors=['#237c8a','#d88d32','#b7506e']
    fig,axes=plt.subplots(1,3,figsize=(16,5),layout='constrained')
    for name,label,color in zip(names,labels,colors):
        group=[r for r in rows if r['scenario']==name];curves=np.array([r['alive_curve'] for r in group])
        axes[0].plot(group[0]['time_min'],curves.mean(axis=0),label=label,color=color,lw=2.5)
        low,high=np.quantile(curves,[.1,.9],axis=0);axes[0].fill_between(group[0]['time_min'],low,high,color=color,alpha=.12)
    axes[0].set(title='Different imposed limitations',xlabel='Time (min)',ylabel='Surviving targets',ylim=(0,205));axes[0].legend(fontsize=8)
    for ax,key,title in zip(axes[1:],['beta_um3_per_min','effective_elimination_per_contact_min'],['Encounter intensity (um3/min)','Effective elimination (/contact min)']):
        for i,(name,color) in enumerate(zip(names,colors)):
            mean=summary[name]['rates'][key];lo,hi=summary[name]['pointwise_mc_ci95'][key]
            ax.errorbar(i,mean,yerr=[[mean-lo],[hi-mean]],fmt='o',capsize=5,color=color,ms=8)
            beta,k,q=SCENARIOS[name];truth=beta if key.startswith('beta') else k*q
            ax.plot(i,truth,marker='_',ms=24,color='black',label='Generating value' if i==0 else None)
        ax.set(title=title,xticks=range(3),xticklabels=['Reference','Fewer\nencounters','Lower\nelimination']);ax.set_ylim(bottom=0);ax.legend(fontsize=8)
    fig.suptitle('Synthetic CD19 CAR-T coculture | complete, exact observations',fontsize=17,fontweight='bold')
    fig.supxlabel('32 stochastic runs per scenario. Left: mean and 10–90% run range. Right: pooled estimates and pointwise 95% run-bootstrap intervals.\nAssumed parameters; no experimental calibration. Simulation runs are not biological replicates.',fontsize=9)
    fig.savefig(out/'mechanism_demo.png',dpi=180);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,4.8),layout='constrained')
    for name,label,style in [('lower_effective_elimination','k = 0.25, q = 1','-'),('recognition_equivalent','k = 1, q = 0.25','--')]:
        group=[r for r in rows if r['scenario']==name]
        axes[0].plot(group[0]['time_min'],np.mean([r['alive_curve'] for r in group],axis=0),style,lw=3,label=label)
    axes[0].set(title='Same effective hazard: h = k × q = 0.25/min',xlabel='Time (min)',ylabel='Mean surviving targets');axes[0].legend()
    x=np.linspace(.1,1,200);axes[1].plot(x,.25/x,color='#644c91',lw=3)
    axes[1].scatter([1,.25],[.25,1],color=['#b7506e','#237c8a'],s=80)
    axes[1].set(title='An ambiguity more trajectories cannot resolve',xlabel='Effective recognition q (assumed, unitless)',ylabel='Killing scale k (/contact min)',ylim=(0,2.6))
    fig.suptitle('A useful demo also shows what remains unidentifiable',fontsize=16,fontweight='bold')
    fig.supxlabel('Uniform, fixed recognition and exact model events. Even complete histories identify h, not k and q separately.\nq is not measured CD19 density. Independent functional information is required.',fontsize=10)
    fig.savefig(out/'identifiability_demo.png',dpi=180);plt.close(fig)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path);parser.add_argument('--executable',type=Path,required=True);parser.add_argument('--workers',type=int,default=4);args=parser.parse_args()
    require(args.workers>0,'Need positive worker count');out=args.output.resolve();out.mkdir(parents=True,exist_ok=False);exe=args.executable.resolve(strict=True)
    root=Path(__file__).resolve().parents[1]
    source_paths=[*root.glob('src/coculture*.cpp'),*root.glob('include/cartffront/coculture*.hpp'),root/'CMakeLists.txt',*[root/'python'/s for s in ('cd19_collaboration_demo.py', 'coculture_identifiability.py', 'validate_coculture.py', 'study_support.py')]]
    manifest={'status':'planned','synthetic':True,'biologically_calibrated':False,'scenarios':SCENARIOS,'seeds':SEEDS,'workers':args.workers,'engine_sha256':digest(exe),'sources':{str(p.relative_to(root)):digest(p) for p in source_paths},'assumptions':['200 targets, 20 effectors, 1e6 um3, 120 min, separation 1/min','Well mixed; constant rates; uniform fixed q; no proliferation or effector loss','All events and identities exactly observed; no marker delay','Intervals quantify Monte Carlo sampling only; not biological uncertainty']}
    mp=out/'manifest.json';mp.write_text(json.dumps(manifest,indent=2)+'\n')
    (out/'cases').mkdir()
    cases=[(s,seed) for s in SCENARIOS for seed in SEEDS]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:rows=list(pool.map(lambda c:execute(exe,out,c),cases))
    keyed={(r['scenario'],r['seed']):r for r in rows}
    for seed in SEEDS:
        a=keyed['lower_effective_elimination',seed];b=keyed['recognition_equivalent',seed]
        for name in ('events.csv','counts.csv','effectors.csv'):require(a['hashes'][name]==b['hashes'][name],'Equivalent hazards differ')
    summary=summarize(rows,SEEDS)
    (out/'runs.json').write_text(json.dumps(rows,indent=2)+'\n');(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    plot(rows,summary,out);manifest.update(status='complete',verified_cases=len(rows),equivalent_history_checks=32*3)
    manifest['artifact_sha256']={p.name:digest(p) for p in out.iterdir() if p.is_file() and p!=mp}
    mp.write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(summary,indent=2))

if __name__=='__main__':main()

