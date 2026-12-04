"""Computed 3D response/regrowth with disclosed outcome selection and full-cohort curves."""
import argparse,json,math,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from .render_spatial_patch import load,W,H,RH
from .render_spatial_regrowth import GrowthScene,text
from prepare_spatial_dose_video import PANELS,RULE,select_seed,verify_core
from report_spatial_dose import check_campaign
from spatial_dose_study import CONDITIONS,SEEDS,inspect
from validate_coculture import read,require
from study_support import atomic_json,digest
from .progressive_video import progressive_indices,progressive_repetitions
NAMES=('200 CAR-T: retained','200 CAR-T: loss','400 CAR-T: retained')
COLORS=('#59d6c0','#ef8098','#8cafff')

def playback_indices():return list(range(31))+list(range(33,241,3))+list(range(241,361))
def repetitions(index):return 36 if index==0 else 48 if index==360 else 9 if index<=10 else 5 if index<=30 else 2 if index<=240 else 1

def opening_style(t,progressive=False):
 # Presentation only. No positions, radii, identities or counters are edited.
 if t>=60:return {'effector_opacity':1.,'trail_opacity':.35}
 progress=max(0.,t/60) if progressive else max(0.,(t-20)/40)
 if progressive:progress=progress*progress*(3-2*progress)
 return {'effector_opacity':.35+.65*progress,'trail_opacity':.08+.27*progress}

def apply_opening_style(scene,t,progressive=False):
 style=opening_style(t,progressive);scene.group_actors[3].GetProperty().SetOpacity(style['effector_opacity']);scene.trail_actor.GetProperty().SetOpacity(style['trail_opacity'])

def check_sources(campaign,sources):
 rows,folders,summary=check_campaign(campaign);seed,eligible=select_seed(rows);m=json.loads((sources/'manifest.json').read_text());require(m['status']=='complete' and m['seed']==seed and m['eligible_seeds']==eligible and m['selection_rule']==RULE and m['panels']==list(PANELS) and m['outcome_conditioned_selection'] is True and m['dt']==.05,'Changed/incomplete frame selection');require(m['campaign_manifest_sha256']==digest(campaign/'manifest.json'),'Frame source cohort changed')
 original={(r['condition'],r['seed'],r['dt']):r for r in rows};saved={r['condition']:r for r in json.loads((sources/'cases.json').read_text())};framed={}
 for c in PANELS:
  folder=sources/c;verify_core(folder,original[c,seed,.05]);current=inspect(folder,c,seed,.05,720.);require(current==saved[c]['result'],'Changed frame evidence');framed[c]=current
 return seed,folders,summary,framed

