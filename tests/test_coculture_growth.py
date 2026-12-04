import sys,tempfile,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'python'))
from validate_coculture_growth import validate
EXE=ROOT/'build-release/coculture_demo'

@unittest.skipUnless(EXE.exists(),'Build coculture_demo first')
class GrowthIntegrationTests(unittest.TestCase):
    def test_lineage_replay_cadence_and_fixed_model_rejection(self):
        from validate_coculture import validate as fixed
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp)
            for name,sample in [('a','1'),('b','.3')]:
                subprocess.run([str(EXE),str(parent/name),'--targets','5','--effectors','2','--beta','1000000','--division','.2','--duration','10','--sample',sample],check=True,capture_output=True)
                validate(parent/name)
            for name in ('events.csv','targets.csv'):self.assertEqual((parent/'a'/name).read_bytes(),(parent/'b'/name).read_bytes())
            with self.assertRaises(ValueError):fixed(parent/'a')
            final=parent/'a/targets.csv';text=final.read_text();lines=text.splitlines();fields=lines[-1].split(',');fields[5]='999';lines[-1]=','.join(fields);final.write_text('\n'.join(lines)+'\n')
            with self.assertRaises(ValueError):validate(parent/'a')

    def test_cap_does_not_write_complete_status(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'case'
            process=subprocess.run([str(EXE),str(out),'--targets','1','--effectors','0','--division','10','--max-targets','1'],capture_output=True)
            self.assertNotEqual(process.returncode,0);self.assertFalse((out/'run.txt').exists())
