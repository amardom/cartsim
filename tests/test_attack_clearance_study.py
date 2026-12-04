import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from attack_clearance_study import benefit
from clearance_study import paired_difference
class FactorialTests(unittest.TestCase):
    def test_lower_survival_is_positive_benefit(self):
        self.assertEqual(benefit({1:10,2:20},{2:15,1:8},"alive"),[2,5])
    def test_deeper_penetration_is_positive_benefit(self):
        self.assertEqual(benefit({1:1,2:2},{2:5,1:4},"max_center_depth_um"),[3,3])
    def test_interaction_is_difference_of_benefits(self):
        immediate=dict(zip([1,2],benefit({1:20,2:20},{1:10,2:9},"alive")))
        delayed=dict(zip([1,2],benefit({1:20,2:20},{1:18,2:17},"alive")))
        self.assertEqual(paired_difference(immediate,delayed),[8,8])
    def test_equal_benefits_give_zero_interaction(self):
        self.assertEqual(paired_difference({1:5,2:6},{2:6,1:5}),[0,0])
    def test_dead_volume_not_an_efficacy_outcome(self):
        with self.assertRaises(ValueError):benefit({1:1,2:2},{1:2,2:3},"dead_volume_um3")
if __name__=="__main__":unittest.main()
