import csv,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from validate_spatial_regrowth import validate
from spatial_regrowth_study import summarize
ROOT=Path(__file__).resolve().parents[1]
class SpatialRegrowthAuditTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.source=Path(cls.tmp.name)/'run'
  subprocess.run([str(ROOT/'build/spatial_regrowth_demo'),str(cls.source),'7300','.01','.01','.1','8','1','v1'],check=True,capture_output=True)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def clone(self,td):
  p=Path(td)/'copy';shutil.copytree(self.source,p);return p
 def rewrite(self,p,name,mutate):
  with (p/name).open() as f:r=csv.DictReader(f);fields=r.fieldnames;rows=list(r)
  mutate(rows)
  with (p/name).open('w') as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
 def test_valid_run_audits_births_and_exported_geometry(self):
  result=validate(self.source);self.assertGreater(result['births'],0);self.assertEqual(result['frames'],5)
 def test_broken_founder_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);self.rewrite(p,'lineages.csv',lambda r:r[200].update(founder='999'));self.assertRaises(ValueError,validate,p)
 def test_displaced_daughter_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);self.rewrite(p,'lineages.csv',lambda r:r[200].update(x='100000'));self.assertRaises(ValueError,validate,p)
 def test_corrupted_counts_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);self.rewrite(p,'counts.csv',lambda r:r[-1].update(alive='99999'));self.assertRaises(ValueError,validate,p)
 def test_duplicate_death_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td)
   def mutate(rows):
    death=next(r for r in rows if r['event']=='death');rows.append(death.copy());rows.sort(key=lambda r:float(r['time_min']))
   self.rewrite(p,'events.csv',mutate);self.assertRaises(ValueError,validate,p)
 def test_missing_frame_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);next(p.glob('frame_*.vtp')).unlink();self.assertRaises(FileNotFoundError,validate,p)
 def test_incomplete_run_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);(p/'complete.txt').unlink();self.assertRaises(FileNotFoundError,validate,p)
 def test_missing_factorial_cases_rejected(self):self.assertRaises(ValueError,summarize,[])
if __name__=='__main__':unittest.main()
