import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from clearance_study import paired_difference, contrast
class ClearanceAnalysisTests(unittest.TestCase):
    def test_pairs_by_seed_not_insertion_order(self):
        self.assertEqual(paired_difference({2:8,1:4},{1:1,2:3}),[3,5])
    def test_missing_seed_is_rejected(self):
        with self.assertRaises(ValueError):paired_difference({1:2,2:3},{1:2,3:3})
    def test_identical_regimes_have_zero_effect(self):
        values=paired_difference({1:4,2:8},{2:8,1:4})
        row=contrast("control","alive",values,.05)
        self.assertEqual((row["paired_mean"],row["ci95_low"],row["ci95_high"]),(0,0,0))
    def test_difference_of_effects_detects_discretization(self):
        coarse=dict(zip([1,2],paired_difference({1:9,2:10},{1:3,2:4})))
        fine=dict(zip([1,2],paired_difference({1:7,2:8},{1:3,2:4})))
        self.assertEqual(paired_difference(coarse,fine),[2,2])
if __name__=="__main__":unittest.main()
