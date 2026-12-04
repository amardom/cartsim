"""Complete-history likelihood diagnostics for the synthetic coculture model.

These estimates condition on known effective recognition and fully observed events.
They are not an experimental-data fitter or a clinical failure classifier.
"""
import argparse
import json
import math
from pathlib import Path
from validate_coculture import read, require, validate

def history_statistics(q, effectors, volume, duration, events):
    require(all(math.isfinite(v) and 0 <= v <= 1 for v in q), 'Invalid recognition')
    require(isinstance(effectors, int) and effectors >= 0, 'Invalid effector count')
    require(math.isfinite(volume) and volume > 0 and math.isfinite(duration) and duration >= 0, 'Invalid units/horizon')
    partners = [None] * effectors
    alive = [True] * len(q)
    target_partner = [None] * len(q)
    time = encounter_exposure = contact_exposure = weighted_exposure = 0.
    counts = dict(encounter=0, separation=0, killing=0)
    killed_q = []
    per_target = [dict(target_id=i, recognition=v, alive=True, encounters=0, separations=0,
                       killings=0, contact_min=0., free_alive_min=0., encounter_exposure=0.)
                  for i, v in enumerate(q)]

    def integrate(end):
        nonlocal time, encounter_exposure, contact_exposure, weighted_exposure
        dt = end - time
        bound = [t for t in partners if t is not None]
        free_targets = sum(a and p is None for a, p in zip(alive, target_partner))
        encounter_exposure += dt * (effectors - len(bound)) * free_targets / volume
        contact_exposure += dt * len(bound)
        weighted_exposure += dt * sum(q[t] for t in bound)
        for i, row in enumerate(per_target):
            if not alive[i]: continue
            if target_partner[i] is None:
                row['free_alive_min'] += dt
                row['encounter_exposure'] += dt * (effectors - len(bound)) / volume
            else: row['contact_min'] += dt
        time = end

    for event in events:
        end = float(event['time_min'])
        require(math.isfinite(end) and time < end <= duration, 'Invalid event ordering')
        e, t = int(event['effector_id']), int(event['target_id'])
        require(0 <= e < effectors and 0 <= t < len(q) and alive[t], 'Invalid event identity/state')
        kind = event['event']
        require(kind in counts, 'Unknown event')
        integrate(end)
        if kind == 'encounter':
            require(partners[e] is None and target_partner[t] is None, 'Nonexclusive encounter')
            partners[e], target_partner[t] = t, e
            per_target[t]['encounters'] += 1
        else:
            require(partners[e] == t and target_partner[t] == e, 'Invalid release')
            partners[e] = target_partner[t] = None
            if kind == 'killing':
                require(q[t] > 0, 'Unrecognized target killed')
                alive[t] = False
                killed_q.append(q[t])
                per_target[t]['alive'] = False
                per_target[t]['killings'] += 1
            else: per_target[t]['separations'] += 1
        counts[kind] += 1
    integrate(duration)  # Include right-censored encounters and event-free tail.
    return dict(encounter_exposure=encounter_exposure, contact_exposure_min=contact_exposure,
                recognition_weighted_exposure_min=weighted_exposure, counts=counts,
                per_target=per_target, killed_recognition=killed_q, max_recognition=max(q, default=0), volume=volume)

def conditional_estimates(stats):
    result = {}
    for name, kind, exposure in (
        ('beta_volume_per_min', 'encounter', 'encounter_exposure'),
        ('kill_per_contact_min', 'killing', 'recognition_weighted_exposure_min'),
        ('detach_per_contact_min', 'separation', 'contact_exposure_min')):
        denominator = stats[exposure]
        result[name] = dict(estimate=stats['counts'][kind] / denominator if denominator > 0 else None,
                            information='positive_exposure' if denominator > 0 else 'no_exposure')
    return result

def log_likelihood(stats, beta, kill, detach, recognition_scale=1):
    require(all(math.isfinite(v) and v >= 0 for v in (beta, kill, detach)), 'Invalid candidate rate')
    require(math.isfinite(recognition_scale) and recognition_scale > 0 and
            stats['max_recognition'] * recognition_scale <= 1, 'Invalid recognition rescaling')
    value = -beta * stats['encounter_exposure'] - detach * stats['contact_exposure_min']
    value -= kill * recognition_scale * stats['recognition_weighted_exposure_min']
    for count, rate in ((stats['counts']['encounter'], beta),
                        (stats['counts']['killing'], kill),
                        (stats['counts']['separation'], detach)):
        if count:
            if rate == 0: return -math.inf
            value += count * math.log(rate)
    value -= stats['counts']['encounter'] * math.log(stats['volume'])
    value += sum(math.log(q * recognition_scale) for q in stats['killed_recognition'])
    return value

def analyze(folder):
    folder = Path(folder)
    audit = validate(folder)
    meta = dict(line.split('=', 1) for line in (folder / 'run.txt').read_text().splitlines())
    q = [float(row['initial_recognition']) for row in read(folder / 'targets.csv')]
    stats = history_statistics(q, int(meta['effectors']), float(meta['volume_um3']),
                               float(meta['duration_min']), read(folder / 'events.csv'))
    beta, kill, detach = (float(meta[k]) for k in
                         ('beta_um3_per_min', 'kill_per_contact_min', 'detach_per_contact_min'))
    baseline = log_likelihood(stats, beta, kill, detach)
    equivalent = log_likelihood(stats, beta, 2 * kill, detach, recognition_scale=.5)
    return dict(scope='Synthetic complete-history diagnostics; not biological calibration',
                assumptions='All encounters, separations and deaths observed; effective recognition treated as known for conditional estimates',
                statistics=stats, conditional_estimates=conditional_estimates(stats),
                symmetry_check=dict(transformation='q -> q/2; k -> 2*k',
                                    baseline_log_likelihood=baseline,
                                    transformed_log_likelihood=equivalent,
                                    difference=equivalent-baseline),
                conclusion='Without an independent recognition scale, even complete event histories cannot separate k from q in this model.',
                source_hashes=audit['hashes'])

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    print(json.dumps(analyze(parser.parse_args().folder), indent=2, allow_nan=False))
