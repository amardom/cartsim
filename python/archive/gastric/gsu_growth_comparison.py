"""Exploratory constant versus adapting GFP-growth comparison; controls only."""

# Support both direct CLI execution and package imports.
if __package__ in (None, ""):
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
from archive.gastric.gsu_control_growth import fit_growth,write_csv

TRAIN_END=48
TAU_GRID=tuple(i/4 for i in range(193))  # 0..48 h, 0.25 h spacing, fixed before execution.

def effective_time(t,tau):
    """Integral of 1-exp(-t/tau); tau=0 is constant growth."""
    if not math.isfinite(t) or t<0 or not math.isfinite(tau) or tau<0:
        raise ValueError('Require finite nonnegative time and adaptation scale')
    if tau==0:return t
    z=t/tau
    if z<1e-4:
        return t*(z/2-z*z/6+z**3/24-z**4/120)
    return t+tau*math.expm1(-z)

def fit_adaptation(times,signals,training_end_h=TRAIN_END,tau_grid=TAU_GRID):
    # Reuse input validation and anchored constant-growth reference.
    fit_growth(times,signals,training_end_h)
    if not tau_grid or tau_grid[0]!=0 or any(not math.isfinite(t) or t<0 for t in tau_grid):
        raise ValueError('Adaptation grid must include zero and finite nonnegative scales')
    if any(b<=a for a,b in zip(tau_grid,tau_grid[1:])):raise ValueError('Grid must increase strictly')
    training=[(t,math.log(f/signals[0])) for t,f in zip(times,signals) if t<=training_end_h]
    profile=[]
    for tau in tau_grid:
        x=[effective_time(t,tau) for t,_ in training]
        g=max(0.,sum(u*y for u,(_,y) in zip(x,training))/sum(u*u for u in x))
        loss=sum((g*u-y)**2 for u,(_,y) in zip(x,training))
        profile.append(dict(tau_h=tau,growth_per_h=g,training_log_sse=loss))
    # Stable tie convention favors the simpler tau=0 boundary.
    best=min(profile,key=lambda p:(p['training_log_sse'],p['tau_h']))
    return dict(best),profile

def comparison_metrics(times,signals,rate,tau):
    residual=[rate*effective_time(t,tau)-math.log(f/signals[0]) for t,f in zip(times,signals)]
    def rmse(training):
        values=[r*r for t,r in zip(times,residual) if (t<=TRAIN_END)==training]
        return math.sqrt(statistics.fmean(values)) if values else None
    return dict(training_log_rmse=rmse(True),heldout_log_rmse=rmse(False),
                endpoint_prediction_to_observation=math.exp(residual[-1]))

def compare(observations):
    groups={}
    for row in observations:
        if row['treatment']=='UTD':
            key=(row['genotype'],row['donor'],int(row['replicate']))
            groups.setdefault(key,[]).append((float(row['time_h']),float(row['normalized_gfp'])))
    expected={(g,d,r) for g in ('WT','MesoKO','CLDN18.2KO') for d in ('ND4','ND5') for r in (1,2,3)}
    if set(groups)!=expected:raise ValueError('Incorrect UTD cohort')
    fits=[];predictions=[];profiles=[]
    for (genotype,donor,replicate),pairs in sorted(groups.items()):
        pairs.sort();times=[t for t,_ in pairs];signals=[f for _,f in pairs]
        if times!=list(range(0,99,2)):raise ValueError('Incorrect source clock')
        labels=dict(genotype=genotype,donor=donor,replicate=replicate)
        constant=fit_growth(times,signals,TRAIN_END)
        best,profile=fit_adaptation(times,signals)
        for item in profile:profiles.append(dict(**labels,**item))
        parameters={'constant':(constant['effective_signal_growth_per_h'],0),
                    'adaptation':(best['growth_per_h'],best['tau_h'])}
        for model,(g,tau) in parameters.items():
            fits.append(dict(**labels,model=model,growth_per_h=g,tau_h=tau,
                tau_at_upper_boundary=(model=='adaptation' and tau==TAU_GRID[-1]),
                **comparison_metrics(times,signals,g,tau)))
        for t,f in pairs:
            predictions.append(dict(**labels,time_h=t,observed_relative=f/signals[0],
                constant_relative=math.exp(parameters['constant'][0]*t),
                adaptation_relative=math.exp(best['growth_per_h']*effective_time(t,best['tau_h']))))
    return fits,predictions,profiles

