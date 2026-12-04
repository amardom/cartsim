import csv,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from validate_antigen_patch import mapping,validate
from validate_coculture import read
class AntigenMappingTests(unittest.TestCase):
 def fixture(self):
  return [dict(target_id=str(i),antigen_a='1' if i<100 else '0',antigen_b='0',profile='A_only' if i<100 else 'neither',effective_recognition='1' if i<100 else '0') for i in range(200)]
 def test_a_and_or_are_identical_without_b(self):
  rows=self.fixture();self.assertEqual(mapping(rows,'A'),mapping(rows,'OR'))
 def test_unsupported_logic_or_false_label_is_rejected(self):
  rows=self.fixture()
  with self.assertRaises(ValueError):mapping(rows,'AND')
  rows[0]['profile']='both'
  with self.assertRaises(ValueError):mapping(rows,'A')
class AntigenOutputAuditTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.exe=Path(__file__).resolve().parents[1]/'build/antigen_patch_demo'
  if not cls.exe.exists():raise unittest.SkipTest('Build antigen_patch_demo first')
 def run_case(self,folder):
  subprocess.run([str(self.exe),str(folder),'OR','7300','107300','.05','1','1'],check=True,capture_output=True,text=True)
 def rewrite(self,path,rows):
  with path.open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
 def test_complete_export_is_accepted_and_sources_are_hashed(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'case';self.run_case(p);result=validate(p);self.assertEqual(result['initial_class_counts'],[50]*4);self.assertEqual(result['frames_checked'],5);self.assertIn('antigen_map.csv',result['hashes'])
 def test_impossible_class_survival_is_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'case';self.run_case(p);rows=read(p/'counts.csv');rows[-1]['alive_neither']='49';self.rewrite(p/'counts.csv',rows)
   with self.assertRaises(ValueError):validate(p)
 def test_unrecognized_target_death_is_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'case';self.run_case(p);mapping_rows=read(p/'antigen_map.csv');ident=next(int(r['target_id']) for r in mapping_rows if r['profile']=='neither');rows=read(p/'final_targets.csv');rows[ident]['state']='dead';self.rewrite(p/'final_targets.csv',rows)
   with self.assertRaisesRegex(ValueError,'Unrecognized target eliminated'):validate(p)
 def test_invalid_cli_does_not_create_output(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'case';proc=subprocess.run([str(self.exe),str(p),'AND','7300','107300','.05','1','0'],capture_output=True,text=True);self.assertNotEqual(proc.returncode,0);self.assertFalse(p.exists())
if __name__=='__main__':unittest.main()
