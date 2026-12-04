"""Standalone, audited scientific images accompanying the existing videos."""
import argparse,json,math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from antigen_campaign_validation import check_campaign as check_antigen,STRATEGIES
from report_spatial_dose import check_campaign as check_dose
from .render_antigen_patch import split_survivors
from validate_antigen_patch import CLASSES
from spatial_dose_study import DOSES,SEEDS
from validate_coculture import read,require
from study_support import atomic_json,digest
BG='#0b1422';AX='#122135';TEXT='#e7eef5';MUTED='#adc0d0';GRID='#304359'
POLICY={'A':'#52c6ca','B':'#efb05b','OR':'#e282aa'}

def style():
 plt.rcParams.update({'figure.facecolor':BG,'axes.facecolor':AX,'savefig.facecolor':BG,'text.color':TEXT,'axes.labelcolor':MUTED,'axes.edgecolor':GRID,'xtick.color':MUTED,'ytick.color':MUTED,'font.family':'DejaVu Sans','font.size':11,'axes.titlesize':14,'axes.labelsize':11,'xtick.labelsize':10,'ytick.labelsize':10,'axes.spines.top':False,'axes.spines.right':False,'grid.color':GRID,'grid.alpha':.6,'legend.facecolor':BG,'legend.edgecolor':GRID})

def load_counts(folder):
 rows=read(folder/'counts.csv');return np.array([float(r['time_min']) for r in rows]),np.array([int(r['alive']) for r in rows])

