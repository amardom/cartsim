"""Conditional WT GSU reporter fits; no spatial or per-contact calibration."""

# Support both direct CLI execution and package imports.
if __package__ in (None, ""):
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse,csv,hashlib,json,math,statistics
from pathlib import Path
import numpy as np
from archive.gastric.gsu_control_growth import fit_growth,write_csv
from archive.gastric.gsu_growth_comparison import effective_time,fit_adaptation

KILLS=tuple(i*.0025 for i in range(121))
DECAYS=(0.,.01,.03,.1,.3,1.)
BRIGHTNESS=(0.,.5,1.)

def simulate(times,g,tau,kills,decays,step=.25,start_h=0):
    """Exact integrated live growth; frozen-mean growth for D per subinterval.

    Death hazard constant, no CAR dynamics. Rates h^-1, time h. Refinement of
    step is required for adapting growth; constant growth is exact to roundoff.
    """
    if len(times)<1 or times[0]!=0 or any(not math.isfinite(t) or t<0 for t in times):
        raise ValueError('Times must start at zero and be finite')
    if any(b<=a for a,b in zip(times,times[1:])):raise ValueError('Time ordering')
    if not math.isfinite(step) or step<=0 or not math.isfinite(g) or g<0:
        raise ValueError('Invalid step or growth')
    if not math.isfinite(start_h) or start_h<0:raise ValueError("Invalid assay start hour")
    effective_time(0,tau)
    if not kills or not decays or any(not math.isfinite(x) or x<0 for x in (*kills,*decays)):
        raise ValueError('Invalid hazards')
    k=np.array(kills)[:,None];delta=np.array(decays)[None,:]
    live=np.ones((len(kills),1));dead=np.zeros((len(kills),len(decays)))
    lives=[live[:,0].copy()];deads=[dead.copy()]
    for left,right in zip(times,times[1:]):
        n=math.ceil((right-left)/step);h=(right-left)/n
        for j in range(n):
            a=left+j*h;b=left+(j+1)*h
            growth=g*(effective_time(b+start_h,tau)-effective_time(a+start_h,tau))/h
            z=(growth-k+delta)*h
            exprel=np.divide(np.expm1(z),z,out=np.ones_like(z),where=z!=0)
            fading=np.exp(-delta*h)
            dead=dead*fading+k*live*h*fading*exprel
            live=live*np.exp((growth-k)*h)
        lives.append(live[:,0].copy());deads.append(dead.copy())
    return np.array(lives),np.array(deads)

def signal(live,dead,brightness):
    if not math.isfinite(brightness) or not 0<=brightness<=1:raise ValueError('Invalid brightness')
    result=live[:,:,None]+brightness*dead
    if not np.all(np.isfinite(result)) or np.any(result<=0):raise ValueError('Invalid predicted reporter')
    return result

def observations_by_donor(rows):
    groups={}
    for row in rows:
        if row['genotype']=='WT' and row['treatment'] in ('UTD','hu8e5-CD28z'):
            key=(row['donor'],row['treatment'],int(row['replicate']))
            groups.setdefault(key,[]).append((float(row['time_h']),float(row['normalized_gfp'])))
    expected={(d,t,r) for d in ('ND4','ND5') for t in ('UTD','hu8e5-CD28z') for r in (1,2,3)}
    if set(groups)!=expected:raise ValueError('Missing or unexpected WT cohort')
    for pairs in groups.values():
        pairs.sort()
        if [t for t,_ in pairs]!=list(range(0,99,2)) or any(not math.isfinite(f) or f<=0 for _,f in pairs):
            raise ValueError('Invalid source times or signal')
    result={}
    for donor in ('ND4','ND5'):
        result[donor]={}
        for treatment in ('UTD','hu8e5-CD28z'):
            values=[statistics.fmean(groups[donor,treatment,r][i][1] for r in (1,2,3)) for i in range(50)]
            result[donor][treatment]=np.array(values)/values[0]
    return result

