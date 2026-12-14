"""SE-02 and SE-03: the A/B report gives an interval for the difference at any size.

Expected values come from SciPy 1.17.0 and Statsmodels 0.14.6, not from this engine.
"""
import json
import math
import subprocess
import sys
import unittest
from fractions import Fraction

from support import ENGINE_PATH, engine, run_cli


def compare(a, na, b, nb):
    return engine.compare(a, na, b, nb, independent_units=True)


class DifferenceInterval(unittest.TestCase):
    # a, total a, b, total b, lower and upper endpoint in percentage points
    STATSMODELS_NEWCOMBE = (
        (20, 100, 30, 100, -2.0249362153, 21.6734354018),
        (40, 100, 55, 100, 1.1723935320, 28.0448521011),
        (0, 10, 2, 10, -11.2353102612, 50.9837528463),
        (0, 10, 0, 10, -27.7532799863, 27.7532799863),
        (10, 10, 0, 10, -100.0, -60.7509350431),
    )

    def test_matches_statsmodels(self):
        for a, na, b, nb, expected_low, expected_high in self.STATSMODELS_NEWCOMBE:
            with self.subTest(table=(a, na, b, nb)):
                low, high = compare(a, na, b, nb)['difference_ci_95_percentage_points']
                self.assertAlmostEqual(low, expected_low, places=9)
                self.assertAlmostEqual(high, expected_high, places=9)

    def test_swapping_the_arms_mirrors_the_interval(self):
        low, high = compare(21, 90, 34, 110)['difference_ci_95_percentage_points']
        swapped_low, swapped_high = compare(34, 110, 21, 90)['difference_ci_95_percentage_points']
        self.assertAlmostEqual(swapped_low, -high)
        self.assertAlmostEqual(swapped_high, -low)


class LargeSampleTest(unittest.TestCase):
    def setUp(self):
        self.report = compare(1200, 24000, 1320, 24000)

    def test_ordinary_web_test_gets_rates_lift_and_interval(self):
        self.assertEqual((self.report['a']['rate'], self.report['b']['rate']), (0.05, 0.055))
        self.assertAlmostEqual(self.report['relative_lift'], 0.1)
        low, high = self.report['difference_ci_95_percentage_points']
        self.assertAlmostEqual(low, 0.1009216244, places=9)
        self.assertAlmostEqual(high, 0.8994205008, places=9)

    def test_pooled_z_test_matches_statsmodels(self):
        test = self.report['significance_test']
        self.assertEqual(test['method'], 'pooled_two_proportion_z')
        self.assertAlmostEqual(test['z'], 2.45579079027074, places=9)
        self.assertAlmostEqual(test['two_sided_p'], 0.01405749691017708, places=12)

    def test_pooled_z_test_with_unequal_arms_matches_statsmodels(self):
        test = compare(300, 6000, 1010, 18000)['significance_test']
        self.assertAlmostEqual(test['z'], 1.8046159140446223, places=9)
        self.assertAlmostEqual(test['two_sided_p'], 0.07113480603631793
, places=12)

    def test_fisher_field_is_empty_when_fisher_was_not_used(self):
        self.assertIsNone(self.report['fisher_two_sided_p'])

    def test_negative_difference_gives_negative_z_and_the_same_p_value(self):
        test = compare(1320, 24000, 1200, 24000)['significance_test']
        self.assertAlmostEqual(test['z'], -2.45579079027074, places=9)
        self.assertAlmostEqual(test['two_sided_p'], 0.01405749691017708, places=12)

    def test_report_is_valid_json_from_the_command_line(self):
        status, stdout, _ = run_cli('ab', '--a-success', 1200, '--a-total', 24000, '--b-success', 1320,
                                    '--b-total', 24000, '--independent-units')
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(stdout)['significance_test']['method'], 'pooled_two_proportion_z')


