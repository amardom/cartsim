import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from render_antigen_patch import split_survivors,survival_label,playback_indices,frame_repetitions
class AntigenResidualPresentationTests(unittest.TestCase):
 def test_single_A_partition_is_policy_specific(self):
  result=split_survivors([37,50,35,50],[50,50,50,50],'A');self.assertEqual(result['uncovered_alive'],100);self.assertEqual(result['recognizable_alive'],72);self.assertEqual(result['initial_recognizable'],100);self.assertEqual(result['total_alive'],172)
 def test_single_B_uses_different_eligible_classes(self):
  result=split_survivors([50,35,36,50],[50,50,50,50],'B');self.assertEqual(result['recognizable_alive'],71);self.assertEqual(result['uncovered_alive'],100)
 def test_OR_denominator_prevents_misleading_absolute_comparison(self):
  result=split_survivors([34.875,35.125,34.625,50],[50,50,50,50],'OR');self.assertEqual(result['initial_recognizable'],150);self.assertEqual(result['recognizable_alive'],104.625);self.assertEqual(result['uncovered_alive'],50);self.assertAlmostEqual(result['recognizable_survival_fraction'],.6975);self.assertEqual(result['total_alive'],154.625)
 def test_absent_recognizable_class_has_no_fraction(self):
  result=split_survivors([200,0,0,0],[200,0,0,0],'B');self.assertIsNone(result['recognizable_survival_fraction']);self.assertIn('none initially',survival_label(0,0))
 def test_invalid_or_impossible_class_counts_rejected(self):
  for alive in ([51,50,50,50],[-1,50,50,50],[float('nan'),0,0,0],[1,2]):
   with self.subTest(alive=alive):self.assertRaises(ValueError,split_survivors,alive,[50,50,50,50],'OR')
  self.assertRaises(ValueError,split_survivors,[0,0,0,0],[50,50,50,50],'AND')
 def test_grouping_never_mutates_source_counts(self):
  alive=np.array([37.,50.,35.,50.]);before=alive.copy();initial=np.array([50.,50.,50.,50.]);split_survivors(alive,initial,'A');np.testing.assert_array_equal(alive,before);np.testing.assert_array_equal(initial,[50,50,50,50])
 def test_refined_timeline_covers_full_study_and_fixed_duration(self):
  indices=playback_indices(481);self.assertEqual((indices[0],indices[-1]),(0,480));self.assertEqual(indices,sorted(set(indices)));self.assertEqual(sum(frame_repetitions(i,480,i*.25) for i in indices),363)
 def test_late_playback_keeps_original_cadence(self):
  for i in playback_indices(481):
   if i*.25>20:self.assertEqual(frame_repetitions(i,480,i*.25),48 if i==480 else 1)
if __name__=='__main__':unittest.main()
