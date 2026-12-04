"""Small synthetic engineering pilot; not biological calibration or production study."""
import argparse,csv,hashlib,itertools,json,math,statistics,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from validate_coculture import validate,read

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--executable',type=Path,required=True)
    args=parser.parse_args();exe=args.executable.resolve(strict=True);out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    profiles=[('reference',1,0),('weak_recognition',.25,0),('mixed_null',1,20)]
    cases=[]
    for (name,q,nulls),seed,kill in itertools.product(profiles,range(1900,1904),(1,4)):
        cases.append(dict(name=f'{name}_seed{seed}_kill{kill}',profile=name,q=q,nulls=nulls,seed=seed,kill=kill,beta=1000,effectors=20,sample=1))
    for name,changes in [('zero_encounter',dict(beta=0)),('zero_kill',dict(kill=0)),('all_null',dict(q=0))]:
        c=dict(name=name,profile='control',q=1,nulls=0,seed=1900,kill=1,beta=1000,effectors=20,sample=1);c.update(changes);cases.append(c)
    cases.append(dict(name='cadence_check',profile='cadence',q=1,nulls=20,seed=1900,kill=1,beta=1000,effectors=20,sample=.37))
    manifest=dict(status='running',calibrated=False,seeds=list(range(1900,1904)),workers=4,
        scope='Engineering pilot only; fixed populations, no growth or clinical relapse prediction',
        executable_sha256=digest(exe),cases=cases,source_sha256={str(p.relative_to(root)):digest(p) for p in [*root.glob('include/cartffront/coculture*.hpp'),*root.glob('src/coculture*.cpp'),root/'python/validate_coculture.py',Path(__file__),root/'CMakeLists.txt']})
    mp=out/'manifest.json';mp.write_text(json.dumps(manifest,indent=2)+'\n');started=time.monotonic()
    def run(c):
        folder=out/c['name'];command=[str(exe),str(folder),'--seed',str(c['seed']),'--recognition',str(c['q']),'--null-count',str(c['nulls']),'--kill',str(c['kill']),'--beta',str(c['beta']),'--effectors',str(c['effectors']),'--sample',str(c['sample'])]
        subprocess.run(command,check=True,capture_output=True,text=True);audit=validate(folder)
        return dict(**c,alive=audit['alive'],killed=audit['killed'],events=audit['events'],hashes=audit['hashes'])
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(run,cases))
        for name in ('events.csv','targets.csv'):
            if (out/'mixed_null_seed1900_kill1'/name).read_bytes()!=(out/'cadence_check'/name).read_bytes():raise ValueError('Cadence changed trajectory')
        for a,b in zip(read(out/'mixed_null_seed1900_kill1/effectors.csv'),read(out/'cadence_check/effectors.csv')):
            if (a['effector_id'],a['target_id'])!=(b['effector_id'],b['target_id']):raise ValueError('Cadence changed final partners')
            for key in ('free_min','engaged_min'):
                if not math.isclose(float(a[key]),float(b[key]),rel_tol=1e-10,abs_tol=1e-8):raise ValueError('Cadence changed time budget')
        if any(r['killed'] for r in results if r['profile']=='control'):raise ValueError('Negative control failed')
        summary=[]
        for name,_,_ in profiles:
            for kill in (1,4):
                values=[r['killed'] for r in results if r['profile']==name and r['kill']==kill]
                summary.append(dict(profile=name,kill_per_contact_min=kill,n=len(values),mean_killed=statistics.fmean(values),min_killed=min(values),max_killed=max(values)))
        with (out/'summary.csv').open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=summary[0].keys());writer.writeheader();writer.writerows(summary)
        manifest.update(status='complete',results=results,wall_seconds=time.monotonic()-started,validated_cases=len(results),output_cadence_invariant=True)
    except BaseException as exc:manifest.update(status='failed',error=str(exc));raise
    finally:mp.write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(validated_cases=len(results),wall_seconds=manifest['wall_seconds'],summary=summary),indent=2))
if __name__=='__main__':main()