def antigen(campaign,out):
 evidence=check_antigen(campaign);m=evidence['manifest'];require(m['mode']=='study','Need full antigen study');seeds=m['seeds'];summary={(r['mixture'],r['strategy'],r['dt']):r for r in evidence['summary']};contrasts={(r['mixture'],r['single'],r['dt']):r for r in evidence['contrasts']};fig,axes=plt.subplots(2,2,figsize=(16,10));fig.subplots_adjust(left=.075,right=.965,bottom=.15,top=.82,hspace=.40,wspace=.25);splits={}
 for ax,mixture in zip(axes[0],('balanced','overlap_rich')):
  for strategy in STRATEGIES:
   for dt in (.05,.025):
    runs=[load_counts(campaign/'cases'/f'{mixture}_{strategy}_{seed}_dt{dt}') for seed in seeds];t=runs[0][0];values=np.stack([r[1] for r in runs]);mean=values.mean(axis=0);color=POLICY[strategy]
    if dt==.05:lo,hi=np.percentile(values,[10,90],axis=0);ax.fill_between(t,lo,hi,color=color,alpha=.12,lw=0)
    ax.plot(t,mean,color=color,lw=2.1 if dt==.05 else 1.4,ls='-' if dt==.05 else '--')
  composition=m['mixtures'][mixture];title='Balanced composition' if mixture=='balanced' else 'Overlap-rich composition';ax.set_title(title,loc='left',fontweight='bold',pad=20);ax.text(0,1.025,'A only / B only / both / neither: '+' / '.join(map(str,composition)),transform=ax.transAxes,color=MUTED,fontsize=10)
  ax.set(xlim=(0,120),ylim=(0,200),xlabel='Time (min)',ylabel='Live targets');ax.grid(axis='y');ax.set_xticks([0,30,60,90,120])
 ax=axes[1,0];x=[];labels=[]
 for group,mixture in enumerate(('balanced','overlap_rich')):
  for j,strategy in enumerate(STRATEGIES):
   position=group*4+j;row=summary[mixture,strategy,.05];counts=[row['mean_class_alive'][c] for c in CLASSES];s=split_survivors(counts,m['mixtures'][mixture],strategy);splits[mixture+'_'+strategy]=s;x.append(position);labels.append(strategy)
   ax.bar(position,s['uncovered_alive'],color='#8095a8',width=.70);ax.bar(position,s['recognizable_alive'],bottom=s['uncovered_alive'],color=POLICY[strategy],width=.70)
   ax.text(position,s['uncovered_alive']/2,f"{s['uncovered_alive']:g}",ha='center',va='center',color=TEXT,fontsize=10)
   ax.text(position,s['uncovered_alive']+s['recognizable_alive']/2,f"{s['recognizable_alive']:.1f}\n/ {s['initial_recognizable']:g}",ha='center',va='center',color=BG,fontsize=10,fontweight='bold')
   ax.text(position,s['total_alive']+4,f"{s['total_alive']:.1f}",ha='center',fontsize=10,color=TEXT)
 ax.set_title('At 120 min: uncovered (gray) + recognizable (color)',loc='left',fontweight='bold',pad=18,fontsize=12);ax.set(ylim=(0,205),ylabel='Live targets',xticks=x,xticklabels=labels);ax.grid(axis='y');ax.text(1,-.17,'Balanced',ha='center',transform=ax.get_xaxis_transform(),color=MUTED);ax.text(5,-.17,'Overlap-rich',ha='center',transform=ax.get_xaxis_transform(),color=MUTED)
 ax=axes[1,1];xs=[];ticklabels=[];all_values=[]
 for g,mixture in enumerate(('balanced','overlap_rich')):
  for j,single in enumerate(('A','B')):
   base=g*3+j;xs.append(base);ticklabels.append('OR vs '+single);color=POLICY[single]
   for dt,shift,marker in ((.05,-.10,'o'),(.025,.10,'D')):
    row=contrasts[mixture,single,dt];values=np.asarray(row['paired_differences']);all_values.extend(values.tolist());lo,hi=row['pointwise_mc_ci95']
    if dt==.05:ax.scatter(base+shift+np.linspace(-.065,.065,len(values)),values,s=15,color=color,alpha=.40,edgecolors='none')
    ax.errorbar(base+shift,row['mean'],yerr=[[row['mean']-lo],[hi-row['mean']]],fmt=marker,color=color,ms=7,capsize=5,lw=1.7)
 ax.axhline(0,color=MUTED,lw=.9);ax.set_title('Additional elimination with ideal OR',loc='left',fontweight='bold',pad=18);ax.set(ylabel='Additional targets eliminated',xticks=xs,xticklabels=ticklabels,ylim=(min(0,min(all_values))-3,max(all_values)+5));ax.grid(axis='y');ax.text(.5,-.17,'Balanced',ha='center',transform=ax.get_xaxis_transform(),color=MUTED);ax.text(3.5,-.17,'Overlap-rich',ha='center',transform=ax.get_xaxis_transform(),color=MUTED)
 ax.legend(handles=[Line2D([],[],color=MUTED,marker='o',ls='none',label='dt 0.05'),Line2D([],[],color=MUTED,marker='D',ls='none',label='dt 0.025')],loc='upper right',fontsize=9)
 fig.text(.055,.955,'WHAT REMAINS AFTER BROADER ANTIGEN TARGETING?',fontsize=24,fontweight='bold');fig.text(.055,.918,'192 synthetic runs | 16 paired seeds | two fixed compositions | two timesteps',fontsize=13,color=MUTED)
 fig.legend(handles=[Line2D([],[],color=POLICY[s],lw=3,label='Target '+('A OR B' if s=='OR' else s)) for s in STRATEGIES]+[Line2D([],[],color=MUTED,lw=2,label='Solid: dt 0.05 + 10–90% seed band'),Line2D([],[],color=MUTED,lw=1.5,ls='--',label='Dashed: dt 0.025')],loc='upper left',bbox_to_anchor=(.05,.90),ncol=5,frameon=False,fontsize=10)
 fig.text(.055,.068,'Bars: dt 0.05 means; colored segment labels give survivors / initially eligible cells. Error bars: pointwise 95% Monte Carlo bootstrap intervals.',fontsize=10,color=MUTED)
 fig.text(.055,.043,'Fixed abstract A/B labels; ideal OR; static targets; open domain. Surviving eligible cells do not identify a cause of failure.',fontsize=11,color=MUTED)
 fig.text(.055,.018,'SYNTHETIC MECHANISM EXPERIMENT — no antigen evolution, calibrated dual-CAR product or patient prediction.',fontsize=11,color='#efb05b')
 return fig,{'cases':192,'seeds_per_condition':16,'displayed_initial_target_count':200,'recognition_partitions_at_dt_005':splits,'uncertainty':'Bands: 10–90% seed variation, not a CI. Error bars: Monte Carlo bootstrap intervals, not biological uncertainty.'}

