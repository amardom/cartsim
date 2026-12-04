"""Render verified event histories as a schematic, not spatial cell trajectories."""
import argparse,json,math,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from validate_coculture import read,validate,require
from study_support import digest
W,H,FPS,SECONDS=1920,1080,24,26
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
COLORS=['#52c6ca','#efb05b','#e282aa'];NAMES=['Reference','Fewer encounters','Lower effective elimination']
SCENARIOS=['reference','fewer_encounters','lower_effective_elimination']
FONTS={}
def font(n,bold=False):
 key=n,bold
 if key not in FONTS:FONTS[key]=ImageFont.truetype(BOLD if bold else FONT,n)
 return FONTS[key]
def text(d,xy,value,n=24,fill='#e7eef5',bold=False):d.text(xy,value,font=font(n,bold),fill=fill)
def sprite(radius,color):
 r=radius*3;size=r*2+5;im=Image.new('RGBA',(size,size));d=ImageDraw.Draw(im)
 rgb=tuple(int(color[i:i+2],16) for i in (1,3,5));cx=cy=size/2
 for rr in range(r,0,-1):
  f=rr/r;factor=.45+.55*(1-f*f)**.5
  d.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),fill=tuple(int(c*factor) for c in rgb)+(255,))
 d.ellipse((cx-r*.45,cy-r*.5,cx-r*.02,cy-r*.07),fill=(240,255,255,65))
 return im.resize((radius*2+2,radius*2+2),Image.Resampling.LANCZOS)
