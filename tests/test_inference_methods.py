"""V3-R-17, M3: the computations of estimation and inference for one mean, two independent means (Welch),
paired means and one proportion. References: exact fractions and 50-digit square roots written here; the
worked examples of NIST sections 7.2.2, 7.2.4 and 7.2.4.1 to the digits they print; and values from SciPy 1.17.0
and Statsmodels 0.14.6, recorded once with their calls. docs/validation compares the engine with SciPy over
many generated samples."""
import math
import unittest
from decimal import Decimal, localcontext
from fractions import Fraction

import support  # noqa: F401  makes the engine importable
from statevidence.exact_numbers import read_decimal
from statevidence.inference_methods import (
    EXACT_TEST_MAX_TRIALS, Refusal, Sample, check_counts, one_mean, one_proportion, welch, wilson_interval)

WAFERS = (50, 48, 44, 56, 61, 52, 53, 55, 67, 51)  # NIST 7.2.2: particle counts of ten wafers
FIRST = (12.1, 13.4, 11.8, 14.2, 12.9, 13.7)
SECOND = (10.2, 11.9, 10.8, 12.4, 11.1, 10.5, 11.7, 12.0)
BEFORE = (72, 68, 75, 80, 66, 71, 77, 74)
AFTER = (70, 67, 71, 78, 66, 68, 75, 70)
ALPHA = 0.05


def sample(values):
    return Sample.from_readings([read_decimal(str(value), 'decimal_point') for value in values])


def root(fraction):
    """A square root to 50 digits, rounded to the nearest double: a reference that shares no code with the engine."""
    with localcontext() as context:
        context.prec = 50
        return float((Decimal(fraction.numerator) / Decimal(fraction.denominator)).sqrt())


class ExactSample(unittest.TestCase):
    def test_mean_and_variance_are_exact_fractions(self):
        wafers = sample(WAFERS)
        self.assertEqual((wafers.n, wafers.mean, wafers.variance), (10, Fraction(537, 10), Fraction(3881, 90)))

    def test_a_summary_is_read_as_the_decimals_written(self):
        summary = Sample.from_summary(195, 9.26146, 0.022789)
        self.assertEqual((summary.n, summary.mean, summary.variance),
                         (195, Fraction('9.26146'), Fraction('0.022789') ** 2))

    def test_a_summary_needs_a_whole_count_and_a_standard_deviation_of_zero_or_more(self):
        for n, mean, deviation in ((10.0, 1, 1), (True, 1, 1), (10, 1, -0.5), (10, math.inf, 1), (10, 'x', 1),
                                   (10, 1, math.nan), (-1, 1, 1)):
            with self.subTest(n=n, mean=mean, deviation=deviation), self.assertRaises(ValueError):
                Sample.from_summary(n, mean, deviation)


