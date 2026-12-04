"""Independent accounting/lineage/geometry audit for synthetic spatial regrowth."""
import argparse,json,math,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from validate_coculture import read,require
from validate_demo import read as read_vtp
from study_support import digest

def validate(folder,frames=True):
 folder=Path(folder);require((folder/'complete.txt').read_text().strip()=='status=complete','Incomplete spatial run')
 meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines());require(meta['schema'] in ('spatial_regrowth_v1','spatial_regrowth_v2') and meta['calibrated']=='false' and meta['open_domain']=='true','Wrong model')
 ne=int(meta['effectors']);require(0<=ne<=1000 and (meta['schema']!='spatial_regrowth_v1' or ne==20),'Invalid initial effector count')
 dt=float(meta['dt_min']);duration=float(meta['duration_min']);g=float(meta['division_per_min']);mu=float(meta['loss_per_min'])
 require(0<dt<=.1 and 0<duration<=720 and all(math.isfinite(v) and v>=0 for v in (g,mu)),'Invalid rates/times')
 lineage=read(folder/'lineages.csv');events=read(folder/'events.csv');counts=read(folder/'counts.csv');endpoint=read(folder/'final_targets.csv');n=len(lineage)
 require(200<=n<=10000 and len(endpoint)==n,'Invalid target accounting');xyz=np.array([[float(r[k]) for k in ('x','y','z')] for r in lineage]);birth=np.array([float(r['birth_min']) for r in lineage]);radii=np.array([float(r['radius']) for r in lineage]);death=np.full(n,np.inf)
 require(np.all(np.isfinite(xyz)) and np.all(radii==5),'Invalid geometry');require(np.all(np.isfinite(birth)) and np.all(birth>=0) and np.all(birth<=duration+1e-7),'Invalid birth times')
 born=set(range(200));lost=set();birth_events={};previous=0;nb=nd=na=blocked=0;cursor=0;tree=cKDTree(xyz)
 for j,row in enumerate(lineage):
  require(int(row['id'])==j and 0<=float(row['recognition'])<=1,'Invalid identity/recognition')
  if j<200:require(row['parent']=='' and int(row['founder'])==j and birth[j]==0,'Invalid initial lineage')
  else:
   parent=int(row['parent']);require(0<=parent<j and int(row['founder'])==int(lineage[parent]['founder']) and birth[parent]<birth[j]+1e-8 and row['recognition']==lineage[parent]['recognition'],'Broken lineage')
   require(abs(np.linalg.norm(xyz[j]-xyz[parent])-10.0000001)<1e-6,'Daughter not placed beside parent')
 for e in events:
  t=float(e['time_min']);kind=e['event'];j=int(e['id']);parent=int(e['parent']);require(math.isfinite(t) and previous-1e-8<=t<=duration+1e-7,'Nonmonotone event times');previous=t
  if kind=='birth':
   require(j==len(born) and j<n and parent in born and math.isinf(death[parent]),'Invalid live parent or birth identity');require(parent==int(lineage[j]['parent']) and abs(t-birth[j])<1e-7,'Birth/lineage mismatch');born.add(j);birth_events[j]=t
   for k in tree.query_ball_point(xyz[j],10.00001):
    if k>=j:continue
    age=t-death[k];fraction=1. if age<2 else max(0.,1-(age-2)/4)
    if fraction>0:require(np.linalg.norm(xyz[j]-xyz[k])>=5+5*fraction**(1/3)-1e-6,'Daughter overlaps an existing target/debris')
  elif kind=='death':require(j in born and math.isinf(death[j]),'Duplicate/unknown death');death[j]=t
  elif kind=='effector_loss':require(0<=j<ne and j not in lost,'Duplicate/unknown loss');lost.add(j)
  elif kind=='birth_blocked':require(j in born and math.isinf(death[j]),'Blocked birth of nonliving parent')
  else:raise ValueError('Unknown spatial event')
 require(len(born)==n,'Missing births');require(g>0 or n==200,'Birth at zero division');require(mu>0 or not lost,'Loss at zero rate')
 require(len(counts)==round(duration/dt)+1,'Wrong count grid')
 lost_now=set()
 for i,row in enumerate(counts):
  t=float(row['time_min']);require(abs(t-i*dt)<1e-7,'Wrong observation time')
  while cursor<len(events) and float(events[cursor]['time_min'])<=t+1e-7:
   e=events[cursor];kind=e['event'];nb+=kind=='birth';nd+=kind=='death';na+=kind in ('birth','birth_blocked');blocked+=kind=='birth_blocked'
   if kind=='effector_loss':lost_now.add(int(e['id']))
   cursor+=1
  expected={'alive':200+nb-nd,'births':nb,'alive_effectors':ne-len(lost_now),'lost_effectors':len(lost_now),'birth_attempts':na,'blocked_births':blocked}
  for k,v in expected.items():require(int(row[k])==v,'Count/event mismatch: '+k)
  minimum_dead=int(np.count_nonzero((death<=t+1e-7)&(death>t-6+1e-7)));maximum_dead=int(np.count_nonzero((death<=t+1e-7)&(death>=t-6-1e-7)));require(minimum_dead<=int(row['dead'])<=maximum_dead and int(row['removed'])==nd-int(row['dead']),'Clearance/count mismatch')
  require(0<=int(row['outside_initial_box'])<=ne-len(lost_now),'Invalid outside count')
 for j,row in enumerate(endpoint):
  state='alive' if math.isinf(death[j]) else 'removed' if duration-death[j]>=6-1e-7 else 'dead'
  allowed={'dead','removed'} if abs(duration-death[j]-6)<1e-7 else {state};require(int(row['cell_id'])==j and row['state'] in allowed and float(row['recognition'])==float(lineage[j]['recognition']),'Endpoint mismatch')
 loss_times=np.full(ne,np.inf)
 for e in events:
  if e['event']=='effector_loss':loss_times[int(e['id'])]=float(e['time_min'])
 files=['run.txt','complete.txt','counts.csv','events.csv','lineages.csv','final_targets.csv'];frame_count=0;minimum_gap=math.inf
 initial_points=None
 if meta['schema']=='spatial_regrowth_v2':
  files.append('initial_effectors.csv');initial=read(folder/'initial_effectors.csv');require(len(initial)==ne,'Wrong initial effector table')
  initial_points=np.array([[float(row[k]) for k in ('x','y','z')] for row in initial]).reshape(-1,3)
  require(np.all(np.isfinite(initial_points)),'Nonfinite effector placement')
  for j,row in enumerate(initial):require(int(row['effector_id'])==j and int(row['motion_stream_id'])==200+j,'Wrong initial effector identity/stream')
  initial_tree=cKDTree(initial_points)
  require(not initial_tree.query_pairs(6.1-1e-7),'Initial effector overlap')
  for point in initial_points:
   require(abs(point[0])<=45 and abs(point[1])<=45 and abs(point[2])<=69,'Initial effector outside placement box')
   for k in tree.query_ball_point(point,8.100001):
    if k<200:require(np.linalg.norm(point-xyz[k])>=8.1-1e-7,'Initial effector overlaps target placement gap')
 if frames and (folder/'cells.pvd').exists():
  files.append('cells.pvd');entries=ET.parse(folder/'cells.pvd').findall('./Collection/DataSet');require(entries and float(entries[0].attrib['timestep'])==0 and abs(float(entries[-1].attrib['timestep'])-duration)<1e-7,'Wrong frame coverage')
  for entry in entries:
   t=float(entry.attrib['timestep']);name=entry.attrib['file'];require(Path(name).name==name,'Frame path escaped run');files.append(name);points,a=read_vtp(folder/name);ids=a['cell_id'].astype(int);types=a['cell_type'].astype(int);states=a['cell_state'].astype(int);rs=a['radius_um']
   require(len(set(ids))==len(ids) and np.all(np.isfinite(points)) and np.all(rs>0) and np.all(np.isin(types,[0,1])),'Invalid visual geometry');mask=types==0;tids=ids[mask]
   mandatory=set(np.flatnonzero((birth<=t+1e-7)&(death>t-6+1e-7)));possible=set(np.flatnonzero((birth<=t+1e-7)&(death>=t-6-1e-7)));require(mandatory<=set(tids)<=possible,'Frame targets mismatch')
   tp=points[mask];tr=rs[mask];ages=t-death[tids];fractions=np.where(ages<2,1.,np.maximum(0.,1-(ages-2)/4))
   require(np.all(np.linalg.norm(tp-xyz[tids],axis=1)<1e-7),'Stationary target moved')
   require(np.all(np.abs((tr/5)**3-fractions)<1e-7) and np.all(states[mask]==(death[tids]<=t+1e-7).astype(int)),'Frame target state/radius mismatch')
   live_e={1000000000+j for j in range(ne) if loss_times[j]>t+1e-7}
   require(set(ids[~mask])==live_e and np.all(states[~mask]==0) and np.all(rs[~mask]==3),'Frame effectors mismatch')
   if t==0 and initial_points is not None:require(np.all(np.linalg.norm(points[~mask]-initial_points,axis=1)<1e-7),'Initial frame/table mismatch')
   if len(tids):
    tt=cKDTree(tp);pairs=tt.query_pairs(10.00001)
    for i,j in pairs:require(np.linalg.norm(tp[i]-tp[j])>=tr[i]+tr[j]-1e-6,'Frame target overlap')
    for point in points[~mask]:
     for k in tt.query_ball_point(point,8.00001):
      gap=np.linalg.norm(point-tp[k])-3-tr[k];minimum_gap=min(minimum_gap,gap);require(gap>=-1e-6,'Frame effector overlaps target')
   row=counts[round(t/dt)];positions=points[~mask];outside=int(np.sum((np.abs(positions[:,0])>45)|(np.abs(positions[:,1])>45)|(np.abs(positions[:,2])>69))) if len(positions) else 0;require(outside==int(row['outside_initial_box']),'Outside count mismatch');frame_count+=1
 return {'hashes':{name:digest(folder/name) for name in files},'frames':frame_count,'targets':n,'births':n-200,'final_alive':int(counts[-1]['alive']),'minimum_exported_effector_gap_um':None if math.isinf(minimum_gap) else minimum_gap,'scope':'Accounting, lineage, birth placement and exported geometry; not biological validation or full attack replay'}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);a=p.parse_args();print(json.dumps(validate(a.folder),indent=2))
