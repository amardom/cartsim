import math,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from archive.gastric.gsu_switch_comparison import switched_signal,fit_switch
from archive.gastric.gsu_treated_profiles import simulate,signal
from archive.gastric.gsu_growth_comparison import effective_time

class SwitchingTests(unittest.TestCase):
    def test_equal_rates_reproduce_constant_hazard_in_both_control_laws(self):
        times=list(range(0,99,2));kills=[.02,.06]
        for tau in (0,6):
            f=switched_signal(times,.03,tau,kills,[0,.1],24,.5)
            reference=signal(*simulate(times,.03,tau,kills,[0,.1],.125),.5)
            for i in range(2):np.testing.assert_allclose(f[:,i,i,:],reference[:,i,:],rtol=1e-12,atol=1e-12)
    def test_zero_dead_brightness_matches_integrated_piecewise_survival(self):
        times=[0,8,16,24,48,98]
        result=switched_signal(times,.03,6,[.02,.08],[.1],16,0)
        expected=[math.exp(.03*effective_time(t,6)-.02*min(t,16)-.08*max(t-16,0)) for t in times]
        np.testing.assert_allclose(result[:,0,1,0],expected,rtol=1e-12)
    def test_retained_unit_reporter_conserves_mass_across_switch(self):
        f=switched_signal([0,8,16,48,98],0,0,[0,.1],[0],16,1)
        np.testing.assert_allclose(f,1,atol=1e-12)
    def test_known_switch_recovered_without_future_data_leakage(self):
        times=list(range(0,99,2))
        observed=np.array([math.exp(.02*t-.02*min(t,16)-.08*max(t-16,0)) for t in times])
        args=dict(kills=[.02,.08],decays=[0],brightnesses=[0],switches=[8,16,24])
        best,_,_,_=fit_switch(times,observed,.02,0,**args)
        self.assertEqual((best['k_before_per_h'],best['k_after_per_h'],best['switch_h']),(.02,.08,16))
        modified=observed.copy();modified[np.array(times)>48]*=3
        other,_,_,_=fit_switch(times,modified,.02,0,**args)
        for key in ('k_before_per_h','k_after_per_h','switch_h','training_log_sse'):self.assertEqual(best[key],other[key])
    def test_offset_growth_preserves_absolute_assay_time(self):
        live,_=simulate([0,2,8],.03,6,[.02],[.1],start_h=16)
        expected=math.exp(.03*(effective_time(24,6)-effective_time(16,6))-.02*8)
        self.assertAlmostEqual(live[-1,0],expected,places=12)
    def test_switch_outside_training_or_off_clock_is_rejected(self):
        for switch in (0,3,48,60,float('nan')):
            with self.assertRaises(ValueError):switched_signal([0,8,16,48,98],.02,0,[.02],[.1],switch,1)

if __name__=='__main__':unittest.main()
