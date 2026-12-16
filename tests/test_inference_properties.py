"""M3: properties that every inference result must have, checked on many seeded random samples. They need no
reference value, so they catch faults that a fixed example can miss: a shift or a change of unit must not
change a test, the two one-sided p-values must add up, an interval must match its test, and the exact and
Wilson methods must be symmetric in successes and failures. docs/validation/validate_inference.py compares
the values themselves with independent references."""
import random
import unittest
from fractions import Fraction
from math import comb

import support  # noqa: F401  makes the engine importable
from statevidence.exact_numbers import read_decimal
from statevidence.inference import infer_bytes, infer_without_file
from statevidence.inference_methods import (Sample, exact_binomial_p_value, one_mean, one_proportion, welch,
                                            wilson_interval)

CASES = 60
T_CASES = 20  # each t result computes a quantile; validate_inference.py checks 250 random samples per method
SEED = 20261216
CLOSE = 1e-12


def texts(generator, n):
    decimals = generator.choice((0, 1, 2, 3))
    return [f'{generator.uniform(-50, 50):.{decimals}f}' for _ in range(n)]


def sample(values):
    return Sample.from_readings([read_decimal(value, 'decimal_point') for value in values])


def as_text(fraction, decimals):
    """A fraction with a terminating decimal, written with the given decimals: exact, never rounded."""
    scaled = fraction * 10 ** decimals
    assert scaled.denominator == 1
    sign, digits = ('-' if scaled < 0 else ''), str(abs(scaled.numerator)).rjust(decimals + 1, '0')
    return sign + (digits[:-decimals] + '.' + digits[-decimals:] if decimals else digits)


def decimals_of(values):
    return max((len(value.split('.')[1]) if '.' in value else 0) for value in values)


def close(test, computed, expected, scale=1.0):
    test.assertLessEqual(abs(computed - expected), CLOSE * max(abs(expected), abs(scale)), (computed, expected))


