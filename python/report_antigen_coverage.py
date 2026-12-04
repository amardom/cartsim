"""Audit and summarize the prespecified synthetic A/B/OR study before rendering."""
import argparse,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from study_support import digest,atomic_json,bootstrap_mean_ci
from validate_coculture import require
from validate_antigen_patch import CLASSES
from antigen_campaign_validation import check_campaign
CLASS_COLORS=('#4db9cd','#b89ae6','#86c967','#9cabb8')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('--verification',action='store_true');a=p.parse_args();out=a.campaign
 evidence=check_campaign(out,allowed_modes=('verification',) if a.verification else ('study',));manifest=evidence['manifest'];rows=evidence['rows'];summary=evidence['summary'];contrasts=evidence['contrasts'];checked=evidence['files_checked'];keyed={(r['mixture'],r['strategy'],r['seed'],r['dt']):r for r in rows};duration=manifest['duration_min'];replicates=len(manifest['seeds']);technical=manifest['mode']=='verification'

 numerical=[]
 for mixture in manifest['mixtures']:
  for strategy in manifest['strategies']:
   diffs=[int(keyed[mixture,strategy,seed,.025]['audit']['final']['alive'])-int(keyed[mixture,strategy,seed,.05]['audit']['final']['alive']) for seed in manifest['seeds']];numerical.append({'mixture':mixture,'strategy':strategy,'fine_minus_coarse_mean_alive':float(np.mean(diffs)),'mean_absolute_paired_difference':float(np.mean(np.abs(diffs))),'max_absolute_paired_difference':max(map(abs,diffs))})
 report=out/'report';report.mkdir(exist_ok=False);fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
 for row_index,mixture in enumerate(manifest['mixtures']):
  ax=axes[row_index,0];bottom=np.zeros(3)
  for c,color in zip(CLASSES,CLASS_COLORS):
   values=[next(r['mean_class_alive'][c] for r in summary if (r['mixture'],r['strategy'],r['dt'])==(mixture,s,.05)) for s in manifest['strategies']];ax.bar(range(3),values,bottom=bottom,color=color,label=c);bottom+=values
  ax.set(title=mixture.replace('_',' '),xticks=range(3),xticklabels=['Recognize A','Recognize B','Ideal A OR B'],ylabel=f'Mean targets alive at {duration:g} min',ylim=(0,200))
  if row_index==0:ax.legend(fontsize=8,ncol=2)
  ax=axes[row_index,1]
  for x,single in enumerate(('A','B')):
   for shift,dt,marker,color in [(-.06,.05,'o','#237c8a'),(.06,.025,'s','#75568d')]:
    r=next(r for r in contrasts if (r['mixture'],r['single'],r['dt'])==(mixture,single,dt));lo,hi=r['pointwise_mc_ci95'];ax.errorbar(x+shift,r['mean'],yerr=[[r['mean']-lo],[hi-r['mean']]],fmt=marker,color=color,capsize=4,label=f'dt={dt} min' if x==0 else None)
  ax.axhline(0,color='grey',lw=.8);ax.set(xticks=range(2),xticklabels=['OR versus A','OR versus B'],ylabel='Additional elimination with ideal OR');ax.legend(fontsize=8)
 for ax in axes.flat:ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.15)
 fig.suptitle(('TECHNICAL VERIFICATION — ' if technical else '')+'Fixed synthetic antigen coverage: class-specific survival and paired contrasts',fontsize=14);fig.supxlabel(f'{replicates} paired seeds per mixture. Left: dt=0.05 means. Right: pointwise 95% Monte Carlo bootstrap intervals.\nFixed binary antigens, static targets, open domain. No CD19/CD22 calibration or real-product efficacy claim.',fontsize=9);fig.savefig(report/'antigen_coverage_results.png',dpi=180);plt.close(fig)
 lines=['# TECHNICAL VERIFICATION — NOT STUDY RESULTS' if technical else '# Full synthetic A/B/OR coverage study','', 'Completed 2026-10-29. This report evaluates the design fixed in docs/antigen_coverage_video.md. Abstract fixed antigen labels; no calibrated CD19/CD22 biology, actual dual-CAR product or clinical relapse model.','',f"{len(rows)} cases: two mixtures, three strategies, {replicates} paired seeds and two timesteps; duration {duration:g} min. First seed 7300 and balanced mixture were fixed by design. Both mixture results are retained.",'', '## Final survival by initial antigen class','', '| Mixture | dt | Strategy | Mean alive | A-only | B-only | Both | Neither |','|---|---:|---|---:|---:|---:|---:|---:|']
 for r in summary:lines.append('| '+r['mixture']+' | '+str(r['dt'])+' | '+r['strategy']+' | '+f"{r['mean_alive']:.3f}"+' | '+' | '.join(f"{r['mean_class_alive'][c]:.3f}" for c in CLASSES)+' |')
 lines+=['','## Paired elimination contrast','', 'Positive values mean additional elimination with ideal OR, relative to the named single-label strategy. Intervals describe seed-level Monte Carlo variation only, not biological uncertainty.','', '| Mixture | dt | Versus | Mean additional elimination | Pointwise 95% MC interval |','|---|---:|---|---:|---:|']
 for r in contrasts:
  lo,hi=r['pointwise_mc_ci95'];lines.append(f"| {r['mixture']} | {r['dt']} | {r['single']} | {r['mean']:.3f} | [{lo:.3f}, {hi:.3f}] |")
 lines+=['','## Timestep diagnostic','', '| Mixture | Strategy | Fine minus coarse mean alive | Mean absolute paired change | Largest paired change |','|---|---|---:|---:|---:|']
 for r in numerical:lines.append(f"| {r['mixture']} | {r['strategy']} | {r['fine_minus_coarse_mean_alive']:.3f} | {r['mean_absolute_paired_difference']:.3f} | {r['max_absolute_paired_difference']} |")
 lines+=['', 'This is a two-step finite diagnostic, not asymptotic convergence certification. No numerical acceptance threshold was prespecified for this new experiment. Paired contrast values at both timesteps should be inspected before drawing small-effect conclusions.','', '## Interpretation limits','', 'Recognizing either label broadens the eligible target set by construction. A positive contrast quantifies a conditional consequence of that idealized rule; it does not discover a new biological mechanism or establish that a real dual-CAR product is superior. Double positives receive no extra attack hazard. Antigen-negative cells remain mechanical obstacles, and pre-existing heterogeneity is not treatment-induced antigen loss. Antigen labels are stable, q is binary and no antigen-specific adhesion or product fitness cost is modeled.','', 'Static target geometry, open-boundary effector departure, finite horizon and stochastic trajectory divergence also influence outcomes. Multiple effectors may attack one target; effector-effector exclusion is absent. The video shows one realization with cohort means and per-class fractions, not average trajectories. Source data and assumptions must accompany any presentation.','', '## Independent verification','',f"All {len(rows)} output audits completed; {checked} recorded source-file hashes were rechecked. All final overall/class means and paired differences/4000-resample bootstrap intervals were independently recomputed from saved outputs. {sum(r['audit']['frames_checked'] for r in rows)} exported VTP frames passed the campaign identity, state, class-count and collision checks.", '', 'Source manifests are unchanged. New report artifacts record their hashes separately. Existing previous videos were not overwritten.']
 (report/'report.md').write_text('\n'.join(lines)+'\n');atomic_json(report/'verification.json',{'cases':len(rows),'files_rehashed':checked,'numerical':numerical,'summary_recomputed':True,'contrasts_recomputed':True,'mode':manifest['mode'],'reporter_sha256':digest(Path(__file__)),'campaign_checker_sha256':digest(Path(__file__).with_name('antigen_campaign_validation.py')),'artifacts':{p.name:digest(p) for p in report.iterdir() if p.is_file()}})
 print(json.dumps({'summary':summary,'contrasts':[{k:v for k,v in r.items() if k!='paired_differences'} for r in contrasts],'numerical':numerical},indent=2))
if __name__=='__main__':main()
