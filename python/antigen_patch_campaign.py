"""Frozen A/B/OR synthetic experiment. Smoke mode is a technical check only."""
import argparse,json,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from study_support import digest,atomic_json,bootstrap_mean_ci
from validate_coculture import require,read
from validate_antigen_patch import validate,CLASSES
from antigen_campaign_validation import STRATEGIES,MIXTURES,design
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--executable',type=Path,required=True);p.add_argument('--workers',type=int,default=4);mode_options=p.add_mutually_exclusive_group();mode_options.add_argument('--smoke',action='store_true');mode_options.add_argument('--verification',action='store_true');a=p.parse_args();require(a.workers>0,'Need positive worker count')
 out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);(out/'cases').mkdir();exe=a.executable.resolve(strict=True);root=Path(__file__).resolve().parents[1]
 mode='smoke' if a.smoke else 'verification' if a.verification else 'study';seeds,dts,mixtures,duration=design(mode)
 sources=[*root.glob('src/*.cpp'),*root.glob('include/cartffront/*.hpp'),root/'CMakeLists.txt',*[root/'python'/n for n in ('antigen_patch_campaign.py','antigen_campaign_validation.py','validate_antigen_patch.py','validate_coculture.py','validate_demo.py','study_support.py')]]
 manifest={'schema':'antigen_campaign_v1','status':'planned','mode':mode,'synthetic':True,'calibrated':False,'seeds':seeds,'map_seed_rule':'seed + 100000','dts':dts,'duration_min':duration,'mixtures':mixtures,'strategies':STRATEGIES,'workers':a.workers,'engine_sha256':digest(exe),'sources':{str(p.relative_to(root)):digest(p) for p in sources},'assumptions':['Fixed binary antigen labels A/B, not calibrated CD19/CD22','OR is max recognition, no double-positive attack bonus','Same effector count and kill scale; no product cost/fitness modeling','Static targets, open domain, no antigen evolution or relapse','No guaranteed survival ordering is assumed']};atomic_json(out/'manifest.json',manifest)
 def execute(case):
  mixture,strategy,seed,dt=case;name=f'{mixture}_{strategy}_{seed}_dt{dt}';folder=out/'cases'/name;frames=seed==seeds[0] and dt==dts[0]
  proc=subprocess.run([str(exe),str(folder),strategy,str(seed),str(seed+100000),str(dt),str(duration),str(int(frames)),*[str(n) for n in mixtures[mixture]]],capture_output=True,text=True);require(proc.returncode==0,proc.stderr)
  return {'mixture':mixture,'strategy':strategy,'seed':seed,'dt':dt,'folder':name,'audit':validate(folder)}
 try:
  cases=[(m,s,seed,dt) for m in mixtures for s in STRATEGIES for seed in seeds for dt in dts]
  with ThreadPoolExecutor(max_workers=a.workers) as pool:rows=list(pool.map(execute,cases))
  for m in mixtures:
   first=out/'cases'/f'{m}_A_{seeds[0]}_dt{dts[0]}'/'frame_000000.vtp'
   for s in ('B','OR'):require(first.read_bytes()==(out/'cases'/f'{m}_{s}_{seeds[0]}_dt{dts[0]}'/'frame_000000.vtp').read_bytes(),'Initial geometry differs')
  for m in mixtures:
   for seed in seeds:
    for dt in dts:
     maps=[read(out/'cases'/f'{m}_{s}_{seed}_dt{dt}'/'antigen_map.csv') for s in STRATEGIES]
     identities=[[(r['target_id'],r['antigen_a'],r['antigen_b'],r['profile']) for r in data] for data in maps];require(identities[0]==identities[1]==identities[2],'Antigen assignment differs across strategies')
  summary=[]
  for m in mixtures:
   for dt in dts:
    for s in STRATEGIES:
     group=[r for r in rows if (r['mixture'],r['dt'],r['strategy'])==(m,dt,s)]
     summary.append({'mixture':m,'dt':dt,'strategy':s,'mean_alive':float(np.mean([int(r['audit']['final']['alive']) for r in group])),'mean_class_alive':{c:float(np.mean([int(r['audit']['final']['alive_'+c]) for r in group])) for c in CLASSES}})
  contrasts=[]
  if not a.smoke:
   keyed={(r['mixture'],r['strategy'],r['seed'],r['dt']):r for r in rows}
   for m in mixtures:
    for dt in dts:
     for s in ('A','B'):
      diffs=[int(keyed[m,s,seed,dt]['audit']['final']['alive'])-int(keyed[m,'OR',seed,dt]['audit']['final']['alive']) for seed in seeds];contrasts.append({'mixture':m,'dt':dt,'single':s,'sign':'single minus OR alive; positive means extra elimination with OR','paired_differences':diffs,'mean':float(np.mean(diffs)),'pointwise_mc_ci95':bootstrap_mean_ci(diffs)})
  atomic_json(out/'audit.json',rows);atomic_json(out/'summary.json',summary);atomic_json(out/'contrasts.json',contrasts);manifest.update(status='complete',verified_cases=len(rows));atomic_json(out/'manifest.json',manifest);print(f'Completed {manifest["mode"]}: {len(rows)} verified cases. No video rendered.')
 except BaseException:
  manifest['status']='failed';atomic_json(out/'manifest.json',manifest);raise
if __name__=='__main__':main()
