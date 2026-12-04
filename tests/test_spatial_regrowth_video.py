import json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
import vtk
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from render_spatial_regrowth import check_campaign,GrowthScene,text
class SpatialGrowthVideoTests(unittest.TestCase):
 def test_numeric_plot_labels_render(self):
  from PIL import Image,ImageDraw
  im=Image.new('RGB',(100,50));text(ImageDraw.Draw(im),(0,0),720,16)
 def test_verification_cannot_be_presented_as_pilot(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'manifest.json').write_text(json.dumps({'status':'complete','mode':'verification'}));self.assertRaises(ValueError,check_campaign,p)
 def test_failed_campaign_cannot_render(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'manifest.json').write_text(json.dumps({'status':'failed','mode':'pilot'}));self.assertRaises(ValueError,check_campaign,p)
 def test_missing_lost_effector_breaks_trail_without_inventing_positions(self):
  scene=GrowthScene(vtk.vtkRenderer(),[])
  def f(t,has):
   xyz=np.array([[20.,0,0]]) if has else np.empty((0,3));n=len(xyz)
   arrays={'cell_id':np.array([1000000000]) if has else np.array([]),'cell_type':np.ones(n),'cell_state':np.zeros(n),'radius_um':np.full(n,3.)}
   return (t,xyz,arrays,{})
  self.assertEqual(scene.update([f(0,True),f(2,False)],1),0);self.assertEqual(scene.groups[3].GetNumberOfPoints(),0);self.assertEqual(scene.trails.GetNumberOfPoints(),0)
 def test_live_offscreen_effector_is_counted(self):
  scene=GrowthScene(vtk.vtkRenderer(),[]);arrays={'cell_id':np.array([1000000000]),'cell_type':np.array([1]),'cell_state':np.array([0]),'radius_um':np.array([3.])}
  self.assertEqual(scene.update([(0,np.array([[300.,0,0]]),arrays,{})],0),1);self.assertEqual(scene.groups[3].GetNumberOfPoints(),0)
if __name__=='__main__':unittest.main()
