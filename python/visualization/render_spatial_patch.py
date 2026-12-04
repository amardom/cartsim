"""VTK sphere rendering of actual synthetic spatial-patch coordinates."""
import argparse,json,math,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from validate_demo import read
from validate_coculture import require
from study_support import digest
from .progressive_video import history_indices
W,H,RH=1920,1080,520
COLORS=['#52c6ca','#efb05b','#e282aa'];SCENARIOS=['reference','reduced_motility','lower_elimination'];NAMES=['Reference','Reduced CAR-T motility','Lower effective elimination']
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';FONTS={}
def text(d,xy,value,size=22,color='#e7eef5',bold=False):
 key=size,bold
 if key not in FONTS:FONTS[key]=ImageFont.truetype(BOLD if bold else FONT,size)
 d.text(xy,value,font=FONTS[key],fill=color)
def load(folder):
 entries=ET.parse(folder/'cells.pvd').findall('./Collection/DataSet');rows=__import__('csv').DictReader((folder/'counts.csv').open());counts=list(rows);dt=float(dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())['dt_min'])
 frames=[]
 for e in entries:
  t=float(e.attrib['timestep']);xyz,a=read(folder/e.attrib['file']);frames.append((t,xyz,a,counts[round(t/dt)]))
 return frames
class Scene:
 def __init__(self,renderer):
  self.r=renderer;renderer.SetBackground(.038,.066,.105);renderer.SetBackground2(.075,.115,.17);renderer.GradientBackgroundOn();renderer.SetUseFXAA(True)
  renderer.SetUseDepthPeeling(True);renderer.SetMaximumNumberOfPeels(4);renderer.SetOcclusionRatio(.1);renderer.AutomaticLightCreationOff()
  for pos,color,intensity in [((100,-100,160),(1.,.95,.85),1.2),((-100,60,80),(.5,.75,1.),.9),((0,100,-40),(.6,1.,.95),.7)]:
   light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,0);light.SetColor(*color);light.SetIntensity(intensity);renderer.AddLight(light)
  self.sphere=vtk.vtkSphereSource();self.sphere.SetThetaResolution(24);self.sphere.SetPhiResolution(16);self.sphere.SetRadius(1)
  self.groups=[];self.group_actors=[]
  for color,opacity in [((.40,.71,.75),1.),((.40,.71,.75),.23),((.92,.35,.32),.8),((1.,.75,.32),1.)]:
   poly=vtk.vtkPolyData();mapper=vtk.vtkGlyph3DMapper();mapper.SetInputData(poly);mapper.SetSourceConnection(self.sphere.GetOutputPort());mapper.SetScaleArray('radius');mapper.SetScaleModeToScaleByMagnitude();mapper.ScalarVisibilityOff()
   actor=vtk.vtkActor();actor.SetMapper(mapper);prop=actor.GetProperty();prop.SetColor(*color);prop.SetOpacity(opacity);prop.SetInterpolationToPBR();prop.SetRoughness(.32);prop.SetMetallic(.06);renderer.AddActor(actor);self.groups.append(poly);self.group_actors.append(actor)
  self.trails=vtk.vtkPolyData();mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(self.trails);actor=vtk.vtkActor();actor.SetMapper(mapper);actor.GetProperty().SetColor(1.,.75,.32);actor.GetProperty().SetOpacity(.35);actor.GetProperty().SetLineWidth(1.5);renderer.AddActor(actor);self.trail_actor=actor
  # Initial placement box, a visual reference only: it is not a reflecting boundary.
  box=vtk.vtkCubeSource();box.SetXLength(90);box.SetYLength(90);box.SetZLength(138);mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(box.GetOutputPort());actor=vtk.vtkActor();actor.SetMapper(mapper);actor.GetProperty().SetRepresentationToWireframe();actor.GetProperty().SetColor(.35,.5,.65);actor.GetProperty().SetOpacity(.12);renderer.AddActor(actor)
  renderer.GetActiveCamera().ParallelProjectionOn();renderer.GetActiveCamera().SetParallelScale(110)
 def update(self,frames,index):
  _,xyz,a,_=frames[index];target=a['cell_type']==0;alive=target&(a['cell_state']==0);dead=target&(a['cell_state']==1);cart=~target
  # Same fixed hemisphere in every panel and frame; no collision changes.
  front=xyz@np.array([.55,.65,.52])>0;visible=np.linalg.norm(xyz,axis=1)<=100
  for poly,mask in zip(self.groups,[alive&~front,alive&front,dead,cart&visible]):
   points=vtk.vtkPoints();points.SetData(numpy_to_vtk(xyz[mask],deep=True));poly.SetPoints(points);rad=numpy_to_vtk(a['radius_um'][mask],deep=True);rad.SetName('radius');poly.GetPointData().AddArray(rad);poly.Modified()
  points=vtk.vtkPoints();lines=vtk.vtkCellArray()
  trail_frames=history_indices(frames,index,3.0,13)
  for ident in range(200,220):
   history=[]
   for h in history_indices(frames,index,3.,13):
    _,p,b,_=frames[h]
    pos=p[b['cell_id']==ident][0]
    if np.linalg.norm(pos)>100:history=[]
    else:history.append(pos)
   if len(history)>1:
    ids=[points.InsertNextPoint(*p) for p in history];lines.InsertNextCell(len(ids))
    for i in ids:lines.InsertCellPoint(i)
  self.trails.SetPoints(points);self.trails.SetLines(lines);self.trails.Modified()
  phase=frames[index][0]/max(1e-12,frames[-1][0]);az=.85+.22*phase;el=.35
  camera=self.r.GetActiveCamera();camera.SetPosition(350*math.cos(el)*math.cos(az),350*math.cos(el)*math.sin(az),350*math.sin(el));camera.SetFocalPoint(0,0,0);camera.SetViewUp(0,0,1);self.r.ResetCameraClippingRange()
  return int(np.sum(cart&~visible))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('output',type=Path);p.add_argument('--preview',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
 manifest=json.loads((a.campaign/'manifest.json').read_text());require(manifest['status']=='complete','Campaign incomplete')
 data=[load(a.campaign/'cases'/f'{s}_7300_dt0.05') for s in SCENARIOS];require(all([f[0] for f in d]==[f[0] for f in data[0]] for d in data),'Frame times differ')
 summary=json.loads((a.campaign/'summary.json').read_text());means=[]
 for s in SCENARIOS:
  curves=[]
  for seed in manifest['seeds']:
   rows=__import__('csv').DictReader((a.campaign/'cases'/f'{s}_{seed}_dt0.05'/'counts.csv').open());curves.append([int(r['alive']) for r in rows])
  means.append(np.mean(curves,axis=0))
 window=vtk.vtkRenderWindow();window.SetOffScreenRendering(1);window.SetSize(W,RH);window.SetMultiSamples(0);window.SetAlphaBitPlanes(1);scenes=[]
 for k in range(3):
  renderer=vtk.vtkRenderer();renderer.SetViewport(k/3,0,(k+1)/3,1);window.AddRenderer(renderer);scenes.append(Scene(renderer))
 capture=vtk.vtkWindowToImageFilter();capture.SetInput(window);capture.SetInputBufferTypeToRGB();capture.ReadFrontBufferOff();capture.ShouldRerenderOff()
 video=a.output/'cd19_spatial_3d.mp4';encoder=None
 if not a.preview:encoder=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','12','-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
 indices=[len(data[0])//2] if a.preview else list(range(0,len(data[0]),2))
 try:
  for index in indices:
   outside=[scene.update(frames,index) for scene,frames in zip(scenes,data)];window.Render();capture.Modified();capture.Update();rgb=vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars()).reshape(RH,W,3)[::-1].copy()
   im=Image.new('RGB',(W,H),'#0b1422');im.paste(Image.fromarray(rgb),(0,190));d=ImageDraw.Draw(im);t=data[0][index][0]
   text(d,(55,28),'FROM ENCOUNTERS TO ACCESS IN 3D',43,bold=True);text(d,(57,87),'Synthetic CD19 coculture  /  computed movement, collision, killing and corpse shrinkage',24,color='#a7b9cb');text(d,(1640,40),f'{t:06.2f} min',28,bold=True)
   for k,(name,color) in enumerate(zip(NAMES,COLORS)):
    x=35+k*640;text(d,(x,143),name,28,color,bold=True);r=data[k][index][3]
    text(d,(x,721),f"Alive {int(r['alive']):3d}   Dead {int(r['dead']):2d}   Cleared {int(r['removed']):2d}",24,bold=True)
    text(d,(x,757),f"Outside initial box: {r['outside_initial_box']}/20  |  Off-screen: {outside[k]}/20",18,color='#a7b9cb')
    # 20um scale bar uses the parallel camera scale.
    length=20*RH/220;d.line((x+20,674,x+20+length,674),fill='#d3e0e8',width=3);text(d,(x+20,645),'20 um',16,color='#c5d5e0')
   gx,gy,gw,gh=540,815,1270,135;text(d,(55,812),'Mean surviving targets',24,bold=True);text(d,(55,849),'8 runs / scenario; no fitted biology',19,color='#a7b9cb');text(d,(55,885),'Top: fixed seed 7300',19,color='#a7b9cb')
   for value in (0,100,200):
    yy=gy+gh*(1-value/200);d.line((gx,yy,gx+gw,yy),fill='#29384a');text(d,(gx-45,yy-10),str(value),17,color='#94a9bd')
   end=round(t/.05)
   for curve,color in zip(means,COLORS):
    points=[(gx+i/(len(curve)-1)*gw,gy+gh*(1-curve[i]/200)) for i in range(0,end+1,5)]
    if len(points)>1:d.line(points,fill=color,width=4)
   for tick in (0,30,60,90,120):text(d,(gx+tick/120*gw-12,958),str(tick),17,color='#94a9bd')
   text(d,(55,994),'Pale teal: live targets  |  Gold + trails: CAR-T  |  Coral: dead targets shrinking over time',21)
   text(d,(55,1034),'STATIC TARGETS, OPEN DOMAIN. Front targets made transparent for visibility. No marrow anatomy or biological calibration.',19,color='#efb05b')
   if a.preview:im.save(a.output/'preview.png')
   else:
    if index in (0,len(data[0])//2,len(data[0])-1):im.save(a.output/f'frame_{index:04d}.png')
    for _ in range(13 if index in (0,len(data[0])-1) else 1):encoder.stdin.write(im.tobytes())
    if index%80==0:print(f'Rendered {index+1}/{len(data[0])}',flush=True)
  if encoder:encoder.stdin.close();require(encoder.wait()==0,'Encoding failed')
 except BaseException:
  if encoder:encoder.kill()
  raise
 window.Finalize()
 if not a.preview:
  info={'synthetic':True,'calibrated':False,'fps':12,'resolution':[W,H],'frames':len(indices)+24,'seed':7300,'renderer':'VTK spheres/PBR/three lights/parallel orbit; gold trails are exported positions','view_radius_um':100,'front_target_opacity':.23,'transparency_changes_physics':False,'initial_box_is_boundary':False,'video_sha256':digest(video),'renderer_sha256':digest(Path(__file__)),'helper_sha256':digest((Path(__file__).resolve().parents[1]/'study_support.py')),'campaign_manifest_sha256':digest(a.campaign/'manifest.json')};(a.output/'video_manifest.json').write_text(json.dumps(info,indent=2)+'\n');print(video)
if __name__=='__main__':main()
