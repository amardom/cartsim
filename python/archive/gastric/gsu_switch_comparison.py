"""One-switch effective death rate versus constant rate; exploratory WT GSU."""

# Support both direct CLI execution and package imports.
if __package__ in (None, ""):
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse,csv,hashlib,json,math
from pathlib import Path
import numpy as np
from archive.gastric.gsu_control_growth import fit_growth,write_csv
from archive.gastric.gsu_growth_comparison import fit_adaptation
from archive.gastric.gsu_treated_profiles import simulate,profile_grid,observations_by_donor,KILLS,DECAYS,BRIGHTNESS

SWITCHES=(8.,16.,24.,32.,40.)  # strictly inside the 0-48h fit window

def switched_signal(times,g,tau,kills,decays,switch,eta,step=.125):
    """Output shape (time,k_before,k_after,decay); one shared decay and brightness."""
    if not math.isfinite(switch) or not 0<switch<48 or switch not in times:
        raise ValueError('Switch must be an observed time inside training window')
    if not math.isfinite(eta) or not 0<=eta<=1:raise ValueError('Invalid brightness')
    prefix_l,prefix_d=simulate(times,g,tau,kills,decays,step)
    index=times.index(switch)
    suffix_times=[t-switch for t in times[index:]]
    suffix_l,suffix_d=simulate(suffix_times,g,tau,kills,decays,step,start_h=switch)
    values=[]
    for i,t in enumerate(times):
        if t<=switch:
            f=prefix_l[i,:,None]+eta*prefix_d[i]
            values.append(np.broadcast_to(f[:,None,:],(len(kills),len(kills),len(decays))).copy())
        else:
            j=i-index;initial_l=prefix_l[index,:,None,None]
            live=initial_l*suffix_l[j,None,:,None]
            dead=prefix_d[index,:,None,:]*np.exp(-np.array(decays)*(t-switch))[None,None,:]+initial_l*suffix_d[j,None,:,:]
            values.append(live+eta*dead)
    result=np.array(values)
    if not np.all(np.isfinite(result)) or np.any(result<=0):raise ValueError('Invalid reporter')
    return result

