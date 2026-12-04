"""Descriptive exposure and survival by INITIAL effective-recognition class.

Exact supplied q values define classes. They are not clinical CD19 thresholds.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from coculture_identifiability import history_statistics
from validate_coculture import read, require, validate

def summarize_classes(stats):
    rows = []
    for q in sorted({row['recognition'] for row in stats['per_target']}):
        group = [row for row in stats['per_target'] if row['recognition'] == q]
        contact = math.fsum(row['contact_min'] for row in group)
        killed = sum(row['killings'] for row in group)
        survivors = [row for row in group if row['alive']]
        rows.append(dict(initial_recognition=q, initial_count=len(group), alive=len(survivors),
                         killed=killed, encounters=sum(row['encounters'] for row in group),
                         separations=sum(row['separations'] for row in group),
                         contact_min=contact,
                         encounter_exposure=math.fsum(row['encounter_exposure'] for row in group),
                         survivor_never_encountered=sum(row['encounters'] == 0 for row in survivors),
                         survivor_encountered=sum(row['encounters'] > 0 for row in survivors),
                         survivor_contact_min=math.fsum(row['contact_min'] for row in survivors),
                         effective_kill_per_contact_min=killed/contact if contact > 0 else None,
                         exposure_status='positive_contact' if contact > 0 else 'no_contact'))
    require(sum(row['killed'] for row in rows) == stats['counts']['killing'], 'Class killing total mismatch')
    require(math.isclose(math.fsum(row['contact_min'] for row in rows), stats['contact_exposure_min'], abs_tol=1e-8, rel_tol=1e-10), 'Class contact total mismatch')
    require(math.isclose(math.fsum(row['encounter_exposure'] for row in rows), stats['encounter_exposure'], abs_tol=1e-10, rel_tol=1e-10), 'Class encounter total mismatch')
    return rows

def analyze(folder):
    folder = Path(folder)
    audit = validate(folder)
    meta = dict(line.split('=', 1) for line in (folder/'run.txt').read_text().splitlines())
    targets = read(folder/'targets.csv')
    stats = history_statistics([float(row['initial_recognition']) for row in targets],
                               int(meta['effectors']), float(meta['volume_um3']),
                               float(meta['duration_min']), read(folder/'events.csv'))
    per_target = stats['per_target']
    for replay, target in zip(per_target, targets):
        require(replay['alive'] == bool(int(target['alive'])), 'Class replay final-state mismatch')
    if meta['schema'] == 'coculture_v2':
        for row, source in zip(per_target, read(folder/'input_targets.csv')):
            row['source_id'] = source['source_id']
    else:
        for row in per_target: row['source_id'] = 'legacy_' + str(row['target_id'])
    return dict(scope='Synthetic complete-history class diagnostics; not clinical failure attribution',
                class_definition='Exact initial effective recognition; no measured-CD19 threshold',
                classes=summarize_classes(stats), per_target=per_target,
                limitations=['No uncertainty intervals; no biological replicates.',
                             'D/contact estimates effective hazard within a constant-q class, not recognition and killing separately.',
                             'Survivors with contact are not automatically antigen escape or exhausted-CAR-T cases.',
                             'Survivor-conditioned contact totals are descriptive and selection-biased for comparisons.',
                             'Complete contact/death observations assumed; missing-event observation model not implemented.'],
                source_hashes=audit['hashes'],
                analysis_sha256={name: hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                                 for name in ('coculture_classes.py','coculture_identifiability.py','validate_coculture.py')})

def write_report(folder, output):
    report = analyze(folder)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    schemas = {
        'classes': ['initial_recognition','initial_count','alive','killed','encounters','separations','contact_min','encounter_exposure','survivor_never_encountered','survivor_encountered','survivor_contact_min','effective_kill_per_contact_min','exposure_status'],
        'per_target': ['target_id','recognition','alive','encounters','separations','killings','contact_min','free_alive_min','encounter_exposure','source_id']}
    for name, rows in [('classes',report['classes']),('per_target',report['per_target'])]:
        with (output/(name+'.csv')).open('w', newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=schemas[name]);writer.writeheader();writer.writerows(rows)
    (output/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    lines=['# Initial recognition-class diagnostics','',report['scope'],'',
           '| Initial q | Initial | Alive | Killed | Encounters | Contact min | Surviving, never encountered | Surviving, encountered |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for row in report['classes']:
        lines.append(f"| {row['initial_recognition']:g} | {row['initial_count']} | {row['alive']} | {row['killed']} | {row['encounters']} | {row['contact_min']:.6f} | {row['survivor_never_encountered']} | {row['survivor_encountered']} |")
    lines+=['','Class labels are fixed at initialization. Encountered survivors are not assigned a biological failure mechanism.','']
    lines += ['- '+line for line in report['limitations']]
    (output/'report.md').write_text('\n'.join(lines)+'\n')
    return report

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args();result=write_report(args.folder,args.output)
    print(json.dumps(result['classes'],indent=2))
