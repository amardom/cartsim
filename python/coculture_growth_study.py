"""Small predeclared synthetic proliferation sensitivity; not ALL calibration."""
import argparse,itertools,json,math,statistics,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from study_support import atomic_json, digest
from study_support import bootstrap_mean_ci
from study_support import write_csv
from validate_coculture_growth import validate
from validate_coculture import read

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--executable',type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();exe=args.executable.resolve(strict=True);out.mkdir(parents=True,exist_ok=False)
    root=Path(__file__).resolve().parents[1];rates=(0.,math.log(2)/240,math.log(2)/120);seeds=tuple(range(8000,8016))
    sources=[*root.glob('src/coculture*.cpp'),*root.glob('include/cartffront/coculture*.hpp'),root/'include/cartffront/coculture_pair.hpp',root/'CMakeLists.txt',
        *[root/'python'/n for n in ('coculture_growth_study.py', 'validate_coculture_growth.py', 'validate_coculture.py', 'study_support.py')]]
    manifest=dict(status='running',rates=rates,seeds=seeds,calibrated=False,engine_sha256=digest(exe),sources={str(p.relative_to(root)):digest(p) for p in sources})
    atomic_json(out/'manifest.json',manifest)
    def run(case):
        rate,seed=case;folder=out/f'g{rate}_seed{seed}'
        subprocess.run([str(exe),str(folder),'--seed',str(seed),'--null-count','20','--division',str(rate)],check=True,capture_output=True)
        audit=validate(folder);last=read(folder/'counts.csv')[-1]
        row=dict(rate=rate,seed=seed,alive=audit['alive'],births=int(last.get('births',0)),killed=audit['killed'],alive_null=int(last['alive_null']))
        return row,audit['hashes']
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:done=list(pool.map(run,itertools.product(rates,seeds)))
        rows=[r for r,h in done];keyed={(r['rate'],r['seed']):r for r in rows};summary=[]
        for rate in rates:
            values=[keyed[rate,seed]['alive']-keyed[0.,seed]['alive'] for seed in seeds];low,high=bootstrap_mean_ci(values)
            summary.append(dict(division_per_min=rate,pure_birth_doubling_min=math.log(2)/rate if rate else None,
                mean_alive=statistics.fmean(keyed[rate,s]['alive'] for s in seeds),
                mean_births=statistics.fmean(keyed[rate,s]['births'] for s in seeds),
                mean_killed=statistics.fmean(keyed[rate,s]['killed'] for s in seeds),
                mean_alive_null_descendants=statistics.fmean(keyed[rate,s]['alive_null'] for s in seeds),
                alive_change_mean=statistics.fmean(values),ci95_low=low,ci95_high=high))
        write_csv(out/'cases.csv',rows);write_csv(out/'summary.csv',summary)
        lines=['# Synthetic proliferation sensitivity','',
            '| Pure-birth doubling min | Mean alive | Mean births | Mean killed | Alive change vs no division | Paired 95% MC interval |',
            '|---|---:|---:|---:|---:|---:|']
        for r in summary:
            lines.append(f"| {r['pure_birth_doubling_min']} | {r['mean_alive']:.3f} | {r['mean_births']:.3f} | {r['mean_killed']:.3f} | {r['alive_change_mean']:.3f} | [{r['ci95_low']:.3f}, {r['ci95_high']:.3f}] |")
        lines+=['','48 synthetic cases, 16 fixed paired seeds; rates are illustrative, not measured ALL growth.',
                'Initial targets + births = alive + killed. More killings can coexist with more survivors when targets proliferate.',
                'No effector expansion, carrying capacity, cell-cycle age or antigen evolution. Pointwise intervals describe Monte Carlo variation only.']
        (out/'report.md').write_text('\n'.join(lines)+'\n')
        manifest.update(status='complete',cases=48,outputs={f"g{r['rate']}_seed{r['seed']}":h for r,h in done})
    except BaseException as exc:manifest.update(status='failed',error=str(exc));raise
    finally:atomic_json(out/'manifest.json',manifest)
    print((out/'report.md').read_text())

if __name__=='__main__':main()
