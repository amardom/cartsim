"""Synthetic residual regrowth study; no target additions and no relapse prediction.

Biological assumptions/design live here in Python. Operational flags control
workers, output, technical verification and verified case-level resume only.
"""
import argparse,json,math,statistics,subprocess
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from study_support import atomic_json,coordinator_lock,digest
from validate_coculture import read,require
from validate_coculture_growth import validate

GROWTH=math.log(2)/60
CONDITIONS={
 'retained_effectors':{'division':GROWTH,'loss':0.},
 'moderate_effector_loss':{'division':GROWTH,'loss':math.log(2)/120},
 'fast_effector_loss':{'division':GROWTH,'loss':math.log(2)/60},
 'no_target_growth':{'division':0.,'loss':math.log(2)/60},
}
CRITERIA={'response_fraction':.25,'rebound_fraction':.5,'dwell_min':20.}
OUTCOMES=('no_initial_response','extinction_without_regrowth','residual_without_observed_regrowth','regrowth_after_response')
VIDEO_TITLE='RELAPSE SCENARIO — REGROWTH FROM RESIDUAL CELLS'
VIDEO_SUBTITLE='Synthetic mechanism experiment, not a prediction of clinical relapse. No tumor-cell injection.'

def classify_path(times,counts,response_fraction=.25,rebound_fraction=.5,dwell_min=20.):
    """Classify an exact right-continuous step path, including the final horizon.

    A rebound must remain at/above its threshold continuously for dwell_min.
    All outcomes are retained; no conditioning on response or visual selection.
    """
    require(len(times)==len(counts) and len(times)>=2 and times[0]==0,'Need aligned path starting at zero')
    require(all(math.isfinite(t) and t>=0 for t in times) and all(b>a for a,b in zip(times,times[1:])),'Invalid path times')
    require(all(type(n) is int and n>=0 for n in counts) and counts[0]>0,'Invalid target counts')
    require(0<response_fraction<rebound_fraction<=1 and math.isfinite(dwell_min) and dwell_min>0,'Invalid regrowth criteria')
    zeros=[i for i,n in enumerate(counts) if n==0]
    require(not zeros or all(n==0 for n in counts[zeros[0]:]),'Targets reappeared after extinction without an intervention')
    n0=counts[0];response=next((i for i,n in enumerate(counts) if n<=n0*response_fraction),None)
    onset=confirmed=None;above=None
    if response is not None:
        for i in range(response,len(times)-1):
            if counts[i]>=n0*rebound_fraction:
                if above is None:above=times[i]
                if times[i+1]-above>=dwell_min:
                    onset=above;confirmed=above+dwell_min;break
            else:above=None
    extinct=times[zeros[0]] if zeros else None
    outcome='no_initial_response' if response is None else 'regrowth_after_response' if confirmed is not None else 'extinction_without_regrowth' if extinct is not None else 'residual_without_observed_regrowth'
    return {'outcome':outcome,'response_time_min':None if response is None else times[response],
            'regrowth_onset_min':onset,'regrowth_confirmed_min':confirmed,'extinction_time_min':extinct,
            'nadir':min(counts),'nadir_first_min':times[counts.index(min(counts))],
            'final_alive':counts[-1],'horizon_min':times[-1],
            'regrowth_right_censored':response is not None and extinct is None and confirmed is None}

def target_path(folder):
    meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
    require(meta['schema'] in ('coculture_v2','coculture_v3','coculture_v4'),'Residual study forbids expansion/challenge schemas')
    initial=int(meta['targets']);horizon=float(meta['duration_min']);alive=initial;times=[0.];counts=[initial]
    for event in read(folder/'events.csv'):
        kind=event['event'];require(kind in ('encounter','killing','separation','division','effector_loss'),'Unexpected intervention/event')
        if kind in ('killing','division'):
            alive+=1 if kind=='division' else -1;times.append(float(event['time_min']));counts.append(alive)
    if times[-1]<horizon:times.append(horizon);counts.append(alive)
    return times,counts

def summarize(rows,seeds):
    expected={(c,s) for c in CONDITIONS for s in seeds};keyed={(r['condition'],r['seed']):r for r in rows}
    require(len(rows)==len(expected) and set(keyed)==expected,'Incomplete/duplicate residual-regrowth design')
    result=[]
    for condition in CONDITIONS:
        group=[keyed[condition,s] for s in seeds];outcomes={k:sum(r['classification']['outcome']==k for r in group) for k in OUTCOMES}
        require(sum(outcomes.values())==len(seeds),'Outcomes do not partition cohort')
        if condition=='no_target_growth':require(outcomes['regrowth_after_response']==0,'Regrowth occurred without target division')
        responders=len(seeds)-outcomes['no_initial_response'];regrowth=outcomes['regrowth_after_response']
        result.append({'condition':condition,'runs':len(seeds),'initial_response_runs':responders,'regrowth_fraction_among_responders':regrowth/responders if responders else None,'outcome_counts':outcomes,
          'outcome_fractions_all_runs':{k:v/len(seeds) for k,v in outcomes.items()},
          'mean_final_alive':statistics.fmean(r['classification']['final_alive'] for r in group),
          'scope':'Monte Carlo cohort under assumed rates; not a patient relapse probability'})
    return result

