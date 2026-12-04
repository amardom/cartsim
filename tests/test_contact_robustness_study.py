import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from contact_robustness_study import interaction_samples,validate_release_cohort
class ContactRuleAnalysisTests(unittest.TestCase):
    def test_zero_release_cases_are_valid_with_active_ensemble(self):
        validate_release_cohort([0,0,2,3])
    def test_all_zero_ensemble_or_invalid_counts_are_rejected(self):
        for counts in ([0,0],[-1,2],[.5,2],[]):
            with self.assertRaises(ValueError):validate_release_cohort(counts)
    def test_clearance_blunts_gain_gives_positive_interaction(self):
        self.assertEqual(interaction_samples({1:20,2:20},{2:9,1:10},{1:20,2:20},{2:17,1:18}),[8,8])
    def test_equal_gains_give_zero_interaction(self):
        self.assertEqual(interaction_samples({1:20,2:20},{1:10,2:10},{1:15,2:15},{1:5,2:5}),[0,0])
    def test_unmatched_cross_regime_seeds_rejected(self):
        with self.assertRaises(ValueError):interaction_samples({1:20,2:20},{1:10,2:10},{3:15,4:15},{3:5,4:5})
if __name__=="__main__":unittest.main()
