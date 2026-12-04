import math
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from archive.gastric.gsu_growth_comparison import effective_time,fit_adaptation,compare

class GrowthComparisonTests(unittest.TestCase):
    def test_recovers_known_adaptation_from_training_only(self):
        times=list(range(0,99,2));signals=[100*math.exp(.04*effective_time(t,8.5)) for t in times]
        best,_=fit_adaptation(times,signals)
        self.assertEqual(best['tau_h'],8.5)
        self.assertAlmostEqual(best['growth_per_h'],.04)
        altered=[f if t<=48 else f*10 for t,f in zip(times,signals)]
        other,_=fit_adaptation(times,altered)
        self.assertEqual(best,other)
    def test_constant_is_nested_and_selected_for_exact_exponential(self):
        times=list(range(0,99,2));signals=[100*math.exp(.03*t) for t in times]
        best,_=fit_adaptation(times,signals)
        self.assertEqual(best['tau_h'],0)
        self.assertAlmostEqual(best['growth_per_h'],.03)
    def test_adaptation_integral_matches_independent_quadrature(self):
        tau=10.;duration=12.;n=10000;dt=duration/n
        integral=sum((1-math.exp(-(i+.5)*dt/tau))*dt for i in range(n))
        self.assertAlmostEqual(effective_time(duration,tau),integral,7)
        self.assertAlmostEqual(effective_time(1e-7,tau),1e-14/(2*tau),places=22)
    def test_training_sse_cannot_exceed_nested_constant(self):
        times=list(range(0,99,2));signals=[100*math.exp(.02*t+.05*math.sin(t/5)) for t in times]
        best,profile=fit_adaptation(times,signals)
        self.assertLessEqual(best['training_log_sse'],profile[0]['training_log_sse'])
    def test_invalid_grid_and_nonfinite_inputs_are_rejected(self):
        for grid in [(),(1,2),(0,1,1),(0,float('nan'))]:
            with self.assertRaises(ValueError):fit_adaptation([0,2],[100,110],tau_grid=grid)
        with self.assertRaises(ValueError):effective_time(1,-1)
        with self.assertRaises(ValueError):fit_adaptation([0,2],[100,0])
    def test_missing_cohort_cannot_be_averaged_away(self):
        with self.assertRaises(ValueError):compare([])

if __name__=='__main__':unittest.main()
