"""Predeclared spatial dose/persistence experiment. No parameter tuning or video selection."""
import argparse,itertools,json,math,statistics,subprocess,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from validate_coculture import read,require
from validate_spatial_regrowth import validate
from residual_regrowth_study import classify_path,OUTCOMES
from study_support import atomic_json,coordinator_lock,digest
DOSES=(20,80,200,400)
SEEDS=tuple(range(7400,7408))
DTS=(.1,.05)
GROWTH=math.log(2)/120
CRITERIA={'response_fraction':.25,'rebound_fraction':.5,'dwell_min':20.}
CONDITIONS={f'dose_{dose}_{persistence}':{'effectors':dose,'division':GROWTH,'loss':0. if persistence=='retained' else GROWTH,'control':False} for dose in DOSES for persistence in ('retained','loss')}
CONDITIONS['dose_400_loss_no_growth']={'effectors':400,'division':0.,'loss':GROWTH,'control':True}

def burden_path(events,duration):
 """Aggregate simultaneous committed deaths/births; zero is absorbing.

 Events are already independently audited. Split losses can commit deaths
 inside a nominal solver step. Observation frames do not define response.
 """
 times=[0.];counts=[200]
 for raw_t,group in itertools.groupby(events,key=lambda e:min(duration,float(e['time_min']))):
  delta=sum(1 if e['event']=='birth' else -1 if e['event']=='death' else 0 for e in group)
  if not delta:continue
  require(raw_t>times[-1] and raw_t<=duration,'Nonmonotone burden path')
  times.append(raw_t);counts.append(counts[-1]+delta)
 if times[-1]<duration:times.append(duration);counts.append(counts[-1])
 return times,counts

def inspect(folder,condition,seed,dt,duration):
 audit=validate(folder);meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines());settings=CONDITIONS[condition]
 require(meta['schema']=='spatial_regrowth_v2','Dose campaign requires variable-dose schema')
 for name,value in {'seed':seed,'effectors':settings['effectors'],'division_per_min':settings['division'],'loss_per_min':settings['loss'],'dt_min':dt,'duration_min':duration,'targets':200,'speed_um_per_min':6,'kill_per_contact_min':1}.items():require(float(meta[name])==value,'Changed setting '+name)
 times,counts=burden_path(read(folder/'events.csv'),duration);require(counts[-1]==audit['final_alive'],'Burden endpoint disagrees with audit')
 result={'condition':condition,'seed':seed,'dt':dt,'classification':classify_path(times,counts,**CRITERIA),'audit':audit}
 if settings['control']:require(result['classification']['outcome']!='regrowth_after_response','No-growth control regrew')
 return result

def check_initial_pairing(folder_by_key,seeds,dts):
 """Check exact target geometry and nested initial effector prefixes."""
 for seed in seeds:
  baseline=None;largest=None
  for condition in CONDITIONS:
   for dt in dts:
    folder=folder_by_key[condition,seed,dt];lineage=read(folder/'lineages.csv')[:200];initial=read(folder/'initial_effectors.csv')
    if baseline is None:baseline=lineage
    require(lineage==baseline,'Initial target geometry changed across conditions')
    if largest is None:largest=initial
    if len(initial)>len(largest):require(initial[:len(largest)]==largest,'Effector prefix changed');largest=initial
    else:require(largest[:len(initial)]==initial,'Effector prefix changed')
 return {'same_target_geometry':True,'nested_effector_prefixes':True}

