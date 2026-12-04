import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from coculture_observation import observed_statistics

def observation(windows):
    return dict(schema='coculture_visible_windows_v1',recognition=[.5],effectors=1,volume=2,duration_min=10,windows=windows)

class ObservationWindowTests(unittest.TestCase):
    def test_contact_spanning_window_boundaries_is_censored_not_separated(self):
        result=observed_statistics(observation([dict(start_min=2,end_min=4,alive=[True],partners=[0],events=[])]))
        self.assertEqual(result['contact_exposure_min'],2)
        self.assertEqual(result['recognition_weighted_exposure_min'],1)
        self.assertEqual(result['counts']['separation'],0)

    def test_gap_exposure_and_hidden_events_are_not_invented(self):
        result=observed_statistics(observation([
            dict(start_min=0,end_min=1,alive=[True],partners=[None],events=[]),
            dict(start_min=9,end_min=10,alive=[False],partners=[None],events=[])]))
        self.assertEqual(result['encounter_exposure'],.5)
        self.assertEqual(result['observed_duration_min'],2)
        self.assertEqual(result['counts']['killing'],0)

    def test_zero_visibility_yields_no_exposure(self):
        from coculture_holdout import pool_fit
        result=observed_statistics(observation([]))
        with self.assertRaises(ValueError):pool_fit([result])

    def test_invalid_snapshots_and_overlaps_are_rejected(self):
        for window in [dict(start_min=0,end_min=1,alive=[False],partners=[0],events=[]),
                       dict(start_min=0,end_min=1,alive=[True],partners=[3],events=[])]:
            with self.assertRaises(ValueError):observed_statistics(observation([window]))
        window=dict(start_min=0,end_min=2,alive=[True],partners=[None],events=[])
        with self.assertRaises(ValueError):observed_statistics(observation([window,window]))

    def test_adjacent_windows_cannot_hide_an_unobserved_state_change(self):
        windows=[dict(start_min=0,end_min=1,alive=[True],partners=[None],events=[]),
                 dict(start_min=1,end_min=2,alive=[False],partners=[None],events=[])]
        with self.assertRaises(ValueError):observed_statistics(observation(windows))
