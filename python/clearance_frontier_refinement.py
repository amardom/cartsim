"""Additional temporal refinement of the central spatial campaign; same fixed seeds."""
import argparse,json,itertools,time,math
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import clearance_frontier_study as study
from study_support import digest, atomic_json, coordinator_lock
from study_support import write_csv

PAIR=(.00625,.003125)

def refinement_pair(coarse, fine):
    if not all(math.isfinite(x) for x in (coarse,fine)) or not coarse>fine>0:
        raise ValueError("Need ordered finite positive coarse/fine timesteps")
    return coarse,fine

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--executable',type=Path,required=True);parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--coarse-dt',type=float,default=PAIR[0])
    parser.add_argument('--fine-dt',type=float,default=PAIR[1])
    args=parser.parse_args()
    pair=refinement_pair(args.coarse_dt,args.fine_dt)
    if args.workers<1:parser.error('Need >=1 worker')
    ref=args.reference.resolve(strict=True);exe=args.executable.resolve(strict=True);out=args.output.resolve()
    old=json.loads((ref/'manifest.json').read_text());root=Path(__file__).resolve().parents[1]
    if old['status']!='complete' or old['identity']['engine_sha256']!=digest(exe):raise ValueError('Incomplete reference or changed engine')
    # Analysis can evolve; simulation sources and binary must match original cases.
    for name,sha in old['identity']['source_sha256'].items():
        if name.startswith(('src/','include/')) or name=='CMakeLists.txt':
            if digest(root/name)!=sha:raise ValueError('Simulation sources changed')
    seeds=old['identity']['seeds']
    design=old['identity']
    if 'scales' not in design or 'rates' not in design:
        parent_manifest=Path(design['reference'])/'manifest.json'
        if digest(parent_manifest)!=design['reference_manifest_sha256']:
            raise ValueError('Reference ancestry changed')
        design=json.loads(parent_manifest.read_text())['identity']
    if tuple(design['scales'])!=study.SCALES or tuple(design['rates'])!=study.RATES or pair[0] not in old['identity']['dts']:
        raise ValueError('Reference design mismatch')
    identity=dict(reference_manifest_sha256=digest(ref/'manifest.json'),reference=str(ref),engine_sha256=digest(exe),
        seeds=seeds,scales=list(study.SCALES),rates=list(study.RATES),dts=list(pair),source_sha256={str(p.relative_to(root)):digest(p) for pattern in
            ('python/*.py','src/*.cpp','include/cartffront/*.hpp','CMakeLists.txt') for p in root.glob(pattern)})
    if not args.resume:out.mkdir(parents=True,exist_ok=False)
    elif not (out/'manifest.json').exists():raise ValueError('No refinement campaign')
    with coordinator_lock(out):
        mp=out/'manifest.json'
        if args.resume and json.loads(mp.read_text())['identity']!=identity:raise ValueError('Changed refinement source/design')
        manifest=dict(identity=identity,status='running',workers=args.workers,
            reason='Temporal verification of reference campaign; preserve all previous results',
            stopping='One additional halving, same seed cohort; report remaining failures without changing tolerance',calibrated=False)
        atomic_json(mp,manifest);rows=[];started=time.monotonic()
        try:
            for scale,rate,seed in itertools.product(study.SCALES,study.RATES,seeds):
                case=(scale,rate,seed,pair[0])
                checkpoint=ref/'cases'/f'scale_{scale}_rate_{rate}_seed_{seed}_dt_{pair[0]}'/'complete.json'
                if not checkpoint.exists():raise ValueError('Missing reference checkpoint; no new work allowed in reference')
                rows.append(study.execute(exe,ref,case))
            print(f'Revalidated {len(rows)} reference cases',flush=True)
            cases=[(scale,rate,seed,pair[1]) for scale,rate,seed in itertools.product(study.SCALES,study.RATES,seeds)]
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                futures=[pool.submit(study.execute,exe,out,case) for case in cases]
                for n,future in enumerate(as_completed(futures),1):
                    rows.append(future.result())
                    if n%32==0:print(f'Verified {n}/{len(cases)} new fine-step cases',flush=True)
            rows.sort(key=lambda r:(r['scale'],r['rate'],r['seed'],r['dt']))
            contrasts,numerical,pairs=study.analyze(rows,seeds,dts=pair)
            for name,data in [('cases',rows),('contrasts',contrasts),('numerical_controls',numerical),('paired_effects',pairs)]:write_csv(out/(name+'.csv'),data)
            study.plot(contrasts,numerical,out/'central_question.png',dts=pair)
            failed=[r for r in numerical if not r['inside_target']]
            report=['# Central clearance question: additional temporal refinement','',
                f'{len(seeds)} unchanged paired blocks, {len(cases)} new dt={pair[1]:g} min cases and {len(cases)} revalidated dt={pair[0]:g} cases. Previous campaigns preserved.',
                '', '| Full removal time (min) | Mean extra kills, rate 1 to 4 | Paired 95% interval | Mean gain lost vs immediate | Paired 95% interval |',
                '|---|---:|---:|---:|---:|']
            for r in contrasts:
                if r['dt']==pair[-1]:report.append(f"| {r['full_removal_min']:g} | {r['gain_mean']:.3f} | [{r['gain_ci95_low']:.3f}, {r['gain_ci95_high']:.3f}] | {r['attenuation_mean']:.3f} | [{r['attenuation_ci95_low']:.3f}, {r['attenuation_ci95_high']:.3f}] |")
            report+=['',f'Numerical checks outside the unchanged +/-1-cell interval target: {len(failed)}/{len(numerical)}.']
            report+=[str(r) for r in failed]
            report+=['', 'Fixed 30-min horizon; all targets recognizable. Prescribed full removal time is not observed pore-opening time. Rates are per minute of contact. Intervals are paired, pointwise Monte Carlo bootstrap intervals conditional on synthetic model assumptions, not biological uncertainty.',
                '', 'An additional finite refinement checks the declared target; it is not a general convergence proof. Any residual failure remains explicit. No seed-count increase or tolerance relaxation. No GSU fluorescence parameter enters the spatial model.',
                '', 'The question addressed is reduction of a finite 1-to-4 contact-rate benefit by persistent excluded volume. No asymptotic plateau, clinical threshold or validated gastric clearance is established.']
            (out/'report.md').write_text('\n'.join(report)+'\n')
            manifest.update(status='complete',new_cases=len(cases),reused_cases=len(cases),
                numerical_checks_outside_target=len(failed),wall_seconds=time.monotonic()-started)
        except BaseException as exc:manifest.update(status='failed',error=str(exc));raise
        finally:atomic_json(mp,manifest)
        print((out/'report.md').read_text())

if __name__=='__main__':main()
