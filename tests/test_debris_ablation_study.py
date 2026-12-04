import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from debris_ablation_study import check_identity
class AblationAnalysisTests(unittest.TestCase):
    def test_identity_checks_only_selected_live_dynamics(self):
        a=[dict(alive=4,dead=2,depth=1)]
        b=[dict(alive=4,dead=0,depth=1)]
        check_identity(a,b,("alive","depth"))
    def test_changed_live_dynamics_fail(self):
        with self.assertRaises(ValueError):check_identity([dict(alive=4)],[dict(alive=3)],("alive",))
    def test_schedule_mismatch_fails(self):
        with self.assertRaises(ValueError):check_identity([], [dict(alive=4)],("alive",))
if __name__=="__main__":unittest.main()
