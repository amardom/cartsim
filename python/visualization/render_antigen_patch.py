"""Render A/B/OR coverage. Smoke campaigns may only produce a preview."""
import argparse,csv,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from .render_spatial_patch import Scene,text,load,W,H,RH,COLORS
from validate_antigen_patch import validate,CLASSES
from validate_coculture import require,read
from study_support import digest,atomic_json
from antigen_campaign_validation import check_campaign
from .progressive_video import progressive_indices,progressive_repetitions
from prepare_progressive_video_frames import verify_original_files
STRATEGIES=('A','B','OR');CLASS_COLORS=('#4db9cd','#b89ae6','#86c967','#9cabb8');CLASS_LABELS=('A+ B-','A- B+','A+ B+','A- B-')
class AntigenScene(Scene):
 def __init__(self,renderer,classes):
  super().__init__(renderer);self.classes=classes;self.class_groups=[]
  # Hide the two inherited generic live-target actors; retain dead/CAR-T/trails.
  renderer.GetActors().GetItemAsObject(0).SetVisibility(False);renderer.GetActors().GetItemAsObject(1).SetVisibility(False)
  for color in CLASS_COLORS:
   rgb=tuple(int(color[i:i+2],16)/255 for i in (1,3,5))
   for opacity in (1.,.23):
    poly=vtk.vtkPolyData();mapper=vtk.vtkGlyph3DMapper();mapper.SetInputData(poly);mapper.SetSourceConnection(self.sphere.GetOutputPort());mapper.SetScaleArray('radius');mapper.SetScaleModeToScaleByMagnitude();mapper.ScalarVisibilityOff();actor=vtk.vtkActor();actor.SetMapper(mapper);prop=actor.GetProperty();prop.SetColor(*rgb);prop.SetOpacity(opacity);prop.SetInterpolationToPBR();prop.SetRoughness(.32);renderer.AddActor(actor);self.class_groups.append(poly)
 def update(self,frames,index):
  outside=super().update(frames,index);_,xyz,a,_=frames[index];target=a['cell_type']==0;alive=target&(a['cell_state']==0);front=xyz@np.array([.55,.65,.52])>0;labels=np.full(len(xyz),-1,dtype=int);labels[target]=self.classes[a['cell_id'][target].astype(int)]
  for c in range(4):
   for hemisphere in range(2):
    mask=alive&(labels==c)&(front if hemisphere else ~front);poly=self.class_groups[c*2+hemisphere];points=vtk.vtkPoints();points.SetData(numpy_to_vtk(xyz[mask],deep=True));poly.SetPoints(points);r=numpy_to_vtk(a['radius_um'][mask],deep=True);r.SetName('radius');poly.GetPointData().AddArray(r);poly.Modified()
  return outside

def split_survivors(alive_by_class,initial_by_class,strategy):
 require(strategy in STRATEGIES,'Unknown recognition strategy')
 alive=np.asarray(alive_by_class,dtype=float);initial=np.asarray(initial_by_class,dtype=float)
 require(alive.shape==initial.shape==(4,) and np.all(np.isfinite(alive)) and np.all(np.isfinite(initial)) and np.all(initial>=0) and np.all(alive>=0) and np.all(alive<=initial+1e-8),'Invalid class survival')
 mask=np.array([True,False,True,False] if strategy=='A' else [False,True,True,False] if strategy=='B' else [True,True,True,False])
 recognized=float(alive[mask].sum());uncovered=float(alive[~mask].sum());eligible=float(initial[mask].sum());ineligible=float(initial[~mask].sum())
 return {'recognizable_alive':recognized,'uncovered_alive':uncovered,'initial_recognizable':eligible,'initial_uncovered':ineligible,'recognizable_survival_fraction':recognized/eligible if eligible else None,'uncovered_survival_fraction':uncovered/ineligible if ineligible else None,'total_alive':recognized+uncovered}

