import math,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from archive.gastric.gsu_switch_sensitivity import local_rates,EXPANDED_SWITCHES,WIDE_KILLS
from archive.gastric.gsu_switch_comparison import fit_switch
from archive.gastric.gsu_treated_profiles import KILLS

class SensitivityTests(unittest.TestCase):
    def test_local_grid_preserves_centers_bounds_and_half_spacing(self):
        grid,edges=local_rates(0,.105)
        self.assertIn(0,grid);self.assertIn(.105,grid);self.assertIn(.10375,grid)
        self.assertGreaterEqual(min(grid),0);self.assertLessEqual(max(grid),.6)
        grid,_=local_rates(.6,.59)
        self.assertLessEqual(max(grid),.6);self.assertIn(.6,grid)
    def test_expanded_search_retains_original_candidates(self):
        self.assertTrue(set((8.,16.,24.,32.,40.)).issubset(EXPANDED_SWITCHES))
        self.assertTrue(set(round(k,8) for k in KILLS).issubset(WIDE_KILLS))
        self.assertEqual(max(WIDE_KILLS),.6)
    def test_early_synthetic_switch_is_recovered_by_expansion_without_data_leak(self):
        times=list(range(0,99,2))
        observed=np.array([math.exp(.02*t-.01*min(t,4)-.08*max(t-4,0)) for t in times])
        args=dict(kills=[.01,.08],decays=[0],brightnesses=[0])
        old,_,_,_=fit_switch(times,observed,.02,0,switches=[8,16],**args)
        new,_,_,_=fit_switch(times,observed,.02,0,switches=[2,4,8,16],**args)
        self.assertEqual(new['switch_h'],4)
        self.assertLessEqual(new['training_log_sse'],old['training_log_sse'])
        changed=observed.copy();changed[np.array(times)>48]*=4
        other,_,_,_=fit_switch(times,changed,.02,0,switches=[2,4,8,16],**args)
        for key in ('k_before_per_h','k_after_per_h','switch_h','training_log_sse'):self.assertEqual(new[key],other[key])
    def test_invalid_refinement_inputs_rejected(self):
        for before,after,width,spacing in [(-1,.1,.01,.00125),(0,.7,.01,.00125),(0,.1,0,.00125),(0,.1,.01,0),(float('nan'),.1,.01,.00125)]:
            with self.assertRaises(ValueError):local_rates(before,after,width,spacing)

if __name__=='__main__':unittest.main()
