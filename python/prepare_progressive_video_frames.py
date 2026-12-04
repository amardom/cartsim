"""Export denser REAL solver snapshots; only the output predicate is patched.

Tracked simulation drivers, study design and core library are not changed.
Original core files and every previously exported snapshot must match bytes.
"""
import argparse,json,re,subprocess
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from study_support import digest,atomic_json
from validate_coculture import require
from antigen_campaign_validation import check_campaign as check_antigen
from report_spatial_dose import check_campaign as check_dose
from prepare_spatial_dose_video import PANELS,RULE,select_seed
from spatial_dose_study import CONDITIONS,inspect
from validate_antigen_patch import validate as audit_antigen

def patch_export_driver(source, kind):
    """Change only the known export expressions, tolerating C++ whitespace."""
    predicate = r'step\s*%\s*stride\s*==\s*0\s*\|\|\s*step\s*==\s*steps'
    require(len(re.findall(predicate, source)) == 1,
            'Unexpected export predicate; refuse unsafe patch')
    patched = '#include "cartffront/video_export.hpp"\n' + re.sub(
        predicate, 'cartffront::dense_video_frame_due(step, steps, dt, stride)', source)
    if kind == 'dose':
        cadence = r'std::round\(\s*2\.\s*/\s*dt\s*\)'
        require(len(re.findall(cadence, patched)) == 1,
                'Unexpected dose export stride')
        patched = re.sub(cadence, 'std::round(.25 / dt)', patched)
    return patched

def compile_exporter(root,kind,out):
 name='spatial_regrowth_main.cpp' if kind=='dose' else 'antigen_patch_main.cpp';original=root/'src'/name;source=original.read_text(encoding='utf-8-sig')
 patched=patch_export_driver(source,kind)
 original_copy=out/(kind+'_original.cpp');original_copy.write_bytes(original.read_bytes());generated=out/(kind+'_dense.cpp');generated.write_text(patched);exe=out/(kind+'_dense_export');library=root/'build-spatial-release/libcartffront_core.a';command=['g++','-std=c++20','-O3','-DNDEBUG','-I',str(root/'include'),str(generated),str(library),'-o',str(exe)];proc=subprocess.run(command,capture_output=True,text=True);(out/(kind+'_compile.log')).write_text(proc.stdout+proc.stderr);require(proc.returncode==0,'Dense exporter compilation failed')
 return exe,{'original_driver_sha256':digest(original),'source_snapshot_sha256':digest(original_copy),'generated_source_sha256':digest(generated),'header_sha256':digest(root/'include/cartffront/video_export.hpp'),'core_library_sha256':digest(library),'exporter_sha256':digest(exe),'compile_command':command,'compiler_version':subprocess.check_output(['g++','--version'],text=True).splitlines()[0],'change':'Only frame emission frequency; solver cadence and physics untouched'}

def verify_original_files(new,hashes):
 names=[]
 for name,sha in hashes.items():
  if name=='cells.pvd':continue # The index intentionally includes additional real states.
  require(digest(new/name)==sha,'Dense export changed original output: '+name);names.append(name)
 return names

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('dose_campaign',type=Path);p.add_argument('antigen_campaign',type=Path);p.add_argument('output',type=Path);a=p.parse_args();root=Path(__file__).resolve().parents[1];dose_rows,dose_folders,dose_summary=check_dose(a.dose_campaign);antigen=check_antigen(a.antigen_campaign);seed,eligible=select_seed(dose_rows);a.output.mkdir(parents=True,exist_ok=False)
 dose_dir=a.output/'dose';dose_dir.mkdir();antigen_dir=a.output/'antigen';antigen_dir.mkdir();(antigen_dir/'cases').mkdir();bins=a.output/'exporters';bins.mkdir()
 dose_exe,dose_build=compile_exporter(root,'dose',bins);antigen_exe,antigen_build=compile_exporter(root,'antigen',bins)
 dose_manifest={'status':'running','seed':seed,'dt':.05,'eligible_seeds':eligible,'selection_rule':RULE,'outcome_conditioned_selection':True,'panels':list(PANELS),'campaign_manifest_sha256':digest(a.dose_campaign/'manifest.json'),'dense_solver_states':True,'cadence':'Every solver step (0.05 min) through 60 min; 0.25-min states afterward','build':dose_build};atomic_json(dose_dir/'manifest.json',dose_manifest)
 antigen_manifest={'status':'running','seed':7300,'dt':.05,'mixture':'balanced','campaign_manifest_sha256':digest(a.antigen_campaign/'manifest.json'),'dense_solver_states':True,'cadence':'Every solver step (0.05 min) through 60 min; 0.25-min states afterward','build':antigen_build};atomic_json(antigen_dir/'manifest.json',antigen_manifest)
 original={(r['condition'],r['seed'],r['dt']):r for r in dose_rows};antigen_original={r['strategy']:r for r in antigen['rows'] if r['mixture']=='balanced' and r['seed']==7300 and r['dt']==.05}
 def run(kind,c):
  if kind=='dose':
   folder=dose_dir/c;settings=CONDITIONS[c];command=[str(dose_exe),str(folder),str(seed),str(settings['division']),str(settings['loss']),'.05','720','1','v2',str(settings['effectors'])]
  else:folder=antigen_dir/'cases'/f'balanced_{c}_7300_dt0.05';command=[str(antigen_exe),str(folder),c,'7300','107300','.05','120','1']
  proc=subprocess.run(command,capture_output=True,text=True);(a.output/(kind+'_'+c+'.log')).write_text(proc.stdout+proc.stderr);require(proc.returncode==0,'Dense rerun failed '+kind+' '+c)
  if kind=='dose':
   old=original[c,seed,.05];matched=verify_original_files(folder,old['audit']['hashes']);result=inspect(folder,c,seed,.05,720.);require(result['classification']==old['classification'],'Classification changed');row={'condition':c,'matching_core_files':matched,'result':result}
  else:
   old=antigen_original[c];matched=verify_original_files(folder,old['audit']['hashes']);result=audit_antigen(folder);row={'strategy':c,'matching_original_files':matched,'audit':result}
  print('Audited dense states: '+kind+' '+c,flush=True);return kind,row
 try:
  results={'dose':[],'antigen':[]}
  with ThreadPoolExecutor(max_workers=3) as pool:
   for f in as_completed([pool.submit(run,'dose',c) for c in PANELS]+[pool.submit(run,'antigen',s) for s in ('A','B','OR')]):kind,row=f.result();results[kind].append(row)
  results['dose'].sort(key=lambda r:PANELS.index(r['condition']));results['antigen'].sort(key=lambda r:('A','B','OR').index(r['strategy']));atomic_json(dose_dir/'cases.json',results['dose']);atomic_json(antigen_dir/'cases.json',results['antigen']);dose_manifest.update(status='complete');antigen_manifest.update(status='complete');atomic_json(dose_dir/'manifest.json',dose_manifest);atomic_json(antigen_dir/'manifest.json',antigen_manifest);print(a.output)
 except BaseException as error:
  for folder,m in ((dose_dir,dose_manifest),(antigen_dir,antigen_manifest)):m.update(status='failed',error=str(error));atomic_json(folder/'manifest.json',m)
  raise
if __name__=='__main__':main()
