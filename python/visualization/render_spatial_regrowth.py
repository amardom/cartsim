"""Render computed spatial births and lineages from the complete fixed pilot."""
import argparse,json,math,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from .render_spatial_patch import Scene,text as scene_text,load,W,H,RH
from validate_coculture import read,require
from spatial_regrowth_study import CONDITIONS,SEEDS,DTS,DURATION,inspect,summarize
from study_support import atomic_json,digest
from .progressive_video import history_indices
PANELS=['retained_growth','loss_growth','loss_no_growth']
NAMES=['CAR-T retained + growth','CAR-T loss + growth','CAR-T loss, no growth']
COLORS=['#59d6c0','#ef8098','#8cafff','#d9bf73']
ALL=list(CONDITIONS)
def text(d,xy,value,*args,**kwargs):return scene_text(d,xy,str(value),*args,**kwargs)

def check_campaign(folder):
 m=json.loads((folder/'manifest.json').read_text());require(m['status']=='complete' and m['mode']=='pilot','Need complete scientific pilot, not verification')
 require(m['seeds']==SEEDS and m['dts']==DTS and m['duration_min']==DURATION and m['conditions']=={k:list(v) for k,v in CONDITIONS.items()},'Changed spatial design')
 old=json.loads((folder/'cases.json').read_text());rows=[]
 for c in CONDITIONS:
  for seed in SEEDS:
   for dt in DTS:
    name=f'{c}_{seed}_dt{dt}';row=inspect(folder/'cases'/name,c,seed,dt,DURATION);row['folder']=name;rows.append(row)
 rows.sort(key=lambda r:(r['condition'],r['seed'],r['dt']));require(rows==old,'Changed audited spatial evidence');summary=summarize(rows);require(summary==json.loads((folder/'summary.json').read_text()),'Changed spatial summary')
 return m,rows,summary

