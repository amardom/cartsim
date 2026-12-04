"""Within-model synthetic fit/predict/reveal rehearsal; not biological validation."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import statistics
import subprocess
from study_support import atomic_json, digest
from coculture_identifiability import history_statistics,conditional_estimates
from validate_coculture import read,validate,require

CAL_SEEDS=tuple(range(3000,3016))
PRED_SEEDS=tuple(range(4000,4256))
TEST_SEEDS=tuple(range(5000,5016))
LIMIT_CELLS=15.

def pool_fit(stats):
    require(bool(stats),'No calibration wells')
    pooled=dict(counts={name:sum(s['counts'][name] for s in stats) for name in ('encounter','killing','separation')})
    for name in ('encounter_exposure','contact_exposure_min','recognition_weighted_exposure_min'):
        pooled[name]=sum(s[name] for s in stats)
    values=conditional_estimates(pooled)
    require(all(row['estimate'] is not None for row in values.values()),'Unidentifiable rate: zero calibration exposure')
    return {name:row['estimate'] for name,row in values.items()}

def prediction_summary(values):
    require(len(values)>=40,'Predictive ensemble too small for this rehearsal')
    ordered=sorted(values)
    return dict(mean=statistics.fmean(values),low=ordered[int(.025*len(values))],
                high=ordered[int(.975*len(values))],trajectories=len(values))

def score(prediction,observed,comparator):
    require(bool(observed),'No held-out observations')
    errors=[prediction['mean']-value for value in observed]
    mae=statistics.fmean(abs(value) for value in errors)
    return dict(observed=observed,observed_mean=statistics.fmean(observed),
                mean_signed_error=statistics.fmean(errors),mae_cells=mae,
                comparator_mae_cells=statistics.fmean(abs(comparator-value) for value in observed),
                inside_predictive_interval=sum(prediction['low']<=value<=prediction['high'] for value in observed),
                heldout_wells=len(observed),engineering_limit_cells=LIMIT_CELLS,
                engineering_target_met=mae<=LIMIT_CELLS)

def fit_wells(folders):
    stats=[];endpoints=[];hashes={}
    for folder in folders:
        audit=validate(folder)
        meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
        q=[float(row['initial_recognition']) for row in read(folder/'targets.csv')]
        stats.append(history_statistics(q,int(meta['effectors']),float(meta['volume_um3']),float(meta['duration_min']),read(folder/'events.csv')))
        endpoints.append(audit['alive']);hashes[folder.name]=audit['hashes']
    return stats,endpoints,hashes

def simulate(exe,table,folder,effectors,seed,rates):
    subprocess.run([str(exe),str(folder),'--target-table',str(table),'--effectors',str(effectors),
        '--seed',str(seed),'--beta',str(rates['beta_volume_per_min']),
        '--kill',str(rates['kill_per_contact_min']),'--detach',str(rates['detach_per_contact_min'])],
        check=True,capture_output=True,text=True)
    return validate(folder)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path);parser.add_argument('--executable',type=Path,required=True)
    args=parser.parse_args();exe=args.executable.resolve(strict=True);out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    for name in ('calibration','prediction','heldout'):(out/name).mkdir()
    table=out/'known_synthetic_targets.csv'
    q=[0]*20+[.1]*40+[.25]*40+[.5]*50+[1]*50
    table.write_text('target_id,source_id,recognition,cd19_value,cd19_unit\n'+''.join(f'{i},synthetic_{i},{v},,\n' for i,v in enumerate(q)))
    root=Path(__file__).resolve().parents[1]
    sources=[*root.glob('src/coculture*.cpp'),*root.glob('include/cartffront/coculture*.hpp'),root/'CMakeLists.txt',
        *[root/'python'/name for name in ('coculture_holdout.py', 'coculture_identifiability.py', 'validate_coculture.py', 'study_support.py')]]
    manifest=dict(status='running',stage='calibration',calibrated=False,
        scope='Synthetic same-model rehearsal; known q, exact events; no biological validation',
        engine_sha256=digest(exe),source_sha256={str(p.relative_to(root)):digest(p) for p in sources},
        calibration_seeds=CAL_SEEDS,predictive_seeds=PRED_SEEDS,heldout_seeds=TEST_SEEDS,
        engineering_mae_limit_cells=LIMIT_CELLS)
    atomic_json(out/'manifest.json',manifest)
    # Ground truth is used only by the generator, never as fit estimates.
    truth=dict(beta_volume_per_min=1000.,kill_per_contact_min=1.,detach_per_contact_min=1.)
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda seed:simulate(exe,table,out/'calibration'/str(seed),20,seed,truth),CAL_SEEDS))
        stats,cal_alive,cal_hashes=fit_wells([out/'calibration'/str(seed) for seed in CAL_SEEDS])
        fit=pool_fit(stats);rng=random.Random(81234)
        draws=[pool_fit(rng.choices(stats,k=len(stats))) for _ in range(128)]
        atomic_json(out/'calibration_fit.json',dict(fit=fit,bootstrap_draws=draws,source_hashes=cal_hashes,
                    assumption='Effective recognition known exactly; complete event histories'))
        manifest['stage']='prediction';atomic_json(out/'manifest.json',manifest)
        with ThreadPoolExecutor(max_workers=4) as pool:
            audits=list(pool.map(lambda item:simulate(exe,table,out/'prediction'/str(item[0]),40,item[0],draws[item[1]//2]),
                                 [(seed,i) for i,seed in enumerate(PRED_SEEDS)]))
        prediction=prediction_summary([row['alive'] for row in audits])
        frozen=dict(prediction=prediction,comparator_mean_alive=statistics.fmean(cal_alive),
            fit_sha256=digest(out/'calibration_fit.json'),input_table_sha256=digest(table),
            engine_sha256=digest(exe),source_sha256=manifest['source_sha256'],
            prediction_hashes={str(seed):row['hashes'] for seed,row in zip(PRED_SEEDS,audits)},
            heldout_outcomes_read=False,heldout_outcomes_generated=False,
            acceptance=dict(metric='MAE of ensemble mean',limit_cells=LIMIT_CELLS),
            scope='Finite bootstrap predictive mixture, conditional on known q and model assumptions')
        atomic_json(out/'frozen_prediction.json',frozen)
        frozen_sha=digest(out/'frozen_prediction.json')
        manifest.update(stage='reveal',frozen_prediction_sha256=frozen_sha)
        atomic_json(out/'manifest.json',manifest)
        require(not any((out/'heldout').iterdir()),'Held-out outcomes existed before freeze')
        with ThreadPoolExecutor(max_workers=4) as pool:
            heldout=list(pool.map(lambda seed:simulate(exe,table,out/'heldout'/str(seed),40,seed,truth),TEST_SEEDS))
        require(digest(out/'frozen_prediction.json')==frozen_sha,'Prediction changed after freeze')
        require(digest(table)==frozen['input_table_sha256'] and digest(exe)==frozen['engine_sha256'],'Inputs/engine changed after freeze')
        result=score(frozen['prediction'],[row['alive'] for row in heldout],frozen['comparator_mean_alive'])
        result.update(heldout_output_hashes={str(seed):row['hashes'] for seed,row in zip(TEST_SEEDS,heldout)},
                      frozen_prediction_sha256=frozen_sha)
        atomic_json(out/'evaluation.json',result)
        lines=['# Synthetic fit/predict/reveal rehearsal','',
            f"Frozen prediction: mean {prediction['mean']:.3f} alive targets; empirical predictive interval [{prediction['low']}, {prediction['high']}].",
            f"Held-out mean: {result['observed_mean']:.3f}; MAE {result['mae_cells']:.3f} cells; constant-calibration comparator MAE {result['comparator_mae_cells']:.3f}.",
            f"Inside interval: {result['inside_predictive_interval']}/{result['heldout_wells']}; engineering MAE target met: {result['engineering_target_met']}.",
            '', 'This uses known recognition and exact histories generated by the same model. It does not validate biology or independently identify a clinical failure mechanism.',
            'Bootstrap intervals approximate calibration and stochastic uncertainty only; 16 held-out simulations do not establish coverage guarantees. Predictions were saved before generating held-out outcomes.']
        (out/'report.md').write_text('\n'.join(lines)+'\n')
        manifest.update(status='complete',stage='evaluated',engineering_target_met=result['engineering_target_met'])
    except BaseException as exc:manifest.update(status='failed',error=str(exc));raise
    finally:atomic_json(out/'manifest.json',manifest)
    print((out/'report.md').read_text())

if __name__=='__main__':main()
