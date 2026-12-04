"""Audit coculture_v1/v2 output by replaying events independently of the C++ kernel."""
import argparse,csv,hashlib,json,math
from pathlib import Path
FILES=('counts.csv','events.csv','targets.csv','effectors.csv','run.txt')
def require(condition,message):
    if not condition:raise ValueError(message)
def read(path):
    with path.open() as stream:return list(csv.DictReader(stream))
def validate(folder):
    folder=Path(folder)
    meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
    require(meta['status']=='complete' and meta['schema'] in ('coculture_v1','coculture_v2') and meta['calibrated']=='false','Incomplete/unsupported run')
    require(meta['model']=='well_mixed_fixed_population' and meta['volume_unit']=='um3' and meta['time_unit']=='min','Wrong model/units')
    n,e=int(meta['targets']),int(meta['effectors']);duration=float(meta['duration_min']);sample=float(meta['sample_min'])
    null_count=int(meta['null_count']);recognition=float(meta['recognition'])
    require(n>=0 and e>=0 and 0<=null_count<=n and math.isfinite(recognition) and 0<=recognition<=1,'Invalid population metadata')
    require(math.isfinite(duration) and duration>=0 and math.isfinite(sample) and sample>0 and duration/sample<=1000000,'Invalid sampling metadata')
    require(math.isfinite(float(meta['volume_um3'])) and float(meta['volume_um3'])>0,'Invalid volume')
    require(all(math.isfinite(float(meta[k])) and float(meta[k])>=0 for k in ('beta_um3_per_min','kill_per_contact_min','detach_per_contact_min')),'Invalid rate metadata')
    require(meta['recognition_model']=='effective_contact_hazard_multiplier','Wrong recognition rule')
    files=FILES
    if meta['schema']=='coculture_v2':
        files=FILES+('input_targets.csv',)
        require(meta['cd19_measurements']=='metadata_only_no_conversion','Unexpected measurement mapping')
        rows=read(folder/'input_targets.csv')
        require([int(row['target_id']) for row in rows]==list(range(n)),'Input IDs mismatch')
        tokens=set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:-')
        require(len({row['source_id'] for row in rows})==n,'Duplicate source IDs')
        for row in rows:
            require(bool(row['source_id']) and set(row['source_id'])<=tokens,'Invalid source ID')
            require(bool(row['cd19_value'])==bool(row['cd19_unit']),'Missing measurement unit')
            if row['cd19_value']:
                value=float(row['cd19_value']);require(math.isfinite(value) and value>=0 and set(row['cd19_unit'])<=tokens,'Invalid measurement')
        q=[float(row['recognition']) for row in rows]
        require(all(math.isfinite(v) and 0<=v<=1 for v in q),'Invalid per-target recognition')
        if meta['assignment']=='per_target_table':require(q.count(0)==null_count,'Null count mismatch')
        else:require(meta['assignment']=='first_null_count_ids_then_uniform' and q==[0. if t<null_count else recognition for t in range(n)],'Generated assignment mismatch')
    else:
        require(meta['assignment']=='first_null_count_ids_then_uniform','Wrong legacy assignment')
        q=[0. if t<null_count else recognition for t in range(n)]
    targets,eff=read(folder/'targets.csv'),read(folder/'effectors.csv')
    require([int(t['target_id']) for t in targets]==list(range(n)),'Target identity mismatch')
    require([int(t['effector_id']) for t in eff]==list(range(e)),'Effector identity mismatch')
    require([float(t['initial_recognition']) for t in targets]==q,'Recognition assignment mismatch')
    alive=[True]*n;ep=[None]*e;tp=[None]*n;free=[0.]*e;contact=[0.]*e
    events=read(folder/'events.csv');counts=read(folder/'counts.csv')
    times=[float(row['time_min']) for row in counts]
    expected=[0.];i=1
    while i*sample<duration:expected.append(i*sample);i+=1
    if duration>0:expected.append(duration)
    require(times==expected,'Observation schedule mismatch')
    event_times=[float(row['time_min']) for row in events]
    require(all(math.isfinite(t) and 0<t<=duration for t in event_times),'Invalid event times')
    require(all(a<b for a,b in zip(event_times,event_times[1:])),'Events not strictly ordered')
    time=0.;cursor=0;deaths=0
    def accrue(end):
        nonlocal time
        require(end>=time,'Backward replay')
        for j in range(e):
            if ep[j] is None:free[j]+=end-time
            else:contact[j]+=end-time
        time=end
    def close(actual,value):require(math.isclose(float(actual),value,rel_tol=1e-10,abs_tol=1e-8),'Time budget mismatch')
    for row,t in zip(counts,times):
        while cursor<len(events) and event_times[cursor]<=t:
            event=events[cursor];accrue(event_times[cursor]);cursor+=1
            j,k=int(event['effector_id']),int(event['target_id']);kind=event['event']
            require(0<=j<e and 0<=k<n and alive[k],'Invalid event identity/state')
            if kind=='encounter':
                require(float(meta['beta_um3_per_min'])>0,'Encounter at zero propensity')
                require(ep[j] is None and tp[k] is None,'Nonexclusive encounter');ep[j]=k;tp[k]=j
            else:
                require(kind in ('separation','killing'),'Unknown event')
                require(ep[j]==k and tp[k]==j,'Release of nonexisting pair');ep[j]=None;tp[k]=None
                if kind=='killing':
                    require(q[k]>0 and float(meta['kill_per_contact_min'])>0,'Unrecognizable/zero-rate killing')
                    alive[k]=False;deaths+=1
                else:require(float(meta['detach_per_contact_min'])>0,'Zero-rate separation')
        accrue(t);living=sum(alive);null=sum(a and v==0 for a,v in zip(alive,q));engaged=sum(p is not None for p in ep)
        for key,value in dict(alive=living,killed=deaths,alive_null=null,alive_recognizable=living-null,free_effectors=e-engaged,engaged_effectors=engaged).items():
            require(int(row[key])==value,'Count mismatch: '+key)
        close(row['free_effector_min'],sum(free));close(row['engaged_effector_min'],sum(contact))
        close(float(row['free_effector_min'])+float(row['engaged_effector_min']),e*t)
    require(cursor==len(events),'Unreplayed events')
    parse_partner=lambda value:None if value=='' else int(value)
    for k,row in enumerate(targets):
        require(row['alive'] in ('0','1'),'Invalid alive flag')
        require(bool(int(row['alive']))==alive[k] and parse_partner(row['effector_id'])==tp[k],'Final target mismatch')
    for j,row in enumerate(eff):
        require(parse_partner(row['target_id'])==ep[j],'Final effector mismatch')
        close(row['free_min'],free[j]);close(row['engaged_min'],contact[j])
    return dict(status='passed',targets=n,effectors=e,events=len(events),killed=deaths,alive=n-deaths,
        hashes={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in files})
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('folder',type=Path)
    print(json.dumps(validate(parser.parse_args().folder),indent=2))
