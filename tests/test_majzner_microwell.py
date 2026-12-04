"""Publication digitization integrity, ratio identification and real native assay export."""
import csv
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import io

from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import majzner_microwell_reproduction as study

class MajznerTests(unittest.TestCase):
    def test_digitized_means_follow_coordinates_with_reading_uncertainty(self):
        observed = study.observations()
        self.assertEqual(len(observed), 6)
        self.assertAlmostEqual(observed["S10b", "CD28z"]["mean"], 77.5 / 122.5)
        self.assertAlmostEqual(observed["S10c", "41BBz"]["mean"], 22.5 / 320)
        self.assertAlmostEqual(observed["S10c", "41BBz"]["reading_bound"], 2 / 320)

    def test_shared_model_cannot_change_conditional_effector_death_by_changing_killing(self):
        observed = study.observations()
        for model in study.MODELS:
            for arm in study.ARMS:
                k, d, loss = study.rates_for(observed, model, arm)
                self.assertAlmostEqual(k / (k + d + loss), observed["S10b", arm]["mean"])
                calibration = "CD28z" if model == study.MODELS[0] else arm
                self.assertAlmostEqual(loss / (d + loss), observed["S10c", calibration]["mean"])
                self.assertAlmostEqual(100 * loss / (100 * d + 100 * loss), loss / (d + loss))

    def test_changed_mean_and_duplicate_published_rows_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            source = study.DATA / "published_means.csv"
            with source.open() as stream:
                rows = list(csv.DictReader(stream))
            def write(values):
                with (data / "published_means.csv").open("w", newline="") as stream:
                    w = csv.DictWriter(stream, fieldnames=rows[0]); w.writeheader(); w.writerows(values)
            write(rows + [rows[0]])
            self.assertRaises(ValueError, study.observations, data)
            rows[0]["mean_fraction"] = "0.99"
            write(rows)
            self.assertRaises(ValueError, study.observations, data)

    def fixture(self, folder):
        data = folder / "data"; data.mkdir()
        (data / "published_means.csv").write_bytes((study.DATA / "published_means.csv").read_bytes())
        image = Image.new("RGB", (419, 140), "white")
        columns = {"S10b": ((44, 87), (101, 144), (157, 201)), "S10c": ((244, 287), (301, 344), (357, 400))}
        colours = ((255, 127, 127), (127, 127, 255), (255, 127, 255))
        with (data / "published_means.csv").open() as stream:
            for row in csv.DictReader(stream):
                i = study.ARMS.index(row["construct"])
                left, right = columns[row["panel"]][i]
                for x in range(left, right):
                    for y in range(int(row["first_fill_y_px"]), 120):
                        image.putpixel((x, y), colours[i])
        stream = io.BytesIO(); image.save(stream, format="BMP"); bmp = stream.getvalue()
        info, bits = bmp[14:54], bmp[54:]
        emf = bytearray(108); struct.pack_into("<II", emf, 0, 114, 108 + len(info) + len(bits))
        struct.pack_into("<IIII", emf, 84, 108, len(info), 108 + len(info), len(bits))
        emf = bytes(emf) + info + bits
        supplement = folder / "source.docx"
        with zipfile.ZipFile(supplement, "w") as archive:
            archive.writestr("word/media/image10.emf", emf)
        provenance = {"supplement_sha256": hashlib.sha256(supplement.read_bytes()).hexdigest(),
                      "emf_member": "word/media/image10.emf", "emf_sha256": hashlib.sha256(emf).hexdigest(),
                      "bitmap_record_offset": 0, "bitmap_sha256": hashlib.sha256(bmp).hexdigest(), "bitmap_size": [419, 140]}
        (data / "provenance.json").write_text(json.dumps(provenance))
        return data, supplement

    def test_source_extraction_checks_hashes_native_resolution_and_bar_edges(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, source = self.fixture(Path(tmp))
            with patch.object(study, "DATA", data):
                self.assertEqual(study.source_bitmap(source).size, (419, 140))
                path = data / "published_means.csv"
                text = path.read_text().replace("CD28z,44,", "CD28z,45,")
                path.write_text(text)
                self.assertRaises(ValueError, study.source_bitmap, source)

    def test_tampered_supplement_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, source = self.fixture(Path(tmp))
            source.write_bytes(source.read_bytes() + b"changed")
            with patch.object(study, "DATA", data):
                self.assertRaises(ValueError, study.source_bitmap, source)

    def command(self, path, wells="256", schema="v1"):
        return [str(ROOT / "build/microwell_demo"), str(path), "4000000", wells, ".6", ".3", ".1", "50", schema]

    def test_real_export_audit_rejects_changed_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wells.csv"
            subprocess.run(self.command(path), check=True, capture_output=True)
            result = study.audit_case(path, (.6, .3, .1), 256, 4000000, 50)
            self.assertEqual(sum(result["counts"].values()), 256)
            path.write_text(path.read_text().replace("0,4000000,", "1,4000000,"))
            self.assertRaises(ValueError, study.audit_case, path, (.6, .3, .1), 256, 4000000, 50)

    def test_native_cli_refuses_overwrite_and_invalid_design(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wells.csv"
            path.write_text("retain evidence")
            self.assertNotEqual(subprocess.run(self.command(path), capture_output=True).returncode, 0)
            self.assertEqual(path.read_text(), "retain evidence")
            for wells, schema in (("0", "v1"), ("12garbage", "v1"), ("2", "v2")):
                other = Path(tmp) / "invalid.csv"
                self.assertNotEqual(subprocess.run(self.command(other, wells, schema), capture_output=True).returncode, 0)
                self.assertFalse(other.exists())
