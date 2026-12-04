"""Paired synthetic clearance contrast with frozen conditions and timestep diagnostic."""
import argparse,json,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from study_support import digest
from spatial_patch_campaign import audit
from validate_coculture import read,require
from study_support import bootstrap_mean_ci
CONDITIONS={'immediate':(0.,0.),'reference':(2.,4.),'persistent':(20.,40.)}
SEEDS=list(range(7300,7316));DTS=(.05,.025)

def contrasts(rows,seeds):
 keyed={(r['condition'],r['seed'],r['dt']):r for r in rows}
 expected={(c,s,dt) for c in CONDITIONS for s in seeds for dt in DTS}
 require(len(rows)==len(expected) and set(keyed)==expected,'Incomplete or duplicate clearance design')
 result=[]
 for dt in DTS:
  for condition in ('reference','persistent'):
   for metric in ('alive','blocked_dead_min'):
    values=[float(keyed[condition,s,dt]['audit']['final'][metric])-float(keyed['immediate',s,dt]['audit']['final'][metric]) for s in seeds]
    lo,hi=bootstrap_mean_ci(values)
    result.append(dict(condition=condition,baseline='immediate',dt_min=dt,metric=metric,sign='condition minus immediate; positive alive difference means more kills with immediate removal',paired_differences=values,mean=float(np.mean(values)),pointwise_mc_ci95=[lo,hi]))
 return result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--executable',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);(out/'cases').mkdir();exe=a.executable.resolve(strict=True);root=Path(__file__).resolve().parents[1]
 sources=[*root.glob('src/*.cpp'),*root.glob('include/cartffront/*.hpp'),*[root/'python'/n for n in ('clearance_patch_campaign.py', 'spatial_patch_campaign.py', 'validate_demo.py', 'validate_coculture.py', 'study_support.py')],root/'CMakeLists.txt']
 manifest={'status':'planned','synthetic':True,'calibrated':False,'conditions':CONDITIONS,'seeds':SEEDS,'dt_values':DTS,'workers':4,'frames_seed':7300,'common_settings':{'speed_um_per_min':6,'kill_per_contact_min':1,'duration_min':120,'static_targets':200,'effectors':20,'open_domain':True},'hypothesis':'Does changing only post-death excluded-volume persistence change elimination and dead-obstacle blocking in this synthetic open patch?','interval_scope':'Pointwise paired whole-seed bootstrap, 4000 resamples, seed12345; Monte Carlo uncertainty only','engine_sha256':digest(exe),'sources':{str(p.relative_to(root)):digest(p) for p in sources}}
 mp=out/'manifest.json';mp.write_text(json.dumps(manifest,indent=2)+'\n')
 def run(case):
  condition,seed,dt=case;hold,shrink=CONDITIONS[condition];frames=seed==7300 and dt==.05;folder=out/'cases'/f'{condition}_{seed}_dt{dt}'
  proc=subprocess.run([str(exe),str(folder),str(seed),'6','1',str(dt),str(int(frames)),str(hold),str(shrink)],capture_output=True,text=True);require(proc.returncode==0,proc.stderr)
  meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
  for key,value in {'seed':seed,'speed_um_per_min':6,'kill_per_contact_min':1,'dt_min':dt,'hold_min':hold,'shrink_min':shrink}.items():require(float(meta[key])==value,'Wrong clearance case metadata: '+key)
  report=audit(folder,frames);series=read(folder/'counts.csv');blocked=np.array([float(r['blocked_dead_min']) for r in series]);times=np.array([float(r['time_min']) for r in series]);require(np.isfinite(blocked).all() and np.all(np.diff(blocked)>=-1e-9) and np.all(blocked>=0) and np.all(blocked<=20*times+1e-7),'Invalid dead-obstacle budget')
  if condition=='immediate':require(np.all(blocked==0),'Immediate clearance has dead obstacles')
  return dict(condition=condition,seed=seed,dt=dt,folder=folder.name,audit=report)
 cases=[(c,s,dt) for c in CONDITIONS for s in SEEDS for dt in DTS]
 with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(run,cases))
 for condition in ('reference','persistent'):
  require((out/'cases'/f'immediate_7300_dt0.05'/'frame_000000.vtp').read_bytes()==(out/'cases'/f'{condition}_7300_dt0.05'/'frame_000000.vtp').read_bytes(),'Initial frame changed')
 # Exact default-output regression against the prior spatial video campaign.
 old=root/'results/cd19_spatial_patch_20261029';regression=0
 if old.exists():
  for seed in SEEDS[:8]:
   for dt in DTS:
    require((out/'cases'/f'reference_{seed}_dt{dt}'/'counts.csv').read_bytes()==(old/'cases'/f'reference_{seed}_dt{dt}'/'counts.csv').read_bytes(),'Reference regression changed');regression+=1
 results=contrasts(rows,SEEDS)
 summary={c:{str(dt):{key:float(np.mean([float(r['audit']['final'][key]) for r in rows if r['condition']==c and r['dt']==dt])) for key in ('alive','blocked_dead_min','live_contact_min','outside_initial_box')} for dt in DTS} for c in CONDITIONS}
 (out/'audit.json').write_text(json.dumps(rows,indent=2)+'\n');(out/'contrasts.json').write_text(json.dumps(results,indent=2)+'\n');(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');manifest.update(status='complete',verified_cases=len(rows),reference_byte_regressions=regression);mp.write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(summary,indent=2));print(json.dumps(results,indent=2))
if __name__=='__main__':main()
