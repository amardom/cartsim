"""Collect GCC gcov JSON coverage for repository src/*.cpp only."""
import argparse,gzip,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('build',type=Path);p.add_argument('output',type=Path);a=p.parse_args();root=Path(__file__).resolve().parents[1];out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
 objects=sorted(a.build.resolve().rglob('*.gcno'))
 if not objects:raise ValueError('No instrumented GCC objects')
 for obj in objects:subprocess.run(['gcov','--json-format','--branch-probabilities','--branch-counts',str(obj)],cwd=out,check=True,capture_output=True,text=True)
 files={}
 for path in sorted(out.glob('*.gcov.json.gz')):
  data=json.loads(gzip.decompress(path.read_bytes()))
  for file in data['files']:
   source=Path(file['file']);source=source if source.is_absolute() else Path(data['current_working_directory'])/source
   if source.parent!=root/'src' or source.suffix!='.cpp':continue
   record=files.setdefault(source.name,{'lines':{},'branches':[]})
   for line in file['lines']:
    if line['line_number']>0:record['lines'][line['line_number']]=max(record['lines'].get(line['line_number'],0),line['count'])
    record['branches']+=line.get('branches',[])
 rows=[]
 for name,record in sorted(files.items()):
  lines=record['lines'];branches=record['branches'];rows.append({'file':'src/'+name,'lines_total':len(lines),'lines_hit':sum(c>0 for c in lines.values()),'branches_total':len(branches),'branches_hit':sum(b['count']>0 for b in branches),'missing_lines':[n for n,c in sorted(lines.items()) if c==0]})
 def total(group):
  result={key:sum(r[key] for r in group) for key in ('lines_total','lines_hit','branches_total','branches_hit')};result['line_percent']=100*result['lines_hit']/result['lines_total'] if result['lines_total'] else None;result['branch_percent']=100*result['branches_hit']/result['branches_total'] if result['branches_total'] else None;return result
 drivers={'src/main.cpp','src/coculture_main.cpp','src/spatial_patch_main.cpp','src/antigen_patch_main.cpp'}
 result={'scope':'GCC-reported src/*.cpp executable lines and branch edges, including compiler exception edges; excludes headers, tests and dependencies','totals':total(rows),'core':total([r for r in rows if r['file'] not in drivers]),'drivers':total([r for r in rows if r['file'] in drivers]),'files':rows};(out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2));print('Missing core lines:',{r['file']:r['missing_lines'] for r in rows if r['file'] not in drivers and r['missing_lines']})
if __name__=='__main__':main()
