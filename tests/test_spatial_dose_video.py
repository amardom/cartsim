import copy,sys,tempfile,unittest
from pathlib import Path
import numpy as np
import vtk
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from prepare_spatial_dose_video import select_seed,verify_core,PANELS
from render_spatial_dose import playback_indices,repetitions,stage,opening_style,apply_opening_style
from render_spatial_regrowth import GrowthScene
from study_support import digest
class SpatialDoseVideoTests(unittest.TestCase):
 def rows(self):
  return [{'condition':c,'seed':seed,'dt':dt,'classification':{'outcome':'regrowth_after_response' if c=='dose_200_loss' else 'extinction_without_regrowth' if c=='dose_400_retained' else 'residual_without_observed_regrowth'}} for seed in (7401,7400) for c in PANELS for dt in (.1,.05)]
 def test_selection_is_lowest_qualifying_seed_not_input_order(self):self.assertEqual(select_seed(self.rows()),(7400,[7400,7401]))
 def test_regrowth_must_qualify_at_both_timesteps(self):
  rows=self.rows();next(r for r in rows if r['seed']==7400 and r['condition']=='dose_200_loss' and r['dt']==.1)['classification']['outcome']='residual_without_observed_regrowth';self.assertEqual(select_seed(rows),(7401,[7401]))
 def test_no_eligible_case_fails_without_relaxing_rule(self):
  rows=self.rows()
  for r in rows:
   if r['condition']=='dose_200_loss':r['classification']['outcome']='no_initial_response'
  self.assertRaises(ValueError,select_seed,rows)
 def test_frame_rerun_must_match_core_bytes(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);f=p/'counts.csv';f.write_text('original');source={'audit':{'hashes':{'counts.csv':digest(f)}}};self.assertEqual(verify_core(p,source),['counts.csv']);f.write_text('altered');self.assertRaises(ValueError,verify_core,p,source)
 def test_timeline_is_monotone_complete_and_duration_fixed(self):
  indices=playback_indices();self.assertEqual(indices,sorted(set(indices)));self.assertEqual((indices[0],indices[-1]),(0,360));self.assertTrue({72,180,360}.issubset(indices));self.assertEqual(sum(repetitions(i) for i in indices),533)
 def test_regrowth_badge_requires_confirmation_not_onset(self):
  result={'classification':{'extinction_time_min':None,'response_time_min':2,'regrowth_confirmed_min':22}}
  self.assertEqual(stage(1,result),'INITIAL ELIMINATION');self.assertIn('residual',stage(21,result));self.assertIn('CONFIRMED REGROWTH',stage(22,result))
 def test_censored_residual_is_not_labelled_extinction(self):
  result={'classification':{'extinction_time_min':None,'response_time_min':2,'regrowth_confirmed_min':None}};self.assertIn('residual',stage(720,result))
 def test_trails_include_effectors_above_original_twenty(self):
  scene=GrowthScene(vtk.vtkRenderer(),[],80);arrays={'cell_id':np.array([1000000055]),'cell_type':np.array([1]),'cell_state':np.array([0]),'radius_um':np.array([3.])};frames=[(0,np.array([[0.,0,0]]),arrays,{}),(2,np.array([[1.,0,0]]),arrays,{})];scene.update(frames,1);self.assertEqual(scene.trails.GetNumberOfPoints(),2)
 def test_opening_slows_but_later_timing_is_preserved(self):
  self.assertEqual(sum(repetitions(i) for i in range(11)),126)
  for i in playback_indices():
   if i>30:self.assertEqual(repetitions(i),48 if i==360 else 2 if i<=240 else 1)
 def test_opacity_returns_to_original_without_changing_geometry(self):
  self.assertEqual(opening_style(60),{'effector_opacity':1.,'trail_opacity':.35})
  self.assertLess(opening_style(0)['effector_opacity'],opening_style(40)['effector_opacity'])
  scene=GrowthScene(vtk.vtkRenderer(),[],1);arrays={'cell_id':np.array([1000000000]),'cell_type':np.array([1]),'cell_state':np.array([0]),'radius_um':np.array([3.])};xyz=np.array([[1.,2.,3.]])
  scene.update([(0,xyz,arrays,{})],0);poly=scene.groups[3];point=poly.GetPoint(0);radius=poly.GetPointData().GetArray('radius').GetValue(0)
  apply_opening_style(scene,0);self.assertEqual(poly.GetPoint(0),point);self.assertEqual(poly.GetPointData().GetArray('radius').GetValue(0),radius);self.assertEqual(poly.GetNumberOfPoints(),1)
  apply_opening_style(scene,60);self.assertEqual(scene.group_actors[3].GetProperty().GetOpacity(),1.);self.assertEqual(scene.trail_actor.GetProperty().GetOpacity(),.35)
if __name__=='__main__':unittest.main()