class TMethods(unittest.TestCase):
    def setUp(self):
        self.generator = random.Random(SEED)

    def random_case(self):
        generator = self.generator
        values = texts(generator, generator.randint(2, 40))
        if len(set(Fraction(value) for value in values)) < 2:
            values.append(str(Fraction(values[0]) + 1))
        return values, generator.choice((-3, 0, 2.5, 10)), generator.choice((0.01, 0.05, 0.1))

    def test_a_shift_of_data_and_null_value_changes_no_test_and_moves_the_interval(self):
        for _ in range(T_CASES):
            values, null, alpha = self.random_case()
            shift = Fraction(self.generator.choice((1, -7, 1000, 25)))
            places = decimals_of(values)
            moved = [as_text(Fraction(value) + shift, places) for value in values]
            for alternative in ('two_sided', 'greater', 'less'):
                before = one_mean(sample(values), null, alternative, alpha)
                after = one_mean(sample(moved), float(Fraction(repr(null)) + shift), alternative, alpha)
                with self.subTest(values=values, shift=shift, alternative=alternative):
                    self.assertEqual((after['statistic'], after['p_value'], after['degrees_of_freedom']),
                                     (before['statistic'], before['p_value'], before['degrees_of_freedom']))
                    self.assertEqual(after['standard_error'], before['standard_error'])
                    for limit in ('lower', 'upper'):
                        if before['interval'][limit] is None:
                            self.assertIsNone(after['interval'][limit])
                        else:
                            close(self, after['interval'][limit], before['interval'][limit] + float(shift),
                                  before['standard_error'] + float(shift))

    def test_a_change_of_unit_changes_no_test_and_scales_the_interval(self):
        for _ in range(T_CASES):
            values, null, alpha = self.random_case()
            places = decimals_of(values)
            scaled = [as_text(Fraction(value) * 1000, places) for value in values]  # metres to millimetres
            before = one_mean(sample(values), null, 'two_sided', alpha)
            after = one_mean(sample(scaled), float(Fraction(repr(null)) * 1000), 'two_sided', alpha)
            with self.subTest(values=values):
                self.assertEqual((after['statistic'], after['p_value']), (before['statistic'], before['p_value']))
                close(self, after['standard_error'], before['standard_error'] * 1000)
                close(self, after['interval']['lower'], before['interval']['lower'] * 1000,
                      after['standard_error'])

    def test_the_one_sided_p_values_add_up_to_1_and_the_two_sided_is_twice_the_smaller(self):
        for _ in range(T_CASES):
            values, null, alpha = self.random_case()
            greater, less, both = (one_mean(sample(values), null, alternative, alpha)['p_value']
                                   for alternative in ('greater', 'less', 'two_sided'))
            with self.subTest(values=values, null=null):
                if greater is not None and less is not None:
                    self.assertAlmostEqual(greater + less, 1.0, delta=1e-15)
                    self.assertEqual(both, min(1.0, 2 * min(greater, less)))

    def test_each_interval_holds_the_estimate_and_agrees_with_its_test(self):
        for _ in range(T_CASES):
            values, null, alpha = self.random_case()
            for alternative in ('two_sided', 'greater', 'less'):
                result = one_mean(sample(values), null, alternative, alpha)
                lower, upper = result['interval']['lower'], result['interval']['upper']
                with self.subTest(values=values, null=null, alternative=alternative):
                    self.assertTrue((lower is None or lower <= result['estimate']) and
                                    (upper is None or result['estimate'] <= upper))
                    self.assertEqual((lower is None, upper is None),
                                     (alternative == 'less', alternative == 'greater'))
                    p_value = result['p_value']
                    if p_value is not None and abs(p_value - alpha) > 1e-9:
                        outside = (lower is not None and null < lower) or (upper is not None and null > upper)
                        self.assertEqual(outside, p_value < alpha)

    def test_a_larger_significance_level_gives_a_narrower_interval(self):
        for _ in range(T_CASES):
            values, null, _ = self.random_case()
            widths = []
            for alpha in (0.01, 0.05, 0.1, 0.2):
                interval = one_mean(sample(values), null, 'two_sided', alpha)['interval']
                widths.append(interval['upper'] - interval['lower'])
            with self.subTest(values=values):
                self.assertEqual(widths, sorted(widths, reverse=True))

    def test_swapping_the_groups_of_welch_negates_the_difference_and_swaps_the_one_sided_tests(self):
        for _ in range(T_CASES):
            first, _, alpha = self.random_case()
            second, null, _ = self.random_case()
            forward = welch(sample(first), sample(second), null, 'greater', alpha)
            backward = welch(sample(second), sample(first), -null, 'less', alpha)
            with self.subTest(first=first, second=second):
                self.assertEqual((backward['estimate'], backward['statistic']),
                                 (-forward['estimate'], -forward['statistic']))
                self.assertEqual((backward['p_value'], backward['degrees_of_freedom']),
                                 (forward['p_value'], forward['degrees_of_freedom']))
                self.assertEqual(backward['interval']['upper'], -forward['interval']['lower'])


class Proportions(unittest.TestCase):
    def setUp(self):
        self.generator = random.Random(SEED)

    def test_the_exact_test_is_symmetric_in_successes_and_failures(self):
        for _ in range(CASES):
            trials = self.generator.randint(1, 300)
            successes = self.generator.randint(0, trials)
            null = Fraction(self.generator.choice(('0.5', '0.1', '0.37', '0.123')))
            with self.subTest(successes=successes, trials=trials, null=null):
                self.assertEqual(exact_binomial_p_value(successes, trials, null, 'two_sided'),
                                 exact_binomial_p_value(trials - successes, trials, 1 - null, 'two_sided'))
                self.assertEqual(exact_binomial_p_value(successes, trials, null, 'greater'),
                                 exact_binomial_p_value(trials - successes, trials, 1 - null, 'less'))

    def test_the_one_sided_exact_p_values_overlap_by_the_probability_of_the_count_observed(self):
        for _ in range(CASES):
            trials = self.generator.randint(1, 200)
            successes = self.generator.randint(0, trials)
            null = Fraction(self.generator.choice(('0.5', '0.2', '0.65')))
            point = Fraction(comb(trials, successes)) * null ** successes * (1 - null) ** (trials - successes)
            greater = exact_binomial_p_value(successes, trials, null, 'greater')
            less = exact_binomial_p_value(successes, trials, null, 'less')
            with self.subTest(successes=successes, trials=trials, null=null):
                self.assertAlmostEqual(greater + less, float(1 + point), delta=4e-16)
                self.assertLessEqual(exact_binomial_p_value(successes, trials, null, 'two_sided'), 1.0)

    def test_the_wilson_interval_is_symmetric_in_successes_and_failures_and_inside_0_and_1(self):
        z = Fraction(1.959963984540054)
        for _ in range(CASES):
            trials = self.generator.randint(1, 2000)
            successes = self.generator.randint(0, trials)
            lower, upper = wilson_interval(successes, trials, z)
            mirror_lower, mirror_upper = wilson_interval(trials - successes, trials, z)
            with self.subTest(successes=successes, trials=trials):
                self.assertTrue(0 <= lower <= successes / trials <= upper <= 1)
                self.assertAlmostEqual(lower, 1 - mirror_upper, delta=1e-15)
                self.assertAlmostEqual(upper, 1 - mirror_lower, delta=1e-15)

    def test_the_score_test_and_its_wilson_interval_agree(self):
        for _ in range(CASES):
            trials = self.generator.randint(40, 3000)
            successes = self.generator.randint(0, trials)
            null = self.generator.choice((0.5, 0.3, 0.6))
            alpha = self.generator.choice((0.01, 0.05, 0.1))
            result = one_proportion(successes, trials, null, 'two_sided', alpha, 'score')
            p_value = result['p_value']
            with self.subTest(successes=successes, trials=trials, null=null):
                if p_value is not None and abs(p_value - alpha) > 1e-9:
                    outside = not result['interval']['lower'] <= null <= result['interval']['upper']
                    self.assertEqual(outside, p_value < alpha)