def stage(t,result):
 c=result['classification']
 if c['extinction_time_min'] is not None and t>=c['extinction_time_min']:return 'EXTINCTION — no living targets'
 if c['regrowth_confirmed_min'] is not None and t>=c['regrowth_confirmed_min']:return 'RESPONSE → CONFIRMED REGROWTH'
 if c['response_time_min'] is not None and t>=c['response_time_min']:return 'RESPONSE — residual cells remain'
 return 'INITIAL ELIMINATION'

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('sources',type=Path);p.add_argument('output',type=Path);p.add_argument('--preview',action='store_true');p.add_argument('--progressive',action='store_true');a=p.parse_args();seed,folders,summary,framed=check_sources(a.campaign,a.sources);a.output.mkdir(parents=True,exist_ok=False)
 require(not a.progressive or json.loads((a.sources/'manifest.json').read_text()).get('dense_solver_states') is True,'Need verified dense solver states for progressive motion')
 data=[load(a.sources/c) for c in PANELS];lineages=[read(a.sources/c/'lineages.csv') for c in PANELS];require(all([f[0] for f in d]==[f[0] for f in data[0]] for d in data),'Frame times differ');means={}
 for c in PANELS:
  for dt in (.1,.05):
   runs=[read(folders[c,s,dt]/'counts.csv') for s in SEEDS];means[c,dt]=np.mean([[int(row['alive']) for row in run] for run in runs],axis=0)
 fine={r['condition']:r for r in summary['by_condition'] if r['dt']==.05};paired={r['condition']:r for r in summary['paired_timesteps']};ymax=max(200.,max(v.max() for v in means.values()),max(float(f[3]['alive']) for d in data for f in d))*1.08
 window=vtk.vtkRenderWindow();window.SetOffScreenRendering(1);window.SetSize(W,RH);window.SetMultiSamples(0);window.SetAlphaBitPlanes(1);scenes=[]
 for k,c in enumerate(PANELS):
  renderer=vtk.vtkRenderer();renderer.SetViewport(k/3,0,(k+1)/3,1);window.AddRenderer(renderer);scene=GrowthScene(renderer,lineages[k],CONDITIONS[c]['effectors']);renderer.GetActiveCamera().SetParallelScale(145);scenes.append(scene)
 capture=vtk.vtkWindowToImageFilter();capture.SetInput(window);capture.SetInputBufferTypeToRGB();capture.ReadFrontBufferOff();capture.ShouldRerenderOff();encoder=None;video=a.output/'spatial_response_regrowth_3d.mp4';indices=[0,5,10,30,72,360] if a.preview else playback_indices();written=0
 motion=None
 if a.progressive:
  indices,motion=progressive_indices([f[0] for f in data[0]],'dose')
  if a.preview:indices=sorted(set(np.searchsorted([f[0] for f in data[0]],[0,2,10,20,60,144,360,720]).tolist()))
 if not a.preview:encoder=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','12','-i','-','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
 try:
  for frame_number,index in enumerate(indices):
   t=data[0][index][0]
   for scene in scenes:apply_opening_style(scene,t,a.progressive)
   hidden=[scene.update(frames,index) for scene,frames in zip(scenes,data)];window.Render();capture.Modified();capture.Update();rgb=vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars()).reshape(RH,W,3)[::-1].copy();im=Image.new('RGB',(W,H),'#0b1422');im.paste(Image.fromarray(rgb),(0,190));d=ImageDraw.Draw(im);t=data[0][index][0]
   text(d,(45,24),'RELAPSE SCENARIO: RESPONSE THEN REGROWTH',37,bold=True);text(d,(1605,35),f'{t:5.1f} / 720 min',27,bold=True)
   text(d,(47,80),'Can an initial response persist when effectors are lost?',25,color='#bccddd');text(d,(1410,83),'Gradual playback / real snapshots' if a.progressive else 'Slow opening / translucent CAR-T' if t<60 else 'Playback speed varies',18,color='#a7b9cb')
   text(d,(47,119),f'Seed {seed}: lowest qualifying seed, selected by outcomes. Cohort curves include all eight seeds; no patient calibration.',19,color='#a7b9cb')
   for k,(c,name,color) in enumerate(zip(PANELS,NAMES,COLORS)):
    x=25+640*k;row=data[k][index][3];initial=CONDITIONS[c]['effectors'];text(d,(x,155),name,27,color,bold=True)
    text(d,(x,716),f"Live targets {row['alive']} / 200  |  CAR-T {row['alive_effectors']} / {initial}",22,bold=True)
    text(d,(x,752),f"Lost {row['lost_effectors']}  |  Outside box {row['outside_initial_box']}  |  Hidden {hidden[k]}",18,color='#a7b9cb')
    text(d,(x,780),stage(t,framed[c]),21,color,bold=True)
    result=fine[c]['outcome_counts'];n=fine[c]['runs']
    caption=f"Fine: {result['residual_without_observed_regrowth']}/{n} residual; horizon-censored" if k==0 else f"Fine: {result['regrowth_after_response']}/{n} regrowth; both dt: {paired[c]['regrowth_at_both_timesteps']}/{n} seeds" if k==1 else f"Both dt: {result['extinction_without_regrowth']}/{n} extinction"
    text(d,(x,813),caption,17,color='#b8c9d8')
    length=20*RH/290;d.line((x+20,676,x+20+length,676),fill='#d3e0e8',width=3);text(d,(x+20,650),'20 um',16)
    gx,gy,gw,gh=x+45,849,545,95
    def yy(v):return gy+gh*(1-math.log1p(float(v))/math.log1p(ymax))
    for tick in (0,10,100):
     y=yy(tick);d.line((gx,y,gx+gw,y),fill='#29384a');text(d,(gx-35,y-9),tick,15,color='#94a9bd')
    for threshold in (50,100):
     y=yy(threshold)
     for offset in range(0,545,12):d.line((gx+offset,y,min(gx+offset+5,gx+gw),y),fill='#667587')
    for dt in (.1,.05):
     curve=means[c,dt];end=round(t/dt);stride=max(1,round(2/dt));pts=[(gx+i/(len(curve)-1)*gw,yy(curve[i])) for i in range(0,end+1,stride)]
     if len(pts)>1:
      if dt==.05:d.line(pts,fill=color,width=3)
      else:
       for j in range(0,len(pts)-1,3):d.line(pts[j:j+2],fill=color,width=1)
    selected=[(gx+f[0]/720*gw,yy(f[3]['alive'])) for f in data[k][:index+1]]
    if len(selected)>1:d.line(selected,fill='#d8e0e9',width=1)
    for tick in (0,180,360,540,720):text(d,(gx+tick/720*gw-10,951),tick,15,color='#94a9bd')
   text(d,(45,981),'Cells: teal original | violet descendants | gold CAR-T | coral dead. Links: lineage. Translucency: display aid.',18)
   text(d,(45,1008),'Curves: colored 8-run means (solid dt=0.05, dashed dt=0.10); white illustrated seed. Count axis: log(1+n).',18,color='#a7b9cb')
   text(d,(45,1040),'SYNTHETIC. Response ≤50; rebound ≥100 for 20 min. Open domain, fixed parents, no clinical relapse prediction.',18,color='#efb05b')
   if a.preview or (a.progressive and frame_number in (0,12,60,120,240,len(indices)-1)) or (not a.progressive and index in (0,5,10,30,72,180,360)):im.save(a.output/f'frame_{index:04d}.png')
   if encoder:
    for _ in range(progressive_repetitions(index,indices[-1]) if a.progressive else repetitions(index)):encoder.stdin.write(im.tobytes());written+=1
    if index%30==0:print(f'Rendered simulation time {t:.0f} / 720 min',flush=True)
  if encoder:encoder.stdin.close();require(encoder.wait()==0,'Encoding failed')
 except BaseException:
  if encoder:encoder.kill()
  raise
 finally:window.Finalize()
 atomic_json(a.output/'video_manifest.json',{'synthetic':True,'calibrated':False,'preview':a.preview,'selection_rule':RULE,'outcome_conditioned_selection':True,'seed':seed,'panels':list(PANELS),'all_cohort_seeds':list(SEEDS),'full_cohort_cases':144,'illustration_dt':.05,'fps':12,'frames':written,'variable_playback_speed':True,'progressive_playback':a.progressive,'motion':motion,'presentation_revision':'dense real states and continuously eased clock' if a.progressive else 'slower opening, reduced early CAR-T opacity','opening_repetitions':{'initial_hold':1,'all_motion_samples':1,'final_hold':36} if a.progressive else {'initial_hold':36,'up_to_20_min':9,'22_to_60_min':5},'early_effector_opacity':.35,'early_trail_opacity':.08,'original_style_restored_at_min':60,'presentation_changes_physics':False,'source_indices':indices,'parallel_camera_scale_um':145,'view_radius_um':135,'front_target_opacity':.23,'transparency_changes_physics':False,'campaign_manifest_sha256':digest(a.campaign/'manifest.json'),'frame_manifest_sha256':digest(a.sources/'manifest.json'),'renderer_sha256':digest(Path(__file__)),'scene_sha256':digest(Path(__file__).with_name('render_spatial_regrowth.py')),'base_scene_sha256':digest(Path(__file__).with_name('render_spatial_patch.py')),'cohort_summary':summary,'video_sha256':None if a.preview else digest(video)})
 print(a.output)
if __name__=='__main__':main()
