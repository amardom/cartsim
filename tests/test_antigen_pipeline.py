"""Small end-to-end tests: manifests, class accounting and fail-closed output handling."""
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
from study_support import digest
class AntigenPipelineTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.exe=ROOT/'build/antigen_patch_demo'
  if not cls.exe.exists():raise unittest.SkipTest('Build antigen_patch_demo first')
  cls.temp=tempfile.TemporaryDirectory();cls.out=Path(cls.temp.name)/'smoke'
  cls.command=[sys.executable,str(ROOT/'python/antigen_patch_campaign.py'),str(cls.out),'--executable',str(cls.exe),'--workers','2','--smoke']
  subprocess.run(cls.command,cwd='/tmp',capture_output=True,text=True,check=True)
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def test_completed_manifest_and_all_output_hashes_match(self):
  m=json.loads((self.out/'manifest.json').read_text());self.assertEqual(m['mode'],'smoke');self.assertEqual(m['status'],'complete');self.assertEqual(m['verified_cases'],3);self.assertIn('python/study_support.py',m['sources'])
  for row in json.loads((self.out/'audit.json').read_text()):
   for name,sha in row['audit']['hashes'].items():self.assertEqual(digest(self.out/'cases'/row['folder']/name),sha)
 def test_class_summaries_partition_survival_without_claiming_intervals(self):
  for row in json.loads((self.out/'summary.json').read_text()):
   self.assertEqual(row['mean_alive'],sum(row['mean_class_alive'].values()));self.assertEqual(row['mean_class_alive']['neither'],50)
  self.assertEqual(json.loads((self.out/'contrasts.json').read_text()),[])
 def test_reexecution_refuses_to_overwrite_completed_evidence(self):
  before=digest(self.out/'manifest.json');process=subprocess.run(self.command,cwd='/tmp',capture_output=True,text=True);self.assertNotEqual(process.returncode,0);self.assertEqual(digest(self.out/'manifest.json'),before)
if __name__=='__main__':unittest.main()