class ChoiceOfTest(unittest.TestCase):
    def assert_method(self, expected, *table):
        self.assertEqual(compare(*table)['significance_test']['method'], expected)

    def test_exact_test_up_to_10000_units(self):
        self.assert_method('fisher_exact', 500, 5000, 550, 5000)

    def test_large_sample_test_from_10001_units(self):
        self.assert_method('pooled_two_proportion_z', 500, 5000, 550, 5001)

    def test_large_sample_test_needs_10_expected_successes_in_each_arm(self):
        self.assert_method('pooled_two_proportion_z', 10, 6000, 10, 6000)
        self.assert_method('fisher_exact', 9, 6000, 10, 6000)

    def test_large_sample_test_needs_10_expected_failures_in_each_arm(self):
        self.assert_method('fisher_exact', 5990, 6000, 5999, 6000)

    def test_condition_uses_the_smaller_arm(self):
        self.assert_method('fisher_exact', 2, 100, 500, 10000)

    def test_rare_events_in_a_large_test_match_scipy(self):
        report = compare(3, 20000, 12, 20000)
        self.assertAlmostEqual(report['significance_test']['two_sided_p'], 0.03512292897196181, places=12)
        self.assertEqual(report['fisher_two_sided_p'], report['significance_test']['two_sided_p'])

    def test_no_events_at_all_gives_no_evidence_of_a_difference(self):
        self.assertAlmostEqual(compare(0, 6000, 0, 6000)['significance_test']['two_sided_p'], 1.0)

    def test_reason_for_the_choice_is_stated(self):
        for table, phrase in (((20, 100, 30, 100), '10,000 units or fewer'),
                              ((1200, 24000, 1320, 24000), 'at least 10 expected'),
                              ((3, 20000, 12, 20000), 'fewer than 10 expected')):
            with self.subTest(table=table):
                self.assertIn(phrase, compare(*table)['significance_test']['reason'])

    def test_exact_test_is_described_as_conservative(self):
        self.assertIn('conservative', compare(20, 100, 30, 100)['significance_test']['reason'])


class BorderlineEvidence(unittest.TestCase):
    def is_flagged(self, *table):
        return any('borderline' in limitation for limitation in compare(*table)['limitations'])

    def test_flagged_when_interval_excludes_zero_but_test_is_not_significant(self):
        self.assertTrue(self.is_flagged(21, 100, 34, 100))

    def test_flagged_for_a_negative_difference_too(self):
        self.assertTrue(self.is_flagged(34, 100, 21, 100))

    def test_not_flagged_when_interval_and_test_agree(self):
        self.assertFalse(self.is_flagged(20, 100, 30, 100))
        self.assertFalse(self.is_flagged(1200, 24000, 1320, 24000))



class ComputationalLimits(unittest.TestCase):
    """F-17: one visitor against a million took 13 s, and larger tables did not finish."""

    def test_lopsided_samples_finish_quickly(self):
        counts = ('--a-success', 1, '--a-total', 1, '--b-success', 49_999_999, '--b-total', 99_999_999)
        run = subprocess.run([sys.executable, '-B', str(ENGINE_PATH), 'ab', *map(str, counts),
                              '--independent-units'], capture_output=True, text=True, timeout=20)
        test = json.loads(run.stdout)['significance_test']
        self.assertEqual((test['method'], test['two_sided_p']), ('fisher_exact', 1.0))

    def test_totals_above_the_tested_range_are_refused(self):
        compare(1, 50_000_000, 1, 50_000_000)
        with self.assertRaisesRegex(ValueError, '100,000,000'):
            compare(1, 50_000_000, 1, 50_000_001)

    def test_exact_test_reads_the_table_by_arm_or_by_outcome(self):
        """Each margin is the smallest once. Expected values: exact fractions from the definition."""
        for table in ((3, 40, 2, 50), (3, 5, 20, 60), (38, 40, 47, 50), (20, 60, 3, 5)):
            a, na, b, nb = table
            total, successes = na + nb, a + b
            weights = {x: math.comb(successes, x)*math.comb(total - successes, na - x)
                       for x in range(max(0, successes - nb), min(na, successes) + 1)}
            expected = Fraction(sum(w for w in weights.values() if w <= weights[a]), math.comb(total, na))
            self.assertEqual(engine.fisher(*table), float(expected))


if __name__ == '__main__':
    unittest.main()
