import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from cd19_collaboration_demo import pool_rates,summarize

class DemoStatisticsTests(unittest.TestCase):
    def test_pools_exposure_rather_than_averaging_run_rates(self):
        rows=[dict(encounters=2,encounter_exposure=1,deaths=1,contact_min=2),dict(encounters=8,encounter_exposure=8,deaths=3,contact_min=18)]
        rates=pool_rates(rows)
        self.assertAlmostEqual(rates['beta_um3_per_min'],10/9)
        self.assertEqual(rates['effective_elimination_per_contact_min'],.2)
    def test_zero_exposure_is_unavailable_not_zero_rate(self):
        rates=pool_rates([dict(encounters=0,encounter_exposure=0,deaths=0,contact_min=0)])
        self.assertTrue(all(v is None for v in rates.values()))
    def test_event_without_exposure_rejected(self):
        with self.assertRaises(ValueError):pool_rates([dict(encounters=1,encounter_exposure=0,deaths=0,contact_min=0)])
    def test_incomplete_or_duplicate_cohort_rejected(self):
        with self.assertRaises(ValueError):summarize([], [1])
        with self.assertRaises(ValueError):summarize([{'scenario':'reference','seed':1}]*4,[1])

if __name__=='__main__':unittest.main()
