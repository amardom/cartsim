"""Render an audited full residual-regrowth cohort; no fabricated spatial trajectories."""
import argparse,json,math,subprocess
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from residual_regrowth_study import CONDITIONS,OUTCOMES,inspect,summarize,VIDEO_TITLE,VIDEO_SUBTITLE
from validate_coculture import require,read
from study_support import digest,atomic_json
W,H,FPS,SECONDS=1920,1080,24,26
COLORS=['#59d6c0','#f2c36b','#ef8098','#8cafff']
NAMES=['Retained effectors','Moderate effector loss','Fast effector loss','No target growth']
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
@lru_cache(None)
def font(size):return ImageFont.truetype(FONT,size)
def text(d,xy,s,size=24,color='#e6eef7'):
 d.text(xy,str(s),font=font(size),fill=color)
def live_effectors(row):
 return float(row['free_effectors'])+float(row['engaged_effectors'])
def load_cohort(campaign):
 manifest=json.loads((campaign/'manifest.json').read_text());identity=manifest['identity']
 require(manifest['status']=='complete' and identity['mode']=='study','Need a complete full study; verification cannot make a scientific video')
 require(identity['conditions']==CONDITIONS and identity['duration_min']==720 and identity['seeds']==list(range(12000,12032)),'Unexpected study design')
 expected=json.loads((campaign/'cases.json').read_text());rows=[];arrays=[];hashes={}
 for condition in CONDITIONS:
  group=[]
  for seed in identity['seeds']:
   parent=campaign/'cases'/f'{condition}_{seed}';checkpoint=json.loads((parent/'complete.json').read_text());name=checkpoint['attempt']
   require(name.startswith('attempt_') and name[8:].isdigit(),'Invalid attempt path');folder=parent/name
   result=inspect(folder,condition,seed,720.);require(result==checkpoint['result'],'Changed checkpoint evidence');rows.append(result)
   counts=read(folder/'counts.csv');group.append(np.array([[float(r['time_min']),float(r['alive']),live_effectors(r)] for r in counts]));hashes[str(folder)]=result['source_hashes']
  arrays.append(np.stack(group))
 require(sorted(rows,key=lambda r:(r['condition'],r['seed']))==expected,'Changed cohort evidence')
 summary=summarize(rows,identity['seeds']);require(summary==json.loads((campaign/'summary.json').read_text()),'Changed summary')
 return arrays,summary,hashes

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 arrays,summary,hashes=load_cohort(a.campaign);a.output.mkdir(parents=True,exist_ok=False)
 quantiles=[np.percentile(x[:,:,1:],[10,50,90],axis=0) for x in arrays];times=arrays[0][0,:,0]
 max_target=max(200.,max(q[2,:,0].max() for q in quantiles));top=10**math.ceil(math.log10(max_target+1))
 video=a.output/'residual_regrowth_relapse_scenario.mp4';proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
 def frame(t):
  im=Image.new('RGB',(W,H),'#091321');d=ImageDraw.Draw(im)
  text(d,(55,27),'RELAPSE SCENARIO',48);text(d,(57,88),'REGROWTH FROM RESIDUAL CELLS',30,'#ef8098')
  text(d,(57,137),'Synthetic mechanism experiment • No tumor-cell injection • Not a clinical prediction',23,'#a9bdce')
  text(d,(1480,42),f'{t:05.0f} / 720 min',30);text(d,(1480,88),'128 runs • 4 conditions',23)
  n=max(1,np.searchsorted(times,t,side='right'));ts=times[:n]
  for panel,(y0,y1,column,label) in enumerate([(265,565,0,'LIVE TARGETS — log(1 + count) scale'),(670,900,1,'LIVE EFFECTORS — count')]):
   x0,x1=100,1270
   text(d,(65,y0-52),label,25)
   def yy(v):return y1-(math.log1p(max(0,float(v)))/math.log1p(top) if column==0 else float(v)/20)*(y1-y0)
   ticks=[0,10,100,1000,10000,100000] if column==0 else [0,5,10,15,20]
   for tick in ticks:
    if column==0 and tick>top:continue
    y=yy(tick);d.line((x0,y,x1,y),fill='#243247');text(d,(25,y-12),tick,18,'#879bb0')
   for hour in range(0,721,120):
    x=x0+hour/720*(x1-x0);d.line((x,y0,x,y1),fill='#17283b');text(d,(x-14,y1+10),hour,18,'#879bb0')
   if column==0:
    for value,name in [(50,'response'),(100,'rebound')]:
     y=yy(value);d.line((x0,y,x1,y),fill='#768398',width=1);text(d,(x1-170,y-22),name,17,'#aab5c3')
   xs=x0+ts/720*(x1-x0)
   for q,color in zip(quantiles,COLORS):
    overlay=Image.new('RGBA',im.size);od=ImageDraw.Draw(overlay);rgb=tuple(bytes.fromhex(color[1:]))
    points=list(zip(xs,[yy(v) for v in q[0,:n,column]]))+list(zip(xs[::-1],[yy(v) for v in q[2,:n,column][::-1]]))
    if n>1:od.polygon(points,fill=rgb+(27,))
    im.paste(overlay,(0,0),overlay);d=ImageDraw.Draw(im)
    if n>1:d.line(list(zip(xs,[yy(v) for v in q[1,:n,column]])),fill=color,width=4)
   x=x0+t/720*(x1-x0);d.line((x,y0,x,y1),fill='#cad8e7',width=1)
  text(d,(1360,220),'ALL 32 SEEDS / CONDITION',23)
  text(d,(1360,257),'Final outcome counts',21,'#a9bdce')
  labels=['No initial response','Extinction, no regrowth','Residual / censored','Response then regrowth']
  for j,(row,name,color) in enumerate(zip(summary,NAMES,COLORS)):
   y=310+j*142;text(d,(1360,y),name,23,color)
   for k,(outcome,label) in enumerate(zip(OUTCOMES,labels)):
    text(d,(1365,y+32+k*23),f'{row["outcome_counts"][outcome]:2d}/32  {label}',18,'#bbc9d8')
  text(d,(65,977),'Lines: median • Shading: 10–90% of all runs • Fixed seeds; no trajectory selection',22,'#a9bdce')
  text(d,(65,1014),'Assumed constant rates; well-mixed model. Response ≤25%; rebound ≥50% for 20 min. Not clinical criteria.',20,'#a9bdce')
  return im
 try:
  frame(720).save(a.output/'cohort_summary.png')
  for i in range(FPS*SECONDS):
   t=720*min(1,max(0,(i/FPS-2)/21));proc.stdin.write(frame(t).tobytes())
 finally:proc.stdin.close()
 require(proc.wait()==0,'Video encoding failed')
 atomic_json(a.output/'render_manifest.json',{'title':VIDEO_TITLE,'subtitle':VIDEO_SUBTITLE,'campaign':str(a.campaign.resolve()),'campaign_manifest_sha256':digest(a.campaign/'manifest.json'),'evidence':hashes,'summary':summary,'video_sha256':digest(video),'representation':'Audited cohort curves; no spatial trajectories','renderer_sha256':digest(Path(__file__))})
 print(video)
if __name__=='__main__':main()