class OneMean(unittest.TestCase):
    def test_nist_7_2_2_wafer_example(self):
        """NIST prints a mean of 53.7, a standard deviation of 6.567, t = 1.782 with 9 degrees of freedom."""
        result = one_mean(sample(WAFERS), 50, 'two_sided', ALPHA)
        self.assertEqual(result['estimate'], 53.7)
        self.assertEqual(result['degrees_of_freedom'], 9)
        self.assertEqual(result['statistic'], root(Fraction(12321, 3881)))  # t squared is 10 * 3.7**2 / (3881 / 90)
        self.assertEqual(round(result['statistic'], 3), 1.782)
        self.assertEqual(round(result['critical_value'], 3), 2.262)
        self.assertEqual(result['standard_error'], root(Fraction(3881, 900)))
        self.assertAlmostEqual(result['p_value'], 0.10847290878263144, delta=1e-12 * 0.11)  # scipy ttest_1samp
        self.assertEqual(result['interval']['sides'], 'two_sided')
        self.assertAlmostEqual(result['interval']['lower'], 49.00242913029366, delta=1e-12 * 50)
        self.assertAlmostEqual(result['interval']['upper'], 58.39757086970634, delta=1e-12 * 58)

    def test_one_sided_tests_give_one_bound(self):
        greater = one_mean(sample(WAFERS), 50, 'greater', ALPHA)
        less = one_mean(sample(WAFERS), 50, 'less', ALPHA)
        self.assertAlmostEqual(greater['p_value'], 0.05423645439131572, delta=1e-12 * 0.05)
        self.assertAlmostEqual(less['p_value'], 0.9457635456086843, delta=1e-12)
        self.assertEqual((greater['interval']['sides'], greater['interval']['upper']), ('lower_bound', None))
        self.assertAlmostEqual(greater['interval']['lower'], 49.89337769499791, delta=1e-12 * 50)
        self.assertEqual((less['interval']['sides'], less['interval']['lower']), ('upper_bound', None))
        self.assertAlmostEqual(less['interval']['upper'], 57.5066223050021, delta=1e-12 * 58)

    def test_without_a_null_value_only_the_interval_is_given(self):
        result = one_mean(sample(WAFERS), None, 'two_sided', ALPHA)
        self.assertEqual((result['statistic'], result['p_value'], result['p_value_not_available']), (None, None, None))
        self.assertAlmostEqual(result['interval']['lower'], 49.00242913029366, delta=1e-12 * 50)

    def test_the_confidence_level_follows_the_significance_level(self):
        result = one_mean(sample(WAFERS), None, 'two_sided', 0.1)
        self.assertEqual(result['interval']['confidence_level'], 0.9)
        narrower = result['interval']['upper'] - result['interval']['lower']
        self.assertLess(narrower, 58.39757086970634 - 49.00242913029366)

    def test_nist_1_3_5_2_interval_from_a_summary(self):
        """N = 195, mean 9.261460, standard deviation 0.022789: NIST prints (9.258242, 9.264679). NIST computed the
        interval from the data, and its endpoints put the mean at 9.2614605, so the printed summary, rounded to
        seven digits, gives each endpoint to within about 1e-6."""
        interval = one_mean(Sample.from_summary(195, 9.26146, 0.022789), None, 'two_sided', ALPHA)['interval']
        self.assertAlmostEqual(interval['lower'], 9.258242, delta=1e-6)
        self.assertAlmostEqual(interval['upper'], 9.264679, delta=1e-6)

    def test_a_mean_equal_to_the_null_value_gives_t_zero_and_p_one(self):
        result = one_mean(sample((1, 2, 3)), 2, 'two_sided', ALPHA)
        self.assertEqual((result['statistic'], result['p_value']), (0.0, 1.0))

    def test_too_little_data_is_refused_with_a_reason(self):
        for values, reason in (((5,), 'needs_two_values'), ((), 'needs_two_values'), ((4, 4, 4), 'no_variation')):
            with self.subTest(values=values), self.assertRaises(Refusal) as refused:
                one_mean(sample(values), 3, 'two_sided', ALPHA)
            self.assertEqual(refused.exception.reason, reason)

    def test_a_p_value_below_the_smallest_double_is_not_reported_as_zero(self):
        result = one_mean(sample((1000, 1000.000000001, 999.999999999, 1000.000000002) * 30), 0, 'two_sided', ALPHA)
        self.assertIsNone(result['p_value'])
        self.assertEqual(result['p_value_not_available'], 'below_smallest_representable_number')

    def test_the_significance_level_must_be_from_0_001_to_0_5(self):
        for alpha in (0, 0.0009, 0.51, 1, -0.05, math.nan, '0.05', True):
            with self.subTest(alpha=alpha), self.assertRaises(ValueError):
                one_mean(sample(WAFERS), None, 'two_sided', alpha)

    def test_an_unknown_alternative_is_refused(self):
        with self.assertRaises(ValueError):
            one_mean(sample(WAFERS), 50, 'not_equal', ALPHA)


