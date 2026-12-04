"""Adversarial original-file timing checks; never substitute a nominal frame interval."""
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from wang_image_metadata import tiff_index, plane_metadata_location, plane_timing, volume_layout

class WangMetadataTests(unittest.TestCase):
    def header(self, records):
        data = bytearray(64 + 8 + len(records) * 20)
        data[:4] = b"II*\0"
        struct.pack_into("<I", data, 12, 64)
        struct.pack_into("<II", data, 64, 3453623, len(records))
        for i, row in enumerate(records):
            struct.pack_into("<IIIII", data, 72 + 20 * i, *row)
        return bytes(data)

    def test_reserved_slots_do_not_duplicate_real_frame_zero(self):
        result = tiff_index(self.header([(0, 0, 0, 0, 1000), (0, 0, 1, 0, 2000),
                                         (0, 0, 0, 0, 0)]), 10000)
        self.assertEqual(result, [{"frame": 0, "ifd": 1000}, {"frame": 1, "ifd": 2000}])

    def test_nontrailing_empty_slot_and_unrecorded_frame_rejected(self):
        for records in ([(0, 0, 0, 0, 0), (0, 0, 1, 0, 2000)], [(0, 0, 7, 0, 0)]):
            self.assertRaises(ValueError, tiff_index, self.header(records), 10000)

    def test_duplicate_frame_and_out_of_bounds_offsets_rejected(self):
        for records in ([(0, 0, 1, 0, 1000), (0, 0, 1, 0, 2000)], [(0, 0, 0, 0, 10001)]):
            self.assertRaises(ValueError, tiff_index, self.header(records), 10000)

    def test_truncated_and_wrong_format_index_rejected(self):
        valid = self.header([(0, 0, 0, 0, 1000)])
        for bad in (valid[:-1], b"MM" + valid[2:], b"", valid[:20]):
            self.assertRaises(ValueError, tiff_index, bad, 10000)

    def directory(self, tags):
        return struct.pack("<H", len(tags)) + b"".join(struct.pack("<HHII", *t) for t in tags)

    def test_metadata_location_requires_one_bounded_ascii_tag(self):
        tag = (51123, 2, 100, 3000)
        self.assertEqual(plane_metadata_location(self.directory([tag]), 10000), (3000, 100))
        for tags in ([tag, tag], [(270, 2, 100, 3000)], [(51123, 2, 100, 9990)], [(51123, 4, 100, 3000)]):
            self.assertRaises(ValueError, plane_metadata_location, self.directory(tags), 10000)

    def test_actual_timestamps_are_preserved_without_cadence_rounding(self):
        value = {"FrameIndex": 6480, "ElapsedTime-ms": 132099.125, "Exposure-ms": 19., "ReceivedTime": "original"}
        row = plane_timing(json.dumps(value).encode() + b"\0", 6480)
        self.assertEqual(row["elapsed_ms"], 132099.125)
        self.assertEqual(row["received_time"], "original")
        self.assertRaises(ValueError, plane_timing, json.dumps(value).encode(), 6481)

    def test_nonfinite_missing_or_boolean_timestamps_rejected(self):
        for bad in (float("nan"), float("inf"), -1, True):
            value = {"FrameIndex": 0, "ElapsedTime-ms": bad, "Exposure-ms": 19}
            self.assertRaises(ValueError, plane_timing, json.dumps(value).encode(), 0)
        self.assertRaises(KeyError, plane_timing, b'{"FrameIndex":0}', 0)

    def test_reconstruction_index_is_not_elapsed_minutes(self):
        row = volume_layout(5099)
        self.assertEqual(row, {"first_plane": 611760, "last_plane": 611879,
                               "roi": 9, "burst": 21, "within_burst": 4})
        self.assertEqual(volume_layout(55)["first_plane"], 6480)
        self.assertEqual(volume_layout(60)["within_burst"], 5)
        self.assertRaises(ValueError, volume_layout, 0)
