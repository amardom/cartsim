"""Resume the bounded Wang technical pilot; never download the full deposit.

Only files in the frozen public manifest are requested. A 429 response stops
immediately; resume later. Acquired files are validated before atomic rename.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import time
import urllib.error
import urllib.request

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / 'data/cd19/wang2026/pilot_roi_manifest.json'
CACHE = REPO / 'data/raw/wang2026/complete_pilot_hd10_roi9'

def local_path(root, relative):
    path = PurePosixPath(relative)
    if path.is_absolute() or '\\' in relative or not path.parts or any(x in ('.', '..') for x in path.parts):
        raise ValueError('Unsafe manifest path')
    destination = (root / str(path)).resolve()
    if not destination.is_relative_to(root.resolve()):
        raise ValueError('Manifest path escapes cache')
    return destination

def valid_file(path, row):
    return (path.is_file() and path.stat().st_size == row['bytes']
            and hashlib.md5(path.read_bytes()).hexdigest() == row['md5'])

def acquire(manifest, root, audit_only=False, max_files=20):
    rows = manifest['files']
    if len({x['path'] for x in rows}) != len(rows) or len({x['id'] for x in rows}) != len(rows):
        raise ValueError('Duplicate manifest entry')
    for row in rows:
        local_path(root, row['path'])
        if (type(row['bytes']) is not int or not 0 < row['bytes'] <= 100_000_000
                or len(row['id']) != 32 or len(row['md5']) != 32
                or any(c not in '0123456789abcdef' for c in row['id'] + row['md5'])):
            raise ValueError('Invalid source identity, checksum or size')
    if sum(x['bytes'] for x in rows) > 200_000_000:
        raise ValueError('Pilot exceeds bounded transfer budget')
    verified = [x for x in rows if valid_file(local_path(root, x['path']), x)]
    missing = [x for x in rows if x not in verified]
    report = {'expected_files': len(rows), 'verified_files': len(verified),
              'missing_files': len(missing), 'downloaded_this_run': 0,
              'calibration_ready': False, 'status': 'complete' if not missing else 'incomplete'}
    if audit_only:
        return report
    for row in missing[:max_files]:
        request = urllib.request.Request('https://china.scidb.cn/download?fileId=' + row['id'],
                                         headers={'User-Agent': 'cartffront-public-data-audit/1.0'})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status != 200:
                    raise ValueError('Expected complete public file response')
                data = response.read(row['bytes'] + 1)
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
            report.update(status='rate_limited', http_status=429,
                          retry_after=error.headers.get('Retry-After'))
            break
        if len(data) != row['bytes'] or hashlib.md5(data).hexdigest() != row['md5']:
            raise ValueError('Source size/checksum mismatch: ' + row['path'])
        local = local_path(root, row['path'])
        local.parent.mkdir(parents=True, exist_ok=True)
        temporary = local.with_suffix(local.suffix + '.part')
        temporary.write_bytes(data)
        temporary.replace(local)
        report['downloaded_this_run'] += 1
        report['verified_files'] += 1
        report['missing_files'] -= 1
        if not report['missing_files']:
            report['status'] = 'complete'
        time.sleep(2)
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit-only', action='store_true')
    parser.add_argument('--max-files', type=int, default=20)
    args = parser.parse_args()
    if not 1 <= args.max_files <= 924:
        parser.error('--max-files must be between 1 and 924')
    report = acquire(json.loads(MANIFEST.read_text()), CACHE, args.audit_only, args.max_files)
    print(json.dumps(report, indent=2))
    return 2 if report['status'] == 'rate_limited' else 0

if __name__ == '__main__':
    raise SystemExit(main())
