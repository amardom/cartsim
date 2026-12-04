"""Check command/import compatibility after moving presentation modules."""
import importlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

class VisualizationLayoutTests(unittest.TestCase):
    def test_legacy_imports_alias_actual_implementation(self):
        for path in sorted((ROOT / "python/visualization").glob("*.py")):
            if path.stem == "__init__":
                continue
            with self.subTest(module=path.stem):
                old = importlib.import_module(path.stem)
                new = importlib.import_module("visualization." + path.stem)
                self.assertIs(old, new)
                self.assertEqual(Path(old.__file__).resolve(), path.resolve())
                if hasattr(old, "main"):
                    self.assertEqual(Path(old.main.__code__.co_filename).resolve(), path.resolve())

    def test_documented_commands_start_outside_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ("render_antigen_patch", "render_spatial_dose", "plot_study_companion"):
                with self.subTest(command=name):
                    result = subprocess.run(
                        [sys.executable, str(ROOT / "python" / (name + ".py")), "--help"],
                        cwd=directory, capture_output=True, text=True, timeout=60,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("usage:", result.stdout)
                    self.assertEqual(list(Path(directory).iterdir()), [])

    def test_package_imports_also_work_before_legacy_imports(self):
        code = """import importlib,sys
sys.path.insert(0,sys.argv[1])
for name in ('render_spatial_patch','render_spatial_regrowth','render_antigen_patch','render_spatial_dose','progressive_video'):
    canonical=importlib.import_module('visualization.'+name)
    assert canonical is importlib.import_module(name),name
"""
        subprocess.run([sys.executable, "-c", code, str(ROOT / "python")],
                       check=True, capture_output=True, text=True, timeout=60)

if __name__ == "__main__":
    unittest.main()
