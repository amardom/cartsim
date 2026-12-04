"""Second 3D demo: vary only post-death excluded-volume persistence."""
import argparse,csv,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from .render_spatial_patch import Scene,text,load,W,H,RH,COLORS
from validate_coculture import require
from study_support import digest
CONDITIONS=['immediate','reference','persistent'];NAMES=['Immediate removal','Reference: 2 + 4 min','Persistent: 20 + 40 min']

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('output',type=Path);p.add_argument('--preview',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
 manifest=json.loads((a.campaign/'manifest.json').read_text());require(manifest['status']=='complete','Campaign incomplete');require(manifest['conditions']=={'immediate':[0,0],'reference':[2,4],'persistent':[20,40]},'Unexpected clearance design')
 data=[load(a.campaign/'cases'/f'{c}_7300_dt0.05') for c in CONDITIONS];require(all([f[0] for f in d]==[f[0] for f in data[0]] for d in data),'Frame times differ')
 means={metric:[] for metric in ('alive','blocked_dead_min')}
 for c in CONDITIONS:
  values=[]
  for seed in manifest['seeds']:
   with (a.campaign/'cases'/f'{c}_{seed}_dt0.05'/'counts.csv').open() as f:values.append(list(csv.DictReader(f)))
  for metric in means:means[metric].append(np.mean([[float(r[metric]) for r in run] for run in values],axis=0))
 window=vtk.vtkRenderWindow();window.SetOffScreenRendering(1);window.SetSize(W,RH);window.SetMultiSamples(0);window.SetAlphaBitPlanes(1);scenes=[]
 for k in range(3):
  renderer=vtk.vtkRenderer();renderer.SetViewport(k/3,0,(k+1)/3,1);window.AddRenderer(renderer);scenes.append(Scene(renderer))
 capture=vtk.vtkWindowToImageFilter();capture.SetInput(window);capture.SetInputBufferTypeToRGB();capture.ReadFrontBufferOff();capture.ShouldRerenderOff()
 video=a.output/'cd19_clearance_3d.mp4';encoder=None
 if not a.preview:encoder=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','12','-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
 indices=[len(data[0])//2] if a.preview else list(range(0,len(data[0]),2));blocked_max=max(1,max(curve[-1] for curve in means['blocked_dead_min']))*1.08
 try:
  for index in indices:
   outside=[scene.update(frames,index) for scene,frames in zip(scenes,data)];window.Render();capture.Modified();capture.Update();rgb=vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars()).reshape(RH,W,3)[::-1].copy();im=Image.new('RGB',(W,H),'#0b1422');im.paste(Image.fromarray(rgb),(0,190));d=ImageDraw.Draw(im);t=data[0][index][0]
   text(d,(55,25),'DO DEAD CELLS LIMIT ACCESS TO THE NEXT TARGET?',38,bold=True);text(d,(57,83),'Same starting cells, motility and attack rules. Only post-death volume persistence changes.',24,color='#a7b9cb');text(d,(1640,40),f'{t:06.2f} min',28,bold=True)
   text(d,(57,116),'More blocking is clear; the paired survival contrasts remain uncertain in these 16 runs.',18,color='#efb05b')
   for k,(name,color) in enumerate(zip(NAMES,COLORS)):
    x=35+k*640;text(d,(x,141),name,28,color,bold=True);r=data[k][index][3]
    text(d,(x,718),f"Alive {int(r['alive']):3d}   Dead {int(r['dead']):2d}   Cleared {int(r['removed']):2d}",24,bold=True)
    text(d,(x,753),f"Blocked by dead cells: {float(r['blocked_dead_min']):.1f} CAR-T min",20,color=color)
    text(d,(x,782),f"Outside initial box: {r['outside_initial_box']}/20 | Off-screen: {outside[k]}/20",17,color='#a7b9cb');length=20*RH/220;d.line((x+20,674,x+20+length,674),fill='#d3e0e8',width=3);text(d,(x+20,645),'20 um',16,color='#c5d5e0')
   end=round(t/.05)
   for metric,gx,title,ymax in [('alive',115,'Mean surviving targets',200),('blocked_dead_min',1080,'Mean time blocked by dead cells (CAR-T min)',blocked_max)]:
    gy,gw,gh=862,700,100;text(d,(gx-35,825),title,22,bold=True)
    ticks=(0,100,200) if metric=='alive' else (0,blocked_max/2,blocked_max)
    for value in ticks:
     yy=gy+gh*(1-value/ymax);d.line((gx,yy,gx+gw,yy),fill='#29384a');text(d,(gx-43,yy-9),f'{value:.0f}',16,color='#94a9bd')
    for curve,color in zip(means[metric],COLORS):
     points=[(gx+i/(len(curve)-1)*gw,gy+gh*(1-curve[i]/ymax)) for i in range(0,end+1,5)]
     if len(points)>1:d.line(points,fill=color,width=4)
    for tick in (0,30,60,90,120):text(d,(gx+tick/120*gw-12,970),str(tick),16,color='#94a9bd')
    text(d,(gx+gw+35,970),'min',16,color='#94a9bd')
   text(d,(55,1005),'Top: fixed seed 7300. Curves: 16-run means. Teal = immediate; amber = reference; pink = persistent.',20)
   text(d,(55,1040),'SYNTHETIC STATIC TARGET PATCH, OPEN DOMAIN. Transparency is visual only. No biological calibration or marrow anatomy.',18,color='#efb05b')
   if a.preview:im.save(a.output/'preview.png')
   else:
    if index in (0,len(data[0])//2,len(data[0])-1):im.save(a.output/f'frame_{index:04d}.png')
    repeats=13 if index==0 else 49 if index==len(data[0])-1 else 1
    for _ in range(repeats):encoder.stdin.write(im.tobytes())
    if index%80==0:print(f'Rendered {index+1}/{len(data[0])}',flush=True)
  if encoder:encoder.stdin.close();require(encoder.wait()==0,'Encoding failed')
 except BaseException:
  if encoder:encoder.kill()
  raise
 window.Finalize()
 if not a.preview:
  info={'synthetic':True,'calibrated':False,'fps':12,'resolution':[W,H],'frames':len(indices)+60,'seed':7300,'video_sha256':digest(video),'renderer_sha256':digest(Path(__file__)),'helper_sha256':digest((Path(__file__).resolve().parents[1]/'study_support.py')),'shared_renderer_sha256':digest(Path(__file__).with_name('render_spatial_patch.py')),'campaign_manifest_sha256':digest(a.campaign/'manifest.json'),'view_radius_um':100,'front_target_opacity':.23,'trails':'Exported actual positions; no interpolation','conditions':manifest['conditions'],'mean_curve_seeds':manifest['seeds']};(a.output/'video_manifest.json').write_text(json.dumps(info,indent=2)+'\n');print(video)
if __name__=='__main__':main()
