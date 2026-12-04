import json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from study_support import digest
ROOT=Path(__file__).resolve().parents[1]
class SpatialDoseCampaignTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.original=Path(cls.tmp.name)/'campaign';cls.exe=ROOT/'build/spatial_regrowth_demo'
  subprocess.run(cls.command(cls.original),check=True,capture_output=True,text=True,timeout=120)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def command(cls,p,exe=None):return [sys.executable,str(ROOT/'python/spatial_dose_study.py'),str(p),'--executable',str(exe or cls.exe),'--verification','--workers','2']
 def clone(self,td):
  p=Path(td)/'copy';shutil.copytree(self.original,p);return p
 def test_complete_technical_factorial_and_pairing(self):
  m=json.loads((self.original/'manifest.json').read_text());self.assertEqual(m['status'],'complete');self.assertEqual(m['verified_cases'],18);self.assertTrue(m['initial_pairing']['nested_effector_prefixes']);self.assertFalse(list(self.original.rglob('*.mp4')))
 def test_resume_revalidates_without_rewriting_checkpoints(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);before={str(f.relative_to(p)):digest(f) for f in p.rglob('complete.json')};subprocess.run(self.command(p)+['--resume'],check=True,capture_output=True,text=True,timeout=120);self.assertEqual(before,{str(f.relative_to(p)):digest(f) for f in p.rglob('complete.json')})
 def test_changed_case_evidence_is_not_silently_reused(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);f=next(p.rglob('counts.csv'));f.write_text(f.read_text()+'\n');proc=subprocess.run(self.command(p)+['--resume'],capture_output=True,text=True,timeout=120);self.assertNotEqual(proc.returncode,0);self.assertEqual(json.loads((p/'manifest.json').read_text())['status'],'failed')
 def test_changed_executable_rejected_before_manifest_rewrite(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);other=Path(td)/'changed_engine';other.write_text('never execute');before=digest(p/'manifest.json');proc=subprocess.run(self.command(p,other)+['--resume'],capture_output=True,text=True,timeout=120);self.assertNotEqual(proc.returncode,0);self.assertEqual(before,digest(p/'manifest.json'))
if __name__=='__main__':unittest.main()
