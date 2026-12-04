import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from clearance_patch_campaign import contrasts,CONDITIONS,DTS
class ClearancePatchContrastsTests(unittest.TestCase):
 def fixture(self):
  return [dict(condition=c,seed=s,dt=dt,audit={'final':{'alive':100+s+(0 if c=='immediate' else 5),'blocked_dead_min':0 if c=='immediate' else 12}}) for c in CONDITIONS for s in (1,2) for dt in DTS]
 def test_paired_sign_and_metrics(self):
  rows=contrasts(self.fixture(),[1,2]);self.assertEqual(len(rows),8)
  for r in rows:self.assertEqual(r['mean'],5 if r['metric']=='alive' else 12)
 def test_missing_or_duplicate_pair_rejected(self):
  rows=self.fixture()
  for bad in (rows[:-1],rows+[rows[0]]):
   with self.assertRaises(ValueError):contrasts(bad,[1,2])
 def test_different_timestep_contrasts_not_pooled(self):
  rows=self.fixture()
  for r in rows:
   if r['dt']==.025 and r['condition']=='persistent':r['audit']['final']['alive']+=7
  result=contrasts(rows,[1,2]);self.assertEqual([r['mean'] for r in result if r['condition']=='persistent' and r['metric']=='alive'],[5,12])
if __name__=='__main__':unittest.main()
