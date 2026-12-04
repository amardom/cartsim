import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from telemetry_study import validate_budget
class DiagnosticTests(unittest.TestCase):
    def valid(self):
        return dict(time_min=30,live_contact_min=100,moving_min=500,blocked_live_min=20,
                    blocked_dead_min=100,idle_min=0,resident_min=300,depth_time_um_min=1500,entries=40,exits=30)
    def test_valid_population_budget(self):validate_budget(self.valid())
    def test_missing_time_is_detected(self):
        row=self.valid();row['moving_min']=499
        with self.assertRaises(ValueError):validate_budget(row)
    def test_impossible_depth_or_crossings_are_detected(self):
        row=self.valid();row['depth_time_um_min']=16000
        with self.assertRaises(ValueError):validate_budget(row)
        row=self.valid();row['exits']=41
        with self.assertRaises(ValueError):validate_budget(row)
    def test_individual_budget(self):
        row=self.valid();row.update(live_contact_min=10,moving_min=10,blocked_live_min=0,
            blocked_dead_min=10,resident_min=15,depth_time_um_min=50,entries=2,exits=1)
        validate_budget(row,n_cart=1)
if __name__=="__main__":unittest.main()