class WelchTwoMeans(unittest.TestCase):
    def test_agrees_with_scipy(self):
        result = welch(sample(FIRST), sample(SECOND), 0, 'two_sided', ALPHA)
        self.assertAlmostEqual(result['statistic'], 3.584616411685656, delta=1e-12 * 3.6)  # ttest_ind, equal_var=False
        self.assertAlmostEqual(result['p_value'], 0.005142701442105634, delta=1e-12 * 0.005)
        self.assertAlmostEqual(result['degrees_of_freedom'], 9.791386390464316, delta=1e-13 * 9.8)
        self.assertAlmostEqual(result['interval']['lower'], 0.6371097080063883, delta=1e-12 * 3)
        self.assertAlmostEqual(result['interval']['upper'], 2.746223625326948, delta=1e-12 * 3)

    def test_degrees_of_freedom_are_the_exact_welch_satterthwaite_fraction(self):
        first, second = sample(FIRST), sample(SECOND)
        v1, v2 = first.variance / 6, second.variance / 8
        exact = (v1 + v2) ** 2 / (v1 ** 2 / 5 + v2 ** 2 / 7)
        self.assertEqual(welch(first, second, 0, 'two_sided', ALPHA)['degrees_of_freedom'], float(exact))

    def test_swapping_the_groups_changes_only_the_sign(self):
        forward = welch(sample(FIRST), sample(SECOND), 0, 'two_sided', ALPHA)
        backward = welch(sample(SECOND), sample(FIRST), 0, 'two_sided', ALPHA)
        self.assertEqual(backward['estimate'], -forward['estimate'])
        self.assertEqual(backward['statistic'], -forward['statistic'])
        self.assertEqual(backward['p_value'], forward['p_value'])
        self.assertEqual((backward['interval']['lower'], backward['interval']['upper']),
                         (-forward['interval']['upper'], -forward['interval']['lower']))

    def test_one_constant_group_leaves_the_other_groups_degrees_of_freedom(self):
        result = welch(sample((5, 5, 5)), sample(SECOND), 0, 'two_sided', ALPHA)
        self.assertEqual(result['degrees_of_freedom'], 7)

    def test_refusals(self):
        cases = (((5,), SECOND, 'needs_two_values'), (FIRST, (), 'needs_two_values'),
                 ((3, 3), (4, 4, 4), 'no_variation'))
        for first, second, reason in cases:
            with self.subTest(first=first, second=second), self.assertRaises(Refusal) as refused:
                welch(sample(first), sample(second), 0, 'two_sided', ALPHA)
            self.assertEqual(refused.exception.reason, reason)


class PairedMeans(unittest.TestCase):
    def test_paired_is_the_one_sample_t_test_of_the_differences(self):
        differences = sample([after - before for after, before in zip(AFTER, BEFORE)])
        result = one_mean(differences, 0, 'two_sided', ALPHA)
        self.assertAlmostEqual(result['statistic'], -4.582575694955841, delta=1e-12 * 4.6)  # scipy ttest_rel
        self.assertAlmostEqual(result['p_value'], 0.002535996080258101, delta=1e-12 * 0.0025)
        self.assertAlmostEqual(result['interval']['lower'], -3.4110074596127395, delta=1e-12 * 3.4)
        self.assertAlmostEqual(result['interval']['upper'], -1.0889925403872607, delta=1e-12 * 3.4)


class OneProportionExact(unittest.TestCase):
    def test_agrees_with_scipy_binomtest(self):
        for alternative, expected in (('two_sided', 0.15701932964996074), ('greater', 0.10045728651287211),
                                      ('less', 0.9327753159265749)):
            with self.subTest(alternative=alternative):
                result = one_proportion(26, 200, 0.1, alternative, ALPHA, 'exact')
                self.assertAlmostEqual(result['p_value'], expected, delta=1e-12 * expected)

    def test_two_sided_p_value_is_an_exact_sum(self):
        """10 trials at one half, 8 successes: P(X <= 2) + P(X >= 8) = 2 (1 + 10 + 45) / 1024."""
        self.assertEqual(one_proportion(8, 10, 0.5, 'two_sided', ALPHA, 'exact')['p_value'], 112 / 1024)
        self.assertEqual(one_proportion(8, 10, 0.5, 'greater', ALPHA, 'exact')['p_value'], 56 / 1024)

    def test_ties_are_exact_for_the_decimal_written(self):
        """4 trials at 0.2: P(X = 0) = P(X = 1) = 0.4096, so both counts are as likely and the p-value is 1."""
        for successes in (0, 1):
            self.assertEqual(one_proportion(successes, 4, 0.2, 'two_sided', ALPHA, 'exact')['p_value'], 1.0)

    def test_reported_with_the_wilson_interval(self):
        interval = one_proportion(26, 200, 0.1, 'two_sided', ALPHA, 'exact')['interval']
        self.assertAlmostEqual(interval['lower'], 0.09028202279669323, delta=1e-13)  # statsmodels, wilson
        self.assertAlmostEqual(interval['upper'], 0.1836635187224841, delta=1e-13)

    def test_refusals(self):
        for successes, trials, reason in ((0, 0, 'no_trials'),
                                          (5, EXACT_TEST_MAX_TRIALS + 1, 'too_many_trials_for_exact_test')):
            with self.subTest(reason=reason), self.assertRaises(Refusal) as refused:
                one_proportion(successes, trials, 0.5, 'two_sided', ALPHA, 'exact')
            self.assertEqual(refused.exception.reason, reason)

    def test_the_exact_test_takes_at_most_10000_trials_the_cap_of_d_04(self):
        self.assertIsNotNone(one_proportion(5000, 10_000, 0.5, 'two_sided', ALPHA, 'exact')['p_value'])
        with self.assertRaises(Refusal) as refused:
            one_proportion(5000, 10_001, 0.5, 'two_sided', ALPHA, 'exact')
        self.assertEqual(refused.exception.reason, 'too_many_trials_for_exact_test')

    def test_counts_and_null_value_are_checked(self):
        for successes, trials, null in ((3, 2, 0.5), (-1, 5, 0.5), (1.0, 5, 0.5), (1, 5, 0), (1, 5, 1), (1, 5, 1.5),
                                        (1, 5, math.nan), (True, 5, 0.5)):
            with self.subTest(successes=successes, trials=trials, null=null), self.assertRaises(ValueError):
                one_proportion(successes, trials, null, 'two_sided', ALPHA, 'exact')


