import sys,unittest,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from signal_tracking import detect_objects,associate

class SignalProposalTests(unittest.TestCase):
    def test_centroid_and_size_are_known_for_synthetic_object(self):
        a=np.zeros((12,12,12));a[3:6,4:7,5:8]=100
        rows=detect_objects(a,50,sigma=0,min_voxels=20,max_voxels=30)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['voxels'],27)
        self.assertEqual(rows[0]['position_zyx'],[4,5,6])

    def test_missing_and_ambiguous_detections_are_not_forced(self):
        candidate=lambda x:dict(position_zyx=[0,0,x],label=x,voxels=1)
        self.assertEqual(associate([0,0,0],[candidate(20)])['status'],'not_detected')
        self.assertEqual(associate([0,0,0],[candidate(4),candidate(5)])['status'],'ambiguous')
        self.assertEqual(associate([0,0,0],[candidate(4),candidate(8)])['status'],'candidate')

    def test_fixed_threshold_can_miss_visible_low_signal(self):
        a=np.ones((5,5,5))*100
        self.assertEqual(detect_objects(a,200,sigma=0,min_voxels=1),[])
        self.assertEqual(len(detect_objects(a,50,sigma=0,min_voxels=1)),1)

    def test_invalid_data_cannot_produce_proposals(self):
        with self.assertRaises(ValueError):detect_objects(np.ones((3,3)),1)
        with self.assertRaises(ValueError):associate([0,0,float('nan')],[])
