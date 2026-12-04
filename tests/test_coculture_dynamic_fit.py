import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from coculture_dynamic_fit import dynamic_statistics,fit_dynamic,estimate_rate

def event(time,kind,target='',effector='',child=''):
    return dict(time_min=time,event=kind,target_id=target,effector_id=effector,child_id=child)

class DynamicFitTests(unittest.TestCase):
    def test_birth_and_loss_use_living_risk_sets_and_censored_tail(self):
        s=dynamic_statistics([.5],1,1,5,[event(1,'division','0',child='1'),event(2,'encounter','1','0'),event(3,'effector_loss','1','0')])
        self.assertEqual(s['target_alive_min'],9)
        self.assertEqual(s['effector_alive_min'],3)
        self.assertEqual(s['contact_exposure_min'],1)
        self.assertEqual(s['recognition_weighted_exposure_min'],.5)
        self.assertEqual(s['encounter_exposure'],3)
        self.assertEqual(s['counts']['division'],1)
        self.assertEqual(s['counts']['effector_loss'],1)

    def test_control_strata_determine_growth_and_loss_not_coculture_truth(self):
        s=dict(counts=dict(encounter=6,killing=2,separation=4,division=999,effector_loss=999),encounter_exposure=3,recognition_weighted_exposure_min=2,contact_exposure_min=4)
        g=dict(counts=dict(division=2),target_alive_min=20)
        loss=dict(counts=dict(effector_loss=3),effector_alive_min=30)
        self.assertEqual(fit_dynamic([g],[loss],[s]),dict(beta=2,kill=1,detach=1,division=.1,loss=.1))

    def test_zero_exposure_is_not_an_estimated_zero_rate(self):
        with self.assertRaises(ValueError):estimate_rate([dict(counts=dict(division=0),target_alive_min=0)],'division','target_alive_min')
        self.assertEqual(estimate_rate([dict(counts=dict(division=0),target_alive_min=2)],'division','target_alive_min'),0)

    def test_lost_effectors_cannot_participate_in_future_events(self):
        with self.assertRaises(ValueError):dynamic_statistics([1],1,1,5,[event(1,'effector_loss',effector='0'),event(2,'encounter','0','0')])

if __name__=='__main__':unittest.main()
