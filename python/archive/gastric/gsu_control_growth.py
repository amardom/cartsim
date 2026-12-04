"""Audit exponential reporter growth in UTD wells; not a proliferation calibration."""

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

def fit_growth(times,signals,training_end_h):
    if len(times)!=len(signals) or len(times)<2 or times[0]!=0:
        raise ValueError('Need aligned observations starting at zero hours')
    if not math.isfinite(training_end_h) or training_end_h<=0:
        raise ValueError('Invalid training window')
    if any(not math.isfinite(t) or t<0 for t in times) or any(b<=a for a,b in zip(times,times[1:])):
        raise ValueError('Times must be finite and strictly increasing')
    if any(not math.isfinite(f) or f<=0 for f in signals):
        raise ValueError('Log growth fit requires strictly positive finite signals')
    log_signal=[math.log(f/signals[0]) for f in signals]
    train=[i for i,t in enumerate(times) if t<=training_end_h]
    denominator=sum(times[i]**2 for i in train)
    if denominator==0:raise ValueError('No positive-time training observations')
    # Baseline anchored, unweighted least squares in log signal; g constrained >=0.
    rate=max(0.,sum(times[i]*log_signal[i] for i in train)/denominator)
    residual=[rate*t-y for t,y in zip(times,log_signal)]
    test=[i for i,t in enumerate(times) if t>training_end_h]
    rmse=lambda ids:math.sqrt(statistics.fmean(residual[i]**2 for i in ids)) if ids else None
    return dict(effective_signal_growth_per_h=rate,
        effective_signal_growth_per_min=rate/60,
        training_log_rmse=rmse(train),heldout_log_rmse=rmse(test),
        endpoint_prediction_to_observation=math.exp(residual[-1]))

def analyze_controls(observations):
    groups={}
    for row in observations:
        if row['treatment']=='UTD':
            key=(row['genotype'],row['donor'],int(row['replicate']))
            groups.setdefault(key,[]).append((float(row['time_h']),float(row['normalized_gfp'])))
    expected={(g,d,r) for g in ('WT','MesoKO','CLDN18.2KO') for d in ('ND4','ND5') for r in (1,2,3)}
    if set(groups)!=expected:raise ValueError('Incorrect donor/genotype/replicate cohort')
    fits=[];predictions=[]
    for (genotype,donor,replicate),pairs in sorted(groups.items()):
        pairs.sort();times=[p[0] for p in pairs];signals=[p[1] for p in pairs]
        if times!=list(range(0,99,2)):raise ValueError('Missing or changed source clock')
        early=fit_growth(times,signals,24);full=fit_growth(times,signals,98)
        fits.append(dict(genotype=genotype,donor=donor,replicate=replicate,
            early_growth_per_h=early['effective_signal_growth_per_h'],
            all_growth_per_h=full['effective_signal_growth_per_h'],
            early_training_log_rmse=early['training_log_rmse'],
            early_heldout_log_rmse=early['heldout_log_rmse'],
            early_endpoint_prediction_to_observation=early['endpoint_prediction_to_observation'],
            all_training_log_rmse=full['training_log_rmse']))
        for t,f in pairs:
            predictions.append(dict(genotype=genotype,donor=donor,replicate=replicate,
                time_h=t,observed_relative_signal=f/signals[0],
                predicted_early_relative_signal=math.exp(early['effective_signal_growth_per_h']*t),
                predicted_all_relative_signal=math.exp(full['effective_signal_growth_per_h']*t)))
    return fits,predictions

def write_csv(path,rows):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)

