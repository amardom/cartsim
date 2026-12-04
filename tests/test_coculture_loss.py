import sys,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'python'))
from validate_coculture_growth import validate
EXE=ROOT/'build-release/coculture_demo'

@unittest.skipUnless(EXE.exists(),'Build coculture_demo first')
class LossIntegrationTests(unittest.TestCase):
    def test_free_effector_loss_and_time_budget_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'case'
            subprocess.run([str(EXE),str(out),'--targets','0','--effectors','4','--loss','1','--duration','30'],check=True,capture_output=True)
            self.assertEqual(validate(out)['alive_effectors'],0)
            effectors=out/'effectors.csv';text=effectors.read_text();lines=text.splitlines();fields=lines[-1].split(',');fields[-2]='1';lines[-1]=','.join(fields);effectors.write_text('\n'.join(lines)+'\n')
            with self.assertRaises(ValueError):validate(out)

    def test_growth_and_loss_cadence_and_unsupported_inference(self):
        from validate_coculture import validate as fixed
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp)
            for name,step in [('a','1'),('b','.3')]:
                subprocess.run([str(EXE),str(parent/name),'--targets','10','--effectors','3','--beta','1000000','--division','.05','--loss','.2','--duration','20','--sample',step],check=True,capture_output=True)
                validate(parent/name)
            for name in ('events.csv','targets.csv'):self.assertEqual((parent/'a'/name).read_bytes(),(parent/'b'/name).read_bytes())
            with self.assertRaises(ValueError):fixed(parent/'a')
