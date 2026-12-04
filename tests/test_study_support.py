import json,sys,tempfile,unittest,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from study_support import digest,atomic_json,write_csv,bootstrap_mean_ci
class SharedStudySupportTests(unittest.TestCase):
 def test_hash_matches_external_sha256_reference(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'sample';p.write_bytes(b'abc')
   self.assertEqual(digest(p),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
 def test_failed_json_serialization_preserves_previous_checkpoint(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'checkpoint.json';atomic_json(p,{'status':'complete'})
   with self.assertRaises(ValueError):atomic_json(p,{'invalid':float('nan')})
   self.assertEqual(json.loads(p.read_text()),{'status':'complete'})
 def test_csv_retains_quoting_and_record_delimiters(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'table.csv';write_csv(p,[{'name':'a,b','value':1}])
   self.assertEqual(p.read_bytes(),b'name,value\r\n"a,b",1\r\n')
 def test_bootstrap_constant_sample_and_invalid_input(self):
  self.assertEqual(bootstrap_mean_ci([2.,2.,2.]),(2.,2.))
  for sample in ([],[1.],[1.,float('nan')]):
   with self.assertRaises(ValueError):bootstrap_mean_ci(sample)
 def test_active_analysis_imports_do_not_load_historical_studies(self):
  folder=Path(__file__).resolve().parents[1]/'python'
  script="import sys,importlib;sys.path.insert(0,sys.argv[1]);[importlib.import_module(n) for n in ['coculture_study','coculture_dynamic_holdout','clearance_patch_campaign','spatial_patch_campaign','cd19_collaboration_demo']];bad=set(sys.modules)&{'campaign_runner','convergence','clearance_study','spatial_recognition_study','archive.gastric.gsu_control_growth'};assert not bad,bad"
  subprocess.run([sys.executable,'-c',script,str(folder)],check=True,capture_output=True,text=True)
if __name__=='__main__':unittest.main()
