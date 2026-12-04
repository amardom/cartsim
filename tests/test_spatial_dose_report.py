import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from report_spatial_dose import check_campaign
class SpatialDoseReportGuards(unittest.TestCase):
 def run_guard(self,manifest):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'manifest.json').write_text(json.dumps(manifest));self.assertRaises(ValueError,check_campaign,p)
 def test_incomplete_study_rejected(self):self.run_guard({'status':'failed','identity':{'mode':'study'}})
 def test_technical_verification_cannot_make_scientific_report(self):self.run_guard({'status':'complete','identity':{'mode':'verification'}})
 def test_changed_design_rejected(self):self.run_guard({'status':'complete','identity':{'mode':'study','schema':'other'}})
if __name__=='__main__':unittest.main()