class OneProportionScore(unittest.TestCase):
    def test_nist_7_2_4_and_7_2_4_1_wafer_example(self):
        """26 defective of 200 against 0.10: NIST prints z = 1.414 and a one-sided lower bound of 0.09577."""
        result = one_proportion(26, 200, 0.1, 'greater', ALPHA, 'score')
        self.assertEqual(result['statistic'], math.sqrt(2))  # z squared is (26 - 20)**2 / (200 * 0.1 * 0.9) = 2
        self.assertAlmostEqual(result['p_value'], 0.07864960352514258, delta=1e-12 * 0.08)  # scipy norm.sf
        self.assertEqual(round(result['interval']['lower'], 5), 0.09577)
        self.assertAlmostEqual(result['interval']['lower'], 0.09577274821084575, delta=1e-13)  # statsmodels
        self.assertIsNone(result['interval']['upper'])

    def test_the_success_failure_condition_uses_the_null_value(self):
        with self.assertRaises(Refusal) as refused:
            one_proportion(5, 20, 0.1, 'two_sided', ALPHA, 'score')
        self.assertEqual(refused.exception.reason, 'success_failure_condition_not_met')
        one_proportion(5, 100, 0.1, 'two_sided', ALPHA, 'score')  # 10 expected successes and 90 failures

    def test_only_the_exact_and_score_tests_and_up_to_100_million_trials(self):
        with self.assertRaisesRegex(ValueError, 'The test must be one of'):
            one_proportion(3, 12, 0.5, 'two_sided', ALPHA, 'likelihood_ratio')
        with self.assertRaisesRegex(ValueError, 'up to 100,000,000 trials'):
            check_counts(1, 100_000_001)
        check_counts(1, 100_000_000)

    def test_exactly_10_expected_successes_and_failures_are_enough(self):
        self.assertIsNotNone(one_proportion(10, 100, 0.1, 'two_sided', ALPHA, 'score')['p_value'])
        self.assertIsNotNone(one_proportion(90, 100, 0.9, 'two_sided', ALPHA, 'score')['p_value'])
        for null in (0.095, 0.905):  # 9.5 expected successes, then 9.5 expected failures
            with self.subTest(null=null), self.assertRaises(Refusal):
                one_proportion(10, 100, null, 'two_sided', ALPHA, 'score')

    def test_the_score_statistic_has_the_sign_of_the_difference(self):
        below = one_proportion(14, 200, 0.1, 'two_sided', ALPHA, 'score')
        self.assertTrue(math.isclose(below['statistic'], -math.sqrt(2), rel_tol=1e-15))  # (14 - 20) / sqrt(18)

    def test_below_10_expected_successes_or_failures_the_score_test_is_refused(self):
        for null in (0.4, 0.6):  # 8 expected successes and 12 failures, then 12 and 8
            with self.subTest(null=null), self.assertRaises(Refusal) as refused:
                one_proportion(10, 20, null, 'two_sided', ALPHA, 'score')
            self.assertEqual(refused.exception.reason, 'success_failure_condition_not_met')

    def test_score_test_and_wilson_interval_agree(self):
        for successes in range(0, 101):
            result = one_proportion(successes, 100, 0.3, 'two_sided', ALPHA, 'score')
            outside = not result['interval']['lower'] <= 0.3 <= result['interval']['upper']
            if abs(result['p_value'] - ALPHA) > 1e-9:
                self.assertEqual(result['p_value'] < ALPHA, outside, successes)


