"""Extract original K-camera timing for the frozen Wang technical pilot.

Only header/IFD/JSON byte ranges are read, never complete original TIFFs.
The output represents K-camera acquisition windows; it does not resolve the
H-camera offset or infer observations across gaps.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.request
from wang_image_metadata import tiff_index, plane_metadata_location, plane_timing, volume_layout

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/cd19/wang2026'

def read_range(row, start, size, cache):
    if not (0 <= start < row['size'] and 0 < size <= 131072 and start + size <= row['size']):
        raise ValueError('Invalid metadata range')
    path = cache / (row['id'] + f'_{start}_{size}.bin')
    if path.exists() and path.stat().st_size == size:
        return path.read_bytes()
    request = urllib.request.Request('https://china.scidb.cn/download?fileId=' + row['id'],
        headers={'Range': f'bytes={start}-{start + size - 1}', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(request, timeout=30) as response:
        if (response.status != 206 or response.headers.get('Content-Range') !=
                f'bytes {start}-{start + size - 1}/{row["size"]}'):
            raise ValueError('Server did not honor the exact metadata range')
        data = response.read(size + 1)
    if len(data) != size:
        raise ValueError('Truncated metadata range')
    cache.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.part')
    temporary.write_bytes(data)
    temporary.replace(path)
    time.sleep(2)
    return data

def extract(output, burst_ends=False):
    cache = output / 'timing_ranges'
    rows = json.loads((SOURCE / 'original_tiff_manifest.json').read_text())['files']
    pilot = json.loads((SOURCE / 'pilot_roi_manifest.json').read_text())['files']
    volumes = sorted(int(Path(x['path']).name.split('_')[0]) for x in pilot
                     if x['path'].endswith('_predictions.h5'))
    if burst_ends:
        volumes = [v for v in volumes if volume_layout(v)['within_burst'] in (0, 5)]
    needed = {volume_layout(v)[endpoint] for v in volumes for endpoint in ('first_plane', 'last_plane')}
    lookup, seen, plane_count = {}, set(), 0
    for row in rows:
        entries = tiff_index(read_range(row, 0, 131072, cache), row['size'])
        for entry in entries:
            frame = entry['frame']
            if frame in seen:
                raise ValueError('Duplicate original frame across TIFF files')
            seen.add(frame)
            if frame in needed:
                lookup[frame] = (row, entry['ifd'])
        plane_count += len(entries)
    if set(lookup) != needed:
        raise ValueError('Original frame mapping is incomplete')
    result = []
    for volume in volumes:
        layout = volume_layout(volume)
        if layout['roi'] != 9:
            raise ValueError('Unexpected pilot ROI')
        for endpoint, key in [('start', 'first_plane'), ('end', 'last_plane')]:
            frame = layout[key]
            row, ifd = lookup[frame]
            offset, count = plane_metadata_location(read_range(row, ifd, 1024, cache), row['size'])
            raw = read_range(row, offset, count, cache)
            result.append(dict(plane_timing(raw, frame), volume_filename=f'{volume:05d}',
                endpoint=endpoint, original_file_id=row['id'], original_file=row['fileName'],
                metadata_offset=offset, metadata_size=count,
                metadata_sha256=hashlib.sha256(raw).hexdigest()))
        print(f'Original timing verified for volume {volume:05d}', flush=True)
    report = {'status': 'complete_for_requested_K_camera_windows', 'planes_indexed': plane_count,
              'burst_ends_only': burst_ends, 'calibration_ready': False, 'rows': result}
    output.mkdir(parents=True, exist_ok=True)
    path = output / ('burst_endpoint_timing.json' if burst_ends else 'volume_timing.json')
    path.write_text(json.dumps(report, indent=2) + '\n')
    return report

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--burst-ends', action='store_true')
    args = parser.parse_args()
    extract(args.output, args.burst_ends)
