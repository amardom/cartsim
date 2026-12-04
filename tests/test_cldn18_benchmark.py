import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from archive.gastric.cldn18_benchmark import contrasts, coordinate, extract

def fixture():
    cells = {"B13": "Figure 4C", "C15": "GSU MesoKO", "W15": "GSU CLDN18.2KO",
             "AQ15": "GSU WT", "B16": "hours", "V16": "hours"}
    for start in [3, 23, 43]:
        for offset, treatment in [(0, "hu8e5-CD28z"), (12, "UTD")]:
            column = start + offset
            cells[coordinate(column, 16)] = treatment
            for donor, shift in [("ND5", 0), ("ND4", 3)]:
                cells[coordinate(column + shift, 17)] = donor
                for replicate in range(3):
                    for row in range(18, 68):
                        cells[coordinate(column + shift + replicate, row)] = 100 if row == 18 else 200
    for row in range(18, 68):
        cells[f"B{row}"] = cells[f"V{row}"] = 2 * (row - 18)
    return cells

class BenchmarkTests(unittest.TestCase):
    def test_preserves_reporter_growth_and_donor_structure(self):
        records = extract(fixture())
        self.assertEqual(len(records), 1800)
        self.assertEqual({r["donor"] for r in records}, {"ND4", "ND5"})
        self.assertEqual(max(r["normalized_gfp"] for r in records), 200)
        self.assertEqual(max(r["time_h"] for r in records), 98)
        self.assertTrue(all(r["relative_gfp"] == 1 for r in contrasts(records)))

    def test_no_silent_missing_data(self):
        cells = fixture()
        del cells["AQ30"]
        with self.assertRaises(ValueError):
            extract(cells)

    def test_no_silent_time_reinterpretation(self):
        cells = fixture()
        cells["V19"] = 1
        with self.assertRaises(ValueError):
            extract(cells)

    def test_donor_mapping_guard(self):
        cells = fixture()
        cells["AT17"] = "ND6"
        with self.assertRaises(ValueError):
            extract(cells)

    def test_control_normalization_is_not_killed_fraction(self):
        cells = fixture()
        for col in range(43, 49):
            cells[coordinate(col, 19)] = 50
        ratios = contrasts(extract(cells))
        wt = [r for r in ratios if r["genotype"] == "WT" and r["time_h"] == 2]
        self.assertTrue(all(r["relative_gfp"] == .25 for r in wt))

if __name__ == "__main__":
    unittest.main()
