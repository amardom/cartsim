import json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from progressive_video import progressive_indices,progressive_repetitions,history_indices
from render_spatial_dose import opening_style
from prepare_progressive_video_frames import verify_original_files,compile_exporter,patch_export_driver
from study_support import digest

def dense_times(duration):return [i*.05 for i in range(round(duration/.05)+1) if i<=1200 or i%5==0]
class ProgressiveVideoTests(unittest.TestCase):
 def test_real_states_advance_from_the_first_frame(self):
  for kind,duration in [('dose',720),('antigen',120)]:
   times=dense_times(duration);indices,meta=progressive_indices(times,kind);self.assertEqual(indices[0],0);self.assertGreater(indices[1],indices[0]);self.assertTrue(all(b>a for a,b in zip(indices,indices[1:])));self.assertTrue(all(progressive_repetitions(i,indices[-1])==1 for i in indices[:-1]));self.assertLessEqual(meta['maximum_time_quantization_min'],.125+1e-8)
 def test_clock_knots_and_final_reading_hold(self):
  for kind,duration,at_second,target,frames in [('dose',720,10,20,540),('antigen',120,9,20,360)]:
   times=dense_times(duration);indices,meta=progressive_indices(times,kind);self.assertAlmostEqual(times[indices[at_second*12]],target);self.assertEqual(times[indices[-1]],duration);self.assertEqual(sum(progressive_repetitions(i,indices[-1]) for i in indices),frames)
 def test_sparse_old_exports_are_rejected_instead_of_frozen(self):
  self.assertRaisesRegex(ValueError,'too sparse',progressive_indices,np.arange(0,722,2),'dose')
  self.assertRaisesRegex(ValueError,'too sparse',progressive_indices,np.arange(0,120.25,.25),'antigen')
 def test_bad_time_grids_rejected(self):
  for times in ([0,0,720],[0,float('nan'),720],[1,720],[0,100]):self.assertRaises(ValueError,progressive_indices,times,'dose')
 def test_trails_use_only_exported_past(self):
  frames=[(t,None,None,None) for t in [0,.05,.1,1,2,3,5,8,12,16,20]];indices=history_indices(frames,9,3,13);self.assertTrue(indices);self.assertTrue(all(0<=i<=9 for i in indices));self.assertEqual(indices[-1],9);self.assertEqual(indices,sorted(set(indices)))
 def test_opacity_eases_immediately_and_returns_without_jump(self):
  self.assertGreater(opening_style(1,True)['effector_opacity'],opening_style(0,True)['effector_opacity']);self.assertEqual(opening_style(60,True)['effector_opacity'],1.);self.assertLess(1-opening_style(59.99,True)['effector_opacity'],1e-6)
 def test_export_changes_only_the_index_not_original_data(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)
   for name in ('counts.csv','frame_000000.vtp','cells.pvd'):(p/name).write_text('original')
   hashes={f.name:digest(f) for f in p.iterdir()};(p/'cells.pvd').write_text('more real snapshots');self.assertEqual(set(verify_original_files(p,hashes)),{'counts.csv','frame_000000.vtp'});(p/'frame_000000.vtp').write_text('wrong geometry');self.assertRaises(ValueError,verify_original_files,p,hashes)
 def test_unexpected_cpp_export_site_is_not_patched(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/'src').mkdir();(root/'src/spatial_regrowth_main.cpp').write_text('different driver');self.assertRaisesRegex(ValueError,'Unexpected export predicate',compile_exporter,root,'dose',root)
class ExportDriverFormattingTests(unittest.TestCase):
 def test_compact_and_spaced_export_expressions_are_supported(self):
  for predicate,cadence in [('step%stride==0||step==steps','std::round(2./dt)'),
                            ('step % stride == 0 ||\n step == steps','std::round(2. / dt)')]:
   source='// untouched\nif ('+predicate+') { write(); }\nauto stride='+cadence+';'
   actual=patch_export_driver(source,'dose')
   self.assertIn('if (cartffront::dense_video_frame_due(step, steps, dt, stride)) { write(); }',actual)
   self.assertIn('auto stride=std::round(.25 / dt);',actual)
   self.assertIn('// untouched',actual)
 def test_ambiguous_predicates_and_changed_cadence_are_rejected(self):
  predicate='step % stride == 0 || step == steps'
  for source in (predicate+';'+predicate, predicate+';std::round(3. / dt)',
                 predicate+';std::round(2./dt);std::round(2./dt)'):
   self.assertRaises(ValueError,patch_export_driver,source,'dose')
 def test_antigen_export_does_not_change_its_stride(self):
  source='if (step%stride==0||step==steps) write(); auto stride=std::round(.25/dt);'
  result=patch_export_driver(source,'antigen')
  self.assertIn('std::round(.25/dt)',result)
  self.assertNotIn('step%stride',result)

if __name__=='__main__':unittest.main()
