"""Exercise all four C++ entry points and independently validate their outputs."""
import argparse,json,subprocess
from pathlib import Path
from study_support import atomic_json,digest
from validate_coculture import read,require
from validate_coculture_growth import validate as validate_dynamic
from validate_antigen_patch import validate as validate_antigen
from spatial_patch_campaign import audit as validate_spatial

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('build',type=Path);p.add_argument('output',type=Path);a=p.parse_args();build=a.build.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);records=[]
 designs=[('cartffront',['--duration','.2','--dt','.05','--frame-stride','1']),('coculture_demo',['--targets','4','--effectors','2','--null-count','1','--beta','1000','--volume','1000','--division','.05','--loss','.1','--duration','20','--sample','1']),('spatial_patch_demo',['7300','6','1','.05','1']),('antigen_patch_demo',['OR','7300','107300','.05','1','1'])]
 for exe,flags in designs:
  folder=out/exe;proc=subprocess.run([str(build/exe),str(folder),*flags],capture_output=True,text=True);require(proc.returncode==0,proc.stderr)
  if exe=='coculture_demo':report=validate_dynamic(folder)
  elif exe=='antigen_patch_demo':report=validate_antigen(folder)
  elif exe=='spatial_patch_demo':report=validate_spatial(folder,True)
  else:
   rows=read(folder/'counts.csv');n=sum(int(rows[0][k]) for k in ('alive','dead','removed'));require(all(sum(int(r[k]) for k in ('alive','dead','removed'))==n for r in rows),'Spatial population failure');require((folder/'cells.pvd').exists(),'Missing original spatial frames');report={'population':n,'rows':len(rows)}
  invalid=subprocess.run([str(build/exe)],capture_output=True,text=True);require(invalid.returncode!=0,'Missing arguments accepted')
  records.append({'executable':exe,'executable_sha256':digest(build/exe),'validated':True,'invalid_arguments_rejected':True,'report':report})
 root=Path(__file__).resolve().parents[1];reference=root/'results/cd19_spatial_patch_20261029/cases/reference_7300_dt0.05/counts.csv';regression=None
 if reference.exists():regression=(out/'spatial_patch_demo/counts.csv').read_bytes()==reference.read_bytes();require(regression,'Ordinary-scale spatial reference changed')
 atomic_json(out/'checks.json',{'records':records,'ordinary_spatial_reference_byte_identical':regression});print('Four entry points validated; invalid arguments rejected; ordinary spatial reference unchanged:',regression)
if __name__=='__main__':main()
