import csv,sys,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'python'))
from validate_coculture import validate,read
EXE=ROOT/'build-release/coculture_demo'
@unittest.skipUnless(EXE.exists(),'Build coculture_demo before integration tests')
class CocultureRunnerTests(unittest.TestCase):
    def run_case(self,parent,name,*args):
        folder=parent/name
        subprocess.run([str(EXE),str(folder),*args],check=True,capture_output=True)
        return folder
    def test_exports_replay_and_cadence_invariance(self):
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp);common=['--targets','12','--effectors','3','--null-count','3','--recognition','.25','--beta','100000','--duration','7.3']
            a=self.run_case(parent,'a',*common,'--sample','1');b=self.run_case(parent,'b',*common,'--sample','.17')
            self.assertEqual(validate(a)['killed'],validate(b)['killed'])
            for name in ('events.csv','targets.csv'):self.assertEqual((a/name).read_bytes(),(b/name).read_bytes())
            for left,right in zip(read(a/'effectors.csv'),read(b/'effectors.csv')):
                self.assertEqual(left['target_id'],right['target_id'])
                for key in ('free_min','engaged_min'):self.assertAlmostEqual(float(left[key]),float(right[key]),places=8)
    def test_controls_and_zero_duration(self):
        with tempfile.TemporaryDirectory() as temp:
            for i,args in enumerate([['--effectors','0'],['--targets','0'],['--beta','0'],['--kill','0'],['--recognition','0'],['--duration','0']]):
                folder=self.run_case(Path(temp),str(i),'--duration','2',*args) if '--duration' not in args else self.run_case(Path(temp),str(i),*args)
                self.assertEqual(validate(folder)['killed'],0)
    def test_corruption_and_overwrite_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=self.run_case(Path(temp),'case','--duration','2')
            self.assertNotEqual(subprocess.run([str(EXE),str(folder)],capture_output=True).returncode,0)
            counts=folder/'counts.csv';original=counts.read_text();rows=original.splitlines();fields=rows[-1].split(',');fields[1]='999';rows[-1]=','.join(fields);counts.write_text('\n'.join(rows)+'\n')
            with self.assertRaises(ValueError):validate(folder)
            counts.write_text(original);meta=(folder/'run.txt').read_text()
            (folder/'run.txt').write_text(meta.replace('sample_min=1','sample_min=0'))
            with self.assertRaises(ValueError):validate(folder)
            (folder/'run.txt').write_text(meta.replace('status=complete','status=incomplete'))
            with self.assertRaises(ValueError):validate(folder)
    def test_table_identity_order_and_measurement_separation(self):
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp);table=parent/'input.csv'
            header='target_id,source_id,recognition,cd19_value,cd19_unit\n'
            rows=['0,cell_A,0,100,MFI\n','1,cell_B,.25,0,MFI\n','2,cell_C,1,,\n']
            table.write_text(header+''.join(rows))
            common=['--target-table',str(table),'--effectors','2','--beta','1000000','--duration','5']
            a=self.run_case(parent,'a',*common);self.assertEqual(len(validate(a)['hashes']),6)
            table.write_text(header+''.join(reversed(rows)))
            b=self.run_case(parent,'b',*common);validate(b)
            for name in ('input_targets.csv','events.csv','targets.csv'):self.assertEqual((a/name).read_bytes(),(b/name).read_bytes())
            table.write_text(header+''.join(rows).replace('100,MFI','9000,relative_units').replace('.25,0,MFI','.25,777,relative_units'))
            c=self.run_case(parent,'c',*common);validate(c)
            for name in ('events.csv','targets.csv','counts.csv'):self.assertEqual((a/name).read_bytes(),(c/name).read_bytes())
            archive=a/'input_targets.csv';archive.write_text(archive.read_text().replace('cell_B,0.25','cell_B,0.5'))
            with self.assertRaises(ValueError):validate(a)
    def test_invalid_table_leaves_no_output_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp);table=parent/'bad.csv';table.write_text('bad header\n')
            result=subprocess.run([str(EXE),str(parent/'out'),'--target-table',str(table)],capture_output=True)
            self.assertNotEqual(result.returncode,0);self.assertFalse((parent/'out').exists())
    def test_class_report_retains_source_ids_and_empty_headers(self):
        from coculture_classes import write_report
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp)
            folder=self.run_case(parent,'case','--targets','3','--effectors','1','--null-count','1','--beta','1000000','--duration','3')
            report=write_report(folder,parent/'report')
            self.assertEqual(sum(row['initial_count'] for row in report['classes']),3)
            self.assertEqual([row['source_id'] for row in report['per_target']],['synthetic_0','synthetic_1','synthetic_2'])
            with self.assertRaises(FileExistsError):write_report(folder,parent/'report')
            empty=self.run_case(parent,'empty','--targets','0','--duration','0')
            self.assertEqual(write_report(empty,parent/'empty_report')['classes'],[])
            self.assertTrue((parent/'empty_report/classes.csv').read_text().startswith('initial_recognition,'))
    def test_full_visibility_reconstructs_complete_history_exposures(self):
        from coculture_observation import make_observation,observed_statistics
        from coculture_identifiability import history_statistics
        with tempfile.TemporaryDirectory() as temp:
            folder=self.run_case(Path(temp),'case','--targets','12','--effectors','3','--beta','1000000','--duration','25')
            full=history_statistics([1.]*12,3,1000000,25,read(folder/'events.csv'))
            observed=observed_statistics(make_observation(folder,1.))
            self.assertEqual(full['counts'],observed['counts'])
            for key in ('encounter_exposure','contact_exposure_min','recognition_weighted_exposure_min'):
                self.assertAlmostEqual(full[key],observed[key],places=9)
            self.assertEqual(observed['observed_duration_min'],25)
if __name__=='__main__':unittest.main()