def number(value):return f'{value:.1f}'.rstrip('0').rstrip('.')
def survival_label(alive,initial):return f'{number(alive)} / {number(initial)}' if initial else f'{number(alive)} (none initially)'
def playback_indices(frame_count):return list(range(0,frame_count,2))
def frame_repetitions(index,last_index,time_min):return 36 if index==0 else 48 if index==last_index else 2 if time_min<=20 else 1

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('output',type=Path);p.add_argument('--mixture',default='balanced');p.add_argument('--preview',action='store_true');p.add_argument('--progressive-sources',type=Path);a=p.parse_args()
 evidence=check_campaign(a.campaign,allowed_modes=('study','smoke','verification') if a.preview else ('study',));manifest=evidence['manifest'];require(a.mixture in manifest['mixtures'],'Unknown mixture')
 seed=manifest['seeds'][0];dt=manifest['dts'][0];duration=manifest['duration_min'];data=[];maps=[];audited=evidence['rows']
 dense=None;dense_rows={}
 if a.progressive_sources:
  dense=json.loads((a.progressive_sources/'manifest.json').read_text());require(manifest['mode']=='study' and dense['status']=='complete' and dense['dense_solver_states'] is True and dense['seed']==seed and dense['dt']==dt and dense['mixture']==a.mixture and dense['campaign_manifest_sha256']==digest(a.campaign/'manifest.json'),'Invalid dense antigen evidence')
  dense_rows={row['strategy']:row for row in json.loads((a.progressive_sources/'cases.json').read_text())}
 for strategy in STRATEGIES:
  folder=a.campaign/'cases'/f'{a.mixture}_{strategy}_{seed}_dt{dt}';shown=folder
  if dense:
   shown=a.progressive_sources/'cases'/folder.name;original=next(row for row in audited if row['folder']==folder.name);verify_original_files(shown,original['audit']['hashes']);require(validate(shown)==dense_rows[strategy]['audit'],'Dense antigen frames changed')
  data.append(load(shown));maps.append(read(shown/'antigen_map.csv'))
 require(all([f[0] for f in d]==[f[0] for f in data[0]] for d in data),'Frame times differ')
 a.output.mkdir(parents=True,exist_ok=False)
 classes=np.array([CLASSES.index(r['profile']) for r in maps[0]]);initial=np.bincount(classes,minlength=4);means=[];class_means=[]
 for strategy in STRATEGIES:
  records=[]
  for chosen_seed in manifest['seeds']:
   folder=a.campaign/'cases'/f'{a.mixture}_{strategy}_{chosen_seed}_dt{dt}';source=next(r['audit'] for r in audited if r['folder']==folder.name);require(digest(folder/'counts.csv')==source['hashes']['counts.csv'],'Cohort curve changed');records.append(read(folder/'counts.csv'))
  means.append(np.mean([[int(r['alive']) for r in run] for run in records],axis=0));class_means.append(np.mean([[[int(r['alive_'+c]) for c in CLASSES] for r in run] for run in records],axis=0))
 final_groups={strategy:split_survivors(values[-1],initial,strategy) for strategy,values in zip(STRATEGIES,class_means)}
 window=vtk.vtkRenderWindow();window.SetOffScreenRendering(1);window.SetSize(W,RH);window.SetMultiSamples(0);window.SetAlphaBitPlanes(1);scenes=[]
 for k in range(3):
  renderer=vtk.vtkRenderer();renderer.SetViewport(k/3,0,(k+1)/3,1);window.AddRenderer(renderer);scenes.append(AntigenScene(renderer,classes))
 capture=vtk.vtkWindowToImageFilter();capture.SetInput(window);capture.SetInputBufferTypeToRGB();capture.ReadFrontBufferOff();capture.ShouldRerenderOff();encoder=None;video=a.output/'antigen_coverage_3d.mp4';last=len(data[0])-1
 if not a.preview:encoder=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','12','-i','-','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
 indices=sorted({0,min(40,last),len(data[0])//2,last}) if a.preview and manifest['mode']=='study' else [len(data[0])//2] if a.preview else playback_indices(len(data[0]));written=0
 motion=None
 if dense:
  indices,motion=progressive_indices([f[0] for f in data[0]],'antigen')
  if a.preview:indices=sorted(set(np.searchsorted([f[0] for f in data[0]],[0,2,10,20,60,duration]).tolist()+[len(data[0])//2]))
 try:
  for frame_number,index in enumerate(indices):
   outside=[scene.update(frames,index) for scene,frames in zip(scenes,data)];window.Render();capture.Modified();capture.Update();rgb=vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars()).reshape(RH,W,3)[::-1].copy();im=Image.new('RGB',(W,H),'#0b1422');im.paste(Image.fromarray(rgb),(0,190));d=ImageDraw.Draw(im);t=data[0][index][0];row_index=round(t/dt)
   text(d,(45,24),'WHAT REMAINS AFTER BROADER ANTIGEN TARGETING?',36,bold=True);text(d,(1650,37),f'{t:5.1f} / {duration:g} min',25,bold=True)
   subtitle='Broader recognition helps; recognizable tumor cells still survive.' if index==last and manifest['mode']=='study' else 'Same antigen map, CAR-T dose and attack rate. Fixed A/B labels; ideal OR recognition.'
   text(d,(47,78),subtitle,23,color='#b9cbdc')
   for label,color,x in zip(('A only','B only','A + B','Neither'),CLASS_COLORS,(50,290,530,770)):text(d,(x,116),label,21,color,bold=True)
   if manifest['mode']!='study':text(d,(1170,116),'TECHNICAL PREVIEW ONLY',19,color='#efb05b',bold=True)
   else:text(d,(1170,116),'Progressive playback; real snapshots' if dense else 'Slower opening; simulation time shown',18,color='#a7b9cb')
   for k,(strategy,color) in enumerate(zip(STRATEGIES,COLORS)):
    x=25+k*640;text(d,(x,155),'Target '+('A OR B' if strategy=='OR' else strategy),27,color,bold=True);row=data[k][index][3];group=split_survivors([int(row['alive_'+c]) for c in CLASSES],initial,strategy)
    text(d,(x,716),'Uncovered alive: '+survival_label(group['uncovered_alive'],group['initial_uncovered']),24,color='#aab9c7',bold=True)
    text(d,(x,753),'Recognizable alive: '+survival_label(group['recognizable_alive'],group['initial_recognizable']),24,color='#e5eef6',bold=True)
    text(d,(x,788),f"Total alive {row['alive']} / 200 | CAR-T outside {row['outside_initial_box']}/20 | Hidden {outside[k]}",17,color='#a7b9cb')
    length=20*RH/220;d.line((x+20,675,x+20+length,675),fill='#d3e0e8',width=3);text(d,(x+20,648),'20 um',16,color='#c5d5e0')
   gx,gy,gw,gh=105,861,700,94;text(d,(50,826),'Mean live targets: A / B / OR',22,bold=True)
   for value in (0,100,200):
    yy=gy+gh*(1-value/200);d.line((gx,yy,gx+gw,yy),fill='#29384a');text(d,(gx-40,yy-9),str(value),16,color='#94a9bd')
   for curve,color in zip(means,COLORS):
    points=[(gx+i/(len(curve)-1)*gw,gy+gh*(1-curve[i]/200)) for i in range(row_index+1)]
    if len(points)>1:d.line(points,fill=color,width=3)
   for tick in np.linspace(0,duration,5):text(d,(gx+tick/duration*gw-10,962),f'{tick:g}',16,color='#94a9bd')
   text(d,(980,826),f'Who remains? {len(manifest["seeds"])}-run means',22,bold=True)
   for x,label in ((995,'Policy'),(1150,'Uncovered'),(1380,'Recognizable / eligible'),(1775,'Total')):text(d,(x,861),label,17,color='#9fb2c5')
   for k,(strategy,color) in enumerate(zip(STRATEGIES,COLORS)):
    group=split_survivors(class_means[k][row_index],initial,strategy);y=892+30*k;text(d,(1000,y),strategy,20,color,bold=True)
    text(d,(1150,y),survival_label(group['uncovered_alive'],group['initial_uncovered']),19,color='#aab9c7')
    fraction=group['recognizable_survival_fraction'];label=survival_label(group['recognizable_alive'],group['initial_recognizable'])+(f' ({fraction:.0%})' if fraction is not None else '')
    text(d,(1380,y),label,19);text(d,(1775,y),number(group['total_alive']),19,bold=True)
   text(d,(45,1005),f'3D + counters: fixed seed {seed}. Curves + table: all {len(manifest["seeds"])} seeds, dt={dt:g} min. Gold: CAR-T; coral: dead targets. Translucency is a display aid.',17)
   text(d,(45,1037),'SYNTHETIC. Fixed A/B labels, ideal OR; static targets, open domain. No antigen evolution or calibrated dual-CAR product.',18,color='#efb05b')
   if a.preview:
    im.save(a.output/f'frame_{index:04d}.png')
    if index==len(data[0])//2:im.save(a.output/'preview.png')
   else:
    if (dense and frame_number in (0,12,60,120,len(indices)-1)) or (not dense and index in (0,40,len(data[0])//2,last)):im.save(a.output/f'frame_{index:04d}.png')
    for _ in range(progressive_repetitions(index,last) if dense else frame_repetitions(index,last,t)):encoder.stdin.write(im.tobytes());written+=1
   if not a.preview and index%80==0:print(f'Rendered {t:g} / {duration:g} min',flush=True)
  if encoder:encoder.stdin.close();require(encoder.wait()==0,'Encoding failed')
 except BaseException:
  if encoder:encoder.kill()
  raise
 finally:window.Finalize()
 artifacts={'preview_sha256':digest(a.output/'preview.png')} if a.preview else {'video_sha256':digest(video),'frames':written,'fps':12}
 atomic_json(a.output/'render_manifest.json',{'synthetic':True,'mode':manifest['mode'],'preview':a.preview,'mixture':a.mixture,'seed':seed,'calibrated':False,'question':'What remains after broader antigen targeting?','progressive_playback':bool(dense),'motion':motion,'dense_manifest_sha256':digest(a.progressive_sources/'manifest.json') if dense else None,'presentation_revision':'Real dense snapshots and continuously eased clock' if dense else 'Uncovered versus recognizable survivors, normalized denominators, slower opening','survivor_groups_are_not_cause_identification':True,'final_cohort_survivor_groups':final_groups,'initial_class_counts':initial.tolist(),'campaign_manifest_sha256':digest(a.campaign/'manifest.json'),'renderer_sha256':digest(Path(__file__)),'shared_renderer_sha256':digest(Path(__file__).with_name('render_spatial_patch.py')),'helper_sha256':digest((Path(__file__).resolve().parents[1]/'study_support.py')),'campaign_checker_sha256':digest((Path(__file__).resolve().parents[1]/'antigen_campaign_validation.py')),'artifacts':artifacts,'view_radius_um':100,'live_front_opacity':.23,'source_indices':indices,'playback':'Continuous PCHIP clock; every motion state is distinct, no initial hold; final 3-s hold' if dense else 'Initial 3-s hold; first 20 simulated minutes at 2 output frames per source; later original cadence; final 4-s hold','interpretation':'Eligible survivors can reflect encounter, attack or horizon limitations; the partition alone does not identify which. Ideal OR is not a real dual-CAR product.'});print('Preview prepared.' if a.preview else video)
if __name__=='__main__':main()