class GrowthScene(Scene):
 def __init__(self,renderer,lineage,effector_count=20):
  require(isinstance(effector_count,int) and 0<=effector_count<=1000,'Invalid scene effector count');self.effector_count=effector_count
  super().__init__(renderer);self.lineage=lineage;self.sphere.SetThetaResolution(16);self.sphere.SetPhiResolution(12);renderer.SetMaximumNumberOfPeels(2)
  self.desc=[]
  for opacity in (1.,.23):
   poly=vtk.vtkPolyData();mapper=vtk.vtkGlyph3DMapper();mapper.SetInputData(poly);mapper.SetSourceConnection(self.sphere.GetOutputPort());mapper.SetScaleArray('radius');mapper.SetScaleModeToScaleByMagnitude();mapper.ScalarVisibilityOff();actor=vtk.vtkActor();actor.SetMapper(mapper);actor.GetProperty().SetColor(.67,.52,.91);actor.GetProperty().SetOpacity(opacity);actor.GetProperty().SetInterpolationToPBR();actor.GetProperty().SetRoughness(.30);renderer.AddActor(actor);self.desc.append(poly)
  self.links=vtk.vtkPolyData();mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(self.links);actor=vtk.vtkActor();actor.SetMapper(mapper);actor.GetProperty().SetColor(.8,.65,1);actor.GetProperty().SetLineWidth(2);renderer.AddActor(actor)
  renderer.GetActiveCamera().SetParallelScale(145)
 def update(self,frames,index):
  t,xyz,a,_=frames[index];ids=a['cell_id'].astype(int);target=a['cell_type']==0;alive=target&(a['cell_state']==0);dead=target&(a['cell_state']==1);cart=~target;founding=alive&(ids<200);descendant=alive&(ids>=200);front=xyz@np.array([.55,.65,.52])>0;visible=np.linalg.norm(xyz,axis=1)<=135
  for poly,mask in zip(self.groups+self.desc,[founding&~front,founding&front,dead,cart&visible,descendant&~front,descendant&front]):
   points=vtk.vtkPoints();points.SetData(numpy_to_vtk(xyz[mask],deep=True));poly.SetPoints(points);r=numpy_to_vtk(a['radius_um'][mask],deep=True);r.SetName('radius');poly.GetPointData().AddArray(r);poly.Modified()
  points=vtk.vtkPoints();lines=vtk.vtkCellArray()
  trail_frames=history_indices(frames,index,16.0,9)
  for ident in range(1000000000,1000000000+self.effector_count):
   history=[]
   for h in history_indices(frames,index,16.,9):
    _,p,b,_=frames[h]
    match=p[b['cell_id']==ident]
    if not len(match) or np.linalg.norm(match[0])>135:history=[]
    else:history.append(match[0])
   if len(history)>1:
    point_ids=[points.InsertNextPoint(*p) for p in history];lines.InsertNextCell(len(point_ids))
    for j in point_ids:lines.InsertCellPoint(j)
  self.trails.SetPoints(points);self.trails.SetLines(lines);self.trails.Modified()
  points=vtk.vtkPoints();lines=vtk.vtkCellArray()
  for ident in ids[descendant]:
   row=self.lineage[ident]
   if 0<=t-float(row['birth_min'])<=8:
    parent=self.lineage[int(row['parent'])];i=points.InsertNextPoint(*[float(parent[k]) for k in ('x','y','z')]);j=points.InsertNextPoint(*[float(row[k]) for k in ('x','y','z')]);lines.InsertNextCell(2);lines.InsertCellPoint(i);lines.InsertCellPoint(j)
  self.links.SetPoints(points);self.links.SetLines(lines);self.links.Modified()
  phase=t/max(1e-12,frames[-1][0]);az=.85+.22*phase;el=.35;camera=self.r.GetActiveCamera();camera.SetPosition(450*math.cos(el)*math.cos(az),450*math.cos(el)*math.sin(az),450*math.sin(el));camera.SetFocalPoint(0,0,0);camera.SetViewUp(0,0,1);self.r.ResetCameraClippingRange()
  return int(np.sum(cart&~visible))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('output',type=Path);p.add_argument('--preview',action='store_true');a=p.parse_args();manifest,rows,summary=check_campaign(a.campaign);require(all(r['classification']['outcome']=='no_initial_response' for r in rows),'Update video interpretation: pilot outcomes changed');a.output.mkdir(parents=True,exist_ok=False)
 data=[];lineages=[]
 for c in PANELS:
  folder=a.campaign/'cases'/f'{c}_{SEEDS[0]}_dt0.05';data.append(load(folder));lineages.append(read(folder/'lineages.csv'))
 require(all([f[0] for f in d]==[f[0] for f in data[0]] for d in data),'Frame times differ')
 curves={};coarse={}
 for c in CONDITIONS:
  for dt,store in [(.05,curves),(.1,coarse)]:
   runs=[read(a.campaign/'cases'/f'{c}_{s}_dt{dt}'/'counts.csv') for s in SEEDS];store[c]=np.mean([[int(row['alive']) for row in run] for run in runs],axis=0)
 ymax=max(200,max(v.max() for v in list(curves.values())+list(coarse.values())))*1.08
 window=vtk.vtkRenderWindow();window.SetOffScreenRendering(1);window.SetSize(W,RH);window.SetMultiSamples(0);window.SetAlphaBitPlanes(1);scenes=[]
 for k in range(3):
  renderer=vtk.vtkRenderer();renderer.SetViewport(k/3,0,(k+1)/3,1);window.AddRenderer(renderer);scenes.append(GrowthScene(renderer,lineages[k]))
 capture=vtk.vtkWindowToImageFilter();capture.SetInput(window);capture.SetInputBufferTypeToRGB();capture.ReadFrontBufferOff();capture.ShouldRerenderOff();encoder=None;video=a.output/'spatial_residual_regrowth_3d.mp4'
 if not a.preview:encoder=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','12','-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
 indices=[len(data[0])//2] if a.preview else list(range(0,len(data[0]),2));written=0
 try:
  for index in indices:
   outside=[scene.update(frames,index) for scene,frames in zip(scenes,data)];window.Render();capture.Modified();capture.Update();rgb=vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars()).reshape(RH,W,3)[::-1].copy();im=Image.new('RGB',(W,H),'#0b1422');im.paste(Image.fromarray(rgb),(0,190));d=ImageDraw.Draw(im);t=data[0][index][0]
   text(d,(50,25),'RELAPSE-RELATED MECHANISM IN 3D',40,bold=True);text(d,(52,83),'Residual survival and local regrowth: do retained CAR-T cells keep reaching their targets?',23,color='#b7c9d9');text(d,(1650,36),f'{t:05.0f} min',29,bold=True)
   text(d,(52,120),'Incomplete initial clearance + regrowth, not remission followed by relapse. Computed positions; fixed seed 7300.',20,color='#a7b9cb')
   for k,(name,c) in enumerate(zip(NAMES,PANELS)):
    x=30+640*k;color=COLORS[ALL.index(c)];text(d,(x,155),name,26,color,bold=True);row=data[k][index][3];eff=int(row['alive_effectors']);lost=int(row['lost_effectors']);out=int(row['outside_initial_box'])
    text(d,(x,716),f"Live targets {row['alive']}  |  Births {row['births']}",23,bold=True)
    text(d,(x,751),f"Live CAR-T {eff} / 20   Lost {lost}",21,color='#e7b867')
    text(d,(x,784),f"Outside initial box {out}  |  Outside view {outside[k]}",18,color='#a7b9cb')
    length=20*RH/290;d.line((x+20,675,x+20+length,675),fill='#d3e0e8',width=3);text(d,(x+20,647),'20 um',16)
   gx,gy,gw,gh=620,845,1235,125;text(d,(50,837),'MEAN LIVE TARGETS',24,bold=True);text(d,(50,875),'4 seeds per condition; all outcomes retained',18,color='#a7b9cb');text(d,(50,907),'Solid dt=0.05; dotted dt=0.10 min',18,color='#a7b9cb');text(d,(50,938),'Fourth condition: retained CAR-T, no growth',17,color=COLORS[3])
   for value in [0,round(ymax/2),round(ymax)]:
    yy=gy+gh*(1-value/ymax);d.line((gx,yy,gx+gw,yy),fill='#29384a');text(d,(gx-60,yy-10),value,16,color='#94a9bd')
   for c,color in zip(ALL,COLORS):
    for dt,store in [(.1,coarse),(.05,curves)]:
     curve=store[c];end=round(t/dt);stride=max(1,round(2/dt));pts=[(gx+i/(len(curve)-1)*gw,gy+gh*(1-curve[i]/ymax)) for i in range(0,end+1,stride)]
     if len(pts)>1:
      if dt==.05:d.line(pts,fill=color,width=3)
      else:
       for i in range(0,len(pts)-1,3):d.line(pts[i:i+2],fill=color,width=1)
   for tick in (0,180,360,540,720):text(d,(gx+tick/720*gw-10,976),tick,16,color='#94a9bd')
   text(d,(50,1010),'Teal: original targets  |  Violet: descendants + brief lineage links  |  Gold: CAR-T  |  Coral: dead targets',19)
   text(d,(50,1043),'SYNTHETIC OPEN DOMAIN, FIXED PARENTS, NO TISSUE MECHANICS. Escape is not cell loss. No clinical relapse prediction.',18,color='#efb05b')
   if a.preview:im.save(a.output/'preview.png')
   else:
    if index in (0,180,360):im.save(a.output/f'frame_{index:04d}.png')
    repeats=14 if index in (0,360) else 2
    for _ in range(repeats):encoder.stdin.write(im.tobytes());written+=1
    if index%40==0:print(f'Rendered {index}/{len(data[0])-1}',flush=True)
  if encoder:encoder.stdin.close();require(encoder.wait()==0,'Encoding failed')
 except BaseException:
  if encoder:encoder.kill()
  raise
 finally:window.Finalize()
 atomic_json(a.output/'video_manifest.json',{'synthetic':True,'calibrated':False,'preview':a.preview,'frames':written,'fps':12,'visual_seed':7300,'visual_dt':.05,'all_seeds':SEEDS,'comparison':'Four-condition pilot, both timesteps; no matched well-mixed calibration','view_radius_um':135,'front_target_opacity':.23,'lineage_links':'Parent-daughter relationships, not trajectories','campaign_manifest_sha256':digest(a.campaign/'manifest.json'),'renderer_sha256':digest(Path(__file__)),'validator_sha256':digest((Path(__file__).resolve().parents[1]/'validate_spatial_regrowth.py')),'scene_helper_sha256':digest(Path(__file__).with_name('render_spatial_patch.py')),'video_sha256':None if a.preview else digest(video)})
 print(a.output)
if __name__=='__main__':main()
