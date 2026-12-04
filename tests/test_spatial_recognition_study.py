import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from spatial_recognition_study import cohort_endpoints,analyze

class SpatialRecognitionTests(unittest.TestCase):
    def test_removed_positive_counts_as_killed_and_empty_central_fraction_is_undefined(self):
        maps=[dict(cell_id='0',recognition='0',x_um='0',y_um='0',z_um='0'),
              dict(cell_id='1',recognition='1',x_um='40',y_um='0',z_um='0')]
        end=[dict(cell_id='0',recognition='0',state='alive'),dict(cell_id='1',recognition='1',state='removed')]
        result=cohort_endpoints(maps,end)
        self.assertEqual(result['positive_killed_fraction'],1)
        self.assertIsNone(result['central_positive_killed_fraction'])
    def test_null_death_and_missing_or_duplicate_ids_rejected(self):
        maps=[dict(cell_id='0',recognition='0',x_um='0',y_um='0',z_um='0')]
        dead=[dict(cell_id='0',recognition='0',state='dead')]
        for end in [dead,[],dead+dead]:
            with self.assertRaises(ValueError):cohort_endpoints(maps,end)
    def test_incomplete_campaign_cannot_generate_contrasts(self):
        with self.assertRaises(ValueError):analyze([], [1000,1001])

if __name__=='__main__':unittest.main()
