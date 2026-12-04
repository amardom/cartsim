"""Bounded switch/rate-grid sensitivity; no added biological mechanisms."""

# Support both direct CLI execution and package imports.
if __package__ in (None, ""):
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse,csv,hashlib,json,math
from pathlib import Path
import numpy as np
from archive.gastric.gsu_control_growth import write_csv
from archive.gastric.gsu_treated_profiles import observations_by_donor,KILLS,DECAYS,BRIGHTNESS
from archive.gastric.gsu_switch_comparison import fit_switch,switched_signal

EXPANDED_SWITCHES=tuple(float(t) for t in range(2,48,2))
WIDE_KILLS=tuple(sorted(set(round(k,8) for k in (*KILLS,*(.305+i*.005 for i in range(60))))))

def local_rates(before,after,half_width=.01,spacing=.00125):
    if not math.isfinite(half_width) or half_width<=0 or not math.isfinite(spacing) or spacing<=0:
        raise ValueError('Invalid local grid settings')
    values=[];edges=[]
    for center in (before,after):
        if not math.isfinite(center) or not 0<=center<=.6:raise ValueError('Invalid rate center')
        low=max(0.,center-half_width);high=min(.6,center+half_width)
        n=round((high-low)/spacing)
        values.extend(low+i*spacing for i in range(n+1))
        values.extend((center,low,high));edges.extend((low,high))
    return tuple(sorted(set(round(v,8) for v in values))),tuple(round(v,8) for v in edges)

def verify_reference(reference,observations,root):
    manifest=json.loads((reference/'manifest.json').read_text())
    if manifest['source_csv_sha256']!=hashlib.sha256(observations.read_bytes()).hexdigest():
        raise ValueError('Reference observation data changed')
    for name,digest in manifest['source_sha256'].items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest:
            raise ValueError(f'Reference source changed: {name}')
    with (reference/'summary.csv').open() as stream:rows=list(csv.DictReader(stream))
    if len(rows)!=4 or {(r['donor'],r['control']) for r in rows}!={(d,c) for d in ('ND4','ND5') for c in ('constant','adaptation')}:
        raise ValueError('Reference cohort mismatch')
    return rows

