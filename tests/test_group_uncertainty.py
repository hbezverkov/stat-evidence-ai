"""SE-08: every rate shows its uncertainty, and small groups are marked."""
import unittest

from support import audit_rows, customer


def campaign(yes, no, unknown=0, channel='email'):
    answers = ['yes']*yes + ['no']*no + ['']*unknown
    return [customer(f'{channel}{i}', answer, channel=channel) for i, answer in enumerate(answers)]


def group(report, label):
    return next(g for g in report['groups']['channel'] if g['group'] == label)


class GroupUncertainty(unittest.TestCase):
    def test_wilson_interval_uses_known_outcomes_only(self):
        """Statsmodels 0.14.6: proportion_confint(30, 100, method='wilson')."""
        report = audit_rows(*campaign(30, 70, unknown=50))
        for summary in (report['overall'], group(report, 'email')):
            low, high = summary['observed_rate_wilson_95']
            self.assertAlmostEqual(low, 0.21894885294932756, places=12)
            self.assertAlmostEqual(high, 0.39584854633346667, places=12)

    def test_no_interval_without_known_outcomes(self):
        report = audit_rows(*campaign(0, 0, unknown=3))
        self.assertIsNone(group(report, 'email')['observed_rate_wilson_95'])

    def test_groups_below_thirty_known_outcomes_are_marked(self):
        report = audit_rows(*campaign(10, 19, unknown=5, channel='email'), *campaign(10, 20, channel='SMS'))
        self.assertTrue(group(report, 'email')['small_group'])
        self.assertFalse(group(report, 'SMS')['small_group'])

    def test_notes_count_small_groups_and_warn_about_many_comparisons(self):
        report = audit_rows(*campaign(10, 19, channel='email'), *campaign(10, 20, channel='SMS'))
        small, comparisons = report['group_notes']
        self.assertIn('1 group has fewer than 30 known outcomes', small)
        self.assertIn('increases false positives', comparisons)

    def test_notes_use_the_plural(self):
        report = audit_rows(*campaign(1, 1, channel='email'), *campaign(1, 1, channel='SMS'))
        self.assertIn('4 groups have fewer than 30 known outcomes', report['group_notes'][0])

    def test_one_large_group_per_column_needs_no_notes(self):
        self.assertEqual(audit_rows(*campaign(15, 15))['group_notes'], [])

    def test_file_without_rows_has_no_notes(self):
        self.assertEqual(audit_rows()['group_notes'], [])

    def test_withheld_rates_have_no_notes(self):
        self.assertEqual(audit_rows(customer('C1'), customer('C1'))['group_notes'], [])


if __name__ == '__main__':
    unittest.main()
