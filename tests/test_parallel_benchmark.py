"""Benchmark calculations and short real engine checks, not performance measurements."""
from pathlib import Path
import os
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from parallel_benchmark import run_batch, scientific_hashes, summarize, THREAD_ENV

class BenchmarkTests(unittest.TestCase):
    def test_known_speedup_efficiency_and_complete_repeats(self):
        rows = [{"repeat": i, "workers": w, "wall_seconds": 120 / w}
                for i in range(3) for w in (1, 2, 4)]
        result = summarize(rows, 24)
        self.assertEqual(result[2]["median_paired_speedup"], 4)
        self.assertEqual(result[2]["median_parallel_efficiency"], 1)
        self.assertEqual(result[0]["cases_per_second"], [.2] * 3)
        for bad in (rows[:-1], rows[:-1] + [rows[0]]):
            self.assertRaises(ValueError, summarize, bad, 24)
        rows[0]["wall_seconds"] = 0
        self.assertRaises(ValueError, summarize, rows, 24)

    def test_short_real_batches_match_and_detect_altered_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases = [("dose_200_retained", 7600), ("dose_200_loss", 7600)]
            env = dict(os.environ, **THREAD_ENV)
            _, reference = run_batch(ROOT / "build/spatial_regrowth_demo", root / "one",
                                     cases, 1, 1, env)
            _, parallel = run_batch(ROOT / "build/spatial_regrowth_demo", root / "two",
                                    cases, 2, 1, env)
            self.assertEqual(reference, parallel)
            folder = root / "two/dose_200_loss_7600"
            with (folder / "events.csv").open("a") as stream:
                stream.write("corrupt evidence")
            self.assertNotEqual(scientific_hashes(folder), reference[folder.name])

    def test_failed_engine_cannot_return_valid_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertRaises(ValueError, run_batch, Path("/bin/false"), Path(tmp) / "failed",
                              [("dose_200_loss", 7600)], 1, 1, dict(os.environ))
