import csv,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'python'))
from validate_coculture_expansion import validate
from validate_coculture_growth import validate as dispatch
from coculture_dynamic_fit import read_statistics
from validate_coculture import read
class TargetChallengeOutputTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.exe=ROOT/'build/coculture_demo'
  if not cls.exe.exists():raise unittest.SkipTest('Build coculture_demo first')
 def simulate(self,p,extra=()):
  args=['--targets','4','--effectors','2','--beta','100','--volume','10','--duration','8','--sample','1','--division','.1','--effector-division','.3','--loss','.05','--challenge-at','3.25','--challenge-targets','4']
  return subprocess.run([str(self.exe),str(p),*args,*extra],capture_output=True,text=True)
 def rewrite(self,p,rows):
  with p.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 def test_complete_replay_includes_off_grid_intervention_and_cohorts(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.assertEqual(self.simulate(p).returncode,0);result=validate(p);self.assertEqual(result,dispatch(p));self.assertEqual(result['added_targets'],4);self.assertEqual(result['initial_targets']+result['target_births']+result['added_targets'],result['alive_targets']+result['killed']);self.assertIn(3.25,[float(r['time_min']) for r in read(p/'counts.csv')]);additions=[r for r in read(p/'events.csv') if r['event']=='target_addition'];self.assertEqual(len(additions),4);self.assertEqual({float(r['time_min']) for r in additions},{3.25})
 def test_no_expansion_control_is_valid_but_old_inference_is_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';subprocess.run([str(self.exe),str(p),'--duration','3','--challenge-at','1','--challenge-targets','2'],check=True,capture_output=True,text=True);self.assertEqual(validate(p)['effector_births'],0)
   with self.assertRaisesRegex(ValueError,'not supported'):read_statistics(p)
 def test_protocol_recognition_cannot_disagree_with_new_targets(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.assertEqual(self.simulate(p).returncode,0);rows=read(p/'challenge_targets.csv');rows[0]['recognition']='0';self.rewrite(p/'challenge_targets.csv',rows)
   with self.assertRaisesRegex(ValueError,'challenge identity/recognition'):validate(p)
 def test_missing_addition_event_is_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.assertEqual(self.simulate(p).returncode,0);rows=read(p/'events.csv');first=next(i for i,r in enumerate(rows) if r['event']=='target_addition');rows.pop(first);self.rewrite(p/'events.csv',rows)
   with self.assertRaises(ValueError):validate(p)
 def test_cohort_changes_are_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.assertEqual(self.simulate(p).returncode,0);rows=read(p/'targets.csv');next(r for r in rows if r['cohort_id']=='1')['cohort_id']='0';self.rewrite(p/'targets.csv',rows)
   with self.assertRaisesRegex(ValueError,'cohort'):validate(p)
 def test_wrong_added_target_count_is_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.assertEqual(self.simulate(p).returncode,0);rows=read(p/'counts.csv');next(r for r in rows if float(r['time_min'])==3.25)['added_targets']='3';self.rewrite(p/'counts.csv',rows)
   with self.assertRaisesRegex(ValueError,'Cohort count'):validate(p)
 def test_invalid_protocol_fails_before_output_creation(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';proc=subprocess.run([str(self.exe),str(p),'--duration','3','--challenge-at','3','--challenge-targets','2'],capture_output=True,text=True);self.assertNotEqual(proc.returncode,0);self.assertFalse(p.exists())
 def test_batch_cap_rejects_incomplete_run_without_success_metadata(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';proc=subprocess.run([str(self.exe),str(p),'--targets','1','--effectors','0','--duration','2','--challenge-at','1','--challenge-targets','3','--max-targets','3'],capture_output=True,text=True);self.assertNotEqual(proc.returncode,0);self.assertIn('batch rejected',proc.stderr);self.assertTrue(p.exists());self.assertFalse((p/'run.txt').exists())
if __name__=='__main__':unittest.main()
