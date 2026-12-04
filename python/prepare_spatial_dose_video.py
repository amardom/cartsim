"""Prepare audited frame reruns for an explicitly outcome-conditioned illustration."""
import argparse,json,subprocess
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from report_spatial_dose import check_campaign
from spatial_dose_study import CONDITIONS,DTS,SEEDS,inspect
from validate_spatial_regrowth import validate
from validate_coculture import require
from study_support import atomic_json,digest
PANELS=('dose_200_retained','dose_200_loss','dose_400_retained')
RULE='Lowest numeric seed with E200-loss regrowth at both timesteps, E200-retained residual at fine timestep, and E400-retained extinction at both timesteps. Outcome-conditioned illustration, not an unselected replicate.'

def select_seed(rows):
 lookup={(r['condition'],r['seed'],r['dt']):r for r in rows};eligible=[]
 for seed in SEEDS:
  try:
   matched=all(lookup['dose_200_loss',seed,dt]['classification']['outcome']=='regrowth_after_response' for dt in DTS)
   matched=matched and lookup['dose_200_retained',seed,.05]['classification']['outcome']=='residual_without_observed_regrowth'
   matched=matched and all(lookup['dose_400_retained',seed,dt]['classification']['outcome']=='extinction_without_regrowth' for dt in DTS)
  except KeyError:matched=False
  if matched:eligible.append(seed)
 require(eligible,'No qualifying matched illustration; do not change selection to manufacture one')
 return min(eligible),eligible

def verify_core(folder,original):
 for name,sha in original['audit']['hashes'].items():require(digest(folder/name)==sha,'Frame rerun changed original evidence: '+name)
 return list(original['audit']['hashes'])

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('output',type=Path);p.add_argument('--executable',required=True,type=Path);a=p.parse_args();rows,folders,summary=check_campaign(a.campaign);seed,eligible=select_seed(rows);exe=a.executable.resolve(strict=True);original_manifest=json.loads((a.campaign/'manifest.json').read_text());require(digest(exe)==original_manifest['identity']['engine_sha256'],'Need original study executable');a.output.mkdir(parents=True,exist_ok=False)
 lookup={(r['condition'],r['seed'],r['dt']):r for r in rows};manifest={'status':'running','synthetic':True,'calibrated':False,'seed':seed,'dt':.05,'selection_rule':RULE,'outcome_conditioned_selection':True,'eligible_seeds':eligible,'panels':list(PANELS),'campaign_manifest_sha256':digest(a.campaign/'manifest.json'),'engine_sha256':digest(exe),'preparer_sha256':digest(Path(__file__))};atomic_json(a.output/'manifest.json',manifest)
 def run(condition):
  settings=CONDITIONS[condition];folder=a.output/condition;command=[str(exe),str(folder),str(seed),str(settings['division']),str(settings['loss']),'.05','720','1','v2',str(settings['effectors'])];proc=subprocess.run(command,capture_output=True,text=True);(a.output/(condition+'.log')).write_text(proc.stdout+proc.stderr);require(proc.returncode==0,'Frame rerun failed: '+condition);original=lookup[condition,seed,.05];matched=verify_core(folder,original);current=inspect(folder,condition,seed,.05,720.);require(current['classification']==original['classification'],'Frame rerun changed classification');return {'condition':condition,'matching_core_files':matched,'result':current}
 try:
  results=[]
  with ThreadPoolExecutor(max_workers=3) as pool:
   for future in as_completed([pool.submit(run,c) for c in PANELS]):r=future.result();results.append(r);print('Audited frame rerun: '+r['condition'],flush=True)
  results.sort(key=lambda r:PANELS.index(r['condition']));atomic_json(a.output/'cases.json',results);manifest.update(status='complete',verified_cases=len(results));atomic_json(a.output/'manifest.json',manifest);print(a.output)
 except BaseException as error:manifest.update(status='failed',error=str(error));atomic_json(a.output/'manifest.json',manifest);raise
if __name__=='__main__':main()
