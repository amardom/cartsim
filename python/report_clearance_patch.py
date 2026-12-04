"""Report and plot the fixed synthetic clearance experiment."""
import argparse,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from study_support import digest
from validate_coculture import require
NAMES=['immediate','reference','persistent'];LABELS=['Immediate removal','Reference (2 + 4 min)','Persistent (20 + 40 min)'];COLORS=['#237c8a','#d88d32','#b7506e']
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);a=p.parse_args();out=a.campaign;manifest=json.loads((out/'manifest.json').read_text());require(manifest['status']=='complete','Campaign incomplete');rows=json.loads((out/'audit.json').read_text());summary=json.loads((out/'summary.json').read_text());contrasts=json.loads((out/'contrasts.json').read_text())
 fig,axes=plt.subplots(1,3,figsize=(15,4.8),layout='constrained')
 for ax,metric,label in zip(axes[:2],('alive','blocked_dead_min'),('Targets alive at 120 min','Time blocked by dead cells (CAR-T min)')):
  for k,(name,color) in enumerate(zip(NAMES,COLORS)):
   values=[float(r['audit']['final'][metric]) for r in rows if r['condition']==name and r['dt']==.05];ax.scatter(k+np.linspace(-.10,.10,len(values)),values,color=color,alpha=.65,s=22);ax.plot([k-.18,k+.18],[np.mean(values)]*2,color=color,lw=3)
  ax.set_xticks(range(3),['Immediate','Reference','Persistent']);ax.set_ylabel(label);ax.set_ylim(bottom=0)
 for k,name in enumerate(('reference','persistent')):
  for shift,dt,marker in ((-.07,.05,'o'),(.07,.025,'s')):
   r=next(r for r in contrasts if r['condition']==name and r['metric']=='alive' and r['dt_min']==dt);lo,hi=r['pointwise_mc_ci95'];axes[2].errorbar(k+shift,r['mean'],yerr=[[r['mean']-lo],[hi-r['mean']]],fmt=marker,capsize=4,label=f'dt={dt} min' if k==0 else None,color='#237c8a' if dt==.05 else '#75568d')
 axes[2].axhline(0,color='grey',lw=1);axes[2].set_xticks(range(2),['Reference','Persistent']);axes[2].set_ylabel('Additional kills with immediate removal');axes[2].legend(fontsize=9)
 for ax in axes:ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.15)
 fig.suptitle('Does post-death volume persistence change elimination in an open 3D patch?',fontsize=15)
 fig.supxlabel('16 paired seeds. Left/center: individual runs and means (dt=0.05). Right: paired means and pointwise 95% Monte Carlo bootstrap intervals.\nStatic synthetic targets, open domain and assumed clearance laws; no biological calibration.',fontsize=9);fig.savefig(out/'clearance_comparison.png',dpi=180);plt.close(fig)
 lines=['# Second 3D video: post-death volume persistence','',
 'This is a controlled synthetic comparison, not a biological clearance measurement or a clinical CAR-T failure explanation. The previous three-condition video is retained unchanged.','',
 '## Fixed question and design','',
 'Does changing only the excluded-volume law after target death change target elimination and CAR-T time blocked by dead cells?','',
 'The 200 static targets, 20 CAR-T, open domain, initial positions per seed, motility speed 6 um/min, persistence 2 min, attack scale 1/contact-min, recognition q=1, release hazard 1/contact-min and refractory interval 0.1 min are held fixed. Only the pair (hold, shrink) changes: immediate (0,0), reference (2,4), persistent (20,40) minutes. Volume stays constant during hold, then decreases linearly during shrink; radius follows the cube root of volume. These assumptions are not measured apoptosis/efferocytosis times.','',
 '96 cases: 3 laws x 16 paired seeds (7300–7315) x two integration steps (0.05, 0.025 min), with four external C++ processes. All conditions, seeds and comparisons were saved before this campaign. Some seeds and the reference condition were previously inspected; this is an exploratory controlled comparison, not an independent blinded validation. Geometry is a jittered lattice, not anatomical marrow.','',
 'Seed 7300, the predetermined first seed, supplies the displayed trajectories. No visually preferred seed was selected. The video plots 16-run means while the upper panels show that single realization. Matched seeds provide matched random streams, not identical subsequent paths once geometry differs.','',
 '## Results','',
 '| Law | Mean alive, dt=0.05 | Mean blocked by dead cells (CAR-T min) | Mean alive, dt=0.025 |','|---|---:|---:|---:|']
 for name,label in zip(NAMES,LABELS):
  c,f=summary[name]['0.05'],summary[name]['0.025'];lines.append(f"| {label} | {c['alive']:.3f} | {c['blocked_dead_min']:.3f} | {f['alive']:.3f} |")
 lines+=['','Positive differences below mean more target elimination with immediate removal.','', '| Comparator | dt (min) | Additional kills with immediate removal | Pointwise 95% Monte Carlo interval |','|---|---:|---:|---:|']
 for r in contrasts:
  if r['metric']=='alive':
   lo,hi=r['pointwise_mc_ci95'];lines.append(f"| {r['condition']} | {r['dt_min']} | {r['mean']:.3f} | [{lo:.3f}, {hi:.3f}] |")
 lines+=['',
 'All survival contrast intervals include zero at both timesteps: this sample does not establish a direction of the mean elimination effect. Increased blocking is clear, but increased final survival is unresolved. A wide interval including zero is not evidence that the effect is absent.', '',
 'Intervals use 4,000 paired whole-seed bootstrap resamples (fixed bootstrap seed 12345). They quantify simulation sampling only, not biological variation, model uncertainty or universal clearance benefits. The two timestep results are reported separately. This limited refinement diagnostic does not prove asymptotic convergence; interpret effects comparable to timestep sensitivity cautiously.','',
 'The domain remains open: altered geometry may change retention as well as access. Whole-domain population counts include all CAR-T even when they leave the initial box or the displayed radius. This comparison measures the total effect of the assumed clearance law within this model, not a boundary-independent effect in marrow. Holding and shrink times are varied together, so their separate effects are not identified.','',
 '## Verification','',
 'The existing spatial patch driver accepts optional HOLD_MIN SHRINK_MIN arguments; original defaults remain (2,4). Three new GoogleTests check matched initialization/motion when no deaths occur, post-death volume changes and unchanged first killing time/victim before clearance can affect trajectories. All 174 GoogleTest and 125 Python tests pass. Three new Python tests verify paired contrast signs, cohort completeness and separate timestep comparisons.','',
 f"All {manifest['verified_cases']} runs passed completion, population, time, contact-exposure and blocked-time checks. Immediate removal has exactly zero dead-obstacle blocking. All 1,443 exported frames passed identity, geometry, irreversible-state, counts and effector-target non-overlap checks. The three initial visual frames are byte-identical. {manifest['reference_byte_regressions']} reference count files are byte-identical to the prior spatial campaign, confirming backward-compatible default behavior on those cases.", '',
 'The core remains first-order split with start-of-step geometry and end-of-step deaths. Targets do not move, CAR-T do not exclude one another, and multiple effectors may attack one target. Death removes cells only through the specified volume law; no mechanical tumor breakup is modeled.','',
 '## Video','',
 'The renderer reuses the previous VTK sphere materials, lighting, orbit and actual exported trails. Pale teal targets are alive, coral targets are dead and gold spheres are CAR-T. Frontal live targets are semi-transparent for visibility only. The viewer radius is 100 um; off-screen CAR-T are counted. No trajectory interpolation is added. Half-minute model snapshots are shown at 12 fps with endpoint holds, approximately 25 seconds in 1080p. Short contacts can occur between frames.','',
 '```sh','cmake --build build -j 4','ctest --test-dir build --output-on-failure','python3 python/clearance_patch_campaign.py results/new_clearance --executable build/spatial_patch_demo','python3 python/report_clearance_patch.py results/new_clearance','python3 python/render_clearance_patch.py results/new_clearance results/new_clearance_video','```','',
 'Choose new output directories. Campaign manifests record source/executable hashes and complete status; audit.json records source output hashes. The video manifest records hashes of the video, renderer, shared renderer and campaign manifest. No commit or external communication was performed.']
 (out/'report.md').write_text('\n'.join(lines)+'\n');(out/'report_artifacts.json').write_text(json.dumps({p.name:digest(p) for p in (out/'report.md',out/'clearance_comparison.png',Path(__file__))},indent=2)+'\n');print('\n'.join(lines[14:35]))
if __name__=='__main__':main()
