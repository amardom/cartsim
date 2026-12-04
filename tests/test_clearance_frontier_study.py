import sys,itertools,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from clearance_frontier_study import analyze,SCALES,RATES,DTS

def fixture():
    rows=[]
    for scale,rate,seed,dt in itertools.product(SCALES,RATES,[1000,1001],DTS):
        # Analytic synthetic contrast: benefit=20-5*scale, no temporal error.
        kills=10 if rate==1 else 30-5*scale
        rows.append(dict(scale=scale,rate=rate,seed=seed,dt=dt,positive_killed=kills,
            geometry_sha256=str(seed),assignment_sha256=str(seed)))
    return rows

class FrontierTests(unittest.TestCase):
    def test_refinement_pair_rejects_invalid_steps_before_campaign_creation(self):
        from clearance_frontier_refinement import refinement_pair
        self.assertEqual(refinement_pair(.003125,.0015625),(.003125,.0015625))
        for pair in [(0,.1),(.1,.1),(.01,.02),(.1,float('nan')),(float('inf'),.01)]:
            with self.assertRaises(ValueError):refinement_pair(*pair)

    def test_numerical_target_is_strict_at_one_cell_boundary(self):
        rows=fixture()
        for row in rows:
            if row['dt']==DTS[0]:row['positive_killed']+=1
        _,numeric,_=analyze(rows,[1000,1001])
        self.assertTrue(all(not r['inside_target'] for r in numeric if r['contrast']=='killed_in_arm'))

    def test_paired_effect_sign_and_prescribed_delay_are_correct(self):
        contrasts,numeric,pairs=analyze(fixture(),[1000,1001])
        row=next(r for r in contrasts if r['scale']==2 and r['dt']==DTS[-1])
        self.assertEqual(row['gain_mean'],10);self.assertEqual(row['attenuation_mean'],10)
        self.assertEqual(row['full_removal_min'],12)
        self.assertEqual(row['fraction_baseline_gain_lost'],.5)
        self.assertTrue(all(r['inside_target'] for r in numeric))
    def test_missing_duplicate_or_unpaired_cases_cannot_be_reported(self):
        rows=fixture()
        for invalid in (rows[:-1],rows+[rows[0]]):
            with self.assertRaises(ValueError):analyze(invalid,[1000,1001])
        rows[0]['geometry_sha256']='wrong'
        with self.assertRaises(ValueError):analyze(rows,[1000,1001])
    def test_numerical_arm_failure_is_not_hidden_by_interaction_cancellation(self):
        rows=fixture()
        for row in rows:
            if row['dt']==DTS[0]:row['positive_killed']+=2
        _,numeric,_=analyze(rows,[1000,1001])
        self.assertTrue(all(r['inside_target'] for r in numeric if r['contrast']=='attenuation'))
        self.assertTrue(all(not r['inside_target'] for r in numeric if r['contrast']=='killed_in_arm'))
    def test_refined_pair_preserves_contrast_and_validates_timestep_order(self):
        rows=fixture()
        for row in rows:row['dt']=.00625 if row['dt']==DTS[0] else .003125
        contrasts,numeric,_=analyze(rows,[1000,1001],dts=(.00625,.003125))
        self.assertEqual({r['dt'] for r in contrasts},{.00625,.003125})
        self.assertTrue(all(r['inside_target'] for r in numeric))
        for pair in [(0,.1),(.01,.02),(.01,float('nan'))]:
            with self.assertRaises(ValueError):analyze(rows,[1000,1001],dts=pair)

    def test_no_positive_immediate_gain_means_no_defined_fraction(self):
        rows=fixture()
        for row in rows:
            if row['scale']==0:row['positive_killed']=10
        contrasts,_,_=analyze(rows,[1000,1001])
        self.assertTrue(all(r['fraction_baseline_gain_lost'] is None for r in contrasts))

if __name__=='__main__':unittest.main()
