import json,os,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'python'))
from residual_regrowth_study import classify_path,summarize,CONDITIONS,target_path
from study_support import digest
class ResidualRegrowthClassificationTests(unittest.TestCase):
 def test_decline_and_sustained_rebound_are_required(self):
  a=classify_path([0,10,30,60],[200,40,110,120]);self.assertEqual(a['outcome'],'regrowth_after_response');self.assertEqual(a['response_time_min'],10);self.assertEqual(a['regrowth_onset_min'],30);self.assertEqual(a['regrowth_confirmed_min'],50)
 def test_no_initial_response_is_not_called_regrowth(self):
  self.assertEqual(classify_path([0,10,60],[200,160,250])['outcome'],'no_initial_response')
 def test_extinction_and_residual_survival_are_distinct(self):
  self.assertEqual(classify_path([0,10,20,60],[200,40,0,0])['outcome'],'extinction_without_regrowth')
  a=classify_path([0,10,60],[200,40,70]);self.assertEqual(a['outcome'],'residual_without_observed_regrowth');self.assertTrue(a['regrowth_right_censored'])
 def test_short_excursions_do_not_accumulate_across_gaps(self):
  a=classify_path([0,10,20,30,50,60],[200,40,110,90,110,110]);self.assertIsNone(a['regrowth_confirmed_min'])
 def test_confirmation_at_horizon_counts_but_later_confirmation_does_not(self):
  self.assertEqual(classify_path([0,10,20,40],[200,40,110,110])['regrowth_confirmed_min'],40)
  self.assertIsNone(classify_path([0,10,20,39.9],[200,40,110,110])['regrowth_confirmed_min'])
 def test_regrowth_followed_by_extinction_retains_both_observations(self):
  a=classify_path([0,10,20,50],[200,40,110,0]);self.assertEqual(a['outcome'],'regrowth_after_response');self.assertEqual(a['extinction_time_min'],50)
 def test_post_extinction_resurrection_is_rejected(self):
  with self.assertRaisesRegex(ValueError,'reappeared'):classify_path([0,10,20],[200,0,1])
 def test_redundant_samples_do_not_change_event_definitions(self):
  a=classify_path([0,10,30,60],[200,40,110,120]);b=classify_path([0,5,10,20,30,40,50,60],[200,200,40,40,110,110,110,120]);self.assertEqual(a,b)
 def test_invalid_times_counts_and_criteria_are_rejected(self):
  for times,counts in [([0,0,10],[200,40,110]),([0,10],[200,1.5]),([0,float('nan')],[200,40]),([0,10],[200,-1])]:
   with self.subTest(times=times),self.assertRaises(ValueError):classify_path(times,counts)
  with self.assertRaises(ValueError):classify_path([0,10],[200,40],response_fraction=.8,rebound_fraction=.5)
 def test_cohort_accounting_keeps_nonresponders_and_missing_denominator(self):
  rows=[{'condition':c,'seed':s,'classification':classify_path([0,60],[200,200])} for c in CONDITIONS for s in (1,2)];result=summarize(rows,[1,2]);self.assertTrue(all(r['outcome_counts']['no_initial_response']==2 and r['regrowth_fraction_among_responders'] is None for r in result))
  with self.assertRaises(ValueError):summarize(rows[:-1],[1,2])
  with self.assertRaises(ValueError):summarize(rows+[rows[0]],[1,2])
 def test_no_growth_control_cannot_be_declared_regrowth(self):
  rows=[{'condition':c,'seed':s,'classification':classify_path([0,60],[200,200])} for c in CONDITIONS for s in (1,2)];next(r for r in rows if r['condition']=='no_target_growth')['classification']=classify_path([0,10,30,60],[200,40,110,120])
  with self.assertRaisesRegex(ValueError,'without target division'):summarize(rows,[1,2])

class ResidualRegrowthPipelineTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.exe=ROOT/'build/coculture_demo'
  if not cls.exe.exists():raise unittest.SkipTest('Build coculture_demo first')
  cls.temp=tempfile.TemporaryDirectory();cls.base=Path(cls.temp.name)/'verification';cls.initial_command=[sys.executable,str(ROOT/'python/residual_regrowth_study.py'),str(cls.base),'--executable',str(cls.exe),'--verification','--workers','2'];subprocess.run(cls.initial_command,check=True,capture_output=True,text=True,timeout=60)
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def command(self,p,exe=None):return [sys.executable,str(ROOT/'python/residual_regrowth_study.py'),str(p),'--executable',str(exe or self.exe),'--verification','--workers','1']
 def clone(self,td):
  p=Path(td)/'campaign';shutil.copytree(self.base,p);return p
 def test_verification_has_eight_cases_and_no_target_addition(self):
  m=json.loads((self.base/'manifest.json').read_text());self.assertEqual(m['status'],'complete');self.assertEqual(m['identity']['mode'],'verification');self.assertEqual(m['verified_cases'],8);self.assertFalse(m['external_target_additions']);self.assertIn('RELAPSE SCENARIO',m['video_title']);self.assertFalse(list(self.base.rglob('*.mp4')))
 def test_resume_reuses_unchanged_checkpoint_evidence(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);before={str(f.relative_to(p)):digest(f) for f in p.rglob('complete.json')};subprocess.run(self.command(p)+['--resume'],check=True,capture_output=True,text=True,timeout=60);self.assertEqual(before,{str(f.relative_to(p)):digest(f) for f in p.rglob('complete.json')})
 def test_changed_completed_output_is_not_silently_reused(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);source=next(p.rglob('counts.csv'));source.write_text(source.read_text()+'\n');proc=subprocess.run(self.command(p)+['--resume'],capture_output=True,text=True,timeout=60);self.assertNotEqual(proc.returncode,0);self.assertEqual(json.loads((p/'manifest.json').read_text())['status'],'failed');self.assertIn('refusing silent reuse',proc.stderr)
 def test_changed_engine_refuses_resume_without_rewriting_manifest(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);engine=Path(td)/'other_engine';engine.write_text('never executed');before=digest(p/'manifest.json');proc=subprocess.run(self.command(p,engine)+['--resume'],capture_output=True,text=True,timeout=60);self.assertNotEqual(proc.returncode,0);self.assertEqual(before,digest(p/'manifest.json'))
 def test_external_target_challenge_cannot_be_misclassified_as_residual_growth(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'challenge';subprocess.run([str(self.exe),str(p),'--duration','2','--challenge-at','1','--challenge-targets','1'],check=True,capture_output=True,text=True)
   with self.assertRaisesRegex(ValueError,'forbids'):target_path(p)
 def test_failed_attempt_log_is_preserved_on_retry(self):
  if os.name!='posix':self.skipTest('POSIX wrapper')
  with tempfile.TemporaryDirectory() as td:
   td=Path(td);flag=td/'fail.flag';flag.write_text('fail retained-effector cases');wrapper=td/'engine';wrapper.write_text('#!/usr/bin/env python3\nimport os,sys\nfrom pathlib import Path\nif Path('+repr(str(flag))+').exists() and sys.argv[sys.argv.index("--loss")+1]=="0.0":\n sys.stderr.write("injected failure\\n");sys.exit(7)\nos.execv('+repr(str(self.exe))+',['+repr(str(self.exe))+']+sys.argv[1:])\n');wrapper.chmod(0o755);p=td/'campaign';proc=subprocess.run(self.command(p,wrapper),capture_output=True,text=True,timeout=60);self.assertNotEqual(proc.returncode,0);log=p/'cases/retained_effectors_12000/attempt_000001.log';before=digest(log);flag.unlink();subprocess.run(self.command(p,wrapper)+['--resume'],check=True,capture_output=True,text=True,timeout=60);self.assertEqual(digest(log),before);self.assertTrue((log.parent/'attempt_000002').is_dir());self.assertEqual(json.loads((p/'manifest.json').read_text())['status'],'complete')
if __name__=='__main__':unittest.main()
