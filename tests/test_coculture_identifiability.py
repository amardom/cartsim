import math, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from coculture_identifiability import history_statistics, conditional_estimates, log_likelihood

def event(t, kind, target):
    return dict(time_min=t, event=kind, effector_id=0, target_id=target)

class IdentifiabilityTests(unittest.TestCase):
    def fixture(self):
        return history_statistics([0, .5], 1, 2, 6,
               [event(1, 'encounter', 1), event(3, 'killing', 1), event(4, 'encounter', 0)])

    def test_integrated_risks_include_censoring_and_depletion(self):
        stats = self.fixture()
        self.assertEqual(stats['encounter_exposure'], 1.5)
        self.assertEqual(stats['contact_exposure_min'], 4)
        self.assertEqual(stats['recognition_weighted_exposure_min'], 1)
        estimates = conditional_estimates(stats)
        self.assertEqual(estimates['beta_volume_per_min']['estimate'], 2 / 1.5)
        self.assertEqual(estimates['kill_per_contact_min']['estimate'], 1)
        self.assertEqual(estimates['detach_per_contact_min']['estimate'], 0)

    def test_parameter_symmetry_is_exact_for_any_valid_path(self):
        stats = self.fixture()
        baseline = log_likelihood(stats, .8, 1.2, .7)
        for scale in (.1, .5, 2):
            self.assertAlmostEqual(baseline, log_likelihood(stats, .8, 1.2/scale, .7, scale), places=12)
        with self.assertRaises(ValueError): log_likelihood(stats, .8, 1, .7, 3)

    def test_zero_exposure_is_not_reported_as_estimated_zero(self):
        stats = history_statistics([1], 0, 1, 10, [])
        self.assertTrue(all(row['estimate'] is None for row in conditional_estimates(stats).values()))
        stats = history_statistics([1], 1, 1, 10, [])
        self.assertEqual(conditional_estimates(stats)['beta_volume_per_min']['estimate'], 0)
        self.assertIsNone(conditional_estimates(stats)['kill_per_contact_min']['estimate'])

    def test_likelihood_at_conditional_estimates_dominates_perturbations(self):
        stats = self.fixture()
        rates = [2/1.5, 1, 0]
        maximum = log_likelihood(stats, *rates)
        for i in range(3):
            altered = rates.copy(); altered[i] += .3
            self.assertLess(log_likelihood(stats, *altered), maximum)
        self.assertEqual(log_likelihood(stats, 0, 1, 1), -math.inf)

    def test_invalid_histories_cannot_generate_diagnostics(self):
        for events in ([event(1, 'killing', 0)], [event(1, 'encounter', 0), event(2, 'encounter', 0)],
                       [event(1, 'encounter', 0), event(2, 'killing', 0)]):
            with self.assertRaises(ValueError):history_statistics([0], 1, 1, 3, events)

if __name__ == '__main__': unittest.main()
