import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from convergence import bootstrap_mean_ci
class BootstrapTests(unittest.TestCase):
    def test_constant_paired_differences(self):
        self.assertEqual(bootstrap_mean_ci([2.0]*8),(2.0,2.0))
    def test_reproducible_and_brackets_mean_for_symmetric_data(self):
        values=[-3,-2,-1,0,1,2,3]
        self.assertEqual(bootstrap_mean_ci(values),bootstrap_mean_ci(values))
        lo,hi=bootstrap_mean_ci(values)
        self.assertLess(lo,0);self.assertGreater(hi,0)
    def test_rejects_insufficient_or_invalid_samples(self):
        for values in ([1.0],[1.0,float("nan")]):
            with self.assertRaises(ValueError):bootstrap_mean_ci(values)
if __name__=="__main__":unittest.main()
