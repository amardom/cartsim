import csv,math,subprocess,sys,tempfile,unittest,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from coculture_identifiability import history_statistics,conditional_estimates,log_likelihood
from validate_antigen_patch import validate
from validate_coculture import read
class DimensionalInferenceTests(unittest.TestCase):
 def events(self,scale=1):
  return [dict(time_min=t*scale,event=kind,effector_id=0,target_id=0) for t,kind in [(0.5,'encounter'),(1.5,'separation'),(2,'encounter'),(4,'killing')]]
 def test_time_units_transform_likelihood_density_and_estimates(self):
  a=history_statistics([.5],1,1000,5,self.events());b=history_statistics([.5],1,1000,40,self.events(8));fa,fb=conditional_estimates(a),conditional_estimates(b)
  for name in fa:self.assertAlmostEqual(fa[name]['estimate']/8,fb[name]['estimate'])
  self.assertAlmostEqual(log_likelihood(b,100/8,.75/8,.5/8),log_likelihood(a,100,.75,.5)-4*math.log(8),places=12)
 def test_volume_units_preserve_likelihood_and_scale_beta_only(self):
  a=history_statistics([.5],1,1000,5,self.events());b=history_statistics([.5],1,8000,5,self.events());self.assertAlmostEqual(log_likelihood(a,100,.75,.5),log_likelihood(b,800,.75,.5),places=12)
  self.assertAlmostEqual(conditional_estimates(b)['beta_volume_per_min']['estimate'],8*conditional_estimates(a)['beta_volume_per_min']['estimate'])
class ExportGeometryCorruptionTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.exe=Path(__file__).resolve().parents[1]/'build/antigen_patch_demo'
  if not cls.exe.exists():raise unittest.SkipTest('Build antigen_patch_demo first')
 def create(self,p):subprocess.run([str(self.exe),str(p),'OR','7300','107300','.05','1','1'],check=True,capture_output=True,text=True)
 def test_corrupted_alive_target_radius_is_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.create(p);frame=p/'frame_000000.vtp';tree=ET.parse(frame);array=tree.find("./PolyData/Piece/PointData/DataArray[@Name='radius_um']");values=array.text.split();values[0]='4';array.text=' '.join(values);tree.write(frame)
   with self.assertRaisesRegex(ValueError,'radius'):validate(p)
 def test_outside_count_must_match_exported_positions(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'case';self.create(p);rows=read(p/'counts.csv');rows[0]['outside_initial_box']='1'
   with (p/'counts.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
   with self.assertRaisesRegex(ValueError,'outside'):validate(p)
if __name__=='__main__':unittest.main()
