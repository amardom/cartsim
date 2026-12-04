import csv,json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'python'))
from validate_coculture_expansion import validate
from validate_coculture_growth import validate as validate_dispatch
from coculture_dynamic_fit import read_statistics
from study_support import digest
from validate_coculture import read
class ExpansionOutputTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.exe=ROOT/'build/coculture_demo'
  if not cls.exe.exists():raise unittest.SkipTest('Build coculture_demo first')
 def run_case(self,p,extra=()):
  return subprocess.run([str(self.exe),str(p),'--targets','8','--effectors','3','--volume','100','--beta','100','--duration','10','--sample','.5','--division','.05','--loss','.1','--effector-division','.2','--max-effectors','1000',*extra],capture_output=True,text=True)
 def write(self,p,rows):
  with p.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 def test_independent_replay_includes_newborns_and_both_population_budgets(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.assertEqual(self.run_case(p).returncode,0);a=validate(p);self.assertEqual(a,validate_dispatch(p));self.assertGreater(a['effector_births'],0);self.assertEqual(a['initial_effectors']+a['effector_births'],a['alive_effectors']+a['lost_effectors'])
 def test_newborn_cannot_receive_prebirth_person_time(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.assertEqual(self.run_case(p).returncode,0);rows=read(p/'effectors.csv');row=next(r for r in rows if r['parent_id']!='');row['free_min']=str(float(row['free_min'])+float(row['birth_min']));self.write(p/'effectors.csv',rows)
   with self.assertRaisesRegex(ValueError,'Budget/time'):validate(p)
 def test_wrong_daughter_id_is_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.assertEqual(self.run_case(p).returncode,0);rows=read(p/'events.csv');next(r for r in rows if r['event']=='effector_division')['child_id']='0';self.write(p/'events.csv',rows)
   with self.assertRaisesRegex(ValueError,'effector daughter'):validate(p)
 def test_legacy_estimator_explicitly_refuses_expansion(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.assertEqual(self.run_case(p).returncode,0)
   with self.assertRaisesRegex(ValueError,'not supported'):read_statistics(p)
 def test_loss_free_expansion_and_zero_initial_population_are_supported(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';proc=subprocess.run([str(self.exe),str(p),'--targets','0','--effectors','0','--duration','1','--effector-division','.2'],capture_output=True,text=True);self.assertEqual(proc.returncode,0);a=validate(p);self.assertEqual(a['effector_births'],0);self.assertEqual(a['alive_effectors'],0)
 def test_resource_limit_retains_partial_outputs_without_complete_status(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';proc=subprocess.run([str(self.exe),str(p),'--targets','0','--effectors','1','--duration','1','--effector-division','10','--max-effectors','1'],capture_output=True,text=True);self.assertNotEqual(proc.returncode,0);self.assertIn('resource cap',proc.stderr);self.assertTrue(p.exists());self.assertFalse((p/'run.txt').exists())
 def test_explicit_zero_keeps_legacy_schema_and_files_identical(self):
  with tempfile.TemporaryDirectory() as td:
   a,b=Path(td)/'default',Path(td)/'zero'
   for out,flags in ((a,[]),(b,['--effector-division','0'])):subprocess.run([str(self.exe),str(out),'--duration','2',*flags],capture_output=True,text=True,check=True)
   for name in ('counts.csv','events.csv','targets.csv','effectors.csv','input_targets.csv','run.txt'):self.assertEqual(digest(a/name),digest(b/name))
if __name__=='__main__':unittest.main()
