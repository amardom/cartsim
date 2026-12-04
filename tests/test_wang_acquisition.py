import hashlib
import io
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from acquire_wang_pilot import acquire, local_path
from extract_wang_pilot_timing import read_range

class WangAcquisitionTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = b'original public data'
        self.row = {'path': 'channel/00055.tif', 'id': 'a' * 32,
                    'bytes': len(self.data), 'md5': hashlib.md5(self.data).hexdigest()}
        self.manifest = {'files': [self.row]}

    def test_valid_cache_needs_no_network(self):
        path = local_path(self.root, self.row['path'])
        path.parent.mkdir()
        path.write_bytes(self.data)
        with patch('acquire_wang_pilot.urllib.request.urlopen') as network:
            report = acquire(self.manifest, self.root)
        network.assert_not_called()
        self.assertEqual(report['status'], 'complete')
        self.assertFalse(report['calibration_ready'])

    def test_corrupt_or_truncated_cache_is_not_verified(self):
        path = local_path(self.root, self.row['path'])
        path.parent.mkdir()
        for data in [self.data[:-1], b'x' * len(self.data)]:
            path.write_bytes(data)
            report = acquire(self.manifest, self.root, audit_only=True)
            self.assertEqual(report['verified_files'], 0)

    def test_manifest_cannot_escape_cache(self):
        for name in ['/tmp/escape', '../escape', 'a/../../escape', 'a\\escape', '.']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                local_path(self.root, name)

    def test_ambiguous_or_excessive_manifest_rejected_before_network(self):
        for files in [[self.row, self.row], [{**self.row, 'bytes': 100_000_001}],
                      [{**self.row, 'md5': 'z' * 32}]]:
            with self.assertRaises(ValueError):
                acquire({'files': files}, self.root, audit_only=True)

    def test_rate_limit_stops_without_publishing_file(self):
        error = urllib.error.HTTPError('https://china.scidb.cn', 429, '', {'Retry-After': '120'}, None)
        with patch('acquire_wang_pilot.urllib.request.urlopen', side_effect=error) as network:
            report = acquire(self.manifest, self.root)
        self.assertEqual(network.call_count, 1)
        self.assertEqual(report['status'], 'rate_limited')
        self.assertEqual(report['retry_after'], '120')
        self.assertFalse(local_path(self.root, self.row['path']).exists())

    def test_transfer_checksum_must_match_before_atomic_publish(self):
        for data, success in [(b'x' * len(self.data), False), (self.data + b'x', False), (self.data, True)]:
            response = io.BytesIO(data)
            response.status = 200
            with patch('acquire_wang_pilot.urllib.request.urlopen', return_value=response), patch('acquire_wang_pilot.time.sleep'):
                if success:
                    report = acquire(self.manifest, self.root)
                    self.assertEqual(report['verified_files'], 1)
                else:
                    with self.assertRaises(ValueError):
                        acquire(self.manifest, self.root)
                    self.assertFalse(local_path(self.root, self.row['path']).exists())

    def test_range_access_refuses_full_file_without_reading_body(self):
        response = io.BytesIO(b'potentially huge image body')
        response.status = 200
        response.headers = {}
        with patch('extract_wang_pilot_timing.urllib.request.urlopen', return_value=response), patch.object(response, 'read') as body:
            with self.assertRaises(ValueError):
                read_range({'id': 'a' * 32, 'size': 1000}, 10, 4, self.root)
            body.assert_not_called()

    def test_range_must_match_requested_offset_and_total(self):
        for content_range in ['bytes 0-3/1000', 'bytes 10-13/999', None]:
            response = io.BytesIO(b'data')
            response.status = 206
            response.headers = {'Content-Range': content_range}
            with patch('extract_wang_pilot_timing.urllib.request.urlopen', return_value=response), self.assertRaises(ValueError):
                read_range({'id': 'a' * 32, 'size': 1000}, 10, 4, self.root)

    def test_verified_range_cache_prevents_second_request(self):
        response = io.BytesIO(b'data')
        response.status = 206
        response.headers = {'Content-Range': 'bytes 10-13/1000'}
        with patch('extract_wang_pilot_timing.urllib.request.urlopen', return_value=response) as network, patch('extract_wang_pilot_timing.time.sleep'):
            row = {'id': 'a' * 32, 'size': 1000}
            self.assertEqual(read_range(row, 10, 4, self.root), b'data')
            self.assertEqual(read_range(row, 10, 4, self.root), b'data')
            self.assertEqual(network.call_count, 1)

    def test_truncated_range_is_not_cached(self):
        response = io.BytesIO(b'dat')
        response.status = 206
        response.headers = {'Content-Range': 'bytes 10-13/1000'}
        with patch('extract_wang_pilot_timing.urllib.request.urlopen', return_value=response), self.assertRaises(ValueError):
            read_range({'id': 'a' * 32, 'size': 1000}, 10, 4, self.root)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_invalid_range_fails_before_network(self):
        with patch('extract_wang_pilot_timing.urllib.request.urlopen') as network:
            for offset, size in [(-1, 4), (998, 4), (0, 0), (0, 131073)]:
                with self.assertRaises(ValueError):
                    read_range({'id': 'a' * 32, 'size': 1000}, offset, size, self.root)
            network.assert_not_called()

if __name__ == '__main__':
    unittest.main()