def fit_switch(times,observed,g,tau,kills=KILLS,decays=DECAYS,brightnesses=BRIGHTNESS,switches=SWITCHES):
    if len(times)!=len(observed) or any(not math.isfinite(x) or x<=0 for x in observed):
        raise ValueError('Invalid observations')
    train=np.array(times)<=48;test=~train
    if not test.any():raise ValueError('Need later evaluation points')
    best=None;best_curve=None;conditional=[]
    log_observed=np.log(observed)
    for switch in switches:
        for eta in brightnesses:
            curves=switched_signal(times,g,tau,kills,decays,switch,eta)
            residual=np.log(curves)-log_observed[:,None,None,None]
            loss=np.sum(residual[train]**2,axis=0)
            for j,decay in enumerate(decays):
                a,b=np.unravel_index(np.argmin(loss[:,:,j]),loss[:,:,j].shape)
                row=dict(k_before_per_h=kills[a],k_after_per_h=kills[b],switch_h=switch,
                    decay_per_h=decay,dead_brightness=eta,training_log_sse=float(loss[a,b,j]),
                    evaluation_log_rmse=float(np.sqrt(np.mean(residual[test,a,b,j]**2))))
                conditional.append(row)
                if best is None or row['training_log_sse']<best['training_log_sse']:
                    best=row;best_curve=curves[:,a,b,j].copy()
    if best is None:raise ValueError('Empty candidate grid')
    # Independent time-refinement check of the selected parameters only.
    selected_k=list(dict.fromkeys([best['k_before_per_h'],best['k_after_per_h']]))
    coarse=switched_signal(times,g,tau,selected_k,[best['decay_per_h']],best['switch_h'],best['dead_brightness'],step=.25)
    a=selected_k.index(best['k_before_per_h']);b=selected_k.index(best['k_after_per_h'])
    difference=float(np.max(np.abs(np.log(coarse[:,a,b,0])-np.log(best_curve))))
    return best,best_curve,conditional,difference

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observations',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    with args.observations.open() as stream:cohorts=observations_by_donor(list(csv.DictReader(stream)))
    times=list(range(0,99,2));summaries=[];predictions=[];conditional=[]
    for donor,series in cohorts.items():
        constant=fit_growth(times,series['UTD'].tolist(),48)
        adapted,_=fit_adaptation(times,series['UTD'].tolist(),48)
        for control,g,tau in [('constant',constant['effective_signal_growth_per_h'],0),
                              ('adaptation',adapted['growth_per_h'],adapted['tau_h'])]:
            treated=series['hu8e5-CD28z']
            _,baseline,curves,base_difference=profile_grid(times,treated,g,tau)
            base_curve,_=curves[baseline['dead_brightness'],baseline['decay_per_h']]
            best,curve,rows,difference=fit_switch(times,treated,g,tau)
            conditional.extend(dict(donor=donor,control=control,**r) for r in rows)
            if best['training_log_sse']>baseline['training_log_sse']+1e-10:
                raise ValueError('Nested switching fit worse on training data')
            summaries.append(dict(donor=donor,control=control,growth_per_h=g,tau_h=tau,**best,
                constant_k_per_h=baseline['kill_per_h'],constant_training_log_rmse=math.sqrt(baseline['training_log_sse']/25),
                switch_training_log_rmse=math.sqrt(best['training_log_sse']/25),
                constant_evaluation_log_rmse=baseline['evaluation_log_rmse'],
                evaluation_error_change=best['evaluation_log_rmse']-baseline['evaluation_log_rmse'],
                switch_at_search_boundary=best['switch_h'] in (SWITCHES[0],SWITCHES[-1]),
                kill_at_search_boundary=best['k_before_per_h'] in (KILLS[0],KILLS[-1]) or best['k_after_per_h'] in (KILLS[0],KILLS[-1]),
                brightness_at_search_boundary=best['dead_brightness'] in (BRIGHTNESS[0],BRIGHTNESS[-1]),
                selected_refinement_max_log_difference=difference,selected_refinement_pass=difference<.001,
                constant_all_grid_refinement_pass=base_difference<.001))
            for t,observed,c,s in zip(times,treated,base_curve,curve):
                predictions.append(dict(donor=donor,control=control,time_h=t,observed_relative=float(observed),
                    constant_prediction=float(c),switch_prediction=float(s)))
            print(f'Finished {donor}/{control}',flush=True)
    args.output.mkdir(parents=True,exist_ok=False)
    for name,rows in [('summary',summaries),('predictions',predictions),('conditional_minima',conditional)]:write_csv(args.output/(name+'.csv'),rows)
    plot(predictions,args.output/'switch_comparison.png')
    root=Path(__file__).resolve().parents[3]
    manifest=dict(source_csv_sha256=hashlib.sha256(args.observations.read_bytes()).hexdigest(),
        source_sha256={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for name in
            ('python/archive/gastric/gsu_switch_comparison.py','python/archive/gastric/gsu_treated_profiles.py','python/archive/gastric/gsu_growth_comparison.py','python/archive/gastric/gsu_control_growth.py','tests/test_gsu_switch_comparison.py') for p in [root/name]},
        numpy_version=np.__version__,training_h=[0,48],evaluation_h=[50,98],switch_grid_h=SWITCHES,
        kill_grid_per_h=[0,.3,.0025],decay_grid_per_h=DECAYS,brightness_grid=BRIGHTNESS,
        comparison='Only death hazard becomes piecewise constant; same UTD control, reporter law and persistence search',
        constraint='One switch within training window; second rate stays fixed afterwards; no later-data fit',
        numerical='Selected switching fits refined .25->.125h, maximum absolute log-signal difference <.001; no rate-grid refinement',
        scope='Exploratory mean reporter model, not spatial calibration or independent validation',
        limitations=['Switch parameter has no identified biological cause',
            'More parameters guarantee improved training fit; evaluate later error',
            'Sparse assumed persistence/rate/switch grids, boundary optima and control discrepancy remain',
            'No uncertainty propagation or patient-level inference; only two donors'])
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report=['# One-switch effective death-hazard comparison','',
        'Same WT GSU donor means, fixed UTD growth laws and reporter assumptions. Fit 0-48h; evaluate 50-98h without refitting. Exploratory: these curves were already inspected.',
        '', '| Donor | Control | k before / after (1/h) | Switch (h) | Constant evaluation log-RMSE | Switching evaluation log-RMSE |',
        '|---|---|---:|---:|---:|---:|']
    for r in summaries:report.append(f"| {r['donor']} | {r['control']} | {r['k_before_per_h']:.4f} / {r['k_after_per_h']:.4f} | {r['switch_h']:.0f} | {r['constant_evaluation_log_rmse']:.3f} | {r['evaluation_log_rmse']:.3f} |")
    improved=sum(r['evaluation_error_change']<0 for r in summaries)
    report+=['',f'Later-error improvements: {improved}/4 donor/control combinations. Selected time-refinement screens passed: {sum(r["selected_refinement_pass"] for r in summaries)}/4.',
        '',f'Switch optima at search edges: {sum(r["switch_at_search_boundary"] for r in summaries)}/4. Inspect all parameter-boundary flags in summary.csv.',
        '', 'Smaller training loss is expected for the larger nested model; it is not evidence of biological validity. Even consistent later improvement would support only a descriptive change of effective activity under the chosen observation assumptions.',
        '', 'No contact killing rate, exhaustion mechanism, reporter persistence or physical clearance is calibrated. If improvement is inconsistent, close this bounded constant-versus-one-switch comparison without adding further mechanisms merely to chase the curve.']
    (args.output/'report.md').write_text('\n'.join(report)+'\n');print((args.output/'report.md').read_text())

def plot(rows,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(10,7),sharex=True,sharey=True)
    for i,donor in enumerate(('ND4','ND5')):
        for j,control in enumerate(('constant','adaptation')):
            selected=[r for r in rows if r['donor']==donor and r['control']==control]
            times=[r['time_h'] for r in selected];axis=axes[i,j]
            for key,label,color,style in [('observed_relative','Published CAR-T signal','#222222','-'),
                ('constant_prediction','Constant death rate','#ce7625','--'),('switch_prediction','One rate change','#2068a0','--')]:
                axis.plot(times,[r[key] for r in selected],label=label,color=color,linestyle=style)
            axis.axvspan(0,48,color='gray',alpha=.12);axis.axvline(48,color='gray',linewidth=.8)
            axis.set(title=f'{donor} | {control} control',yscale='log',xlabel='Time (h)',ylabel='GFP / baseline')
            axis.grid(alpha=.2)
    axes[0,0].legend(fontsize=8)
    fig.suptitle('One bounded extension: a single change in effective death rate')
    fig.text(.5,.015,'Birocchi et al. 2025 Fig. 4C. Train 0-48h; evaluate 50-98h. Exploratory nonspatial fits, not biological calibration.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.045,1,.95));fig.savefig(path,dpi=180);plt.close(fig)

if __name__=='__main__':main()
