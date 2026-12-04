import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from coculture_identifiability import history_statistics
from coculture_classes import summarize_classes

def event(time,kind,target,effector=0):
    return dict(time_min=time,event=kind,target_id=target,effector_id=effector)

class ClassDiagnosticsTests(unittest.TestCase):
    def test_hand_computed_contact_survival_and_censored_tail(self):
        stats=history_statistics([0,.5],1,2,6,
              [event(1,'encounter',1),event(3,'killing',1),event(4,'encounter',0)])
        null,positive=summarize_classes(stats)
        self.assertEqual((null['alive'],null['killed'],null['contact_min']),(1,0,2))
        self.assertEqual(null['survivor_encountered'],1)
        self.assertEqual(null['encounter_exposure'],1)
        self.assertEqual((positive['alive'],positive['killed'],positive['contact_min']),(0,1,2))
        self.assertEqual(positive['effective_kill_per_contact_min'],.5)
        self.assertEqual(positive['encounter_exposure'],.5)
        self.assertEqual(stats['per_target'][1]['free_alive_min'],1)

    def test_unexposed_survival_is_not_zero_estimated_hazard(self):
        rows=summarize_classes(history_statistics([0,.5,1],0,1,10,[]))
        for row in rows:
            self.assertEqual(row['survivor_never_encountered'],1)
            self.assertIsNone(row['effective_kill_per_contact_min'])
            self.assertEqual(row['exposure_status'],'no_contact')

    def test_initial_classes_pool_both_killed_and_surviving_exposures(self):
        stats=history_statistics([.5,.5],1,1,6,
              [event(1,'encounter',0),event(2,'killing',0),event(3,'encounter',1)])
        row=summarize_classes(stats)[0]
        self.assertEqual((row['initial_count'],row['alive'],row['killed']),(2,1,1))
        self.assertEqual(row['contact_min'],4)
        self.assertEqual(row['survivor_contact_min'],3)
        self.assertEqual(row['effective_kill_per_contact_min'],.25)

    def test_simultaneous_pairs_preserve_total_exposure(self):
        stats=history_statistics([.1,1],2,1,5,[event(1,'encounter',0,0),event(2,'encounter',1,1)])
        rows=summarize_classes(stats)
        self.assertEqual(sum(row['contact_min'] for row in rows),7)
        self.assertEqual(sum(row['encounter_exposure'] for row in rows),5)

    def test_empty_population_and_zero_horizon(self):
        self.assertEqual(summarize_classes(history_statistics([],2,1,0,[])),[])
        rows=summarize_classes(history_statistics([1],1,1,0,[]))
        self.assertEqual(rows[0]['alive'],1)
        self.assertIsNone(rows[0]['effective_kill_per_contact_min'])

if __name__=='__main__':unittest.main()
