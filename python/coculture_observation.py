"""Predetermined visibility windows with exact boundary snapshots and in-window events."""
import math
from validate_coculture import read, require, validate

def make_observation(folder,fraction):
    require(math.isfinite(fraction) and 0<=fraction<=1,'Invalid visibility fraction')
    audit=validate(folder)
    meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
    q=[float(row['initial_recognition']) for row in read(folder/'targets.csv')]
    e=int(meta['effectors']);duration=float(meta['duration_min']);volume=float(meta['volume_um3'])
    alive=[True]*len(q);partners=[None]*e;events=read(folder/'events.csv');cursor=0;windows=[]
    def apply(event):
        j,k=int(event['effector_id']),int(event['target_id'])
        if event['event']=='encounter':partners[j]=k
        else:
            partners[j]=None
            if event['event']=='killing':alive[k]=False
    start=0.
    while fraction>0 and start<duration:
        end=min(start+10*fraction,duration)
        while cursor<len(events) and float(events[cursor]['time_min'])<=start:
            apply(events[cursor]);cursor+=1
        window=dict(start_min=start,end_min=end,alive=alive.copy(),partners=partners.copy(),events=[])
        while cursor<len(events) and float(events[cursor]['time_min'])<=end:
            window['events'].append(events[cursor].copy());apply(events[cursor]);cursor+=1
        windows.append(window);start+=10
    return dict(schema='coculture_visible_windows_v1',recognition=q,effectors=e,volume=volume,
                duration_min=duration,visibility_fraction=fraction,windows=windows,
                assumptions='Exact boundary snapshots and complete events inside predetermined windows',
                source_hashes=audit['hashes'])

def observed_statistics(observation):
    require(observation['schema']=='coculture_visible_windows_v1','Unknown observation schema')
    q=observation['recognition'];e=observation['effectors'];volume=observation['volume'];duration=observation['duration_min']
    require(all(math.isfinite(v) and 0<=v<=1 for v in q),'Invalid recognition')
    require(type(e) is int and e>=0 and math.isfinite(volume) and volume>0 and math.isfinite(duration) and duration>=0,'Invalid observation configuration')
    result=dict(counts=dict(encounter=0,killing=0,separation=0),encounter_exposure=0.,
                contact_exposure_min=0.,recognition_weighted_exposure_min=0.,observed_duration_min=0.)
    previous=0.;previous_alive=None;previous_partners=None
    for window in observation['windows']:
        start,end=window['start_min'],window['end_min']
        require(math.isfinite(start) and math.isfinite(end) and previous<=start<end<=duration,'Invalid observation windows')
        alive=window['alive'].copy();partners=window['partners'].copy()
        require(len(alive)==len(q) and all(type(a) is bool for a in alive) and len(partners)==e,'Invalid snapshot shape')
        bound=[t for t in partners if t is not None]
        require(all(type(t) is int and 0<=t<len(q) and alive[t] for t in bound) and len(set(bound))==len(bound),'Invalid snapshot occupancy')
        if previous_alive is not None:
            require(all(not a or old for a,old in zip(alive,previous_alive)),'Resurrection across a gap')
            if start==previous:require(alive==previous_alive and partners==previous_partners,'Unexplained state change without a gap')
        now=start
        def integrate(t):
            nonlocal now
            occupied=[target for target in partners if target is not None]
            dt=t-now;free_targets=sum(alive)-len(occupied)
            result['encounter_exposure']+=dt*(e-len(occupied))*free_targets/volume
            result['contact_exposure_min']+=dt*len(occupied)
            result['recognition_weighted_exposure_min']+=dt*sum(q[k] for k in occupied)
            now=t
        for event in window['events']:
            time=float(event['time_min']);j,k=int(event['effector_id']),int(event['target_id']);kind=event['event']
            require(math.isfinite(time) and now<time<=end,'Invalid observed event time')
            require(0<=j<e and 0<=k<len(q) and alive[k] and kind in result['counts'],'Invalid observed event')
            integrate(time)
            if kind=='encounter':
                require(partners[j] is None and k not in partners,'Nonexclusive observed encounter');partners[j]=k
            else:
                require(partners[j]==k,'Unmatched observed release');partners[j]=None
                if kind=='killing':require(q[k]>0,'Unrecognized killing');alive[k]=False
            result['counts'][kind]+=1
        integrate(end);result['observed_duration_min']+=end-start
        previous=end;previous_alive=alive;previous_partners=partners
    return result
