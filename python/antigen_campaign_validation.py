"""Validate complete antigen-campaign evidence before reporting or rendering.

This checks accidental corruption and consistency, not authenticity against a
party able to rewrite every hash. Frozen historical sources need not match the
current checkout; per-run output hashes and semantics must still match.
"""
import math
from pathlib import Path
import numpy as np
from study_support import bootstrap_mean_ci
from validate_coculture import read,require
from validate_antigen_patch import validate,CLASSES
STRATEGIES=('A','B','OR')
MIXTURES={'balanced':(50,50,50,50),'overlap_rich':(25,25,125,25)}

def design(mode):
    require(mode in ('study','smoke','verification'),'Unknown campaign mode')
    if mode=='smoke':
        return [7300],[.05],{'balanced':MIXTURES['balanced']},2.
    if mode=='verification':
        return [7300,7301],[.05,.025],MIXTURES.copy(),1.
    return list(range(7300,7316)),[.05,.025],MIXTURES.copy(),120.

def check_campaign(folder,allowed_modes=('study',)):
    import json
    folder=Path(folder).resolve()
    def load(name):
        with (folder/name).open() as stream:return json.load(stream)
    manifest=load('manifest.json')
    require(manifest.get('schema')=='antigen_campaign_v1' and manifest.get('status')=='complete','Incomplete/invalid antigen campaign')
    mode=manifest.get('mode');require(mode in allowed_modes,'Campaign mode not allowed for this operation')
    seeds,dts,mixtures,duration=design(mode)
    require(manifest['seeds']==seeds and manifest['dts']==dts and manifest['duration_min']==duration and manifest['map_seed_rule']=='seed + 100000','Campaign design mismatch')
    require(manifest['synthetic'] is True and manifest['calibrated'] is False and manifest['strategies']==list(STRATEGIES),'Unsupported scientific claims/strategies')
    require(manifest['mixtures']=={name:list(counts) for name,counts in mixtures.items()},'Mixture design mismatch')
    rows=load('audit.json');summary=load('summary.json');contrasts=load('contrasts.json')
    expected={(m,s,seed,dt) for m in mixtures for s in STRATEGIES for seed in seeds for dt in dts}
    keyed={(r['mixture'],r['strategy'],r['seed'],r['dt']):r for r in rows}
    require(len(rows)==len(expected) and set(keyed)==expected and manifest['verified_cases']==len(expected),'Incomplete/duplicate campaign cases')
    checked=0
    for key,row in keyed.items():
        m,s,seed,dt=key;name=f'{m}_{s}_{seed}_dt{dt}'
        require(row['folder']==name,'Case folder/design mismatch')
        case=(folder/'cases'/name).resolve()
        require(case.is_relative_to(folder/'cases'),'Case path escaped campaign')
        metadata=dict(line.split('=',1) for line in (case/'run.txt').read_text().splitlines())
        require(metadata['strategy']==s and int(metadata['seed'])==seed and int(metadata['map_seed'])==seed+100000 and float(metadata['dt_min'])==dt and float(metadata['duration_min'])==duration,'Case metadata/design mismatch')
        fixed={'targets':200,'effectors':20,'speed_um_per_min':6,'kill_per_contact_min':1,'persistence_min':2,'detach_per_contact_min':1,'refractory_min':.1,'hold_min':2,'shrink_min':4}
        require(all(float(metadata[k])==value for k,value in fixed.items()),'Case fixed settings mismatch')
        require(metadata['open_domain']=='true' and metadata['antigen_evolution']=='false' and metadata['effector_exclusion']=='false' and metadata['target_exclusive_binding']=='false' and metadata['recognition_rule']=='ideal_binary_single_or_max','Case model assumptions mismatch')
        current=validate(case)
        require(current==row['audit'],'Case outputs/audit changed: '+name)
        require(current['initial_class_counts']==list(mixtures[m]),'Wrong class population')
        expected_frames=seed==seeds[0] and dt==dts[0]
        require(bool(current['frames_checked'])==expected_frames,'Missing/unexpected frame series')
        checked+=len(current['hashes'])
    # Paired policies must see the same labels and exact initial geometry.
    for m in mixtures:
        for seed in seeds:
            for dt in dts:
                maps=[]
                for s in STRATEGIES:
                    records=read(folder/'cases'/keyed[m,s,seed,dt]['folder']/'antigen_map.csv')
                    maps.append([(r['target_id'],r['antigen_a'],r['antigen_b'],r['profile']) for r in records])
                require(maps[0]==maps[1]==maps[2],'Unpaired antigen maps')
        initial=[(folder/'cases'/keyed[m,s,seeds[0],dts[0]]['folder']/'frame_000000.vtp').read_bytes() for s in STRATEGIES]
        require(initial[0]==initial[1]==initial[2],'Unpaired initial geometry')
    wanted={(m,s,dt) for m in mixtures for s in STRATEGIES for dt in dts}
    by_summary={(r['mixture'],r['strategy'],r['dt']):r for r in summary}
    require(len(summary)==len(wanted) and set(by_summary)==wanted,'Incomplete/duplicate summaries')
    for (m,s,dt),row in by_summary.items():
        group=[keyed[m,s,seed,dt]['audit']['final'] for seed in seeds]
        require(math.isfinite(row['mean_alive']) and row['mean_alive']==float(np.mean([int(r['alive']) for r in group])),'Summary mean differs')
        require(set(row['mean_class_alive'])==set(CLASSES),'Missing class summary')
        for c in CLASSES:
            require(row['mean_class_alive'][c]==float(np.mean([int(r['alive_'+c]) for r in group])),'Class mean differs')
    if mode=='smoke':
        require(contrasts==[],'Smoke cannot claim uncertainty intervals')
    else:
        wanted={(m,s,dt) for m in mixtures for s in ('A','B') for dt in dts}
        by_contrast={(r['mixture'],r['single'],r['dt']):r for r in contrasts}
        require(len(contrasts)==len(wanted) and set(by_contrast)==wanted,'Incomplete/duplicate contrasts')
        for (m,s,dt),row in by_contrast.items():
            diff=[int(keyed[m,s,seed,dt]['audit']['final']['alive'])-int(keyed[m,'OR',seed,dt]['audit']['final']['alive']) for seed in seeds]
            require(row['paired_differences']==diff and row['mean']==float(np.mean(diff)) and row['pointwise_mc_ci95']==list(bootstrap_mean_ci(diff)),'Paired contrast differs')
    return {'manifest':manifest,'rows':rows,'summary':summary,'contrasts':contrasts,'files_checked':checked}
