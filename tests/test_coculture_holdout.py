import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from coculture_holdout import pool_fit,prediction_summary,score

class HoldoutTests(unittest.TestCase):
    def test_pooling_uses_counts_over_total_exposure_not_mean_of_rates(self):
        def well(n,t):return dict(counts=dict(encounter=n,killing=n,separation=n),encounter_exposure=t,contact_exposure_min=t,recognition_weighted_exposure_min=t)
        values=pool_fit([well(2,1),well(4,4)])
        self.assertTrue(all(v==1.2 for v in values.values()))
        with self.assertRaises(ValueError):pool_fit([well(0,0)])

    def test_prediction_does_not_accept_heldout_values(self):
        pred=prediction_summary(list(range(100)))
        self.assertEqual(pred,dict(mean=49.5,low=2,high=97,trajectories=100))
        evaluation=score(pred,[0,100],30)
        self.assertEqual(evaluation['mae_cells'],50)
        self.assertEqual(evaluation['inside_predictive_interval'],0)
        self.assertFalse(evaluation['engineering_target_met'])
        self.assertEqual(pred['mean'],49.5)

    def test_zero_counts_with_exposure_are_valid_boundary_estimates(self):
        values=pool_fit([dict(counts=dict(encounter=0,killing=0,separation=0),encounter_exposure=1,contact_exposure_min=1,recognition_weighted_exposure_min=1)])
        self.assertTrue(all(v==0 for v in values.values()))

if __name__=='__main__':unittest.main()
