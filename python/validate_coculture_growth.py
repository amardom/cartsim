"""Independent event/lineage replay for coculture_v3/v4 target births and effector loss."""
import csv,hashlib,json,math
from pathlib import Path
from validate_coculture import read,require,validate as validate_fixed

def validate(folder):
    folder=Path(folder);meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
    if meta['schema'] in ('coculture_v5','coculture_v6'):
        from validate_coculture_expansion import validate as validate_expansion
        return validate_expansion(folder)
    if meta['schema'] not in ('coculture_v3','coculture_v4'):return validate_fixed(folder)
    loss=meta['schema']=='coculture_v4'
    if loss:require(math.isfinite(float(meta['effector_loss_per_min'])) and float(meta['effector_loss_per_min'])>0 and meta['loss_rule']=='irreversible_target_released_without_death','Invalid effector loss')
    require(meta['model']==('well_mixed_birth_loss_population' if loss else 'well_mixed_birth_population') and meta['status']=='complete' and meta['calibrated']=='false','Wrong growth configuration')
    require(meta['inheritance']=='parent_retained_daughter_free_recognition_copied','Wrong division rule')
    require(math.isfinite(float(meta['division_per_min'])) and float(meta['division_per_min'])>=0 and (loss or float(meta['division_per_min'])>0),'Invalid growth rate')
    n,e=int(meta['targets']),int(meta['effectors']);duration=float(meta['duration_min']);sample=float(meta['sample_min'])
    require(n>=0 and e>=0 and math.isfinite(duration) and duration>=0 and math.isfinite(sample) and sample>0 and duration/sample<=1000000,'Invalid dimensions/schedule')
    initial=read(folder/'input_targets.csv');final=read(folder/'targets.csv');eff=read(folder/'effectors.csv');events=read(folder/'events.csv');counts=read(folder/'counts.csv')
    require([int(r['target_id']) for r in initial]==list(range(n)),'Initial IDs mismatch')
    q=[float(r['recognition']) for r in initial];require(all(math.isfinite(v) and 0<=v<=1 for v in q),'Invalid recognition')
    alive=[True]*n;tp=[None]*n;ep=[None]*e;parent=[None]*n;founder=list(range(n));born=[0.]*n
    e_alive=[True]*e;lost_time=[0.]*e
    free=[0.]*e;contact=[0.]*e;time=0.;last_event=-1.;cursor=0;births=killed=0
    def accrue(end):
        nonlocal time
        require(time<=end,'Backward replay')
        for j in range(e):
            if not e_alive[j]:lost_time[j]+=end-time
            elif ep[j] is None:free[j]+=end-time
            else:contact[j]+=end-time
        time=end
    def close(a,b):require(math.isclose(float(a),b,rel_tol=1e-10,abs_tol=1e-8),'Budget/time mismatch')
    expected=[0.];i=1
    while i*sample<duration:expected.append(i*sample);i+=1
    if duration>0:expected.append(duration)
    require([float(r['time_min']) for r in counts]==expected,'Output schedule mismatch')
    for row,t in zip(counts,expected):
        while cursor<len(events) and float(events[cursor]['time_min'])<=t:
            event=events[cursor];when=float(event['time_min']);cursor+=1
            require(math.isfinite(when) and 0<when<=duration and when>last_event,'Invalid event time');last_event=when
            accrue(when);kind=event['event']
            if kind=='effector_loss':
                require(loss and event['child_id']=='','Unexpected effector loss')
                j=int(event['effector_id']);require(0<=j<e and e_alive[j],'Repeated/invalid loss')
                partner=None if event['target_id']=='' else int(event['target_id'])
                require(partner==ep[j],'Loss partner mismatch')
                if partner is not None:require(tp[partner]==j and alive[partner],'Invalid occupied loss');tp[partner]=None
                ep[j]=None;e_alive[j]=False
                continue
            k=int(event['target_id'])
            require(0<=k<len(alive) and alive[k],'Dead/missing event target')
            if kind=='division':
                require(float(meta['division_per_min'])>0 and event['effector_id']=='' and int(event['child_id'])==len(alive),'Invalid daughter identity')
                q.append(q[k]);alive.append(True);tp.append(None);parent.append(k);founder.append(founder[k]);born.append(when);births+=1
            else:
                require(event['child_id']=='','Unexpected daughter field');j=int(event['effector_id'])
                require(0<=j<e and e_alive[j],'Invalid/lost effector')
                if kind=='encounter':
                    require(float(meta['beta_um3_per_min'])>0 and ep[j] is None and tp[k] is None,'Invalid encounter');ep[j]=k;tp[k]=j
                else:
                    require(kind in ('killing','separation') and ep[j]==k and tp[k]==j,'Invalid release');ep[j]=tp[k]=None
                    if kind=='killing':require(q[k]>0 and float(meta['kill_per_contact_min'])>0,'Zero-rate killing');alive[k]=False;killed+=1
                    else:require(float(meta['detach_per_contact_min'])>0,'Zero-rate separation')
        accrue(t);living=sum(alive);nulls=sum(a and v==0 for a,v in zip(alive,q));engaged=sum(v is not None for v in ep)
        for key,value in dict(alive=living,killed=killed,births=births,alive_null=nulls,alive_recognizable=living-nulls,engaged_effectors=engaged,free_effectors=sum(e_alive)-engaged).items():
            require(int(row[key])==value,'Count mismatch: '+key)
        require(n+births==living+killed,'Birth/death conservation failed')
        close(row['free_effector_min'],sum(free));close(row['engaged_effector_min'],sum(contact));close(sum(free)+sum(contact)+sum(lost_time),e*t)
        if loss:
            require(int(row['alive_effectors'])==sum(e_alive) and int(row['lost_effectors'])==e-sum(e_alive),'Effector count mismatch');close(row['lost_effector_min'],sum(lost_time))
    require(cursor==len(events) and len(alive)<=int(meta['max_targets']),'Unreplayed events/resource cap')
    require([int(r['target_id']) for r in final]==list(range(len(alive))),'Final identity mismatch')
    parse=lambda s:None if s=='' else int(s)
    for k,row in enumerate(final):
        require(row['alive'] in ('0','1') and bool(int(row['alive']))==alive[k],'Final alive state mismatch')
        require(float(row['initial_recognition'])==q[k] and parse(row['parent_id'])==parent[k] and int(row['founder_id'])==founder[k],'Lineage/recognition mismatch')
        require(parse(row['effector_id'])==tp[k],'Final target partner mismatch');close(row['birth_min'],born[k])
    require([int(r['effector_id']) for r in eff]==list(range(e)),'Effector identity mismatch')
    for j,row in enumerate(eff):
        require(parse(row['target_id'])==ep[j],'Final effector partner mismatch');close(row['free_min'],free[j]);close(row['engaged_min'],contact[j])
        if loss:
            require(row['alive'] in ('0','1') and bool(int(row['alive']))==e_alive[j],'Effector alive mismatch');close(row['lost_min'],lost_time[j])
    return dict(status='passed',initial=n,births=births,alive=sum(alive),killed=killed,
        alive_effectors=sum(e_alive),alive_null=sum(a and v==0 for a,v in zip(alive,q)),events=len(events),
        hashes={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ('counts.csv','events.csv','targets.csv','effectors.csv','input_targets.csv','run.txt')})

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('folder',type=Path)
    print(json.dumps(validate(parser.parse_args().folder),indent=2))
