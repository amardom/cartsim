"""Frozen four-seed spatial mechanism pilot, not a calibrated relapse study."""
import argparse,json,math,subprocess
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import numpy as np
from validate_coculture import read,require
from validate_spatial_regrowth import validate
from residual_regrowth_study import classify_path
from study_support import atomic_json,digest,coordinator_lock
G=math.log(2)/120
CONDITIONS={'retained_growth':(G,0.),'loss_growth':(G,G),'loss_no_growth':(0.,G),'retained_no_growth':(0.,0.)}
SEEDS=list(range(7300,7304));DTS=[.1,.05];DURATION=720.
def summarize(rows):
 require(len(rows)==32 and len({(r['condition'],r['seed'],r['dt']) for r in rows})==32,'Incomplete/duplicate pilot')
 result=[]
 for c in CONDITIONS:
  for dt in DTS:
   group=[r for r in rows if r['condition']==c and r['dt']==dt];require({r['seed'] for r in group}==set(SEEDS),'Missing paired seed')
   outcomes={name:sum(r['classification']['outcome']==name for r in group) for name in ('no_initial_response','extinction_without_regrowth','residual_without_observed_regrowth','regrowth_after_response')}
   result.append({'condition':c,'dt':dt,'runs':4,'mean_final_alive':float(np.mean([r['audit']['final_alive'] for r in group])),'min_final_alive':min(r['audit']['final_alive'] for r in group),'max_final_alive':max(r['audit']['final_alive'] for r in group),'outcomes':outcomes})
 return result

def inspect(folder,c,seed,dt,duration):
 audit=validate(folder);meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines());g,mu=CONDITIONS[c]
 for key,value in {'seed':seed,'division_per_min':g,'loss_per_min':mu,'dt_min':dt,'duration_min':duration}.items():require(float(meta[key])==value,'Changed setting '+key)
 counts=read(folder/'counts.csv');classification=classify_path([float(r['time_min']) for r in counts],[int(r['alive']) for r in counts])
 return {'condition':c,'seed':seed,'dt':dt,'audit':audit,'classification':classification}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--executable',type=Path,required=True);p.add_argument('--workers',type=int,default=4);p.add_argument('--verification',action='store_true');a=p.parse_args();require(a.workers>0,'Invalid workers');exe=a.executable.resolve(strict=True);out=a.output.resolve();root=Path(__file__).resolve().parents[1];out.mkdir(parents=True,exist_ok=False)
 seeds=SEEDS[:1] if a.verification else SEEDS;duration=4. if a.verification else DURATION
 source_files=[root/'python'/n for n in ('spatial_regrowth_study.py','validate_spatial_regrowth.py','validate_demo.py','residual_regrowth_study.py','study_support.py')]+list((root/'src').glob('*.cpp'))+list((root/'include/cartffront').glob('*.hpp'))+[root/'CMakeLists.txt']
 manifest={'status':'running','mode':'verification' if a.verification else 'pilot','synthetic':True,'calibrated':False,'seeds':seeds,'dts':DTS,'conditions':CONDITIONS,'duration_min':duration,'engine_sha256':digest(exe),'sources':{str(f.relative_to(root)):digest(f) for f in source_files},'visual_seed':SEEDS[0],'visual_dt':.05,'no_trajectory_selection':True,'growth_rule':'Full-size daughter, stationary parent, collision rejection; finite trials inhibit birth','spatial_domain':'Open; escape is distinct from effector loss','classification':'25% response then 50% rebound for 20 minutes, using solver observation grid; not clinical criteria'}
 with coordinator_lock(out):
  atomic_json(out/'manifest.json',manifest);(out/'cases').mkdir()
  def run(case):
   c,seed,dt=case;folder=out/'cases'/f'{c}_{seed}_dt{dt}';g,mu=CONDITIONS[c];frames=seed==SEEDS[0] and dt==.05
   command=[str(exe),str(folder),str(seed),str(g),str(mu),str(dt),str(duration),'1' if frames else '0','v1'];proc=subprocess.run(command,capture_output=True,text=True);(out/'cases'/(folder.name+'.log')).write_text(proc.stdout+proc.stderr);require(proc.returncode==0,'Failed spatial case '+folder.name)
   row=inspect(folder,c,seed,dt,duration);row['folder']=folder.name;return row
  try:
   cases=[(c,seed,dt) for c in CONDITIONS for seed in seeds for dt in DTS];rows=[]
   with ThreadPoolExecutor(max_workers=a.workers) as pool:
    for f in as_completed([pool.submit(run,case) for case in cases]):rows.append(f.result());print(f'Verified {len(rows)}/{len(cases)}',flush=True)
   rows.sort(key=lambda r:(r['condition'],r['seed'],r['dt']));atomic_json(out/'cases.json',rows)
   if not a.verification:atomic_json(out/'summary.json',summarize(rows))
   manifest.update(status='complete',verified_cases=len(rows));atomic_json(out/'manifest.json',manifest)
  except BaseException as error:manifest.update(status='failed',error=str(error));atomic_json(out/'manifest.json',manifest);raise
if __name__=='__main__':main()
