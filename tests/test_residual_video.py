import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from render_residual_regrowth import load_cohort,live_effectors
class ResidualVideoGuardTests(unittest.TestCase):
 def test_live_effector_count_supports_legacy_schema(self):
  self.assertEqual(live_effectors({'free_effectors':'12','engaged_effectors':'8'}),20)
 def test_incomplete_campaign_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'manifest.json').write_text(json.dumps({'status':'failed','identity':{'mode':'study'}}))
   with self.assertRaises(ValueError):load_cohort(p)
 def test_verification_cannot_produce_video(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'manifest.json').write_text(json.dumps({'status':'complete','identity':{'mode':'verification'}}))
   with self.assertRaises(ValueError):load_cohort(p)
 def test_changed_design_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'manifest.json').write_text(json.dumps({'status':'complete','identity':{'mode':'study','conditions':{}}}))
   with self.assertRaises(ValueError):load_cohort(p)
if __name__=='__main__':unittest.main()
