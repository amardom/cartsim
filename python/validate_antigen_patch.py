"""Independent structural/geometry audit for synthetic antigen_patch_v1 outputs."""
import argparse,math,json,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from validate_coculture import read,require
from validate_demo import read as read_vtp
from study_support import digest
CLASSES=('A_only','B_only','both','neither')
def mapping(rows,strategy):
 require(strategy in ('A','B','OR'),'Unknown strategy')
 require(len(rows)==200 and [int(r['target_id']) for r in rows]==list(range(200)),'Invalid antigen identities')
 result=[]
 for row in rows:
  require(row['antigen_a'] in ('0','1') and row['antigen_b'] in ('0','1'),'Nonbinary antigen label')
  a,b=row['antigen_a']=='1',row['antigen_b']=='1';label='both' if a and b else 'A_only' if a else 'B_only' if b else 'neither'
  q=int(a if strategy=='A' else b if strategy=='B' else a or b)
  require(row['profile']==label and float(row['effective_recognition'])==q,'Antigen rule mismatch')
  result.append((CLASSES.index(label),q))
 return result

def validate(folder):
 folder=Path(folder);require((folder/'complete.txt').read_text().strip()=='status=complete','Incomplete antigen run')
 meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines());require(meta['schema']=='antigen_patch_v1' and meta['calibrated']=='false','Wrong antigen schema')
 dt,duration=float(meta['dt_min']),float(meta['duration_min']);require(math.isfinite(dt) and .001<=dt<=.1 and math.isfinite(duration) and 0<duration<=120,'Invalid horizon/step')
 profiles=mapping(read(folder/'antigen_map.csv'),meta['strategy']);initial=np.bincount([c for c,q in profiles],minlength=4);null=np.bincount([c for c,q in profiles if q==0],minlength=4)
 rows=read(folder/'counts.csv');require(len(rows)==round(duration/dt)+1,'Missing count rows');previous=initial.copy();previous_removed=0;old_contact=old_blocked=0.
 for i,row in enumerate(rows):
  a,d,r=[int(row[k]) for k in ('alive','dead','removed')];counts=np.array([int(row['alive_'+c]) for c in CLASSES]);t=float(row['time_min']);contact=float(row['live_contact_min']);blocked=float(row['blocked_dead_min'])
  require(abs(t-i*dt)<1e-9 and a+d+r==200 and d>=0 and r>=previous_removed,'Time/state conservation failure')
  require(np.all(counts>=null) and np.all(counts<=previous) and counts.sum()==a,'Invalid per-class survival or unrecognized killing')
  require(math.isfinite(contact) and math.isfinite(blocked) and old_contact<=contact and old_blocked<=blocked and contact+blocked<=20*t+1e-7,'Invalid exposure budget')
  require(0<=int(row['outside_initial_box'])<=20,'Invalid outside count');previous=counts;previous_removed=r;old_contact=contact;old_blocked=blocked
 require(np.array_equal([int(rows[0]['alive_'+c]) for c in CLASSES],initial),'Wrong initial class counts')
 endpoints=read(folder/'final_targets.csv');require([int(r['cell_id']) for r in endpoints]==list(range(200)),'Invalid endpoint IDs');final=np.zeros(4,dtype=int);totals={'alive':0,'dead':0,'removed':0}
 for row,(c,q) in zip(endpoints,profiles):
  state=row['state'];require(state in totals and float(row['recognition'])==q,'Invalid endpoint state/recognition');require(q>0 or state=='alive','Unrecognized target eliminated');totals[state]+=1
  if state=='alive':final[c]+=1
 require(np.array_equal(final,previous) and all(totals[k]==int(rows[-1][k]) for k in totals),'Endpoint/series mismatch')
 checked=0;minimum=1e9
 if (folder/'cells.pvd').exists():
  entries=ET.parse(folder/'cells.pvd').findall('./Collection/DataSet');require(entries and float(entries[0].attrib['timestep'])==0 and abs(float(entries[-1].attrib['timestep'])-duration)<1e-9,'Incomplete frame horizon');last_time=-1.;present=set(range(200));states={};radii={};positions=None
  for entry in entries:
   path=(folder/entry.attrib['file']).resolve();require(path.is_relative_to(folder.resolve()),'Frame path escaped run')
   t=float(entry.attrib['timestep']);require(last_time<t<=duration,'Invalid frame order');last_time=t;xyz,v=read_vtp(path);ids=v['cell_id'].astype(int);target=v['cell_type']==0;cart=v['cell_type']==1
   require(np.isfinite(xyz).all() and np.all(v['cell_id']==ids) and len(set(ids))==len(ids) and set(ids[cart])==set(range(200,220)) and np.all(target|cart),'Invalid frame identity/position')
   require(np.all(v['radius_um']>0) and np.all(v['radius_um'][cart]==3),'Invalid radii')
   if positions is None:require(set(ids[target])==set(range(200)),'Incomplete initial target geometry');positions=xyz[target].copy()
   current=set(ids[target]);require(current<=present,'Removed target returned');present=current
   require(np.all(v['radius_um'][target]<=5.+1e-12) and np.all(np.abs(v['radius_um'][target&(v['cell_state']==0)]-5.)<=1e-12),'Invalid alive target radius')
   for ident,radius in zip(ids[target],v['radius_um'][target]):
    require(radius<=radii.get(ident,5.)+1e-12,'Target radius increased');radii[ident]=radius
   require(np.allclose(xyz[target],positions[ids[target]],rtol=0,atol=1e-12),'Target moved')
   class_counts=np.zeros(4,dtype=int)
   for ident,state in zip(ids[target],v['cell_state'][target]):
    require(state in (0,1) and state>=states.get(ident,0),'Death reversed');states[ident]=state
    if state==0:class_counts[profiles[ident][0]]+=1
   row=rows[round(t/dt)]
   outside=np.sum(np.any(np.abs(xyz[cart])>np.array([45.,45.,69.]),axis=1))
   require(int(row['outside_initial_box'])==int(outside),'Frame outside count mismatch')
   require(abs(float(row['time_min'])-t)<1e-9 and np.array_equal(class_counts,[int(row['alive_'+c]) for c in CLASSES]),'Frame class counts mismatch')
   require(int(np.sum(target&(v['cell_state']==1)))==int(row['dead']),'Frame dead count mismatch')
   gaps=np.linalg.norm(xyz[cart,None,:]-xyz[None,target,:],axis=2)-v['radius_um'][cart,None]-v['radius_um'][None,target]
   if gaps.size:minimum=min(minimum,float(gaps.min()));require(float(gaps.min())>=-1e-8,'Effector-target overlap')
   checked+=1
 return {'final':rows[-1],'initial_class_counts':initial.tolist(),'frames_checked':checked,'minimum_surface_gap_um':minimum if checked else None,'hashes':{p.name:digest(p) for p in folder.iterdir() if p.is_file()}}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);a=p.parse_args();print(json.dumps(validate(a.folder),indent=2))