def regrowth(campaign,out):
 rows,folders,summary=check_dose(campaign);by={(r['condition'],r['dt']):r for r in summary['by_condition']};fig,axes=plt.subplots(2,4,figsize=(16,10),sharex=True,sharey=True);fig.subplots_adjust(left=.075,right=.975,bottom=.20,top=.79,hspace=.36,wspace=.16);all_arrays={};global_max=200
 for persistence in ('retained','loss'):
  for dose in DOSES:
   c=f'dose_{dose}_{persistence}'
   for dt in (.1,.05):
    runs=[load_counts(folders[c,seed,dt]) for seed in SEEDS];values=np.stack([run[1] for run in runs]);all_arrays[c,dt]=(runs[0][0],values);global_max=max(global_max,int(values.max()))
 ymax=max(1000,math.ceil(global_max/1000)*1000);ticks=[v for v in (0,10,50,100,200,1000,2000,5000,10000) if v<=ymax];transform=np.log1p
 for i,persistence in enumerate(('retained','loss')):
  for j,dose in enumerate(DOSES):
   c=f'dose_{dose}_{persistence}';ax=axes[i,j];color='#8cafff' if c=='dose_400_retained' else '#59d6c0' if persistence=='retained' else '#ef8098'
   for dt in (.1,.05):
    times,values=all_arrays[c,dt]
    if dt==.05:
     for curve in values:ax.plot(times,transform(curve),color=color,alpha=.22,lw=.8)
    ax.plot(times,transform(values.mean(axis=0)),color=color,lw=2.3 if dt==.05 else 1.6,ls='-' if dt==.05 else '--')
   for threshold in (50,100):ax.axhline(transform(threshold),color='#a8b4c4',lw=.75,ls=':',alpha=.65)
   ax.set_title(f'E = {dose} | '+('retained' if persistence=='retained' else 'loss'),color=color,loc='left',fontweight='bold',pad=12);ax.set(xlim=(0,720),ylim=(0,transform(ymax)),xticks=[0,180,360,540,720],yticks=transform(ticks),yticklabels=[str(v) for v in ticks]);ax.grid(axis='y',alpha=.30)
   if i==1:ax.set_xlabel('Time (min)')
   if j==0:ax.set_ylabel('Live targets — log(1 + count)')
   if c=='dose_200_loss':ax.text(.04,.94,'Regrowth: 8/8 fine; 7/8 coarse',transform=ax.transAxes,fontsize=9,color=color,va='top')
   if c=='dose_200_retained':ax.text(.04,.94,'Fine: 8/8 residual / censored',transform=ax.transAxes,fontsize=9,color=color,va='top')
   if c=='dose_400_retained':ax.text(.04,.94,'Extinction: 8/8 at both steps',transform=ax.transAxes,fontsize=9,color=color,va='top')
   if c=='dose_400_loss':ax.text(.04,.94,'Fine: 7 extinct, 1 residual',transform=ax.transAxes,fontsize=9,color=color,va='top')
 fig.text(.055,.955,'CAN AN INITIAL RESPONSE PERSIST WHEN EFFECTORS ARE LOST?',fontsize=23,fontweight='bold');fig.text(.055,.918,'144 synthetic runs | eight seeds per condition | matched geometry | 200 initial targets',fontsize=13,color=MUTED)
 fig.text(.055,.872,'At E = 200 with loss, 7/8 seeds show response followed by regrowth at BOTH tested timesteps.',fontsize=13,color='#ef8098',fontweight='bold')
 fig.legend(handles=[Line2D([],[],color=MUTED,lw=.8,alpha=.6,label='Thin: all eight dt 0.05 paths'),Line2D([],[],color=TEXT,lw=2.3,label='Solid: dt 0.05 mean'),Line2D([],[],color=TEXT,lw=1.6,ls='--',label='Dashed: dt 0.10 mean')],loc='upper left',bbox_to_anchor=(.05,.85),ncol=3,frameon=False,fontsize=11)
 fig.text(.055,.135,'128 main runs are represented above. The 16 no-growth controls reached extinction, with no regrowth, at both steps.',fontsize=11,color=MUTED)
 fig.text(.055,.106,'Model response: ≤50 live targets; rebound: ≥100 continuously for 20 min. Residual cases are horizon-censored, not declared cured.',fontsize=11,color=MUTED)
 fig.text(.055,.077,'Some seed classifications differ between steps. Two timesteps do not establish convergence; eight seeds give broad Monte Carlo uncertainty.',fontsize=10.5,color=MUTED)
 fig.text(.055,.047,'Open domain; retained CAR-T can leave the initial patch. Fixed parents, local full-size births; high-dose motion neglects CAR-T–CAR-T exclusion.',fontsize=10.5,color=MUTED)
 fig.text(.055,.018,'SYNTHETIC MECHANISM EXPERIMENT — assumed rates, no clinical dose recommendation or patient relapse prediction.',fontsize=11,color='#efb05b')
 return fig,{'cases':144,'main_cases_represented':128,'controls_described':16,'seeds_per_condition':8,'y_axis':'log(1+count), including zero','ymax':ymax,'summary':summary,'thin_paths':'All fine-step seeds, no trajectory selection','mean_curves_are_not_individual_outcome_classifications':True}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=('antigen','regrowth'));p.add_argument('campaign',type=Path);p.add_argument('output',type=Path);a=p.parse_args();style();figure,info=(antigen if a.kind=='antigen' else regrowth)(a.campaign,a.output);a.output.mkdir(parents=True,exist_ok=False);name='antigen_residual_cohort.png' if a.kind=='antigen' else 'response_regrowth_cohort.png';figure.savefig(a.output/name,dpi=200,facecolor=BG);plt.close(figure);atomic_json(a.output/'figure_manifest.json',{'kind':a.kind,'synthetic':True,'calibrated':False,'campaign_manifest_sha256':digest(a.campaign/'manifest.json'),'plotter_sha256':digest(Path(__file__)),'image_sha256':digest(a.output/name),'size_px':[3200,2000],'data':info});print(a.output/name)
if __name__=='__main__':main()