def plot(rows,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,3,figsize=(12,7),sharey=True,sharex=True)
    for row,donor in enumerate(('ND4','ND5')):
        for col,genotype in enumerate(('WT','MesoKO','CLDN18.2KO')):
            axis=axes[row,col]
            selected=[r for r in rows if r['genotype']==genotype and r['donor']==donor]
            times=sorted({r['time_h'] for r in selected})
            for key,label,color,style in [('observed_relative','Published UTD data','#222222','-'),
                    ('constant_relative','Constant growth','#ce7625','--'),
                    ('adaptation_relative','Initial adaptation','#2068a0','--')]:
                mean=[statistics.fmean(r[key] for r in selected if r['time_h']==t) for t in times]
                axis.plot(times,mean,label=label,color=color,linestyle=style)
            axis.axvspan(0,48,color='gray',alpha=.12)
            axis.axvline(48,color='gray',linewidth=.8)
            axis.set(title=f'GSU {genotype} | {donor}',yscale='log',xlim=(0,98))
            axis.grid(alpha=.2)
            if row==1:axis.set_xlabel('Time (h)')
            if col==0:axis.set_ylabel('GFP / baseline (log scale)')
    axes[0,0].legend(fontsize=8)
    fig.suptitle('Both models fit on 0-48 h; extrapolation evaluated on 50-98 h')
    fig.text(.5,.015,'Birocchi et al. 2025, Fig. 4C. Means of 3 source replicates. Exploratory signal-model comparison; no spatial CAR-T simulation.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.045,1,.95));fig.savefig(path,dpi=180);plt.close(fig)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observations',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    with args.observations.open() as stream:observations=list(csv.DictReader(stream))
    fits,predictions,profiles=compare(observations)
    args.output.mkdir(parents=True,exist_ok=False)
    for name,rows in [('fits',fits),('predictions',predictions),('adaptation_profile',profiles)]:
        write_csv(args.output/(name+'.csv'),rows)
    summaries=[]
    for genotype in ('WT','MesoKO','CLDN18.2KO'):
        for donor in ('ND4','ND5'):
            selected=[r for r in fits if r['genotype']==genotype and r['donor']==donor]
            const=[r for r in selected if r['model']=='constant']
            adapt=[r for r in selected if r['model']=='adaptation']
            delta=[a['heldout_log_rmse']-c['heldout_log_rmse'] for a,c in zip(adapt,const)]
            summaries.append(dict(genotype=genotype,donor=donor,
                constant_mean_heldout_log_rmse=statistics.fmean(r['heldout_log_rmse'] for r in const),
                adaptation_mean_heldout_log_rmse=statistics.fmean(r['heldout_log_rmse'] for r in adapt),
                adaptation_better_wells=sum(d<0 for d in delta),
                adaptation_mean_tau_h=statistics.fmean(r['tau_h'] for r in adapt),
                adaptation_upper_boundary_wells=sum(r['tau_at_upper_boundary'] for r in adapt),
                constant_endpoint_ratio=statistics.fmean(r['endpoint_prediction_to_observation'] for r in const),
                adaptation_endpoint_ratio=statistics.fmean(r['endpoint_prediction_to_observation'] for r in adapt)))
    write_csv(args.output/'summary.csv',summaries);plot(predictions,args.output/'comparison.png')
    root=Path(__file__).resolve().parents[3]
    manifest=dict(source_csv_sha256=hashlib.sha256(args.observations.read_bytes()).hexdigest(),
        source_doi='https://doi.org/10.1038/s41467-025-61858-z',
        source_sha256={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for name in ('python/archive/gastric/gsu_growth_comparison.py','python/archive/gastric/gsu_control_growth.py','tests/test_gsu_growth_comparison.py') for p in [root/name]},
        training_h=[0,48],evaluation_h=[50,98],tau_grid_h=[0,48,.25],
        constant='log F/F0 = g*t, g>=0',
        adaptation='log F/F0 = g*(t-tau*(1-exp(-t/tau))), g>=0; tau=0 nests constant',
        loss='unweighted anchored training log-SSE; g solved analytically at each tau grid value',
        endpoint='heldout log-RMSE across all 25 evaluation times, per source well',
        status='exploratory: full curves were inspected previously; no independent validation',
        limitations=['2 donors, 3 source replicates per donor/genotype; no population confidence interval',
            'Tau is an effective signal-adaptation parameter, not a measured cell-cycle lag',
            'Grid boundary and profile do not establish parameter identifiability',
            'No treated-arm fit, reporter persistence fit, spatial coupling or biological calibration'])
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report=['# Exploratory GSU control-model comparison','',
        'Both candidates train on 0-48h, including baseline. Evaluation uses all 25 later measurements, 50-98h. Signal is normalized per source well; no donor pooling during fitting.',
        '', '| Genotype | Donor | Constant evaluation log-RMSE | Adaptation evaluation log-RMSE | Wells improved / 3 | Mean tau (h) |',
        '|---|---|---:|---:|---:|---:|']
    for r in summaries:
        report.append(f"| {r['genotype']} | {r['donor']} | {r['constant_mean_heldout_log_rmse']:.4f} | {r['adaptation_mean_heldout_log_rmse']:.4f} | {r['adaptation_better_wells']}/3 | {r['adaptation_mean_tau_h']:.2f} |")
    report+=['',f"Adaptation grid-upper-bound solutions: {sum(r['adaptation_upper_boundary_wells'] for r in summaries)}/18 wells. Full training profiles and endpoint ratios are exported.",
        '', 'Smaller training loss is expected for a nested model with an extra parameter; only temporal extrapolation provides a useful comparison here. The evaluation is exploratory because these curves were already inspected. Same-well future times are not independent biological validation.',
        '', 'Mean log-RMSE is the mean of 3 well-level errors per donor/genotype. No confidence intervals or significance claims. Improvement does not prove cellular adaptation or identify a proliferation rate: fluorescence/background dynamics can also alter the curve.',
        '', 'Do not select a universal winner from an average over heterogeneous genotypes or force a treated-arm calibration. Inspect each donor/genotype and boundary behavior. No CAR-T spatial experiment has been reproduced.']
    (args.output/'report.md').write_text('\n'.join(report)+'\n');print((args.output/'report.md').read_text())

if __name__=='__main__':main()
