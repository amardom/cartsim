"""Independent complete-history replay of coculture_v5/v6 expansion and target challenge.

Constant per-living-effector births are not activation, memory or type-2 biology.
"""
import argparse,json,math
from pathlib import Path
from validate_coculture import read,require
from study_support import digest

def validate(folder):
 folder=Path(folder);meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
 challenge=meta['schema']=='coculture_v6'
 require(meta['schema'] in ('coculture_v5','coculture_v6') and meta['model']==('well_mixed_external_target_challenge' if challenge else 'well_mixed_target_effector_birth_loss_population') and meta['status']=='complete' and meta['calibrated']=='false','Wrong effector-expansion configuration')
 require(meta['time_unit']=='min' and meta['volume_unit']=='um3' and meta['effector_division_rule']=='living_parent_retained_daughter_free' and meta['effector_expansion']=='constant_per_living_effector_not_stimulation_dependent','Wrong expansion rules/units')
 require(meta['inheritance']=='parent_retained_daughter_free_recognition_copied' and meta['loss_rule']=='irreversible_target_released_without_death','Wrong target birth/loss rule')
 rates={k:float(meta[k]) for k in ('beta_um3_per_min','kill_per_contact_min','detach_per_contact_min','division_per_min','effector_loss_per_min','effector_division_per_min')}
 require(all(math.isfinite(v) and v>=0 for v in rates.values()) and (challenge or rates['effector_division_per_min']>0),'Invalid expansion rates')
 n,e=int(meta['targets']),int(meta['effectors']);h=float(meta['duration_min']);sample=float(meta['sample_min']);volume=float(meta['volume_um3'])
 require(n>=0 and e>=0 and math.isfinite(h) and h>=0 and math.isfinite(sample) and sample>0 and h/sample<=1000000 and math.isfinite(volume) and volume>0,'Invalid dimensions')
 initial=read(folder/'input_targets.csv');targets=read(folder/'targets.csv');effectors=read(folder/'effectors.csv');events=read(folder/'events.csv');counts=read(folder/'counts.csv')
 require([int(r['target_id']) for r in initial]==list(range(n)),'Invalid initial target IDs')
 q=[float(r['recognition']) for r in initial];require(all(math.isfinite(v) and 0<=v<=1 for v in q),'Invalid recognition')
 alive=[True]*n;tp=[None]*n;parent=[None]*n;founder=list(range(n));birth=[0.]*n;cohort=[0]*n
 added=0;addition_sources={};challenge_time=None
 if challenge:
  challenge_time=float(meta['challenge_at_min']);number=int(meta['challenge_targets']);challenge_q=float(meta['challenge_recognition'])
  require(math.isfinite(challenge_time) and 0<challenge_time<h and number>0 and math.isfinite(challenge_q) and 0<=challenge_q<=1,'Invalid challenge protocol')
  require(meta['challenge_rule']=='add_targets_retain_effectors_fixed_volume' and meta['intervention_order']=='endogenous_then_addition_then_snapshot','Wrong challenge rule/order')
  interventions=read(folder/'interventions.csv');require(len(interventions)==1,'Expected one intervention');intervention=interventions[0]
  require(float(intervention['time_min'])==challenge_time and intervention['event']=='target_challenge' and int(intervention['count'])==number and float(intervention['recognition'])==challenge_q and int(intervention['cohort_id'])==1,'Intervention metadata mismatch')
  sources=read(folder/'challenge_targets.csv');require(len(sources)==number,'Challenge source count mismatch')
  for i,row in enumerate(sources):
   ident=int(row['target_id']);require(ident not in addition_sources and int(row['cohort_id'])==1 and float(row['recognition'])==challenge_q and row['source_id']==f'challenge_{i}','Invalid challenge identity/recognition');addition_sources[ident]=challenge_q
 ea=[True]*e;ep=[None]*e;e_parent=[None]*e;e_founder=list(range(e));e_birth=[0.]*e;free=[0.]*e;contact=[0.]*e;lost=[0.]*e
 cursor=0;time=0.;previous_event=-1.;target_births=effector_births=killed=0
 parse=lambda v:None if v=='' else int(v)
 def close(a,b):require(math.isfinite(float(a)) and math.isclose(float(a),b,rel_tol=1e-10,abs_tol=1e-8),'Budget/time mismatch')
 def accrue(end):
  nonlocal time
  require(time<=end,'Backward replay')
  for j in range(len(ea)):
   if not ea[j]:lost[j]+=end-time
   elif ep[j] is None:free[j]+=end-time
   else:contact[j]+=end-time
  time=end
 expected=[0.];i=1
 while i*sample<h:expected.append(i*sample);i+=1
 if h>0:expected.append(h)
 if challenge:expected=sorted(set(expected+[challenge_time]))
 require([float(r['time_min']) for r in counts]==expected,'Output schedule mismatch')
 for row,t in zip(counts,expected):
  while cursor<len(events) and float(events[cursor]['time_min'])<=t:
   event=events[cursor];cursor+=1;when=float(event['time_min']);kind=event['event']
   require(math.isfinite(when) and when<=h and when>0 and (when>=previous_event if kind=='target_addition' else when>previous_event),'Invalid event timing')
   previous_event=when;accrue(when);j=parse(event['effector_id']);k=parse(event['target_id']);child=parse(event['child_id'])
   if kind=='target_addition':
    require(challenge and when==challenge_time and j is None and child is None and k==len(alive) and k in addition_sources,'Invalid external target addition')
    q.append(addition_sources[k]);alive.append(True);tp.append(None);parent.append(None);founder.append(k);birth.append(when);cohort.append(1);added+=1
    continue
   if kind in ('effector_division','effector_loss'):
    require(j is not None and 0<=j<len(ea) and ea[j] and k==ep[j],'Invalid effector event/partner')
    if kind=='effector_division':
     require(rates['effector_division_per_min']>0 and child==len(ea),'Invalid effector daughter identity')
     ea.append(True);ep.append(None);e_parent.append(j);e_founder.append(e_founder[j]);e_birth.append(when);free.append(0.);contact.append(0.);lost.append(0.);effector_births+=1
    else:
     require(rates['effector_loss_per_min']>0 and child is None,'Invalid effector loss')
     if k is not None:require(alive[k] and tp[k]==j,'Invalid occupied loss');tp[k]=None
     ea[j]=False;ep[j]=None
   else:
    require(k is not None and 0<=k<len(alive) and alive[k],'Invalid event target')
    if kind=='division':
     require(rates['division_per_min']>0 and j is None and child==len(alive),'Invalid target division')
     q.append(q[k]);alive.append(True);tp.append(None);parent.append(k);founder.append(founder[k]);birth.append(when);cohort.append(cohort[k]);target_births+=1
    else:
     require(kind in ('encounter','killing','separation') and child is None and j is not None and 0<=j<len(ea) and ea[j],'Invalid contact event')
     if kind=='encounter':require(rates['beta_um3_per_min']>0 and ep[j] is None and tp[k] is None,'Invalid encounter');ep[j]=k;tp[k]=j
     else:
      require(ep[j]==k and tp[k]==j,'Unmatched release');ep[j]=None;tp[k]=None
      if kind=='killing':require(q[k]>0 and rates['kill_per_contact_min']>0,'Zero-rate killing');alive[k]=False;killed+=1
      else:require(rates['detach_per_contact_min']>0,'Zero-rate separation')
  accrue(t);living=sum(alive);null=sum(a and v==0 for a,v in zip(alive,q));engaged=sum(p is not None for p in ep);lost_count=len(ea)-sum(ea)
  expected_counts={'alive':living,'killed':killed,'alive_null':null,'alive_recognizable':living-null,'births':target_births,'effector_births':effector_births,'alive_effectors':sum(ea),'lost_effectors':lost_count,'engaged_effectors':engaged,'free_effectors':sum(ea)-engaged}
  for name,value in expected_counts.items():require(int(row[name])==value,'Count mismatch: '+name)
  if challenge:
   for name,value in {'added_targets':added,'alive_initial':sum(a and c==0 for a,c in zip(alive,cohort)),'alive_challenge':sum(a and c==1 for a,c in zip(alive,cohort))}.items():require(int(row[name])==value,'Cohort count mismatch: '+name)
  require(n+target_births+added==living+killed and e+effector_births==sum(ea)+lost_count,'Population conservation failed')
  close(row['free_effector_min'],sum(free));close(row['engaged_effector_min'],sum(contact));close(row['lost_effector_min'],sum(lost));close(sum(free)+sum(contact)+sum(lost),sum(t-b for b in e_birth))
 if challenge:require(added==len(addition_sources) and set(addition_sources)<=set(range(len(alive))),'Unreplayed target challenge')
 require(cursor==len(events) and len(alive)<=int(meta['max_targets']) and len(ea)<=int(meta['max_effectors']),'Unreplayed event or exceeded resource cap')
 require([int(r['target_id']) for r in targets]==list(range(len(alive))),'Invalid final target IDs')
 for k,row in enumerate(targets):
  require(row['alive'] in ('0','1') and bool(int(row['alive']))==alive[k] and float(row['initial_recognition'])==q[k] and parse(row['effector_id'])==tp[k],'Target endpoint mismatch')
  if challenge:require(int(row['cohort_id'])==cohort[k],'Target cohort mismatch')
  require(parse(row['parent_id'])==parent[k] and int(row['founder_id'])==founder[k],'Target lineage mismatch');close(row['birth_min'],birth[k])
 require([int(r['effector_id']) for r in effectors]==list(range(len(ea))),'Invalid final effector IDs')
 for j,row in enumerate(effectors):
  require(row['alive'] in ('0','1') and bool(int(row['alive']))==ea[j] and parse(row['target_id'])==ep[j],'Effector endpoint mismatch')
  require(parse(row['parent_id'])==e_parent[j] and int(row['founder_id'])==e_founder[j],'Effector lineage mismatch');close(row['birth_min'],e_birth[j]);close(row['free_min'],free[j]);close(row['engaged_min'],contact[j]);close(row['lost_min'],lost[j]);close(free[j]+contact[j]+lost[j],h-e_birth[j])
 return {'status':'passed','initial_targets':n,'target_births':target_births,'alive_targets':sum(alive),'killed':killed,'initial_effectors':e,'effector_births':effector_births,'alive_effectors':sum(ea),'lost_effectors':len(ea)-sum(ea),'events':len(events),'added_targets':added,'alive_initial':sum(a and c==0 for a,c in zip(alive,cohort)),'alive_challenge':sum(a and c==1 for a,c in zip(alive,cohort)),'hashes':{name:digest(folder/name) for name in (('counts.csv','events.csv','targets.csv','effectors.csv','input_targets.csv','run.txt','interventions.csv','challenge_targets.csv') if challenge else ('counts.csv','events.csv','targets.csv','effectors.csv','input_targets.csv','run.txt'))}}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);a=p.parse_args();print(json.dumps(validate(a.folder),indent=2))
