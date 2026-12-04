"""Complete-history sufficient statistics for target birth and effector loss.

Caller must validate the source history. No inference from incomplete observations.
"""
import math
from validate_coculture import read,require
from validate_coculture_growth import validate

def dynamic_statistics(q,effectors,volume,duration,events):
    require(all(math.isfinite(v) and 0<=v<=1 for v in q),'Invalid recognition')
    require(type(effectors) is int and effectors>=0 and math.isfinite(volume) and volume>0 and math.isfinite(duration) and duration>=0,'Invalid dimensions')
    q=list(q);alive=[True]*len(q);ea=[True]*effectors;ep=[None]*effectors;tp=[None]*len(q);time=0.
    result=dict(counts={name:0 for name in ('encounter','killing','separation','division','effector_loss')},
                encounter_exposure=0.,contact_exposure_min=0.,recognition_weighted_exposure_min=0.,target_alive_min=0.,effector_alive_min=0.)
    def integrate(end):
        nonlocal time
        dt=end-time;bound=[t for t in ep if t is not None]
        result['target_alive_min']+=dt*sum(alive);result['effector_alive_min']+=dt*sum(ea)
        result['encounter_exposure']+=dt*(sum(ea)-len(bound))*(sum(alive)-len(bound))/volume
        result['contact_exposure_min']+=dt*len(bound);result['recognition_weighted_exposure_min']+=dt*sum(q[t] for t in bound)
        time=end
    for event in events:
        end=float(event['time_min']);require(math.isfinite(end) and time<end<=duration,'Invalid event time')
        kind=event['event'];require(kind in result['counts'],'Unknown event');integrate(end)
        if kind=='effector_loss':
            e=int(event['effector_id']);require(0<=e<effectors and ea[e],'Invalid effector loss')
            t=None if event['target_id']=='' else int(event['target_id']);require(ep[e]==t,'Loss partner mismatch')
            if t is not None:tp[t]=None
            ep[e]=None;ea[e]=False
        else:
            t=int(event['target_id']);require(0<=t<len(alive) and alive[t],'Dead/missing target')
            if kind=='division':
                require(int(event['child_id'])==len(alive),'Daughter identity mismatch')
                q.append(q[t]);alive.append(True);tp.append(None)
            else:
                e=int(event['effector_id']);require(0<=e<effectors and ea[e],'Invalid/lost effector')
                if kind=='encounter':require(ep[e] is None and tp[t] is None,'Nonexclusive pair');ep[e]=t;tp[t]=e
                else:
                    require(ep[e]==t and tp[t]==e,'Invalid release');ep[e]=tp[t]=None
                    if kind=='killing':require(q[t]>0,'Unrecognized killing');alive[t]=False
        result['counts'][kind]+=1
    integrate(duration)
    return result

def read_statistics(folder):
    audit=validate(folder)
    meta=dict(line.split('=',1) for line in (folder/'run.txt').read_text().splitlines())
    require(meta['schema'] not in ('coculture_v5','coculture_v6'),'Effector expansion or target challenge is not supported by this estimator; use an explicit expansion-aware inference model')
    q=[float(row['recognition']) for row in read(folder/'input_targets.csv')]
    stats=dynamic_statistics(q,int(meta['effectors']),float(meta['volume_um3']),float(meta['duration_min']),read(folder/'events.csv'))
    return stats,audit

def estimate_rate(wells,event,exposure):
    denominator=math.fsum(w[exposure] for w in wells)
    require(denominator>0,'Rate unidentifiable: zero '+exposure)
    return sum(w['counts'][event] for w in wells)/denominator

def fit_dynamic(growth_controls,loss_controls,cocultures):
    return dict(beta=estimate_rate(cocultures,'encounter','encounter_exposure'),
                kill=estimate_rate(cocultures,'killing','recognition_weighted_exposure_min'),
                detach=estimate_rate(cocultures,'separation','contact_exposure_min'),
                division=estimate_rate(growth_controls,'division','target_alive_min'),
                loss=estimate_rate(loss_controls,'effector_loss','effector_alive_min'))