def selected_curve(times,g,tau,parameters):
    rates=list(dict.fromkeys([parameters['k_before_per_h'],parameters['k_after_per_h']]))
    f=switched_signal(times,g,tau,rates,[parameters['decay_per_h']],parameters['switch_h'],parameters['dead_brightness'])
    return f[:,rates.index(parameters['k_before_per_h']),rates.index(parameters['k_after_per_h']),0]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observations',type=Path);parser.add_argument('reference',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args();root=Path(__file__).resolve().parents[3]
    reference=verify_reference(args.reference,args.observations,root)
    with args.observations.open() as stream:cohorts=observations_by_donor(list(csv.DictReader(stream)))
    times=list(range(0,99,2));summaries=[];predictions=[];conditional=[];local_grids=[]
    for old in reference:
        donor=old['donor'];control=old['control'];g=float(old['growth_per_h']);tau=float(old['tau_h'])
        observed=cohorts[donor]['hu8e5-CD28z']
        old_parameters={k:float(old[k]) for k in ('k_before_per_h','k_after_per_h','switch_h','decay_per_h','dead_brightness')}
        curve=selected_curve(times,g,tau,old_parameters)
        error=np.log(curve)-np.log(observed)
        if abs(float(np.sqrt(np.mean(error[np.array(times)>48]**2)))-float(old['evaluation_log_rmse']))>1e-10:
            raise ValueError('Reference prediction did not reproduce')
        previous_loss=float(old['training_log_sse'])
        stages=[('reference',old_parameters,curve,previous_loss,float(old['evaluation_log_rmse']),None,None)]
        print(f'{donor}/{control}: expanded time search',flush=True)
        best,curve,rows,numeric=fit_switch(times,observed,g,tau,switches=EXPANDED_SWITCHES)
        conditional.extend(dict(donor=donor,control=control,stage='expanded_time',**r) for r in rows)
        if best['training_log_sse']>previous_loss+1e-10:raise ValueError('Expanded switch grid lost reference solution')
        stages.append(('expanded_time',best,curve,best['training_log_sse'],best['evaluation_log_rmse'],numeric,None))
        previous_loss=best['training_log_sse']
        print(f'{donor}/{control}: conditional upper-rate audit',flush=True)
        wide,curve,rows,numeric=fit_switch(times,observed,g,tau,kills=WIDE_KILLS,switches=(best['switch_h'],))
        conditional.extend(dict(donor=donor,control=control,stage='wide_rate_at_selected_time',**r) for r in rows)
        if wide['training_log_sse']>previous_loss+1e-10:raise ValueError('Expanded rate grid lost selected solution')
        stages.append(('wide_rate_at_selected_time',wide,curve,wide['training_log_sse'],wide['evaluation_log_rmse'],numeric,None))
        rates,edges=local_rates(wide['k_before_per_h'],wide['k_after_per_h'])
        local_grids.append(dict(donor=donor,control=control,kill_grid_per_h=rates,neighborhood_edges_per_h=edges))
        print(f'{donor}/{control}: local half-spacing rate refinement',flush=True)
        fine,curve,rows,numeric=fit_switch(times,observed,g,tau,kills=rates,switches=EXPANDED_SWITCHES)
        conditional.extend(dict(donor=donor,control=control,stage='fine_local_rate',**r) for r in rows)
        if fine['training_log_sse']>wide['training_log_sse']+1e-10:raise ValueError('Local grid lost selected solution')
        stages.append(('fine_local_rate',fine,curve,fine['training_log_sse'],fine['evaluation_log_rmse'],numeric,edges))
        for stage,p,curve,loss,evaluation,numeric,edges in stages:
            summaries.append(dict(donor=donor,control=control,stage=stage,**{k:p[k] for k in old_parameters},
                training_log_sse=loss,training_log_rmse=math.sqrt(loss/25),evaluation_log_rmse=evaluation,
                evaluation_change_vs_reference=evaluation-float(old['evaluation_log_rmse']),
                improves_over_constant_rate=evaluation<float(old['constant_evaluation_log_rmse']),
                switch_on_expanded_boundary=p['switch_h'] in (2.,46.),
                zero_initial_rate=p['k_before_per_h']==0,
                rate_on_physical_or_wide_boundary=any(p[k] in (0.,.6) for k in ('k_before_per_h','k_after_per_h')),
                local_neighborhood_edge_hit=(any(round(p[k],8) in edges for k in ('k_before_per_h','k_after_per_h')) if edges else None),
                numerical_max_log_difference=numeric,numerical_screen_pass=(numeric<.001 if numeric is not None else None)))
            for t,f,pred in zip(times,observed,curve):
                predictions.append(dict(donor=donor,control=control,stage=stage,time_h=t,observed_relative=float(f),predicted_relative=float(pred)))
    args.output.mkdir(parents=True,exist_ok=False)
    for name,rows in [('summary',summaries),('predictions',predictions),('conditional_minima',conditional)]:write_csv(args.output/(name+'.csv'),rows)
    plot(predictions,args.output/'sensitivity.png')
    manifest=dict(source_csv_sha256=hashlib.sha256(args.observations.read_bytes()).hexdigest(),
        reference_manifest_sha256=hashlib.sha256((args.reference/'manifest.json').read_bytes()).hexdigest(),
        reference_summary_sha256=hashlib.sha256((args.reference/'summary.csv').read_bytes()).hexdigest(),
        source_sha256={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for name in
            ('python/archive/gastric/gsu_switch_sensitivity.py','python/archive/gastric/gsu_switch_comparison.py','python/archive/gastric/gsu_treated_profiles.py','python/archive/gastric/gsu_growth_comparison.py','python/archive/gastric/gsu_control_growth.py','tests/test_gsu_switch_sensitivity.py') for p in [root/name]},
        numpy_version=np.__version__,expanded_switch_grid_h=EXPANDED_SWITCHES,wide_rate_grid_per_h=WIDE_KILLS,
        local_grids=local_grids,persistence_decay_grid_per_h=DECAYS,brightness_grid=BRIGHTNESS,
        stages='Original rate grid with expanded times; then wider rates at selected time only; then local rate refinement over expanded times',
        training_h=[0,48],evaluation_h=[50,98],selection='training log-SSE only; no model or parameter selection on later errors',
        scope='Exploratory numerical/search sensitivity; no new mechanisms, no confidence intervals, no spatial calibration',
        limitations=['Local rate refinement is not a global fine-grid search',
            'Upper-rate audit conditions on one selected time, not a full wider-rate/wider-time search',
            '2h earliest switch has only one positive-time point before/at switch and is weakly informed',
            'Zero is a physical nonnegative-hazard bound and cannot be removed by allowing negative death',
            'Persistence grid unchanged and coarse; control-law discrepancy and observational ambiguity remain'])
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report=['# One-switch search-boundary sensitivity','',
        'Same data, controls and reporter equations. Earlier/finer switches: 2..46h every 2h. Rate upper bound audited to .6/h at the selected time; local rate spacing halved to .00125/h in +/- .01/h neighborhoods. Selection uses 0-48h only.',
        '', '| Donor | Control | Stage | k before / after (1/h) | Switch (h) | Later log-RMSE |',
        '|---|---|---|---:|---:|---:|']
    for r in summaries:report.append(f"| {r['donor']} | {r['control']} | {r['stage']} | {r['k_before_per_h']:.5f} / {r['k_after_per_h']:.5f} | {r['switch_h']:.0f} | {r['evaluation_log_rmse']:.4f} |")
    fine=[r for r in summaries if r['stage']=='fine_local_rate']
    report+=['',f"Final local fits still improve over constant-rate baseline: {sum(r['improves_over_constant_rate'] for r in fine)}/4.",
        f"Final expanded-time boundary hits: {sum(r['switch_on_expanded_boundary'] for r in fine)}/4; zero initial rates: {sum(r['zero_initial_rate'] for r in fine)}/4; local neighborhood edge hits: {sum(r['local_neighborhood_edge_hit'] for r in fine)}/4.",
        '', 'These are optimization sensitivity diagnostics, not biological validation. More search flexibility guarantees non-increasing training loss, not better future prediction. Report later errors even when they worsen. Physical-zero bounds, sparse persistence choices and local search prevent an identifiability or global convergence claim.',
        '', 'Do not add mechanisms or tune search settings further to improve the already inspected later curves. Retain this as a bounded descriptive analysis and seek independent measurements before spatial parameter transfer.']
    (args.output/'report.md').write_text('\n'.join(report)+'\n');print((args.output/'report.md').read_text())

