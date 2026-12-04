import math,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from archive.gastric.gsu_treated_profiles import simulate,signal,profile_grid,observations_by_donor
from archive.gastric.gsu_growth_comparison import effective_time

class TreatedProfileTests(unittest.TestCase):
    def test_constant_rates_match_closed_form_and_coincident_exponents(self):
        for g,k,d in [(.02,.1,.2),(0,.25,.25)]:
            times=[0,2,6];live,dead=simulate(times,g,0,[k],[d])
            a=g-k
            for i,t in enumerate(times):
                self.assertAlmostEqual(live[i,0],math.exp(a*t),places=12)
                expected=k*t*math.exp(-d*t) if a+d==0 else k*(math.exp(a*t)-math.exp(-d*t))/(a+d)
                self.assertAlmostEqual(dead[i,0,0],expected,places=12)
    def test_adapting_live_growth_is_exact_and_retained_reporter_conserves_death(self):
        times=[0,2,10]
        live,dead=simulate(times,.03,6,[.1],[0])
        self.assertAlmostEqual(live[-1,0],math.exp(.03*effective_time(10,6)-1),places=12)
        l,d=simulate(times,0,0,[.2],[0])
        np.testing.assert_allclose(signal(l,d,1),1,atol=1e-12)
    def test_zero_dead_brightness_cannot_identify_decay(self):
        live,dead=simulate([0,2,10],.02,6,[.05],[0,.1,1])
        f=signal(live,dead,0)
        np.testing.assert_array_equal(f[:,:,0],f[:,:,1])
        np.testing.assert_array_equal(f[:,:,1],f[:,:,2])
    def test_known_k_recovered_and_future_data_cannot_change_fit(self):
        times=list(range(0,99,2));observed=np.exp((.02-.06)*np.array(times))
        grid,best,_,_=profile_grid(times,observed,.02,0,kills=[.02,.06,.1],decays=[0],brightnesses=[0])
        self.assertEqual(best['kill_per_h'],.06)
        changed=observed.copy();changed[np.array(times)>48]*=10
        _,other,_,_=profile_grid(times,changed,.02,0,kills=[.02,.06,.1],decays=[0],brightnesses=[0])
        self.assertEqual(best['kill_per_h'],other['kill_per_h'])
        self.assertEqual(best['training_log_sse'],other['training_log_sse'])
    def test_refinement_reduces_adaptation_integration_error(self):
        args=([0,6,12],.04,5,[.08],[.1])
        coarse=simulate(*args,step=.5)[1];fine=simulate(*args,step=.25)[1];reference=simulate(*args,step=.03125)[1]
        self.assertLess(np.max(abs(fine-reference)),np.max(abs(coarse-reference)))
    def test_invalid_inputs_and_missing_cohort_fail(self):
        with self.assertRaises(ValueError):simulate([0,0],.02,0,[.1],[.1])
        with self.assertRaises(ValueError):simulate([0,2],.02,0,[-1],[.1])
        with self.assertRaises(ValueError):observations_by_donor([])

if __name__=='__main__':unittest.main()
