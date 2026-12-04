"""Synthetic target growth x effector loss comparison; no clinical parameterization."""
import argparse,itertools,json,math,statistics,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from study_support import atomic_json, digest
from study_support import bootstrap_mean_ci
from study_support import write_csv
from validate_coculture_growth import validate
from validate_coculture import read

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--executable',type=Path,required=True)
    args=parser.parse_args();exe=args.executable.resolve(strict=True);out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    root=Path(__file__).resolve().parents[1];rate=math.log(2)/120;seeds=tuple(range(9000,9016))
    files=[*root.glob('src/coculture*.cpp'),*root.glob('include/cartffront/coculture*.hpp'),root/'CMakeLists.txt',
        *[root/'python'/n for n in ('coculture_loss_study.py', 'validate_coculture_growth.py', 'validate_coculture.py', 'study_support.py')]]
    m=dict(status='running',rate=rate,seeds=seeds,calibrated=False,engine_sha256=digest(exe),sources={str(p.relative_to(root)):digest(p) for p in files})
    atomic_json(out/'manifest.json',m)
    def run(case):
        growth,loss,seed=case;name=f'growth{growth}_loss{loss}_seed{seed}';folder=out/name
        subprocess.run([str(exe),str(folder),'--seed',str(seed),'--null-count','20','--division',str(growth*rate),'--loss',str(loss*rate)],check=True,capture_output=True)
        audit=validate(folder);last=read(folder/'counts.csv')[-1]
        return dict(growth=growth,loss=loss,seed=seed,alive=audit['alive'],killed=audit['killed'],births=int(last.get('births',0)),
                    alive_effectors=int(last.get('alive_effectors',20))),name,audit['hashes']
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:done=list(pool.map(run,itertools.product((0,1),(0,1),seeds)))
        rows=[r for r,n,h in done];keyed={(r['growth'],r['loss'],r['seed']):r for r in rows};summary=[]
        for g,loss in itertools.product((0,1),(0,1)):
            group=[keyed[g,loss,s] for s in seeds]
            diff=[keyed[g,loss,s]['alive']-keyed[g,0,s]['alive'] for s in seeds];low,high=bootstrap_mean_ci(diff)
            summary.append(dict(growth=g,loss=loss,mean_alive=statistics.fmean(r['alive'] for r in group),
                mean_alive_effectors=statistics.fmean(r['alive_effectors'] for r in group),
                mean_births=statistics.fmean(r['births'] for r in group),mean_killed=statistics.fmean(r['killed'] for r in group),
                loss_effect_alive_mean=statistics.fmean(diff),ci95_low=low,ci95_high=high))
        write_csv(out/'cases.csv',rows);write_csv(out/'summary.csv',summary)
        lines=['# Synthetic growth and effector-loss comparison','',
               '| Target growth | Effector loss | Mean alive targets | Mean living effectors | Alive increase from loss | Paired 95% MC interval |',
               '|---|---|---:|---:|---:|---:|']
        for row in summary:
            lines.append(f"| {row['growth']} | {row['loss']} | {row['mean_alive']:.3f} | {row['mean_alive_effectors']:.3f} | {row['loss_effect_alive_mean']:.3f} | [{row['ci95_low']:.3f}, {row['ci95_high']:.3f}] |")
        lines+=['','64 synthetic cases; 16 fixed paired seeds. Growth doubling and effector loss half-life are illustrative 120 min, not measured ALL values.',
                'Effector loss is not exhaustion. No expansion, antigen evolution or molecular immune-coordination mechanism is included.',
                'Intervals quantify pointwise Monte Carlo uncertainty conditional on the model, not biological variability.']
        (out/'report.md').write_text('\n'.join(lines)+'\n')
        m.update(status='complete',cases=64,outputs={n:h for r,n,h in done})
    except BaseException as exc:m.update(status='failed',error=str(exc));raise
    finally:atomic_json(out/'manifest.json',m)
    print((out/'report.md').read_text())

if __name__=='__main__':main()