def plot(rows,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(10,7),sharex=True,sharey=True)
    for i,donor in enumerate(('ND4','ND5')):
        for j,control in enumerate(('constant','adaptation')):
            axis=axes[i,j]
            for stage,label,color,style in [('reference','Original search','#ce7625','--'),('fine_local_rate','Expanded + local refinement','#2068a0','--')]:
                selected=[r for r in rows if r['donor']==donor and r['control']==control and r['stage']==stage]
                times=[r['time_h'] for r in selected]
                if stage=='reference':axis.plot(times,[r['observed_relative'] for r in selected],color='#222222',label='Published CAR-T signal')
                axis.plot(times,[r['predicted_relative'] for r in selected],color=color,linestyle=style,label=label)
            axis.axvspan(0,48,color='gray',alpha=.12);axis.axvline(48,color='gray',linewidth=.8)
            axis.set(title=f'{donor} | {control} control',yscale='log',xlabel='Time (h)',ylabel='GFP / baseline')
            axis.grid(alpha=.2)
    axes[0,0].legend(fontsize=8)
    fig.suptitle('Search sensitivity with unchanged one-switch reporter model')
    fig.text(.5,.015,'Birocchi et al. 2025 Fig. 4C. Train 0-48h, evaluate 50-98h. Local refinement is not global convergence or biological validation.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.045,1,.95));fig.savefig(path,dpi=180);plt.close(fig)

if __name__=='__main__':main()