def inspect(folder,condition,seed,duration):
    audit=validate(folder);meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines());rates=CONDITIONS[condition]
    for key,value in {'seed':seed,'targets':200,'effectors':20,'null_count':0,'recognition':1,'beta_um3_per_min':5000,'volume_um3':1000000,'kill_per_contact_min':1,'detach_per_contact_min':1,'duration_min':duration,'sample_min':1}.items():require(float(meta[key])==value,'Changed case setting: '+key)
    require(float(meta.get('division_per_min',0))==rates['division'] and float(meta.get('effector_loss_per_min',0))==rates['loss'],'Changed growth/loss rate')
    times,counts=target_path(folder)
    if rates['division']==0:require(all(b<=a for a,b in zip(counts,counts[1:])),'Zero-growth burden increased')
    return {'condition':condition,'seed':seed,'classification':classify_path(times,counts,**CRITERIA),'source_hashes':audit['hashes']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--executable',type=Path,required=True);p.add_argument('--workers',type=int,default=4);p.add_argument('--verification',action='store_true');p.add_argument('--resume',action='store_true');a=p.parse_args()
    require(a.workers>0,'Need positive worker count');exe=a.executable.resolve(strict=True);out=a.output.resolve();root=Path(__file__).resolve().parents[1]
    seeds=list(range(12000,12002 if a.verification else 12032));duration=4. if a.verification else 720.
    sources=[*root.glob('src/coculture*.cpp'),*root.glob('include/cartffront/coculture*.hpp'),root/'CMakeLists.txt',*[root/'python'/n for n in ('residual_regrowth_study.py','validate_coculture_growth.py','validate_coculture.py','study_support.py')]]
    identity={'schema':'residual_regrowth_campaign_v1','mode':'verification' if a.verification else 'study','seeds':seeds,'conditions':CONDITIONS,'duration_min':duration,'criteria':CRITERIA,'engine_sha256':digest(exe),'sources':{str(f.relative_to(root)):digest(f) for f in sources}}
    if not a.resume:out.mkdir(parents=True,exist_ok=False)
    with coordinator_lock(out):
        mp=out/'manifest.json'
        if a.resume:require(json.loads(mp.read_text())['identity']==identity,'Cannot resume changed source, engine or scientific design')
        manifest={'status':'running','identity':identity,'workers':a.workers,'synthetic':True,'calibrated':False,'external_target_additions':False,
          'video_title':VIDEO_TITLE,'video_subtitle':VIDEO_SUBTITLE,'video_geometry':'No spatial regrowth implementation; do not invent 3D trajectories'}
        atomic_json(mp,manifest);(out/'cases').mkdir(exist_ok=True)
        def run(case):
            condition,seed=case;parent=out/'cases'/f'{condition}_{seed}';parent.mkdir(exist_ok=True);checkpoint=parent/'complete.json'
            if checkpoint.exists():
                previous=json.loads(checkpoint.read_text());name=previous['attempt'];require(name.startswith('attempt_') and '/' not in name and '\\' not in name and '..' not in name,'Checkpoint path escaped case');folder=(parent/name).resolve();require(folder.is_relative_to(parent.resolve()),'Checkpoint path escaped case')
                current=inspect(folder,condition,seed,duration);require(current==previous['result'],'Completed case changed; refusing silent reuse');return current
            indices=[]
            for previous_path in parent.glob('attempt_*'):
                token=previous_path.name.removesuffix('.log').removeprefix('attempt_')
                if token.isdigit():indices.append(int(token))
            folder=parent/f'attempt_{max(indices,default=0)+1:06d}';rates=CONDITIONS[condition]
            command=[str(exe),str(folder),'--seed',str(seed),'--targets','200','--effectors','20','--beta','5000','--volume','1000000','--kill','1','--detach','1','--recognition','1','--duration',str(duration),'--sample','1','--division',str(rates['division']),'--loss',str(rates['loss']),'--max-targets','100000']
            proc=subprocess.run(command,capture_output=True,text=True);(parent/(folder.name+'.log')).write_text(proc.stdout+proc.stderr);require(proc.returncode==0,'Residual case failed: '+str(folder))
            result=inspect(folder,condition,seed,duration);atomic_json(checkpoint,{'attempt':folder.name,'result':result});return result
        try:
            rows=[];cases=[(c,s) for c in CONDITIONS for s in seeds]
            with ThreadPoolExecutor(max_workers=a.workers) as pool:
                futures=[pool.submit(run,case) for case in cases]
                for future in as_completed(futures):
                    rows.append(future.result())
                    if len(rows)%16==0:print(f'Verified {len(rows)}/{len(cases)}',flush=True)
            rows.sort(key=lambda r:(r['condition'],r['seed']));summary=summarize(rows,seeds);atomic_json(out/'cases.json',rows);atomic_json(out/'summary.json',summary);manifest.update(status='complete',verified_cases=len(rows));atomic_json(mp,manifest)
            print(f'Completed {identity["mode"]}: {len(rows)} audited cases. No video generated.')
        except BaseException as error:
            manifest.update(status='failed',error=str(error));atomic_json(mp,manifest);raise
if __name__=='__main__':main()