def summarize(rows,seeds=SEEDS,dts=DTS):
 expected={(c,s,dt) for c in CONDITIONS for s in seeds for dt in dts};keys=[(r['condition'],r['seed'],r['dt']) for r in rows]
 require(len(keys)==len(expected) and set(keys)==expected,'Missing/duplicate dose campaign cases')
 summaries=[];paired=[];lookup={k:r for k,r in zip(keys,rows)}
 for condition,settings in CONDITIONS.items():
  for dt in dts:
   group=[lookup[condition,s,dt] for s in seeds];outcomes={name:sum(r['classification']['outcome']==name for r in group) for name in OUTCOMES};responders=len(group)-outcomes['no_initial_response']
   require(sum(outcomes.values())==len(group),'Unclassified outcome')
   if settings['control']:require(outcomes['regrowth_after_response']==0,'No-growth control regrew')
   summaries.append({'condition':condition,'dt':dt,'runs':len(group),'outcome_counts':outcomes,'fractions_all_runs':{k:v/len(group) for k,v in outcomes.items()},'initial_response_runs':responders,'regrowth_fraction_among_responders':outcomes['regrowth_after_response']/responders if responders else None,'mean_final_alive':statistics.fmean(r['audit']['final_alive'] for r in group),'mean_nadir':statistics.fmean(r['classification']['nadir'] for r in group)})
  if len(dts)==2:
   both=[(lookup[condition,s,dts[0]],lookup[condition,s,dts[1]]) for s in seeds]
   paired.append({'condition':condition,'runs':len(seeds),'outcome_agreement_runs':sum(a['classification']['outcome']==b['classification']['outcome'] for a,b in both),'regrowth_at_both_timesteps':sum(a['classification']['outcome']==b['classification']['outcome']=='regrowth_after_response' for a,b in both),'mean_fine_minus_coarse_final_alive':statistics.fmean(b['audit']['final_alive']-a['audit']['final_alive'] for a,b in both),'scope':'Paired seed comparison; no pathwise common-random-number coupling or convergence proof'})
 return {'by_condition':summaries,'paired_timesteps':paired,'interpretation':'Synthetic outcomes under assumed rates; not clinical response/relapse probabilities. No dose selected as best.'}

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path);parser.add_argument('--executable',required=True,type=Path);parser.add_argument('--workers',type=int,default=4);parser.add_argument('--verification',action='store_true');parser.add_argument('--resume',action='store_true');a=parser.parse_args();require(a.workers>0,'Need positive workers')
 root=Path(__file__).resolve().parents[1];exe=a.executable.resolve(strict=True);out=a.output.resolve();seeds=list(SEEDS[:1] if a.verification else SEEDS);duration=4. if a.verification else 720.
 sources=[*sorted((root/'src').glob('*.cpp')),*sorted((root/'include/cartffront').glob('*.hpp')),root/'CMakeLists.txt',*[root/'python'/n for n in ('spatial_dose_study.py','validate_spatial_regrowth.py','validate_demo.py','validate_coculture.py','residual_regrowth_study.py','study_support.py')]]
 identity={'schema':'spatial_dose_persistence_v1','mode':'verification' if a.verification else 'study','conditions':CONDITIONS,'seeds':seeds,'dts':list(DTS),'duration_min':duration,'criteria':CRITERIA,'engine_sha256':digest(exe),'sources':{str(f.relative_to(root)):digest(f) for f in sources}}
 if not a.resume:out.mkdir(parents=True,exist_ok=False)
 with coordinator_lock(out):
  manifest_path=out/'manifest.json'
  if a.resume:require(json.loads(manifest_path.read_text())['identity']==identity,'Cannot resume changed design, executable or sources')
  manifest={'status':'running','identity':identity,'synthetic':True,'calibrated':False,'workers':a.workers,'no_target_injection':True,'no_trajectory_selection':True,'response_source':'Simultaneous committed target events, not rendering frames','visualization':'Any later illustration must disclose selection and cohort frequency; frame rerun must reproduce non-frame evidence','limitations':['Open domain; effector escape differs from cell loss','No CAR-T to CAR-T exclusion during motion; high-dose approximation','Instantaneous full-size birth, fixed parent, finite trial inhibition','Only two timesteps; Monte Carlo variation and discretization can both change classification']}
  atomic_json(manifest_path,manifest);(out/'cases').mkdir(exist_ok=True)
  def run(case):
   condition,seed,dt=case;parent=out/'cases'/f'{condition}_{seed}_dt{dt}';parent.mkdir(exist_ok=True);checkpoint=parent/'complete.json'
   if checkpoint.exists():
    previous=json.loads(checkpoint.read_text());name=previous['attempt'];require(name.startswith('attempt_') and name[8:].isdigit(),'Invalid checkpoint path');folder=parent/name;current=inspect(folder,condition,seed,dt,duration);require(current==previous['result'],'Changed completed evidence');return current,folder
   indices=[int(p.name.removesuffix('.log')[8:]) for p in parent.glob('attempt_*') if p.name.removesuffix('.log')[8:].isdigit()];folder=parent/f'attempt_{max(indices,default=0)+1:06d}';settings=CONDITIONS[condition]
   command=[str(exe),str(folder),str(seed),str(settings['division']),str(settings['loss']),str(dt),str(duration),'0','v2',str(settings['effectors'])];start=time.monotonic();proc=subprocess.run(command,capture_output=True,text=True);(parent/(folder.name+'.log')).write_text(proc.stdout+proc.stderr);require(proc.returncode==0,'Failed dose case '+str(folder));current=inspect(folder,condition,seed,dt,duration);atomic_json(checkpoint,{'attempt':folder.name,'elapsed_seconds_including_audit':time.monotonic()-start,'result':current});return current,folder
  try:
   cases=[(c,s,dt) for c in CONDITIONS for s in seeds for dt in DTS];rows=[];folders={}
   with ThreadPoolExecutor(max_workers=a.workers) as pool:
    futures={pool.submit(run,case):case for case in cases}
    for f in as_completed(futures):row,folder=f.result();rows.append(row);folders[futures[f]]=folder;print(f'Verified {len(rows)}/{len(cases)}',flush=True)
   pairing=check_initial_pairing(folders,seeds,DTS);rows.sort(key=lambda r:(r['condition'],r['seed'],r['dt']));report=summarize(rows,seeds,DTS);atomic_json(out/'cases.json',rows);atomic_json(out/'summary.json',report);manifest.update(status='complete',verified_cases=len(rows),initial_pairing=pairing);atomic_json(manifest_path,manifest)
  except BaseException as error:manifest.update(status='failed',error=str(error));atomic_json(manifest_path,manifest);raise
if __name__=='__main__':main()
