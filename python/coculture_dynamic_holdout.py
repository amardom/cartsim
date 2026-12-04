"""Synthetic dynamic fit/predict/reveal with separate growth and survival controls."""
import argparse,json,math,random,statistics,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from study_support import atomic_json, digest
from coculture_dynamic_fit import read_statistics,fit_dynamic
from coculture_holdout import prediction_summary,score
from validate_coculture_growth import validate
from validate_coculture import require

def simulate(exe,folder,seed,targets,effectors,rates):
    command=[str(exe),str(folder),'--seed',str(seed),'--targets',str(targets),'--effectors',str(effectors),'--null-count',str(20 if targets else 0)]
    for name,value in rates.items():command.extend(['--'+name,str(value)])
    subprocess.run(command,check=True,capture_output=True,text=True)
    return validate(folder)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path);parser.add_argument('--executable',type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();exe=args.executable.resolve(strict=True);out.mkdir(parents=True,exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    for name in ('growth_controls','loss_controls','calibration','prediction','heldout'):(out/name).mkdir()
    names=('coculture_dynamic_fit.py', 'coculture_dynamic_holdout.py', 'coculture_holdout.py', 'coculture_identifiability.py', 'validate_coculture_growth.py', 'validate_coculture.py', 'study_support.py')
    files=[*root.glob('src/coculture*.cpp'),*root.glob('include/cartffront/coculture*.hpp'),root/'CMakeLists.txt',*[root/'python'/n for n in names]]
    manifest=dict(status='running',stage='calibration',scope='Synthetic dynamic populations, known q and exact histories; no biological validation',
        engine_sha256=digest(exe),source_sha256={str(p.relative_to(root)):digest(p) for p in files})
    atomic_json(out/'manifest.json',manifest)
    truth=dict(beta=1000.,kill=1.,detach=1.,division=math.log(2)/120,loss=math.log(2)/120)
    try:
        groups=[('growth_controls',range(10000,10008),200,0),('loss_controls',range(11000,11008),0,20),('calibration',range(12000,12016),200,20)]
        for name,seeds,n,e in groups:
            with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(lambda s:simulate(exe,out/name/str(s),s,n,e,truth),seeds))
        strata=[];hashes={};cal_alive=[]
        for name,seeds,n,e in groups:
            stats=[]
            for seed in seeds:
                s,a=read_statistics(out/name/str(seed));stats.append(s);hashes[f'{name}/{seed}']=a['hashes']
                if name=='calibration':cal_alive.append(a['alive'])
            strata.append(stats)
        fit=fit_dynamic(*strata);rng=random.Random(101234)
        draws=[fit_dynamic(*[rng.choices(group,k=len(group)) for group in strata]) for _ in range(64)]
        atomic_json(out/'fit.json',dict(fit=fit,draws=draws,calibration_hashes=hashes,
            strata='Growth and loss from separate controls; encounter/killing/separation from coculture',known_recognition=True))
        manifest['stage']='prediction';atomic_json(out/'manifest.json',manifest)
        seeds=list(range(13000,13128))
        with ThreadPoolExecutor(max_workers=4) as pool:
            predictions=list(pool.map(lambda item:simulate(exe,out/'prediction'/str(item[0]),item[0],200,40,draws[item[1]//2]),[(s,i) for i,s in enumerate(seeds)]))
        frozen=dict(target_prediction=prediction_summary([a['alive'] for a in predictions]),
            effector_prediction=prediction_summary([a['alive_effectors'] for a in predictions]),
            prediction_hashes={str(s):a['hashes'] for s,a in zip(seeds,predictions)},
            fit_sha256=digest(out/'fit.json'),engine_sha256=digest(exe),sources=manifest['source_sha256'],
            known_q=True,heldout_generated=False,heldout_read=False,
            comparator_target_alive=statistics.fmean(cal_alive),engineering_target_mae_limit=15.)
        atomic_json(out/'frozen_prediction.json',frozen);frozen_sha=digest(out/'frozen_prediction.json')
        manifest.update(stage='reveal',frozen_prediction_sha256=frozen_sha);atomic_json(out/'manifest.json',manifest)
        require(not any((out/'heldout').iterdir()),'Held-out outcomes existed before freeze')
        test_seeds=list(range(14000,14016))
        with ThreadPoolExecutor(max_workers=4) as pool:heldout=list(pool.map(lambda s:simulate(exe,out/'heldout'/str(s),s,200,40,truth),test_seeds))
        require(digest(out/'frozen_prediction.json')==frozen_sha,'Frozen predictions changed')
        target=score(frozen['target_prediction'],[a['alive'] for a in heldout],frozen['comparator_target_alive'])
        ep=frozen['effector_prediction'];evalues=[a['alive_effectors'] for a in heldout]
        effector=dict(observed=evalues,mean=statistics.fmean(evalues),mae=statistics.fmean(abs(ep['mean']-v) for v in evalues),
                      inside=sum(ep['low']<=v<=ep['high'] for v in evalues))
        result=dict(target=target,effector=effector,frozen_sha256=frozen_sha,
                    heldout_hashes={str(s):a['hashes'] for s,a in zip(test_seeds,heldout)})
        atomic_json(out/'evaluation.json',result)
        p=frozen['target_prediction'];lines=['# Dynamic synthetic fit/predict/reveal','',
            f"Target prediction: mean {p['mean']:.3f}, predictive interval [{p['low']}, {p['high']}].",
            f"Held-out target mean {target['observed_mean']:.3f}; MAE {target['mae_cells']:.3f}; interval inclusion {target['inside_predictive_interval']}/16.",
            f"Living effector prediction: mean {ep['mean']:.3f}, interval [{ep['low']}, {ep['high']}]; observed mean {effector['mean']:.3f}, MAE {effector['mae']:.3f}.",
            f"Predeclared illustrative target-count MAE <=15 met: {target['engineering_target_met']}.",'',
            'Same-model synthetic controls, known q and exact histories. Prediction saved before generating held-out outcomes.',
            'Control-rate transfer is true by construction here; it remains an experimental hypothesis. No biological validation, growth/loss robustness to missing events, or clinical relapse prediction.']
        (out/'report.md').write_text('\n'.join(lines)+'\n');manifest.update(status='complete',stage='evaluated')
    except BaseException as exc:manifest.update(status='failed',error=str(exc));raise
    finally:atomic_json(out/'manifest.json',manifest)
    print((out/'report.md').read_text())

if __name__=='__main__':main()