def plot(predictions,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,3,figsize=(12,4),sharey=True)
    for axis,genotype in zip(axes,('WT','MesoKO','CLDN18.2KO')):
        for donor,color in [('ND4','#1261a0'),('ND5','#cf6b22')]:
            selected=[r for r in predictions if r['genotype']==genotype and r['donor']==donor]
            times=sorted({r['time_h'] for r in selected})
            mean=lambda key:[statistics.fmean(r[key] for r in selected if r['time_h']==t) for t in times]
            axis.plot(times,mean('observed_relative_signal'),color=color,label=donor+' data')
            axis.plot(times,mean('predicted_early_relative_signal'),color=color,linestyle='--',label=donor+' fit 0-24 h')
        axis.axvspan(0,24,color='gray',alpha=.13)
        axis.set(title='GSU '+genotype,xlabel='Time (h)',yscale='log',xlim=(0,98))
        axis.grid(alpha=.2)
    axes[0].set_ylabel('UTD GFP signal / baseline (log scale)')
    axes[-1].legend(fontsize=8)
    fig.suptitle('Control-signal growth: early fit and temporal extrapolation')
    fig.text(.5,.015,'Source: Birocchi et al. 2025, Fig. 4C. Means of three wells per donor. Dashed curves are reporter-model predictions, not spatial simulations.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.06,1,.94));fig.savefig(path,dpi=180);plt.close(fig)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observations',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    with args.observations.open() as stream:observations=list(csv.DictReader(stream))
    fits,predictions=analyze_controls(observations)
    args.output.mkdir(parents=True,exist_ok=False)
    write_csv(args.output/'fits.csv',fits);write_csv(args.output/'predictions.csv',predictions)
    plot(predictions,args.output/'control_growth.png')
    source_root=Path(__file__).resolve().parents[3]
    manifest=dict(source_csv_sha256=hashlib.sha256(args.observations.read_bytes()).hexdigest(),
        source_doi='https://doi.org/10.1038/s41467-025-61858-z',
        code_sha256={str(p.relative_to(source_root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for pattern in ('python/archive/gastric/gsu_control_growth.py','include/cartffront/assay.hpp','src/assay.cpp','tests/assay_test.cpp') for p in source_root.glob(pattern)},
        training_window_h=[0,24],temporal_holdout_h=[26,98],all_time_fit_h=[0,98],
        method='anchored nonnegative OLS in log signal, each UTD well independently',
        units='per hour; rates are effective reporter growth, not independently measured proliferation',
        scope='control diagnostic only; no CAR-treated fit and no transfer to spatial engine',
        limitations=['Two donors; technical/source replicate columns are not independent donors',
            'Temporal holdout of same wells is not independent biological validation',
            'Normalization, changing brightness, background and background death are not separately measured',
            'Workbook extends to 98h while generic methods describe 72-96h'])
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report=['# GSU control-signal audit','', 'UTD wells only. Exponential baseline-anchored signal fit; not a calibrated tumor growth law.',
        '', '| Genotype | Donor | Early g (1/h), mean of 3 wells | Full g (1/h) | Predicted/observed signal at 98h, early fit |',
        '|---|---|---:|---:|---:|']
    for genotype in ('WT','MesoKO','CLDN18.2KO'):
        for donor in ('ND4','ND5'):
            rows=[r for r in fits if r['genotype']==genotype and r['donor']==donor]
            avg=lambda k:statistics.fmean(r[k] for r in rows)
            report.append(f"| {genotype} | {donor} | {avg('early_growth_per_h'):.5f} | {avg('all_growth_per_h'):.5f} | {avg('early_endpoint_prediction_to_observation'):.3f} |")
    report+=['', 'An endpoint ratio of 1 indicates exact endpoint prediction; deviations diagnose failure of constant effective growth over the full horizon. Ratios above 1 mean overprediction. No pass threshold or statistical confidence is asserted.',
        '', 'The nonspatial observation model is dL/dt=(g-k)L; dD/dt=kL-delta*D; F=L+eta*D. UTD initialization L=1,D=0 and k=0 gives F=exp(g*t), independent of eta and delta: controls cannot estimate reporter persistence.',
        '', 'Assuming constant per-live-cell brightness and negligible background permits interpretation of g as effective net live growth. Those assumptions have not been validated. CAR killing rates, reporter decay and physical clearance have not been fitted.',
        '', 'Next: decide whether control curvature warrants a different growth/observation law before interpreting any treated-arm fit. Do not silently set reporter decay equal to dead-volume clearance.']
    (args.output/'report.md').write_text('\n'.join(report)+'\n')
    print((args.output/'report.md').read_text())

if __name__=='__main__':main()
