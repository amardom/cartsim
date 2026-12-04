"""Audit and report all spatial dose/persistence outcomes, with no curve selection."""
import argparse,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.patches import Patch
from spatial_dose_study import CONDITIONS,DOSES,SEEDS,DTS,CRITERIA,inspect,summarize,check_initial_pairing
from residual_regrowth_study import OUTCOMES
from validate_coculture import read,require
from study_support import digest,atomic_json
COLORS=['#c9727e','#58bfa4','#99aab5','#9c7dde']
LABELS=['No initial response','Extinction, no regrowth','Residual / censored','Response then regrowth']

def check_campaign(campaign):
 manifest=json.loads((campaign/'manifest.json').read_text());identity=manifest['identity']
 require(manifest['status']=='complete' and identity['mode']=='study','Need complete full study; technical data cannot produce a scientific report')
 require(identity['schema']=='spatial_dose_persistence_v1' and identity['conditions']==CONDITIONS and identity['seeds']==list(SEEDS) and identity['dts']==list(DTS) and identity['duration_min']==720 and identity['criteria']==CRITERIA,'Changed dose study design')
 root=Path(__file__).resolve().parents[1]
 for name,sha in identity['sources'].items():require(digest(root/name)==sha,'Source changed since study: '+name)
 rows=[];folders={}
 for condition in CONDITIONS:
  for seed in SEEDS:
   for dt in DTS:
    parent=campaign/'cases'/f'{condition}_{seed}_dt{dt}';checkpoint=json.loads((parent/'complete.json').read_text());name=checkpoint['attempt'];require(name.startswith('attempt_') and name[8:].isdigit(),'Invalid case path');folder=parent/name;row=inspect(folder,condition,seed,dt,720.);require(row==checkpoint['result'],'Changed checkpoint evidence');rows.append(row);folders[condition,seed,dt]=folder
 rows.sort(key=lambda r:(r['condition'],r['seed'],r['dt']));require(rows==json.loads((campaign/'cases.json').read_text()),'Changed cohort rows');report=summarize(rows);require(report==json.loads((campaign/'summary.json').read_text()),'Changed cohort summary');require(check_initial_pairing(folders,SEEDS,DTS)==manifest['initial_pairing'],'Changed initial pairing')
 return rows,folders,report

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows,folders,report=check_campaign(a.campaign);a.output.mkdir(parents=True,exist_ok=False);lookup={(r['condition'],r['seed'],r['dt']):r for r in rows}
 plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
 fig,axes=plt.subplots(3,1,figsize=(14,11),gridspec_kw={'height_ratios':[3,3,1]},constrained_layout=True)
 cmap=ListedColormap(COLORS);norm=BoundaryNorm(np.arange(-.5,4.5),4)
 for ax,persistence in zip(axes[:2],('retained','loss')):
  matrix=np.array([[OUTCOMES.index(lookup[f'dose_{dose}_{persistence}',seed,dt]['classification']['outcome']) for dose in DOSES for dt in DTS] for seed in SEEDS])
  ax.imshow(matrix,cmap=cmap,norm=norm,aspect='auto');ax.set_yticks(range(len(SEEDS)),SEEDS);ax.set_ylabel('Fixed seed');ax.set_xticks(range(8),[f'E={dose}\ndt={dt:.2f}' for dose in DOSES for dt in DTS]);ax.set_title('Effectors retained' if persistence=='retained' else 'Effector loss: assumed half-life 120 min')
  for i in range(1,4):ax.axvline(i*2-.5,color='white',lw=3)
  for i in range(8):
   for j in range(8):ax.text(j,i,['NR','EXT','RES','RG'][matrix[i,j]],ha='center',va='center',fontsize=9,color='#162432')
 control=np.array([[OUTCOMES.index(lookup['dose_400_loss_no_growth',seed,dt]['classification']['outcome']) for seed in SEEDS for dt in DTS]])
 axes[2].imshow(control,cmap=cmap,norm=norm,aspect='auto');axes[2].set_yticks([0],['No-growth control']);axes[2].set_xticks(range(16),[f'{seed}\n{dt:.2f}' for seed in SEEDS for dt in DTS],fontsize=8);axes[2].set_xlabel('Seed / timestep (min), E=400 with loss')
 fig.suptitle('Spatial dose/persistence: all 144 cases\nSynthetic criteria: response ≤50 targets, then ≥100 for 20 min; initial burden 200',fontsize=15)
 fig.legend(handles=[Patch(color=c,label=l) for c,l in zip(COLORS,LABELS)],loc='lower center',bbox_to_anchor=(.5,-.025),ncol=4);fig.savefig(a.output/'outcome_matrix.png',dpi=160,bbox_inches='tight');plt.close(fig)
 fig,axes=plt.subplots(2,4,figsize=(16,8),sharex=True,sharey=True,constrained_layout=True);plot_manifest={}
 for i,persistence in enumerate(('retained','loss')):
  for j,dose in enumerate(DOSES):
   c=f'dose_{dose}_{persistence}';ax=axes[i,j]
   for dt,color in ((.1,'#b87732'),(.05,'#226caa')):
    runs=[read(folders[c,seed,dt]/'counts.csv') for seed in SEEDS];t=np.array([float(row['time_min']) for row in runs[0]]);values=np.array([[int(row['alive']) for row in run] for run in runs]);transformed=np.log1p(values)
    if dt==.05:
     for curve in transformed:ax.plot(t,curve,color=color,alpha=.18,lw=.6)
    ax.plot(t,np.log1p(values.mean(axis=0)),color=color,lw=1.8,ls='-' if dt==.05 else '--',label=f'Mean dt={dt:.2f}')
   for value in (50,100):ax.axhline(np.log1p(value),color='#8e9aa5',ls=':',lw=.6)
   ax.set_title(f'E={dose}; '+('retained' if i==0 else 'loss'));ax.set_xlim(0,720);ax.set_yticks(np.log1p([0,10,50,100,200,1000,10000]),['0','10','50','100','200','1000','10000']);ax.set_ylim(0,np.log1p(10000));ax.grid(alpha=.12)
   if i==1:ax.set_xlabel('Time (min)')
   if j==0:ax.set_ylabel('Live targets — log(1+count)')
 axes[0,0].legend(fontsize=8);fig.suptitle('All eight fine-timestep trajectories + means at both timesteps\nMeans are not individual response/regrowth classifications; no biological calibration',fontsize=14);fig.savefig(a.output/'cohort_trajectories.png',dpi=160,bbox_inches='tight');plt.close(fig)
 lines=['# Spatial dose and persistence: complete synthetic study','','All 144 predeclared cases completed and passed independent audits. No scientific rates, seeds, geometry or criteria were changed to obtain a desired trajectory. No trajectory or dose has been selected for a video.','','Response: ≤50 targets; rebound: ≥100 sustained for 20 minutes; initial burden 200. These are computational thresholds, not clinical criteria.','','| Condition | dt (min) | No response | Extinction | Residual/censored | Response then regrowth | Mean final burden |','| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
 for row in report['by_condition']:lines.append('| '+row['condition']+f" | {row['dt']:.2f} | "+' | '.join(f'{row["outcome_counts"][k]}/8' for k in OUTCOMES)+f" | {row['mean_final_alive']:.2f} |")
 lines+=['','| Condition | Same outcome at both timesteps | Regrowth at both timesteps | Mean fine-minus-coarse final burden |','| --- | ---: | ---: | ---: |']
 for row in report['paired_timesteps']:lines.append(f"| {row['condition']} | {row['outcome_agreement_runs']}/8 | {row['regrowth_at_both_timesteps']}/8 | {row['mean_fine_minus_coarse_final_alive']:.2f} |")
 both=sum(row['regrowth_at_both_timesteps'] for row in report['paired_timesteps']);any_regrowth=sum(row['outcome_counts']['regrowth_after_response'] for row in report['by_condition'])
 if both:interpretation='Some seed/condition pairs show response followed by regrowth at both tested timesteps. This establishes that the implemented spatial assumptions can generate the signature without cell injection. It does not establish pathwise convergence, a clinical relapse mechanism or an optimal dose.'
 elif any_regrowth:interpretation='Qualifying regrowth occurs, but no seed/condition pair reproduces that classification at both timesteps. The signature needs stronger numerical assessment before illustrating it as stable.'
 else:interpretation='No qualifying response-followed-by-regrowth signature was observed in this fixed design. The thresholds were not relaxed and no extra dose search was added to manufacture one.'
 lines+=['',interpretation,'','Eight seeds provide broad Monte Carlo uncertainty. Reported fractions describe model runs, not patients. Initial placements are coupled by nested effector prefixes; timestep paths do not share full common-random-number coupling. Retained effectors can leave the open domain. High-dose motion neglects CAR-T–CAR-T exclusion, and changing dose also changes birth-placement constraints. Instantaneous full-size births and fixed parents remain effective geometric rules. No antigen evolution, clinical calibration or efficacy prediction is claimed.','','The no-growth control is an accounting/mechanism control, not an experimental treatment arm. Both success and failure outcomes remain in the denominators. Incomplete cases would prevent this report from being produced.']
 (a.output/'report.md').write_text('\n'.join(lines)+'\n');atomic_json(a.output/'report_manifest.json',{'synthetic':True,'calibrated':False,'case_count':len(rows),'campaign_manifest_sha256':digest(a.campaign/'manifest.json'),'reporter_sha256':digest(Path(__file__)),'summary_sha256':digest(a.campaign/'summary.json'),'artifacts':{name:digest(a.output/name) for name in ('outcome_matrix.png','cohort_trajectories.png','report.md')},'no_video_selection':True});print(interpretation,flush=True);print(a.output)
if __name__=='__main__':main()
