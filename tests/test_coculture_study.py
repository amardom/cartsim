import itertools,sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from coculture_study import PROFILES,BETAS,KILLS,METRICS,analyze,execute

def fixture():
    return [dict(profile=p,beta=b,kill=k,seed=s,**{m:100-2*b-3*k+s%2 for m in METRICS})
            for p,b,k,s in itertools.product(PROFILES,BETAS,KILLS,[2000,2001])]

class ControlledStudyTests(unittest.TestCase):
    def test_paired_contrast_sign_and_conditional_factor_are_correct(self):
        result=analyze(fixture(),[2000,2001])
        self.assertEqual(len(result),96)
        for row in result:
            expected=9 if row['contrast']=='kill_1_to_4' else 6
            self.assertEqual(row['mean'],expected)
            self.assertEqual(row['ci95_low'],expected)
            self.assertEqual(row['ci95_high'],expected)

    def test_incomplete_or_duplicate_design_is_rejected(self):
        rows=fixture()
        for invalid in (rows[:-1],rows+[rows[0]]):
            with self.assertRaises(ValueError):analyze(invalid,[2000,2001])

class CheckpointTests(unittest.TestCase):
    @unittest.skipUnless((Path(__file__).resolve().parents[1]/'build-release/coculture_demo').exists(),'Build coculture_demo first')
    def test_reuse_revalidates_outputs_and_rejects_corruption(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp);case=('reference',1.,1.,2000)
            first=execute(root/'build-release/coculture_demo',out,case)
            self.assertEqual(execute(root/'build-release/coculture_demo',out,case),first)
            checkpoints=list(out.glob('cases/*/complete.json'));self.assertEqual(len(checkpoints),1)
            folder=checkpoints[0].parent/'attempt_000001'
            counts=folder/'counts.csv';counts.write_text(counts.read_text()+'corrupt\n')
            with self.assertRaises((ValueError,TypeError)):execute(root/'build-release/coculture_demo',out,case)

if __name__=='__main__' :unittest.main()
