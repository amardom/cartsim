"""Complete short pipeline plus adversarial evidence/failure checks."""
import importlib.util,json,os,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'python'))
from antigen_campaign_validation import check_campaign
from study_support import digest

class CompleteAntigenPipelineTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.exe=ROOT/'build/antigen_patch_demo'
  if not cls.exe.exists():raise unittest.SkipTest('Build antigen_patch_demo first')
  cls.temp=tempfile.TemporaryDirectory();cls.base=Path(cls.temp.name)/'verification'
  subprocess.run([sys.executable,str(ROOT/'python/antigen_patch_campaign.py'),str(cls.base),'--executable',str(cls.exe),'--verification','--workers','2'],check=True,capture_output=True,text=True,timeout=60)
  subprocess.run([sys.executable,str(ROOT/'python/report_antigen_coverage.py'),str(cls.base),'--verification'],check=True,capture_output=True,text=True,timeout=60)
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def clone(self,td):
  p=Path(td)/'campaign';shutil.copytree(self.base,p);return p
 def change(self,p,name,mutate):
  path=p/name;value=json.loads(path.read_text());mutate(value);path.write_text(json.dumps(value)+'\n')
 def check(self,p):return check_campaign(p,allowed_modes=('verification',))
 def test_end_to_end_produces_verified_report_and_figure(self):
  evidence=self.check(self.base);self.assertEqual(len(evidence['rows']),24);self.assertEqual(len(evidence['summary']),12);self.assertEqual(len(evidence['contrasts']),8)
  report=self.base/'report';self.assertIn('NOT STUDY RESULTS',(report/'report.md').read_text());verification=json.loads((report/'verification.json').read_text());self.assertEqual(verification['mode'],'verification')
  for name,sha in verification['artifacts'].items():self.assertEqual(digest(report/name),sha)
 def test_incomplete_or_duplicate_case_is_rejected(self):
  for mutation in (lambda rows:rows.pop(),lambda rows:rows.append(rows[0])):
   with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as td:
    p=self.clone(td);self.change(p,'audit.json',mutation)
    with self.assertRaisesRegex(ValueError,'Incomplete/duplicate campaign'):self.check(p)
 def test_empty_summary_or_contrast_cannot_pass_vacuously(self):
  for name,message in [('summary.json','summaries'),('contrasts.json','contrasts')]:
   with self.subTest(name=name),tempfile.TemporaryDirectory() as td:
    p=self.clone(td);(p/name).write_text('[]')
    with self.assertRaisesRegex(ValueError,message):self.check(p)
 def test_wrong_summary_or_interval_is_rejected(self):
  for name,mutation,message in [('summary.json',lambda rows:rows[0].update(mean_alive=-1),'Summary mean'),('contrasts.json',lambda rows:rows[0].update(pointwise_mc_ci95=[-999,999]),'Paired contrast')]:
   with self.subTest(name=name),tempfile.TemporaryDirectory() as td:
    p=self.clone(td);self.change(p,name,mutation)
    with self.assertRaisesRegex(ValueError,message):self.check(p)
 def test_failed_planned_or_unknown_mode_never_counts_as_complete(self):
  for key,value in [('status','failed'),('status','planned'),('mode','invented')]:
   with self.subTest(key=key,value=value),tempfile.TemporaryDirectory() as td:
    p=self.clone(td);self.change(p,'manifest.json',lambda m:m.update({key:value}))
    with self.assertRaises(ValueError):self.check(p)
 def test_case_file_corruption_is_detected_even_if_parsing_is_unchanged(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);row=json.loads((p/'audit.json').read_text())[0];path=p/'cases'/row['folder']/'counts.csv';path.write_text(path.read_text()+'\n')
   with self.assertRaisesRegex(ValueError,'outputs/audit changed'):self.check(p)
 def test_case_folder_cannot_escape_output_root(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);self.change(p,'audit.json',lambda rows:rows[0].update(folder='../other'))
   with self.assertRaisesRegex(ValueError,'folder/design'):self.check(p)
 def test_reordering_tables_does_not_change_the_valid_evidence(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td)
   for name in ('audit.json','summary.json','contrasts.json'):self.change(p,name,lambda rows:rows.reverse())
   self.assertEqual(len(self.check(p)['rows']),24)
 def test_report_reexecution_preserves_existing_artifacts(self):
  before=digest(self.base/'report/verification.json');p=subprocess.run([sys.executable,str(ROOT/'python/report_antigen_coverage.py'),str(self.base),'--verification'],capture_output=True,text=True,timeout=60);self.assertNotEqual(p.returncode,0);self.assertEqual(digest(self.base/'report/verification.json'),before)
 def test_short_verification_requires_explicit_report_opt_in(self):
  p=subprocess.run([sys.executable,str(ROOT/'python/report_antigen_coverage.py'),str(self.base)],capture_output=True,text=True,timeout=60);self.assertNotEqual(p.returncode,0);self.assertIn('mode not allowed',p.stderr)
 def test_engine_failure_retains_successes_without_publishing_a_summary(self):
  if os.name!='posix':self.skipTest('POSIX executable wrapper')
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td);wrapper=tmp/'fail_on_b';wrapper.write_text('#!/usr/bin/env python3\nimport os,sys\nif sys.argv[2]=="B":\n sys.stderr.write("injected engine failure\\n");sys.exit(7)\nos.execv('+repr(str(self.exe))+',['+repr(str(self.exe))+']+sys.argv[1:])\n');wrapper.chmod(0o755);out=tmp/'failed'
   proc=subprocess.run([sys.executable,str(ROOT/'python/antigen_patch_campaign.py'),str(out),'--executable',str(wrapper),'--smoke','--workers','1'],capture_output=True,text=True,timeout=60);self.assertNotEqual(proc.returncode,0);self.assertIn('injected engine failure',proc.stderr);self.assertEqual(json.loads((out/'manifest.json').read_text())['status'],'failed');self.assertTrue((out/'cases/balanced_A_7300_dt0.05/complete.txt').exists());self.assertFalse((out/'summary.json').exists())
   with self.assertRaisesRegex(ValueError,'Incomplete'):check_campaign(out,allowed_modes=('smoke',))
 @unittest.skipUnless(importlib.util.find_spec('vtk') and importlib.util.find_spec('PIL'),'Optional VTK/Pillow renderer dependencies absent')
 def test_renderer_rejects_short_verification_before_creating_video_output(self):
  with tempfile.TemporaryDirectory() as td:
   output=Path(td)/'video';proc=subprocess.run([sys.executable,str(ROOT/'python/render_antigen_patch.py'),str(self.base),str(output)],capture_output=True,text=True,timeout=60);self.assertNotEqual(proc.returncode,0);self.assertIn('mode not allowed',proc.stderr);self.assertFalse(output.exists())
 def test_fixed_physics_metadata_cannot_be_silently_changed(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);row=json.loads((p/'audit.json').read_text())[0];path=p/'cases'/row['folder']/'run.txt';path.write_text(path.read_text().replace('kill_per_contact_min=1','kill_per_contact_min=2'))
   with self.assertRaisesRegex(ValueError,'fixed settings'):self.check(p)
 @unittest.skipUnless(importlib.util.find_spec('vtk') and importlib.util.find_spec('PIL'),'Optional VTK/Pillow renderer dependencies absent')
 def test_renderer_rejects_incomplete_summary_before_creating_preview(self):
  with tempfile.TemporaryDirectory() as td:
   p=self.clone(td);(p/'summary.json').write_text('[]');output=Path(td)/'preview';proc=subprocess.run([sys.executable,str(ROOT/'python/render_antigen_patch.py'),str(p),str(output),'--preview'],capture_output=True,text=True,timeout=60);self.assertNotEqual(proc.returncode,0);self.assertIn('Incomplete/duplicate summaries',proc.stderr);self.assertFalse(output.exists())
 @unittest.skipUnless(importlib.util.find_spec('vtk') and importlib.util.find_spec('PIL'),'Optional VTK/Pillow renderer dependencies absent')
 def test_valid_pipeline_can_render_a_labelled_preview_without_video(self):
  from PIL import Image
  with tempfile.TemporaryDirectory() as td:
   output=Path(td)/'preview';subprocess.run([sys.executable,str(ROOT/'python/render_antigen_patch.py'),str(self.base),str(output),'--preview'],check=True,capture_output=True,text=True,timeout=60);manifest=json.loads((output/'render_manifest.json').read_text());self.assertEqual(manifest['mode'],'verification');self.assertTrue(manifest['preview']);self.assertEqual(digest(output/'preview.png'),manifest['artifacts']['preview_sha256']);self.assertEqual(Image.open(output/'preview.png').size,(1920,1080));self.assertFalse(list(output.glob('*.mp4')))
if __name__=='__main__':unittest.main()