class Reports(unittest.TestCase):
    """Properties of the report: the order of the analyses and Bonferroni's adjustment."""

    COUNTS = [dict(method='one_proportion', successes=k, trials=60, null_value=0.3, independence_confirmed=True)
              for k in (9, 18, 27, 31)]

    def test_the_order_of_the_analyses_changes_no_result(self):
        forward = infer_without_file(analyses=self.COUNTS)['results']
        backward = infer_without_file(analyses=self.COUNTS[::-1])['results'][::-1]
        for one, other in zip(forward, backward):
            self.assertEqual({key: value for key, value in one.items() if key != 'analysis'},
                             {key: value for key, value in other.items() if key != 'analysis'})

    def test_bonferroni_divides_the_level_and_multiplies_the_p_value_up_to_1(self):
        plain = infer_without_file(analyses=self.COUNTS, significance_level=0.1)
        adjusted = infer_without_file(analyses=self.COUNTS, significance_level=0.1, adjustment='bonferroni')
        self.assertEqual(adjusted['multiple_comparisons']['per_analysis_significance_level'], 0.025)
        for one, other in zip(plain['results'], adjusted['results']):
            with self.subTest(analysis=one['analysis']):
                self.assertEqual(other['test']['p_value'], one['test']['p_value'])
                self.assertEqual(other['test']['adjusted_p_value'], min(1.0, 4 * one['test']['p_value']))
                self.assertEqual(other['confidence_interval']['confidence_level'], 0.975)
                self.assertLessEqual(other['confidence_interval']['lower'], one['confidence_interval']['lower'])

    def test_paired_columns_give_the_one_sample_result_of_their_differences(self):
        generator = random.Random(SEED)
        for _ in range(20):
            n = generator.randint(2, 25)
            first, second = texts(generator, n), texts(generator, n)
            places = max(decimals_of(first), decimals_of(second))
            differences = [as_text(Fraction(a) - Fraction(b), places) for a, b in zip(first, second)]
            options = dict(disclosure_mode='standard_analytical', number_format='decimal_point')
            confirmed = dict(null_value=1, independence_confirmed=True, outliers_reviewed=True)
            table = ('x,y,d\n' + ''.join(f'{a},{b},{d}\n' for a, b, d in zip(first, second, differences))).encode()
            roles = dict(x='measurement', y='measurement', d='measurement')
            paired = infer_bytes(table, 'p.csv', roles=roles, analyses=[
                dict(method='paired_means', columns=['x', 'y'], **confirmed)], **options)['results'][0]
            single = infer_bytes(table, 'p.csv', roles=roles, analyses=[
                dict(method='one_mean', column='d', **confirmed)], **options)['results'][0]
            with self.subTest(first=first, second=second):
                self.assertEqual(paired['status'], single['status'])
                for field in ('estimate', 'test', 'confidence_interval'):
                    self.assertEqual(paired[field], single[field])


if __name__ == '__main__':
    unittest.main()
