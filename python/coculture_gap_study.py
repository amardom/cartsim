"""Retrospective synthetic observation-gap stress test; not fresh blinded validation."""
import argparse,json,random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from study_support import atomic_json, digest
from coculture_holdout import CAL_SEEDS,TEST_SEEDS,pool_fit,prediction_summary,score,simulate
from coculture_observation import make_observation,observed_statistics
from validate_coculture import validate,require

FRACTIONS=(1.,.5,.1,.01,.001,0.)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--executable',type=Path,required=True);args=parser.parse_args()
    source=args.source.resolve(strict=True);out=args.output.resolve();exe=args.executable.resolve(strict=True)
    require(json.loads((source/'manifest.json').read_text())['status']=='complete','Incomplete source')
    out.mkdir(parents=True,exist_ok=False)
    root=Path(__file__).resolve().parents[1]
    names=('coculture_gap_study.py', 'coculture_observation.py', 'coculture_holdout.py', 'coculture_identifiability.py', 'validate_coculture.py', 'study_support.py')
    manifest=dict(status='running',scope='Retrospective same-model stress test with exact visible-window snapshots',
        fractions=FRACTIONS,source_manifest_sha256=digest(source/'manifest.json'),engine_sha256=digest(exe),
        analysis_sha256={name:digest(root/'python'/name) for name in names})
    atomic_json(out/'manifest.json',manifest);levels=[]
    try:
        for level,fraction in enumerate(FRACTIONS):
            folder=out/f'visibility_{fraction}';folder.mkdir();stats=[]
            for seed in CAL_SEEDS:
                obs=make_observation(source/'calibration'/str(seed),fraction)
                atomic_json(folder/f'observed_{seed}.json',obs)
                # Reload the observation-only payload: estimator has no source path.
                stats.append(observed_statistics(json.loads((folder/f'observed_{seed}.json').read_text())))
            record=dict(visibility_fraction=fraction,observed_well_minutes=sum(s['observed_duration_min'] for s in stats),
                        observed_events={name:sum(s['counts'][name] for s in stats) for name in ('encounter','killing','separation')},
                        observation_hashes={str(seed):digest(folder/f'observed_{seed}.json') for seed in CAL_SEEDS})
            try:
                fit=pool_fit(stats);rng=random.Random(91234)
                draws=[pool_fit(rng.choices(stats,k=len(stats))) for _ in range(64)]
            except ValueError as error:
                record.update(status='unavailable',reason=str(error));levels.append(record);continue
            seeds=list(range(6000+level*128,6000+(level+1)*128))
            with ThreadPoolExecutor(max_workers=4) as pool:
                audits=list(pool.map(lambda item:simulate(exe,source/'known_synthetic_targets.csv',folder/str(item[0]),40,item[0],draws[item[1]//2]),[(seed,i) for i,seed in enumerate(seeds)]))
            record.update(status='predicted',fit=fit,prediction=prediction_summary([a['alive'] for a in audits]),
                          output_hashes={str(seed):a['hashes'] for seed,a in zip(seeds,audits)})
            levels.append(record);print(f'Visibility {fraction:g}: prediction saved',flush=True)
        frozen=dict(levels=levels,scope=manifest['scope'],heldout_previously_seen=True,
                    heldout_read_in_this_run=False,acceptance_mae_cells=15.,
                    input_table_sha256=digest(source/'known_synthetic_targets.csv'))
        atomic_json(out/'frozen_predictions.json',frozen);frozen_sha=digest(out/'frozen_predictions.json')
        # Deliberately do not inspect held-out outcomes until ALL levels are frozen.
        heldout=[validate(source/'heldout'/str(seed)) for seed in TEST_SEEDS]
        comparator=json.loads((source/'frozen_prediction.json').read_text())['comparator_mean_alive']
        results=[]
        for row in levels:
            if row['status']=='predicted':
                results.append(dict(visibility_fraction=row['visibility_fraction'],fit=row['fit'],prediction=row['prediction'],
                                    evaluation=score(row['prediction'],[a['alive'] for a in heldout],comparator)))
            else:results.append(dict(visibility_fraction=row['visibility_fraction'],status='unavailable',reason=row['reason']))
        require(digest(out/'frozen_predictions.json')==frozen_sha,'Predictions changed after reveal')
        atomic_json(out/'evaluation.json',dict(results=results,frozen_sha256=frozen_sha,
            heldout_hashes={str(seed):a['hashes'] for seed,a in zip(TEST_SEEDS,heldout)}))
        lines=['# Synthetic observation-gap stress test','',manifest['scope'],'',
            '| Visible time fraction | Mean prediction | Predictive interval | MAE cells | Inside interval | Engineering target |',
            '|---|---:|---:|---:|---:|---|']
        for row in results:
            if row.get('status')=='unavailable':lines.append(f"| {row['visibility_fraction']:g} | unavailable | no estimate | — | — | not evaluable |")
            else:
                p=row['prediction'];v=row['evaluation']
                lines.append(f"| {row['visibility_fraction']:g} | {p['mean']:.3f} | [{p['low']}, {p['high']}] | {v['mae_cells']:.3f} | {v['inside_predictive_interval']}/16 | {v['engineering_target_met']} |")
        lines+=['','The held-out cohort was already seen in the earlier rehearsal: this is retrospective stress evaluation, not new blind validation.',
                'Snapshots and retained-window events are exact; arbitrary missing contacts, marker delays and informative losses are not modeled.',
                'Known q, constant rates and same-model generation remain assumed. No universal reliability threshold follows from one synthetic cohort.']
        (out/'report.md').write_text('\n'.join(lines)+'\n')
        manifest.update(status='complete',frozen_sha256=frozen_sha)
    except BaseException as exc:manifest.update(status='failed',error=str(exc));raise
    finally:atomic_json(out/'manifest.json',manifest)
    print((out/'report.md').read_text())

if __name__=='__main__':main()
