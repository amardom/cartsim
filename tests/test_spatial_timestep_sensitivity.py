"""Numerical-metric checks and a small real sensitivity pipeline."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from spatial_timestep_sensitivity import CONDITIONS, DTS, summarize, time_mean_burden
from study_support import digest

class SensitivityMetricTests(unittest.TestCase):
    def test_integral_uses_right_continuous_states_not_trapezoids(self):
        self.assertEqual(time_mean_burden([0, 1, 3], [200, 100, 0]), 400 / 3)
        self.assertEqual(time_mean_burden([0, 2], [200, 0]), 200)
        self.assertEqual(time_mean_burden([0, 1, 2], [0, 0, 0]), 0)

    def test_invalid_paths_rejected(self):
        for times, counts in (([0], [1]), ([0, 0], [1, 1]), ([1, 2], [1, 1]),
                              ([0, 2], [1]), ([0, float("inf")], [1, 1]),
                              ([0, 1], [1, -1]), ([0, 1], [1, float("nan")])):
            with self.subTest(times=times, counts=counts):
                self.assertRaises(ValueError, time_mean_burden, times, counts)

    def rows(self):
        rows = []
        for condition in CONDITIONS:
            for seed in (1, 2):
                for dt, offset in ((.1, 4), (.05, 2), (.025, 1)):
                    value = seed + offset
                    outcome = ("no_initial_response" if seed == 1 else
                               "residual_without_observed_regrowth" if dt == .1 else
                               "regrowth_after_response")
                    rows.append({"condition": condition, "seed": seed, "dt": dt,
                                 "metrics": {"final_alive": value, "time_mean_alive": 2 * value,
                                             "nadir": value - 1},
                                 "classification": {"outcome": outcome}})
        return rows

    def test_exact_contrasts_and_all_run_classification_counts(self):
        result = summarize(self.rows(), [1, 2])
        contrast = next(r for r in result["contrasts"]
                        if r["metric"] == "final_alive" and r["coarse_dt"] == .1 and r["fine_dt"] == .05)
        self.assertEqual(contrast["mean_difference"], 2)
        self.assertEqual(contrast["pointwise_mc_ci95"], [2, 2])
        coarse = next(r for r in result["groups"] if r["dt"] == .1)
        self.assertEqual(coarse["outcome_counts"]["no_initial_response"], 1)
        self.assertEqual(coarse["outcome_counts"]["residual_without_observed_regrowth"], 1)
        changed = result["classifications"][0]
        self.assertEqual(changed["agreement_runs"], 1)
        self.assertEqual(changed["changed"][0]["seed"], 2)

    def test_missing_duplicate_or_nonfinite_cases_rejected(self):
        rows = self.rows()
        for bad in (rows[:-1], rows + [rows[0]]):
            self.assertRaises(ValueError, summarize, bad, [1, 2])
        rows[0]["metrics"]["final_alive"] = float("nan")
        self.assertRaises(ValueError, summarize, rows, [1, 2])
        self.assertRaises(ValueError, summarize, self.rows(), [1, 1])

class SensitivityPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.original = Path(cls.temp.name) / "campaign"
        subprocess.run(cls.command(cls.original), check=True, capture_output=True, text=True, timeout=120)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @classmethod
    def command(cls, out, executable=None):
        return [sys.executable, str(ROOT / "python/spatial_timestep_sensitivity.py"), str(out),
                "--executable", str(executable or ROOT / "build/spatial_regrowth_demo"),
                "--verification", "--workers", "2"]

    def clone(self, directory):
        out = Path(directory) / "copy"
        shutil.copytree(self.original, out)
        return out

    def test_complete_factorial_and_exact_initial_geometry(self):
        manifest = json.loads((self.original / "manifest.json").read_text())
        self.assertEqual(manifest["status"], "complete")
        self.assertEqual(manifest["verified_cases"], 12)
        self.assertTrue(manifest["initial_geometry_identical"])
        self.assertIsNone(manifest["threshold"])
        self.assertEqual(manifest["identity"]["dts"], list(DTS))
        self.assertIn("TECHNICAL VERIFICATION", (self.original / "report.md").read_text())
        self.assertFalse(list(self.original.rglob("*.vtp")))

    def test_resume_reaudits_without_rewriting_checkpoints(self):
        with tempfile.TemporaryDirectory() as directory:
            out = self.clone(directory)
            before = {str(p.relative_to(out)): digest(p) for p in out.rglob("complete.json")}
            subprocess.run(self.command(out) + ["--resume"], check=True, capture_output=True, timeout=120)
            self.assertEqual(before, {str(p.relative_to(out)): digest(p) for p in out.rglob("complete.json")})

    def test_changed_evidence_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            out = self.clone(directory)
            counts = next(out.rglob("counts.csv"))
            counts.write_bytes(counts.read_bytes() + b"\n")
            result = subprocess.run(self.command(out) + ["--resume"], capture_output=True, timeout=120)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(json.loads((out / "manifest.json").read_text())["status"], "failed")

    def test_checkpoint_path_escape_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            out = self.clone(directory)
            checkpoint = next(out.rglob("complete.json"))
            value = json.loads(checkpoint.read_text())
            value["attempt"] = "../attempt_000001"
            checkpoint.write_text(json.dumps(value))
            result = subprocess.run(self.command(out) + ["--resume"], capture_output=True, timeout=120)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(json.loads((out / "manifest.json").read_text())["status"], "failed")

    def test_changed_engine_does_not_relabel_original_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            out = self.clone(directory)
            engine = Path(directory) / "different_engine"
            engine.write_text("never execute")
            before = digest(out / "manifest.json")
            result = subprocess.run(self.command(out, engine) + ["--resume"], capture_output=True, timeout=120)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(before, digest(out / "manifest.json"))

    def test_engine_failure_is_not_reported_as_complete(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = Path(directory) / "failed_engine"
            engine.write_text("#!/bin/sh\nexit 9\n")
            engine.chmod(0o755)
            out = Path(directory) / "failed"
            result = subprocess.run(self.command(out, engine), capture_output=True, timeout=120)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(json.loads((out / "manifest.json").read_text())["status"], "failed")
            self.assertFalse((out / "report.md").exists())

if __name__ == "__main__":
    unittest.main()
