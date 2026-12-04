import csv,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from spatial_patch_campaign import audit
class SpatialPatchAuditTests(unittest.TestCase):
 def fixture(self,folder):
  (folder/'complete.txt').write_text('status=complete\n');(folder/'run.txt').write_text('dt_min=0.1\n')
  rows=[dict(time_min=i*.1,alive=200,dead=0,removed=0,live_contact_min=0,blocked_dead_min=0,outside_initial_box=0) for i in range(1201)]
  return rows
 def write(self,folder,rows):
  with (folder/'counts.csv').open('w') as f:
   w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 def test_conserved_event_free_run_is_accepted(self):
  with tempfile.TemporaryDirectory() as td:
   f=Path(td);rows=self.fixture(f);self.write(f,rows);self.assertEqual(audit(f,False)['final']['alive'],'200')
 def test_population_error_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   f=Path(td);rows=self.fixture(f);rows[-1]['alive']=199;self.write(f,rows)
   with self.assertRaises(ValueError):audit(f,False)
 def test_resurrection_rejected_even_with_conservation(self):
  with tempfile.TemporaryDirectory() as td:
   f=Path(td);rows=self.fixture(f);rows[-2].update(alive=199,dead=1);self.write(f,rows)
   with self.assertRaises(ValueError):audit(f,False)
 def test_impossible_contact_exposure_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   f=Path(td);rows=self.fixture(f);rows[1]['live_contact_min']=3;self.write(f,rows)
   with self.assertRaises(ValueError):audit(f,False)
 def test_missing_timestep_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   f=Path(td);rows=self.fixture(f);rows.pop(50);self.write(f,rows)
   with self.assertRaises(ValueError):audit(f,False)
if __name__=='__main__':unittest.main()
