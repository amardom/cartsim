import csv,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from validate_spatial_regrowth import validate
from spatial_dose_study import burden_path,summarize,CONDITIONS
ROOT=Path(__file__).resolve().parents[1]
class SpatialDoseAccountingTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.source=Path(cls.temp.name)/'frames';cls.exe=ROOT/'build/spatial_regrowth_demo'
  subprocess.run([str(cls.exe),str(cls.source),'7400','.01','.01','.1','8','1','v2','80'],check=True,capture_output=True)
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def clone(self,td):
  p=Path(td)/'clone';shutil.copytree(self.source,p);return p
 def rewrite(self,p,name,mutate):
  with (p/name).open() as f:reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
  mutate(rows)
  with (p/name).open('w') as f:writer=csv.DictWriter(f,fields);writer.writeheader();writer.writerows(rows)
 def test_variable_dose_audits(self):self.assertEqual(validate(self.source)['frames'],5)
 def test_zero_dose_audits_without_spontaneous_effectors(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'zero';subprocess.run([str(self.exe),str(p),'7400','.01','.01','.1','2','1','v2','0'],check=True,capture_output=True);self.assertEqual(validate(p)['frames'],2)
 def test_adding_frames_does_not_change_simulation(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'no_frames';subprocess.run([str(self.exe),str(p),'7400','.01','.01','.1','8','0','v2','80'],check=True,capture_output=True)
   for name in ('counts.csv','events.csv','lineages.csv','initial_effectors.csv','run.txt','complete.txt','final_targets.csv'):self.assertEqual((p/name).read_bytes(),(self.source/name).read_bytes())
 def test_invalid_dose_tokens_rejected_before_creating_output(self):
  with tempfile.TemporaryDirectory() as td:
   for token in ('-1','1.5','20junk','1001'):
    p=Path(td)/token;proc=subprocess.run([str(self.exe),str(p),'7400','.01','.01','.1','2','0','v2',token],capture_output=True);self.assertNotEqual(proc.returncode,0);self.assertFalse(p.exists())
 def test_wrong_effector_count_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);meta=p/'run.txt';meta.write_text(meta.read_text().replace('effectors=80','effectors=81'));self.assertRaises(ValueError,validate,p)
 def test_initial_effector_overlap_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td)
   def mutate(rows):
    for k in ('x','y','z'):rows[1][k]=rows[0][k]
   self.rewrite(p,'initial_effectors.csv',mutate);self.assertRaises(ValueError,validate,p)
 def test_initial_stream_identity_corruption_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);self.rewrite(p,'initial_effectors.csv',lambda rows:rows[0].update(motion_stream_id='999'));self.assertRaises(ValueError,validate,p)
class SpatialDosePathTests(unittest.TestCase):
 def event(self,t,kind):return {'time_min':str(t),'event':kind}
 def test_simultaneous_commits_have_one_net_count(self):
  times,counts=burden_path([self.event(1,'death'),self.event(1,'birth'),self.event(2,'death')],3)
  self.assertEqual(times,[0,2,3]);self.assertEqual(counts,[200,199,199])
 def test_final_floating_time_clamped_to_horizon(self):
  self.assertEqual(burden_path([self.event(720.0000000001,'death')],720),([0,720],[200,199]))
 def test_no_target_events_gives_constant_path(self):self.assertEqual(burden_path([self.event(1,'effector_loss')],2),([0,2],[200,200]))
 def test_complete_cohort_partitions_all_outcomes_and_preserves_nonresponders(self):
  rows=[]
  for c in CONDITIONS:
   for seed in (1,2):
    for dt in (.1,.05):rows.append({'condition':c,'seed':seed,'dt':dt,'classification':{'outcome':'no_initial_response','nadir':100},'audit':{'final_alive':150}})
  report=summarize(rows,(1,2));self.assertTrue(all(row['outcome_counts']['no_initial_response']==2 and row['regrowth_fraction_among_responders'] is None for row in report['by_condition']))
  self.assertTrue(all(row['outcome_agreement_runs']==2 for row in report['paired_timesteps']))
  self.assertRaises(ValueError,summarize,rows[:-1],(1,2))
  self.assertRaises(ValueError,summarize,rows+[rows[0]],(1,2))
if __name__=='__main__':unittest.main()
