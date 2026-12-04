import json
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
import campaign_runner as runner

class CampaignRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.exe=self.root/'engine';self.exe.write_text('fixed binary')
        self.out=self.root/'campaign';self.executions=[]
        def result(case):return dict(case=list(case),runtime_seconds=1)
        def execute(exe,out,*case):
            self.executions.append(case)
            folder=out/runner.case_name(case);folder.mkdir()
            for name in runner.FILES:(folder/name).write_text(json.dumps(list(case)))
            return result(case)
        self.addCleanup(patch.stopall)
        patch.object(runner,'execute',side_effect=execute).start()
        patch.object(runner,'inspect_case',side_effect=lambda folder,*case:result(case)).start()
        patch.object(runner,'complete_report',return_value={}).start()

    def test_case_budget_resume_reuses_completed_cases(self):
        first=runner.run_campaign(self.out,self.exe,[1000,1001],workers=4,max_cases=5)
        self.assertEqual(first['status'],'paused');self.assertEqual(first['verified_cases'],5)
        self.assertFalse((self.out/'report.md').exists())
        final=runner.run_campaign(self.out,self.exe,[1000,1001],workers=4,resume=True)
        self.assertEqual(final['status'],'complete');self.assertEqual(len(self.executions),48)
        self.assertEqual(len(set(self.executions)),48)
        self.assertEqual(final['sessions'][-1]['reused_cases'],5)

    def test_zero_wall_budget_starts_nothing(self):
        manifest=runner.run_campaign(self.out,self.exe,[1000,1001],wall_seconds=0)
        self.assertEqual(manifest['status'],'paused');self.assertEqual(self.executions,[])

    def test_corruption_is_rejected_not_silently_recomputed(self):
        runner.run_campaign(self.out,self.exe,[1000,1001],max_cases=1)
        checkpoint=json.loads(next((self.out/'checkpoints').glob('*.json')).read_text())
        (self.out/checkpoint['folder']/'counts.csv').write_text('corrupt')
        with self.assertRaises(ValueError):runner.run_campaign(self.out,self.exe,[1000,1001],resume=True)
        self.assertEqual(len(self.executions),1)
        self.assertEqual(json.loads((self.out/'manifest.json').read_text())['status'],'verification_failed')

    def test_changed_executable_or_design_requires_new_campaign(self):
        runner.run_campaign(self.out,self.exe,[1000,1001],max_cases=0)
        with self.assertRaises(ValueError):runner.run_campaign(self.out,self.exe,[1000,1002],resume=True)
        self.exe.write_text('new binary')
        with self.assertRaises(ValueError):runner.run_campaign(self.out,self.exe,[1000,1001],resume=True)

    def test_interrupted_attempt_is_preserved_and_retried(self):
        case=('dispersed','immediate',1,1000,.0125)
        runner.run_campaign(self.out,self.exe,[1000,1001],max_cases=0)
        old=self.out/'attempts'/runner.case_name(case)/'attempt_000001'
        old.mkdir(parents=True);(old/'partial.txt').write_text('preserve')
        manifest=runner.run_campaign(self.out,self.exe,[1000,1001],max_cases=1,resume=True)
        self.assertEqual(manifest['verified_cases'],1)
        self.assertEqual((old/'partial.txt').read_text(),'preserve')
        self.assertTrue((old.parent/'attempt_000002').is_dir())

    def test_two_coordinators_cannot_write_same_campaign(self):
        self.out.mkdir()
        with runner.coordinator_lock(self.out):
            with self.assertRaises(ValueError):
                with runner.coordinator_lock(self.out):pass

    def test_failure_preserves_successes_and_does_not_mark_complete(self):
        with patch.object(runner,'execute',side_effect=RuntimeError('engine failure')):
            with self.assertRaises(RuntimeError):
                runner.run_campaign(self.out,self.exe,[1000,1001],workers=1,max_cases=1)
        manifest=json.loads((self.out/'manifest.json').read_text())
        self.assertEqual(manifest['status'],'failed')
        self.assertEqual(manifest['verified_cases'],0)

if __name__=='__main__':unittest.main()
