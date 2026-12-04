"""Fixed small 3D demonstration and paired timestep diagnostic; synthetic only."""
import argparse,json,subprocess,xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from study_support import digest
from validate_coculture import read,require
from validate_demo import read as read_vtp
SCENARIOS={'reference':(6.,1.),'reduced_motility':(1.5,1.),'lower_elimination':(6.,.25)}
SEEDS=list(range(7300,7308))

def audit(folder,frames):
    require((folder/'complete.txt').read_text().strip()=='status=complete','Incomplete spatial run')
    rows=read(folder/'counts.csv');meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines());dt=float(meta['dt_min'])
    require(len(rows)==round(120/dt)+1,'Missing integration rows');previous=200
    for i,row in enumerate(rows):
        a,d,r=[int(row[k]) for k in ('alive','dead','removed')]
        require(a+d+r==200 and 0<=a<=previous and d>=0 and r>=0,'Population conservation or irreversibility failure');previous=a
        require(abs(float(row['time_min'])-i*dt)<1e-9,'Invalid time')
        require(0<=float(row['live_contact_min'])<=20*i*dt+1e-7,'Contact budget failure')
    report={'final':rows[-1],'frames_checked':0}
    if frames:
        entries=ET.parse(folder/'cells.pvd').findall('./Collection/DataSet');previous_ids=set(range(200));states={};initial=None;min_gap=1e9
        for entry in entries:
            xyz,a=read_vtp(folder/entry.attrib['file']);ids=a['cell_id'].astype(int);target=a['cell_type']==0;cart=~target
            require(len(set(ids))==len(ids) and set(ids[cart])==set(range(200,220)),'Frame identity error')
            require(np.isfinite(xyz).all() and np.all(a['radius_um']>0),'Invalid geometry')
            if initial is None:initial=xyz[target].copy()
            present=set(ids[target]);require(present<=previous_ids,'Target reappeared');previous_ids=present
            for ident,state in zip(ids[target],a['cell_state'][target]):
                require(state>=states.get(ident,0),'Death reversed');states[ident]=state
            require(np.allclose(xyz[target],initial[ids[target]],atol=1e-12,rtol=0),'Static target moved')
            gaps=np.linalg.norm(xyz[cart,None,:]-xyz[None,target,:],axis=2)-a['radius_um'][cart,None]-a['radius_um'][None,target]
            if gaps.size:min_gap=min(min_gap,float(gaps.min()));require(float(gaps.min())>=-1e-8,'Effector-target overlap')
            t=float(entry.attrib['timestep']);row=rows[round(t/dt)]
            require(int(row['alive'])==int(np.sum(target&(a['cell_state']==0))) and int(row['dead'])==int(np.sum(target&(a['cell_state']==1))),'Frame counts differ')
        report.update(frames_checked=len(entries),minimum_surface_gap_um=min_gap)
    report['hashes']={p.name:digest(p) for p in folder.iterdir() if p.is_file()}
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--executable',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);(out/'cases').mkdir();exe=a.executable.resolve(strict=True)
    root=Path(__file__).resolve().parents[1];sources=[*root.glob('src/*.cpp'),*root.glob('include/cartffront/*.hpp'),root/'python/spatial_patch_campaign.py',root/'python/study_support.py',root/'python/validate_demo.py',root/'CMakeLists.txt']
    manifest={'status':'planned','calibrated':False,'scenarios':SCENARIOS,'seeds':SEEDS,'dt_values':[.05,.025],'duration_min':120,'workers':4,'frames_seed':7300,'engine_sha256':digest(exe),'sources':{str(f.relative_to(root)):digest(f) for f in sources},'scope':'Static synthetic target patch; open domain; no anatomical marrow model; reduced speed does not guarantee fewer contacts'}
    mp=out/'manifest.json';mp.write_text(json.dumps(manifest,indent=2)+'\n')
    def run(case):
        scenario,seed,dt=case;speed,kill=SCENARIOS[scenario];frames=seed==7300 and dt==.05;folder=out/'cases'/f'{scenario}_{seed}_dt{dt}'
        proc=subprocess.run([str(exe),str(folder),str(seed),str(speed),str(kill),str(dt),str(int(frames))],capture_output=True,text=True);require(proc.returncode==0,proc.stderr)
        report=audit(folder,frames);return dict(scenario=scenario,seed=seed,dt_min=dt,folder=folder.name,audit=report)
    cases=[(s,seed,dt) for s in SCENARIOS for seed in SEEDS for dt in (.05,.025)]
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(run,cases))
    summary={}
    for scenario in SCENARIOS:
        group=[r for r in results if r['scenario']==scenario];coarse=[r for r in group if r['dt_min']==.05];fine=[r for r in group if r['dt_min']==.025]
        differences=[int(b['audit']['final']['alive'])-int(a['audit']['final']['alive']) for a,b in zip(coarse,fine)]
        summary[scenario]={'mean_alive_120_min':float(np.mean([int(r['audit']['final']['alive']) for r in coarse])),
            'mean_contact_minutes':float(np.mean([float(r['audit']['final']['live_contact_min']) for r in coarse])),
            'mean_outside_initial_box':float(np.mean([int(r['audit']['final']['outside_initial_box']) for r in coarse])),
            'paired_dt_half_alive_differences':differences,'mean_paired_dt_half_alive_difference':float(np.mean(differences)),
            'mean_absolute_paired_dt_half_alive_difference':float(np.mean(np.abs(differences)))}
    (out/'audit.json').write_text(json.dumps(results,indent=2)+'\n');(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');manifest.update(status='complete',verified_cases=len(results));mp.write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