def paste(im,s,xy):im.paste(s,(int(xy[0]-s.width/2),int(xy[1]-s.height/2)),s)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
 manifest=json.loads((a.campaign/'manifest.json').read_text());require(manifest['status']=='complete','Incomplete campaign')
 runs=json.loads((a.campaign/'runs.json').read_text());seed=7300;events=[];audits=[]
 for s in SCENARIOS:
  folder=a.campaign/'cases'/f'{s}_{seed}';audits.append(validate(folder));events.append(read(folder/'events.csv'))
 rng=np.random.default_rng(44);positions=np.array([[(j%20)*24+rng.uniform(-3,3),(j//20)*25+rng.uniform(-3,3)] for j in range(200)])
 alive=np.ones((3,200),dtype=bool);partners=np.full((3,20),-1,dtype=int);killed_at=np.full((3,200),-1e6);cursor=[0]*3
 target=sprite(8,'#b6d4d9');eff=sprite(9,'#66a9ed');engaged=[sprite(9,c) for c in COLORS]
 video=a.output/'cd19_synthetic_demo.mp4'
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(video)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 try:
  for frame in range(FPS*SECONDS):
   sec=frame/FPS;t=120*min(1,max(0,(sec-2)/20))
   im=Image.new('RGB',(W,H),'#0b1422');d=ImageDraw.Draw(im)
   text(d,(65,35),'WHY DOES ELIMINATION REMAIN INCOMPLETE?',42,bold=True)
   text(d,(68,94),'Synthetic CD19 CAR-T coculture  /  encounter versus post-contact limitation',25,fill='#a7b9cb')
   d.rounded_rectangle((1570,35,1855,105),radius=16,fill='#1b2c40');text(d,(1600,51),f'{t:05.1f} / 120 min',27,bold=True)
   for k,(name,color) in enumerate(zip(NAMES,COLORS)):
    x=65+k*615;d.rounded_rectangle((x,155,x+585,675),radius=22,fill='#132135',outline='#263950',width=2)
    text(d,(x+25,176),name,29,fill=color,bold=True)
    for e in events[k][cursor[k]:]:
     if float(e['time_min'])>t:break
     j=int(e['effector_id']);q=int(e['target_id']);kind=e['event']
     if kind=='encounter':partners[k,j]=q
     else:
      partners[k,j]=-1
      if kind=='killing':alive[k,q]=False;killed_at[k,q]=float(e['time_min'])
     cursor[k]+=1
    occupied=set(partners[k][partners[k]>=0]);base=np.array([x+58,260])
    for j,pos in enumerate(positions):
     xy=base+pos
     if alive[k,j]:
      if j in occupied:d.ellipse((xy[0]-13,xy[1]-13,xy[0]+13,xy[1]+13),outline=color,width=2)
      paste(im,target,xy)
     elif t-killed_at[k,j]<2:
      rr=9+5*(t-killed_at[k,j]);d.ellipse((xy[0]-rr,xy[1]-rr,xy[0]+rr,xy[1]+rr),outline=color,width=2)
     else:d.ellipse((xy[0]-2,xy[1]-2,xy[0]+2,xy[1]+2),fill='#2c3b4c')
    for j,q in enumerate(partners[k]):
     xy=base+positions[q]+[9,-10] if q>=0 else np.array([x+55+j*24,565])
     paste(im,engaged[k] if q>=0 else eff,xy)
    text(d,(x+25,605),f'{int(alive[k].sum()):3d} targets alive',28,bold=True)
    text(d,(x+315,609),f'{len(occupied):2d} engaged pairs',22,fill=color)
   text(d,(70,701),'32-run mean trajectories',24,bold=True);text(d,(70,736),'Faint band: 10–90% of runs',19,fill='#a7b9cb')
   gx,gy,gw,gh=490,720,1320,180
   for value in (0,100,200):
    yy=gy+gh*(1-value/200);d.line((gx,yy,gx+gw,yy),fill='#29384a');text(d,(gx-48,yy-10),str(value),17,fill='#94a9bd')
   for k,s in enumerate(SCENARIOS):
    group=[r for r in runs if r['scenario']==s];curves=np.array([r['alive_curve'] for r in group]);means=curves.mean(axis=0);lo,hi=np.quantile(curves,[.1,.9],axis=0);end=min(120,int(t))
    if end>0:
     pts=lambda arr:[(gx+i/120*gw,gy+gh*(1-arr[i]/200)) for i in range(end+1)]
     overlay=Image.new('RGBA',(W,H));od=ImageDraw.Draw(overlay);rgb=tuple(int(COLORS[k][i:i+2],16) for i in (1,3,5));od.polygon(pts(lo)+pts(hi)[::-1],fill=rgb+(24,));im=Image.alpha_composite(im.convert('RGBA'),overlay).convert('RGB');d=ImageDraw.Draw(im);d.line(pts(means),fill=COLORS[k],width=4)
   d.line((gx+t/120*gw,gy,gx+t/120*gw,gy+gh),fill='#d0dce8',width=1)
   for tick in (0,30,60,90,120):text(d,(gx+tick/120*gw-12,910),str(tick),18,fill='#94a9bd')
   text(d,(70,800),'200 targets  /  20 effectors',20,fill='#a7b9cb');text(d,(70,835),'Top: one fixed seed (7300)',19,fill='#a7b9cb');text(d,(1640,944),'Time (min)',19,fill='#a7b9cb')
   message='Same simulator. Different imposed rates. Contact histories separate these limitations.' if sec<22 else 'Independent recognition data are still needed: effective elimination = k × q.'
   text(d,(70,964),message,25,bold=True)
   text(d,(70,1010),'SCHEMATIC POSITIONS — NOT 3D TRAJECTORIES  |  Exact events assumed; no marker delay.  |  No biological calibration.',20,fill='#efb05b')
   if frame in (0,288,615):im.save(a.output/f'frame_{frame:04d}.png')
   proc.stdin.write(im.tobytes())
  proc.stdin.close();require(proc.wait()==0,'Video encoding failed')
 except BaseException:
  proc.kill();raise
 for k,s in enumerate(SCENARIOS):
  expected=next(r for r in runs if r['scenario']==s and r['seed']==seed)
  require(int(alive[k].sum())==expected['alive'] and cursor[k]==len(events[k]),'Final video state mismatch')
 info={'synthetic':True,'spatial_positions':'decorative fixed schematic; not model output','seed':seed,'scenario_names':SCENARIOS,'fps':FPS,'seconds':SECONDS,'simulated_minutes':120,'all_event_replays_validated':True,'final_video_states_checked':True,'video_sha256':digest(video),'renderer_sha256':digest(Path(__file__)),'helper_sha256':digest((Path(__file__).resolve().parents[1]/'study_support.py')),'campaign_manifest_sha256':digest(a.campaign/'manifest.json'),'selected_source_hashes':[a['hashes'] for a in audits]}
 (a.output/'video_manifest.json').write_text(json.dumps(info,indent=2)+'\n');print(video)
if __name__=='__main__':main()