class Wilson(unittest.TestCase):
    def test_no_successes_and_all_successes_reach_0_and_1_exactly(self):
        z = Fraction(1.959963984540054)
        self.assertEqual(wilson_interval(0, 30, z)[0], 0.0)
        self.assertEqual(wilson_interval(30, 30, z)[1], 1.0)

    def test_matches_the_released_95_percent_interval(self):
        from statevidence.proportions import wilson
        for successes, trials in ((0, 1), (3, 7), (26, 200), (999, 1000)):
            new, released = wilson_interval(successes, trials, Fraction(1.959963984540054)), wilson(successes, trials)
            for computed, expected in zip(new, released):
                self.assertAlmostEqual(computed, expected, delta=4e-16)



class Boundaries(unittest.TestCase):
    """The limits of the inputs, and the values at the ends of each range."""

    def test_significance_levels_from_0_001_to_0_5_or_an_exact_fraction_from_the_report(self):
        for alpha in (0.001, 0.5, Fraction(1, 2), Fraction(1, 2000)):
            with self.subTest(alpha=alpha):
                self.assertIsNotNone(one_proportion(3, 12, None, 'two_sided', alpha, 'exact')['interval'])
        for alpha in (0.0009, 0.5001, Fraction(-1, 10), Fraction(51, 100), Fraction(0)):
            with self.subTest(alpha=alpha), self.assertRaises(ValueError):
                one_proportion(3, 12, None, 'two_sided', alpha, 'exact')

    def test_a_null_proportion_lies_strictly_between_0_and_1(self):
        for null in (0, 1, -0.1, 1.5):
            with self.subTest(null=null), self.assertRaises(ValueError):
                one_proportion(3, 12, null, 'two_sided', ALPHA, 'exact')

    def test_summaries_and_empty_samples(self):
        self.assertEqual(vars(Sample.from_summary(10, 5, 2)), dict(n=10, mean=5, squares=36))
        self.assertEqual(vars(Sample.from_summary(1, 5, 2)), dict(n=1, mean=5, squares=0))
        self.assertEqual(vars(Sample.from_summary(0, 5, 2)), dict(n=0, mean=5, squares=0))
        self.assertEqual(vars(Sample.from_summary(4, 5, 0)), dict(n=4, mean=5, squares=0))
        for n, deviation in ((-1, 1), (2.0, 1), (10, -0.1)):
            with self.subTest(n=n, deviation=deviation), self.assertRaises(ValueError):
                Sample.from_summary(n, 5, deviation)
        self.assertEqual(vars(Sample.from_readings([])), dict(n=0, mean=None, squares=0))

    def test_counts_are_whole_numbers_with_0_to_all_successes(self):
        for successes, trials in ((0, 0), (0, 10), (10, 10)):
            check_counts(successes, trials)
        for successes, trials in ((-1, 10), (11, 10), (3.0, 10), (3, 10.0), (True, 10)):
            with self.subTest(successes=successes, trials=trials), self.assertRaises(ValueError):
                check_counts(successes, trials)

    def test_welch_with_equal_variances_is_computed(self):
        shifted = sample([value + 1 for value in FIRST])
        result = welch(sample(FIRST), shifted, 0, 'two_sided', ALPHA)
        self.assertEqual((result['estimate'], result['degrees_of_freedom']), (-1.0, 10.0))  # 2 (n - 1) for equal

    def test_the_wilson_interval_at_the_ends(self):
        z = Fraction(1.959963984540054)
        self.assertEqual(wilson_interval(0, 10, z)[0], 0.0)
        self.assertEqual(wilson_interval(10, 10, z)[1], 1.0)
        square = float(z) ** 2
        expected = (1 + square / 2 - float(z) * math.sqrt(9 / 10 + square / 4)) / (10 + square)
        self.assertTrue(math.isclose(wilson_interval(1, 10, z)[0], expected, rel_tol=1e-13))
        self.assertTrue(math.isclose(wilson_interval(9, 10, z)[1], 1 - expected, rel_tol=1e-13))

    def test_one_sided_intervals_of_a_proportion_use_the_one_sided_critical_value(self):
        greater = one_proportion(26, 200, None, 'greater', ALPHA, 'exact')
        less = one_proportion(26, 200, None, 'less', ALPHA, 'exact')
        self.assertTrue(math.isclose(greater['critical_value'], 1.6448536269514722, rel_tol=1e-15))
        self.assertEqual((greater['interval']['upper'], less['interval']['lower']), (None, None))
        self.assertTrue(math.isclose(one_proportion(26, 200, None, 'two_sided', ALPHA, 'exact')['critical_value'],
                                     1.959963984540054, rel_tol=1e-15))


if __name__ == '__main__':
    unittest.main()