def profile_grid(times,observed,g,tau,kills=KILLS,decays=DECAYS,brightnesses=BRIGHTNESS):
    if len(times)!=len(observed) or any(not math.isfinite(f) or f<=0 for f in observed):
        raise ValueError('Invalid observed signal')
    train=np.array(times)<=48;test=~train
    if not train.any() or not test.any():raise ValueError('Need training and evaluation observations')
    coarse=simulate(times,g,tau,kills,decays,.25)
    fine=simulate(times,g,tau,kills,decays,.125)
    profiles=[];predictions={};refinement=0.
    for eta in brightnesses:
        f=signal(*fine,eta);c=signal(*coarse,eta)
        refinement=max(refinement,float(np.max(np.abs(np.log(f)-np.log(c)))))
        error=np.log(f)-np.log(observed)[:,None,None]
        sse=np.sum(error[train]**2,axis=0)
        validation=np.sqrt(np.mean(error[test]**2,axis=0))
        for j,decay in enumerate(decays):
            i=int(np.argmin(sse[:,j]))
            for index,kill in enumerate(kills):
                profiles.append(dict(kill_per_h=kill,decay_per_h=decay,dead_brightness=eta,
                    training_log_sse=float(sse[index,j]),evaluation_log_rmse=float(validation[index,j])))
            predictions[eta,decay]=(f[:,i,j].copy(),kills[i])
    best=min(profiles,key=lambda r:r['training_log_sse'])
    return profiles,best,predictions,refinement

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observations',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    with args.observations.open() as stream:rows=list(csv.DictReader(stream))
    cohorts=observations_by_donor(rows);times=list(range(0,99,2))
    profiles=[];summary=[];predicted=[];controls=[]
    for donor,series in cohorts.items():
        utd=series['UTD'];treated=series['hu8e5-CD28z']
        constant=fit_growth(times,utd.tolist(),48)
        adapted,_=fit_adaptation(times,utd.tolist(),48)
        for model,g,tau in [('constant',constant['effective_signal_growth_per_h'],0),
                             ('adaptation',adapted['growth_per_h'],adapted['tau_h'])]:
            controls.append(dict(donor=donor,model=model,growth_per_h=g,tau_h=tau))
            grid,best,curves,refinement=profile_grid(times,treated,g,tau)
            profiles.extend(dict(donor=donor,model=model,**r) for r in grid)
            conditional=[min((r for r in grid if r['dead_brightness']==eta and r['decay_per_h']==delta),
                             key=lambda r:r['training_log_sse']) for eta in BRIGHTNESS for delta in DECAYS]
            # Descriptive relative-loss neighborhood, explicitly not a likelihood interval.
            near=[r for r in grid if r['training_log_sse']<=best['training_log_sse']*1.05+1e-12]
            summary.append(dict(donor=donor,model=model,**best,
                training_log_rmse=math.sqrt(best['training_log_sse']/25),
                conditional_kill_min=min(r['kill_per_h'] for r in conditional),
                conditional_kill_max=max(r['kill_per_h'] for r in conditional),
                near_grid_kill_min=min(r['kill_per_h'] for r in near),
                near_grid_kill_max=max(r['kill_per_h'] for r in near),
                kill_at_grid_boundary=best['kill_per_h'] in (KILLS[0],KILLS[-1]),
                decay_at_grid_boundary=best['decay_per_h'] in (DECAYS[0],DECAYS[-1]),
                brightness_at_grid_boundary=best['dead_brightness'] in (BRIGHTNESS[0],BRIGHTNESS[-1]),
                max_refinement_log_signal_difference=refinement,
                refinement_screen_pass=refinement<.001))
            curve,_=curves[best['dead_brightness'],best['decay_per_h']]
            for t,observed,fitted in zip(times,treated,curve):
                predicted.append(dict(donor=donor,model=model,time_h=t,observed_relative=float(observed),
                                      predicted_relative=float(fitted)))
    args.output.mkdir(parents=True,exist_ok=False)
    for name,values in [('profiles',profiles),('summary',summary),('predictions',predicted),('fixed_controls',controls)]:
        write_csv(args.output/(name+'.csv'),values)
    plot(predicted,profiles,args.output/'treated_profiles.png')
    root=Path(__file__).resolve().parents[3]
    manifest=dict(source_csv_sha256=hashlib.sha256(args.observations.read_bytes()).hexdigest(),
        source_doi='https://doi.org/10.1038/s41467-025-61858-z',numpy_version=np.__version__,
        source_sha256={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for name in ('python/archive/gastric/gsu_treated_profiles.py','python/archive/gastric/gsu_growth_comparison.py','python/archive/gastric/gsu_control_growth.py','tests/test_gsu_treated_profiles.py') for p in [root/name]},
        training_h=[0,48],evaluation_h=[50,98],kill_grid_per_h=[0,.3,.0025],decay_grid_per_h=DECAYS,brightness_grid=BRIGHTNESS,
        method='Nonspatial constant effective kill hazard; control g,tau fixed from donor mean UTD on 0-48h; treated log-SSE trained 0-48h only',
        biological_replicates=2,source_replicates_per_donor=3,
        aggregation='Means within treatment/donor, no pairing of replicate columns across treatments',
        numerical='Max absolute log-signal change on .25->.125h refinement over entire grid <.001; screen only',
        status='exploratory conditional reporter fits, no independent or spatial validation',
        limitations=['No contact/dose/encounter dynamics; effective k is not spatial per-contact attack rate',
            'Control extrapolation discrepancy and uncertainty not corrected or propagated',
            'Finite grid is assumed sensitivity range, not measured persistence or parameter confidence',
            'Constant k may not describe delayed activation or changing CAR activity',
            '5% training-SSE neighborhood is descriptive, not a confidence or likelihood interval',
            'Observed full curves were inspected previously; no untouched validation cohort'])
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report=['# Conditional WT GSU treated-signal profiles','',
        'UTD control parameters fixed using 0-48h; CAR mean-signal fits trained 0-48h and evaluated 50-98h. Two donors, no replicate-column pairing.',
        '', '| Donor | Control law | Best grid k (1/h) | Decay (1/h) | Dead brightness | Train log-RMSE | Evaluation log-RMSE | Conditional k range (1/h) |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for r in summary:
        report.append(f"| {r['donor']} | {r['model']} | {r['kill_per_h']:.4f} | {r['decay_per_h']:.3f} | {r['dead_brightness']:.1f} | {r['training_log_rmse']:.3f} | {r['evaluation_log_rmse']:.3f} | [{r['conditional_kill_min']:.4f}, {r['conditional_kill_max']:.4f}] |")
    report+=['', 'The conditional range optimizes k separately for every assumed persistence scenario, including poorly fitting scenarios. It is not a confidence interval or a set of equally adequate explanations. Full grid losses and a descriptive 5% relative-SSE neighborhood are exported.',
        '',f"Numerical refinement screens passed: {sum(r['refinement_screen_pass'] for r in summary)}/4. Grid-boundary flags are in summary.csv; boundary solutions must not be interpreted as identified parameters.",
        '', 'A fitted signal curve is not a reproduction by the spatial simulator. Effective k includes all unmodeled encounters/activity and cannot calibrate contact killing or physical clearance. No CAR counts, E:T response, activation lag or proliferation of CAR-T is modeled.',
        '', 'Inspect early residuals and late extrapolation before interpreting any death rate. Retaining a good control fit does not ensure a constant treated death hazard is adequate. Reporter persistence assumptions and control-law discrepancy remain explicit.']
    (args.output/'report.md').write_text('\n'.join(report)+'\n');print((args.output/'report.md').read_text())

def plot(predictions,profiles,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(11,7))
    for row,donor in enumerate(('ND4','ND5')):
        for model,color in [('constant','#ce7625'),('adaptation','#2068a0')]:
            selected=[r for r in predictions if r['donor']==donor and r['model']==model]
            times=[r['time_h'] for r in selected]
            if model=='constant':axes[row,0].plot(times,[r['observed_relative'] for r in selected],color='#222222',label='Published CAR-T signal')
            axes[row,0].plot(times,[r['predicted_relative'] for r in selected],color=color,linestyle='--',label=model+' control')
            profile=[r for r in profiles if r['donor']==donor and r['model']==model]
            values=[min(r['training_log_sse'] for r in profile if r['kill_per_h']==k) for k in KILLS]
            axes[row,1].plot(KILLS,[v-min(values) for v in values],color=color,label=model+' control')
        axes[row,0].axvspan(0,48,color='gray',alpha=.12)
        axes[row,0].set(title=donor+' | Treated reporter',xlabel='Time (h)',ylabel='GFP / baseline',yscale='log')
        axes[row,1].set(title=donor+' | Persistence-profiled training loss',xlabel='Effective k (1/h)',ylabel='Log-SSE above grid minimum',ylim=(0,5))
        for axis in axes[row]:axis.grid(alpha=.2);axis.legend(fontsize=8)
    fig.suptitle('Conditional nonspatial fits: fixed control laws, constant death hazard')
    fig.text(.5,.015,'Birocchi et al. 2025 Fig. 4C. Grid profiles are not confidence intervals. No spatial CAR-T calibration.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.045,1,.95));fig.savefig(path,dpi=180);plt.close(fig)

if __name__=='__main__':main()
