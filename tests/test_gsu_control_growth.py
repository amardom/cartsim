import math
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from archive.gastric.gsu_control_growth import fit_growth,analyze_controls

class GrowthTests(unittest.TestCase):
    def test_recovers_known_growth_and_hour_to_minute_conversion(self):
        times=list(range(0,99,2));signals=[100*math.exp(.03*t) for t in times]
        result=fit_growth(times,signals,24)
        self.assertAlmostEqual(result['effective_signal_growth_per_h'],.03)
        self.assertAlmostEqual(result['effective_signal_growth_per_min'],.0005)
        self.assertLess(result['heldout_log_rmse'],1e-14)
        self.assertAlmostEqual(result['endpoint_prediction_to_observation'],1)
    def test_holdout_does_not_leak_into_training_and_detects_curvature(self):
        times=list(range(0,99,2))
        signals=[100*math.exp(.03*min(t,24)) for t in times]
        result=fit_growth(times,signals,24)
        self.assertAlmostEqual(result['effective_signal_growth_per_h'],.03)
        self.assertGreater(result['endpoint_prediction_to_observation'],5)
    def test_rejects_invalid_clocks_missing_signal_and_invalid_window(self):
        for times,signals,window in [([0,0],[100,100],24),([0,2],[100,0],24),
                ([0,2],[100,float('nan')],24),([0,2],[100,110],0),([0,2],[100,110],1)]:
            with self.assertRaises(ValueError):fit_growth(times,signals,window)
    def test_missing_replicates_cannot_be_pooled_away(self):
        with self.assertRaises(ValueError):analyze_controls([])

if __name__=='__main__':unittest.main()
