"""Small paired synthetic map x clearance x attack-rate pilot; not calibration."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import statistics
import subprocess
import time
from study_support import write_csv
from clearance_study import REGIMES
from convergence import read_case
from telemetry_study import validate_budget

MAPS=('dispersed','core','shell')
RATES=(1,4)
DTS=(.0125,.00625)

def cohort_endpoints(assignments, endpoints, central_radius=25):
    """Central region fixed in initial coordinates; no forced nonzero denominator."""
    if not math.isfinite(central_radius) or central_radius<=0:
        raise ValueError('Invalid central radius')
    def index(rows):
        values={int(r['cell_id']):r for r in rows}
        if len(values)!=len(rows):raise ValueError('Duplicate tumor ID')
        return values
    source=index(assignments);final=index(endpoints)
    if source.keys()!=final.keys():raise ValueError('Missing or unexpected endpoint ID')
    positive=killed=central=central_killed=negative=0
    for ident,row in source.items():
        q=float(row['recognition']);end=final[ident]
        xyz=[float(row[k]) for k in ('x_um','y_um','z_um')]
        if not all(map(math.isfinite,xyz)) or not math.isfinite(q) or not 0<=q<=1:
            raise ValueError('Invalid assignment')
        if float(end['recognition'])!=q or end['state'] not in ('alive','dead','removed'):
            raise ValueError('Changed recognition or invalid state')
        dead=end['state']!='alive'
        if q==0:
            negative+=1
            if dead:raise ValueError('Antigen-null cell killed')
        else:
            positive+=1;killed+=dead
            if math.hypot(*xyz)<=central_radius:
                central+=1;central_killed+=dead
    return dict(positive_initial=positive,positive_killed=killed,negative_initial=negative,
        positive_killed_fraction=killed/positive if positive else None,
        central_positive_initial=central,central_positive_killed=central_killed,
        central_positive_killed_fraction=central_killed/central if central else None)

def read_csv(path):
    with path.open() as stream:return list(csv.DictReader(stream))

def execute(exe,out,layout,regime,rate,seed,dt):
    folder=out/f'{layout}_{regime}_rate_{rate}_seed_{seed}_dt_{dt}'
    hold,shrink=REGIMES[regime]
    command=[str(exe),str(folder),'--geometry','irregular','--geometry-seed',str(100000+seed),
        '--recognition-map',layout,'--negative-count','117','--map-seed',str(200000+seed),
        '--seed',str(seed),'--dt',str(dt),'--duration','30','--hold',str(hold),
        '--shrink',str(shrink),'--attack-rate',str(rate),'--detach-rate','1',
        '--refractory','.5','--no-frames']
    result=subprocess.run(command,capture_output=True,text=True)
    (out/(folder.name+'.log')).write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(f'Failed case {folder}')
    return inspect_case(folder,layout,regime,rate,seed,dt)

def inspect_case(folder,layout,regime,rate,seed,dt):
    hold,shrink=REGIMES[regime]
    rows,runtime=read_case(folder,30)
    for row in rows:validate_budget(row)
    metadata=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
    expected={'recognition_map':layout,'seed':str(seed),'geometry_seed':str(100000+seed),
              'map_seed':str(200000+seed),'negative_count':'117','positive_count':'272'}
    if any(metadata[k]!=v for k,v in expected.items()):raise ValueError('Metadata mismatch')
    for k,v in [('attack_rate_per_min',rate),('hold_min',hold),('shrink_min',shrink),
                ('dt_min',dt),('duration_min',30),('detach_rate_per_min',1),('refractory_min',.5)]:
        if float(metadata[k])!=v:raise ValueError('Incorrect numerical metadata')
    assignments=read_csv(folder/'recognition_map.csv')
    endpoint=cohort_endpoints(assignments,read_csv(folder/'final_tumor.csv'))
    if endpoint['positive_initial']!=272 or endpoint['negative_initial']!=117:
        raise ValueError('Incorrect cohort count')
    if endpoint['positive_killed']!=389-rows[-1]['alive']:raise ValueError('Endpoint/count mismatch')
    if regime=='immediate' and any(r['dead_volume_um3']!=0 or r['blocked_dead_min']>1e-10 for r in rows):
        raise ValueError('Immediate arm retained dead volume/blocking')
    sha=lambda name:hashlib.sha256((folder/name).read_bytes()).hexdigest()
    last=rows[-1]
    return dict(layout=layout,regime=regime,rate=rate,seed=seed,dt=dt,runtime_seconds=runtime,
        geometry_sha256=sha('initial_tumor.vtp'),assignment_sha256=sha('recognition_map.csv'),
        blocked_live_min=last['blocked_live_min'],blocked_dead_min=last['blocked_dead_min'],
        **endpoint)

def analyze(rows,seeds):
    keyed={(r['layout'],r['regime'],r['rate'],r['seed'],r['dt']):r for r in rows}
    expected=set(itertools.product(MAPS,REGIMES,RATES,seeds,DTS))
    if len(keyed)!=len(rows) or set(keyed)!=expected:raise ValueError('Incomplete or duplicate campaign')
    for seed in seeds:
        selected=[r for r in rows if r['seed']==seed]
        if len({r['geometry_sha256'] for r in selected})!=1:raise ValueError('Unpaired geometry')
        for layout in MAPS:
            if len({r['assignment_sha256'] for r in selected if r['layout']==layout})!=1:
                raise ValueError('Unpaired antigen map')
    interactions=[];numerical=[]
    for layout in MAPS:
        for seed in seeds:
            def gain(regime,dt):
                return keyed[layout,regime,4,seed,dt]['positive_killed']-keyed[layout,regime,1,seed,dt]['positive_killed']
            values={dt:gain('immediate',dt)-gain('delayed',dt) for dt in DTS}
            interactions.append(dict(layout=layout,seed=seed,dt=DTS[-1],
                immediate_gain=gain('immediate',DTS[-1]),delayed_gain=gain('delayed',DTS[-1]),
                interaction_killed_cells=values[DTS[-1]]))
            numerical.append(dict(layout=layout,seed=seed,
                coarse_minus_fine_interaction=values[DTS[0]]-values[DTS[1]]))
    controls=[]
    for layout in MAPS:
        differences=[r['coarse_minus_fine_interaction'] for r in numerical if r['layout']==layout]
        # Planning screen only: small n cannot certify convergence or equivalence.
        controls.append(dict(layout=layout,mean_difference=statistics.fmean(differences),
            max_absolute_difference=max(map(abs,differences)),
            planning_screen_pass=abs(statistics.fmean(differences))<1))
    return interactions,numerical,controls

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--executable',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--seeds',type=int,default=4)
    args=parser.parse_args()
    if args.workers<1 or args.seeds<2:parser.error('Need >=1 worker and >=2 seed blocks')
    exe=args.executable.resolve(strict=True);out=args.output.resolve();out.mkdir(exist_ok=False)
    seeds=list(range(1000,1000+args.seeds))
    root=Path(__file__).resolve().parents[1]
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    manifest=dict(status='running',workers=args.workers,seeds=seeds,dts=DTS,
        executable_sha256=sha(exe),source_sha256={str(p.relative_to(root)):sha(p)
            for pattern in ['src/*.cpp','include/cartffront/*.hpp','python/*.py','tests/*.*','CMakeLists.txt'] for p in root.glob(pattern)},
        primary='(positive kills at rate4 - rate1) immediate minus delayed, per map',
        matched='same geometry and map within seed block across rate, clearance and dt; geometry shared across maps',
        central_region='initial center radius <=25 um; denominator can be zero, secondary descriptive only',
        numerical_screen='abs paired mean coarse-minus-fine interaction <1 cell; planning only, not convergence certification',
        calibration=False,study='synthetic feasibility pilot, no population inference')
    mp=out/'manifest.json';mp.write_text(json.dumps(manifest,indent=2)+'\n')
    started=time.monotonic();rows=[]
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(execute,exe,out,*case) for case in itertools.product(MAPS,REGIMES,RATES,seeds,DTS)]
            for n,future in enumerate(as_completed(futures),1):
                rows.append(future.result())
                if n%24==0:print(f'Checked {n}/{len(futures)} cases',flush=True)
        rows.sort(key=lambda r:(r['layout'],r['regime'],r['rate'],r['seed'],r['dt']))
        interactions,numerical,controls=analyze(rows,seeds)
        write_csv(out/'cases.csv',rows);write_csv(out/'interactions.csv',interactions)
        write_csv(out/'numerical_pairs.csv',numerical);write_csv(out/'numerical_screen.csv',controls)
        wall=time.monotonic()-started
        manifest.update(status='complete',case_count=len(rows),wall_seconds=wall,
            sum_case_runtime_seconds=sum(r['runtime_seconds'] for r in rows),
            projected_12h_cases_same_workers=int(43200*len(rows)/wall),
            projection_warning='rough throughput extrapolation from short pilot on current host; not a promised capacity',
            numerical_screen_pass=all(r['planning_screen_pass'] for r in controls))
        report=['# Spatial recognition feasibility pilot','',f'{len(rows)} cases; {len(seeds)} paired blocks; {args.workers} workers; wall time {wall:.2f} s.',
            '', 'Primary interaction = benefit of faster killing under immediate clearance minus benefit under delayed clearance. Positive values indicate attenuation of that benefit under delayed clearance. Units: killed positive cells.',
            '', '| Map | Mean interaction (fine dt) | Mean coarse-fine difference | Max absolute paired difference |',
            '|---|---:|---:|---:|']
        for layout,control in zip(MAPS,controls):
            mean=statistics.fmean(r['interaction_killed_cells'] for r in interactions if r['layout']==layout)
            report.append(f"| {layout} | {mean:.3f} | {control['mean_difference']:.3f} | {control['max_absolute_difference']} |")
        report+=['','Small planning pilot; no confidence or novelty claims. Core maps may contain no initially central positive targets: undefined fractions remain blank, never zero. Live blocking includes both positive and negative cells, so it cannot by itself attribute obstruction to antigen-null targets.',
            '',f"Rough 12-hour capacity with the same worker count: {manifest['projected_12h_cases_same_workers']} cases at this size/settings. Re-estimate on the intended host and reserve time for refinement and failures.",
            '', 'A 12-hour run is not authorized or launched by this pilot. A larger run needs a fixed design, refined numerical controls, restart support and a precise budget. These are synthetic model results, not gastric-tumor validation.']
        (out/'report.md').write_text('\n'.join(report)+'\n')
    except Exception as exc:
        manifest.update(status='failed',error=str(exc));raise
    finally:mp.write_text(json.dumps(manifest,indent=2)+'\n')
    print((out/'report.md').read_text())

if __name__=='__main__':main()
