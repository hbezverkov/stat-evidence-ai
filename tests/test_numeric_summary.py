"""V3-R-14: the summary of a numeric column, checked against analytical results, NIST certified values and
exact definitions written here from the NIST e-Handbook (sections 1.3.5.1, 1.3.5.6, 1.3.5.11, 1.3.5.17,
7.1.6 and 7.2.6.2), not from the engine's code."""
import hashlib
import json
import math
import unittest
from decimal import Decimal, localcontext
from fractions import Fraction

from support import ROOT
from statevidence.descriptive import (
    DEFAULT_PERCENTILES, PERCENTILE_METHODS, STATISTICS, summarize_numbers)
from statevidence.exact_numbers import read_decimal

NIST = json.loads((ROOT / 'tests/fixtures/nist_strd_univariate.json').read_text(encoding='utf-8'))


def readings(*texts):
    return [read_decimal(str(text), 'decimal_point') for text in texts]


def summary(*texts, **options):
    return summarize_numbers(readings(*texts), **options)


def exact(value):
    return float(Fraction(value))


def root(value):
    """The square root of an exact fraction, rounded once: 80 digits, then the nearest float."""
    with localcontext() as context:
        context.prec = 80
        return float((Decimal(value.numerator) / Decimal(value.denominator)).sqrt())


class Definitions(unittest.TestCase):
    def test_every_statistic_is_reported_as_a_number_or_with_a_reason(self):
        result = summary(3, 1, 4, 1, 5, 9, 2, 6)
        self.assertEqual(set(result['statistics']), set(STATISTICS))
        self.assertEqual(result['not_available'], {})
        self.assertEqual(result['n'], 8)

    def test_location_and_scale_by_their_definitions(self):
        values = [3, 1, 4, 1, 5, 9, 2, 6]
        result = summary(*values)['statistics']
        mean = Fraction(sum(values), 8)
        squares = sum((value - mean) ** 2 for value in values)
        self.assertEqual(result['mean'], 3.875)
        self.assertEqual(result['sum'], 31)
        self.assertEqual(result['minimum'], 1)
        self.assertEqual(result['maximum'], 9)
        self.assertEqual(result['range'], 8)
        self.assertEqual(result['median'], 3.5)
        self.assertEqual(result['sample_variance'], float(squares / 7))
        self.assertEqual(result['population_variance'], float(squares / 8))
        self.assertEqual(result['sample_standard_deviation'], root(squares / 7))
        self.assertEqual(result['population_standard_deviation'], root(squares / 8))
        self.assertEqual(result['standard_error_of_mean'], root(squares / 7 / 8))
        self.assertEqual(result['coefficient_of_variation'], root(squares / 7 / mean ** 2))

    def test_median_absolute_deviation_is_not_scaled(self):
        result = summary(1, 1, 2, 2, 4, 6, 9)['statistics']
        self.assertEqual(result['median'], 2)
        self.assertEqual(result['median_absolute_deviation'], 1)  # deviations 1 1 0 0 2 4 7
        self.assertEqual(summary(1, 2, 3, 4)['statistics']['median_absolute_deviation'], 1)  # 1.5 .5 .5 1.5

    def test_skewness_and_kurtosis_of_a_two_point_distribution(self):
        # Values 0 (k times) and 1 (n - k times): moments with denominator n, as NIST 1.3.5.11 defines them.
        for zeros, ones in ((1, 3), (3, 1), (2, 7), (5, 5)):
            p = Fraction(ones, zeros + ones)
            result = summary(*([0] * zeros + [1] * ones))['statistics']
            with self.subTest(zeros=zeros, ones=ones):
                self.assertAlmostEqual(result['skewness'], float((1 - 2 * p) / (p * (1 - p)) ** Fraction(1, 2)),
                                       places=14)
                self.assertEqual(result['kurtosis'], float((1 - 3 * p + 3 * p * p) / (p * (1 - p))))
                self.assertEqual(result['excess_kurtosis'], float((1 - 3 * p + 3 * p * p) / (p * (1 - p)) - 3))

    def test_the_adjusted_skewness_uses_the_factor_of_nist(self):
        n = 10
        result = summary(*range(1, n), 30)['statistics']
        factor = math.sqrt(n * (n - 1)) / (n - 2)
        self.assertAlmostEqual(factor, 1.19, places=2)  # NIST prints 1.19 for N = 10
        self.assertAlmostEqual(result['adjusted_skewness'], result['skewness'] * factor, places=13)

    def test_whole_numbers_from_one_to_n(self):
        for n in (2, 5, 10, 101, 1000):
            result = summary(*range(1, n + 1))['statistics']
            with self.subTest(n=n):
                self.assertEqual(result['mean'], (n + 1) / 2)
                self.assertEqual(result['population_variance'], exact(Fraction(n * n - 1, 12)))
                self.assertEqual(result['sample_variance'], exact(Fraction(n * (n + 1), 12)))
                self.assertEqual(result['skewness'], 0)
                self.assertEqual(result['excess_kurtosis'], exact(Fraction(-6 * (n * n + 1), 5 * (n * n - 1))))

    def test_mode(self):
        self.assertEqual(summary(1, 2, 2, 3, 3, 4)['modes'], dict(values=[2, 3], count=2, frequency=2))
        result = summary(1, 2, 3)
        self.assertIsNone(result['modes'])
        self.assertEqual(result['not_available']['mode'], 'no_repeated_value')
        many = summary(*[value for value in range(30) for _ in range(2)])['modes']
        self.assertEqual((many['count'], len(many['values']), many['values'][:3]), (30, 10, [0, 1, 2]))

    def test_values_are_the_decimals_as_written(self):
        result = summary('0.1', '0.2', '0.3')['statistics']
        self.assertEqual(result['sum'], 0.6)  # in floating point 0.1 + 0.2 + 0.3 is 0.6000000000000001
        self.assertEqual(result['mean'], 0.2)
        self.assertEqual(result['sample_variance'], 0.01)

    def test_spread_of_decimals_is_in_the_units_of_the_data(self):
        texts = ['0.3', '1.25', '-0.5', '2']
        values = [Fraction(text) for text in texts]
        mean = sum(values) / len(values)
        squares = sum((value - mean) ** 2 for value in values)
        result = summary(*texts)['statistics']
        self.assertEqual(result['range'], float(max(values) - min(values)))  # 2.5
        self.assertEqual(result['population_variance'], float(squares / 4))
        self.assertEqual(result['population_standard_deviation'], root(squares / 4))
        self.assertEqual(result['sample_variance'], float(squares / 3))
        self.assertEqual(summary(3, 5, 10)['statistics']['range'], 7)

    def test_a_mode_that_occurs_more_than_twice(self):
        self.assertEqual(summary(1, 2, 2, 2, 3)['modes'], dict(values=[2], count=1, frequency=3))
        many = summary(*([7] * 300 + [8] * 300 + [9]))['modes']
        self.assertEqual(many, dict(values=[7, 8], count=2, frequency=300))

    def test_adjusted_skewness_by_its_definition_for_small_samples(self):
        # NIST 1.3.5.11: G1 = g1 sqrt(n (n - 1)) / (n - 2), g1 = m3 / m2^(3/2), so G1**2 = m3**2 n (n - 1) / (m2**3 (n - 2)**2)
        for values in ((1, 2, 4), (1, 2, 3, 10), (-7, 1, 2, 3), (2, 3, 5, 8, 13), (0, 0, 1, 1, 1, 9)):
            n = len(values)
            mean = Fraction(sum(values), n)
            m2 = sum((value - mean) ** 2 for value in values) / n
            m3 = sum((value - mean) ** 3 for value in values) / n
            squared = m3 ** 2 * n * (n - 1) / (m2 ** 3 * (n - 2) ** 2)
            with self.subTest(values=values):
                self.assertEqual(summary(*values)['statistics']['adjusted_skewness'],
                                 math.copysign(root(squared), m3))

    def test_the_skewness_of_symmetric_values_is_zero_not_minus_zero(self):
        for values in ((1, 2, 3), (1, 2, 3, 4), (-5, 0, 0, 5)):
            result = summary(*values)['statistics']
            for name in ('skewness', 'adjusted_skewness'):
                with self.subTest(values=values, name=name):
                    self.assertEqual(result[name], 0)
                    self.assertEqual(math.copysign(1, result[name]), 1)  # JSON would show -0.0


class Percentiles(unittest.TestCase):
    def nist_r6(self, values, p):
        """NIST 7.2.6.2: p(N+1) = k + d; Y[1] when k = 0, Y[N] when k >= N."""
        ordered, n = sorted(Fraction(value) for value in values), len(values)
        position = p * (n + 1)
        k, d = math.floor(position), position - math.floor(position)
        if k == 0:
            return ordered[0]
        if k >= n:
            return ordered[-1]
        return ordered[k - 1] + d * (ordered[k] - ordered[k - 1])

    def nist_r7(self, values, p):
        """NIST 7.2.6.2: 1 + p(N-1) = k + d."""
        ordered, n = sorted(Fraction(value) for value in values), len(values)
        position = 1 + p * (n - 1)
        k, d = math.floor(position), position - math.floor(position)
        return ordered[-1] if k >= n else ordered[k - 1] + d * (ordered[k] - ordered[k - 1])

    def test_both_methods_follow_their_definitions(self):
        texts = ['95.1', '94.3', '96.2', '95.5', '93.0', '95.9', '94.8', '95.0', '96.4', '94.1', '95.7', '95.2']
        requested = (1, 5, 7.7, 10, 25, 50, 75, 90, 92.3, 95, 99)
        for method, reference in (('hyndman_fan_6', self.nist_r6), ('hyndman_fan_7', self.nist_r7)):
            result = summary(*texts, percentile_method=method, percentiles=requested)
            with self.subTest(method=method):
                self.assertEqual([item['percent'] for item in result['percentiles']], list(requested))
                for item in result['percentiles']:
                    expected = reference([Fraction(text) for text in texts], Fraction(str(item['percent'])) / 100)
                    self.assertEqual(item['value'], float(expected), item)
                self.assertEqual(result['statistics']['first_quartile'],
                                 float(reference([Fraction(text) for text in texts], Fraction(1, 4))))
                self.assertEqual(result['conventions']['percentile_method'], method)

    def test_the_methods_differ_and_the_default_is_the_nist_default(self):
        self.assertEqual(PERCENTILE_METHODS[0], 'hyndman_fan_6')
        six, seven = summary(1, 2, 3, 4)['statistics'], summary(1, 2, 3, 4, percentile_method='hyndman_fan_7')['statistics']
        self.assertEqual((six['first_quartile'], six['third_quartile'], six['interquartile_range']), (1.25, 3.75, 2.5))
        self.assertEqual((seven['first_quartile'], seven['third_quartile'], seven['interquartile_range']),
                         (1.75, 3.25, 1.5))
        self.assertEqual(six['median'], seven['median'])

    def test_percentiles_beyond_the_data_take_the_extreme_value_and_say_so(self):
        result = summary(10, 20, 30, percentiles=(1, 50, 99))['percentiles']
        self.assertEqual([(item['value'], item['at_extreme_value']) for item in result],
                         [(10, True), (20, False), (30, True)])
        seven = summary(10, 20, 30, percentiles=(1, 99), percentile_method='hyndman_fan_7')['percentiles']
        self.assertEqual([(item['value'], item['at_extreme_value']) for item in seven],
                         [(10.2, False), (29.8, False)])

    def test_default_percentiles(self):
        self.assertEqual(DEFAULT_PERCENTILES, (1, 5, 10, 25, 50, 75, 90, 95, 99))
        self.assertEqual(len(summary(*range(100))['percentiles']), 9)

    def test_invalid_requests_are_refused(self):
        for options, message in ((dict(percentile_method='excel'), 'percentile method'),
                                 (dict(percentiles=(0,)), 'between 0 and 100'),
                                 (dict(percentiles=(100,)), 'between 0 and 100'),
                                 (dict(percentiles=(True,)), 'between 0 and 100'),
                                 (dict(percentiles=('50',)), 'between 0 and 100'),
                                 (dict(percentiles=(float('nan'),)), 'between 0 and 100'),
                                 (dict(percentiles=tuple(range(1, 52))), 'at most 50'),
                                 (dict(percentiles=(50, 50)), 'more than once')):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, message):
                summary(1, 2, **options)

    def test_the_limits_of_a_request(self):
        self.assertEqual(len(summary(1, 2, percentiles=tuple(range(1, 51)))['percentiles']), 50)
        for percent in (-5, -0.5, 150, 100.5):
            with self.subTest(percent=percent), self.assertRaisesRegex(ValueError, 'between 0 and 100'):
                summary(1, 2, percentiles=(percent,))

    def test_a_position_on_the_first_or_last_value_is_not_beyond_the_data(self):
        result = summary(10, 20, 30, percentiles=(25, 75))['percentiles']  # p(N + 1) = 1 and 3: Y[1] and Y[N]
        self.assertEqual([(item['value'], item['at_extreme_value']) for item in result], [(10, False), (30, False)])

    def test_a_percentile_is_the_decimal_written_not_its_binary_approximation(self):
        # The double nearest 99.9 is a little above it. With N = 999, p(N + 1) = 0.999 x 1000 = 999 = N exactly:
        # Y[N], reached by the definition, not beyond the data.
        self.assertGreater(Fraction(99.9), Fraction('99.9'))
        result = summary(*range(1, 1000), percentiles=(99.9,))['percentiles']
        self.assertEqual([(item['value'], item['at_extreme_value']) for item in result], [(999, False)])
        # With N = 300, p(N + 1) = 300.699: k = N, beyond the data.
        result = summary(*range(1, 301), percentiles=(99.9,))['percentiles']
        self.assertEqual([(item['value'], item['at_extreme_value']) for item in result], [(300, True)])
        # The double nearest 1.6 is a little above it. With N = 126, 1 + 0.016 x 125 = 3 exactly: Y[3] = 0, whose
        # neighbours lie 1e20 away, so a position off by 1e-16 would move the value by about 1e4.
        self.assertGreater(Fraction(1.6), Fraction('1.6'))
        values = [-10 ** 20, -10 ** 20, 0, *[10 ** 20] * 123]
        seven = summary(*values, percentiles=(1.6,), percentile_method='hyndman_fan_7')['percentiles']
        self.assertEqual(seven[0]['value'], float(self.nist_r7(values, Fraction('1.6') / 100)))
        self.assertEqual(seven[0]['value'], 0)


class Outliers(unittest.TestCase):
    def test_fences_of_nist_7_1_6_and_modified_z_scores_of_1_3_5_17(self):
        values = [10, 11, 12, 12, 13, 13, 14, 15, 30, 60, -40]
        result = summary(*values, records=list(range(2, 13)))
        fences = result['outliers']['fences']
        q1, q3 = result['statistics']['first_quartile'], result['statistics']['third_quartile']
        self.assertEqual((q1, q3), (11, 15))
        self.assertEqual(fences['lower_inner'], q1 - 1.5 * 4)
        self.assertEqual(fences['upper_outer'], q3 + 3 * 4)
        # Q1 = 11 and Q3 = 15: inner fences 5 and 21, outer fences -1 and 27, so 30, 60 and -40 are extreme
        self.assertEqual(result['outliers']['mild'], dict(count=0, records=[]))
        self.assertEqual(result['outliers']['extreme'], dict(count=3, records=[10, 11, 12]))
        # Q1 = 11.5 and Q3 = 14.5: 22 lies between the upper inner fence 19 and the upper outer fence 23.5
        between = summary(10, 11, 12, 12, 13, 13, 14, 15, 22, records=list(range(2, 11)))['outliers']
        self.assertEqual((between['mild'], between['extreme']['count']), (dict(count=1, records=[10]), 0))
        # median 13 and MAD 2: |M| = 0.6745 |x - 13| / 2 exceeds 3.5 for |x - 13| > 10.378
        self.assertEqual(result['outliers']['modified_z_score'], dict(count=3, records=[10, 11, 12]))
        edge = summary(13, 13, 13, 11, 15, 2, 24, records=list(range(2, 9)))['outliers']['modified_z_score']
        self.assertEqual(edge, dict(count=2, records=[7, 8]))  # 2 and 24 lie 11 from the median 13
        # 3.5 x 2 / 0.6745 = 10.37806: a deviation of 10.378 is inside the cut-off, one of 10.3781 beyond it
        close = summary(13, 13, 13, 11, 15, '2.622', '23.3781', records=list(range(2, 9)))
        self.assertEqual(close['outliers']['modified_z_score'], dict(count=1, records=[8]))

    def test_no_modified_z_score_when_most_values_are_equal(self):
        result = summary(5, 5, 5, 5, 9, records=[2, 3, 4, 5, 6])
        self.assertIsNone(result['outliers']['modified_z_score'])
        self.assertEqual(result['not_available']['modified_z_score'], 'median_absolute_deviation_is_zero')

    def test_values_on_a_fence_are_not_beyond_it(self):
        # N = 27: p(N + 1) = 7 and 21, so Q1 = Y[7] = 10 and Q3 = Y[21] = 14; IQR 4, inner fences 4 and 20,
        # outer fences -2 and 26. Mild: -2 <= x < 4 or 20 < x <= 26; extreme: x < -2 or x > 26.
        values = [-3, -2, 3, 4, 5, 10, 10, 11, 11, 12, 12, 12, 12, 12, 12, 12, 13, 13, 13, 13, 14, 14, 20, 21, 23, 26, 27]
        result = summary(*values, records=list(range(2, 29)))
        self.assertEqual((result['statistics']['first_quartile'], result['statistics']['third_quartile']), (10, 14))
        self.assertEqual(result['outliers']['fences'],
                         dict(lower_inner=4, upper_inner=20, lower_outer=-2, upper_outer=26))
        self.assertEqual(result['outliers']['extreme'], dict(count=2, records=[2, 28]))  # -3 and 27
        self.assertEqual(result['outliers']['mild'], dict(count=5, records=[3, 4, 25, 26, 27]))  # -2 3 21 23 26

    def test_outliers_are_all_counted_and_the_first_ten_records_listed(self):
        # Q1 = Q3 = 5, so all twelve values of 100 lie beyond the outer fence 5
        result = summary(*([5] * 40 + [100] * 12), records=list(range(2, 54)))['outliers']
        self.assertEqual(result['extreme'], dict(count=12, records=list(range(42, 52))))

    def test_a_modified_z_score_of_exactly_3_5_is_not_beyond_the_cut_off(self):
        # median 0 and MAD 1349: M = 0.6745 x 7000 / 1349 = 3.5 exactly, not greater than 3.5
        self.assertEqual(Fraction('0.6745') * 7000 / 1349, Fraction('3.5'))
        records = list(range(2, 9))
        at = summary(-7000, -1349, -1349, 0, 1349, 1349, 7000, records=records)['outliers']['modified_z_score']
        self.assertEqual(at, dict(count=0, records=[]))
        beyond = summary(-7001, -1349, -1349, 0, 1349, 1349, 7001, records=records)['outliers']['modified_z_score']
        self.assertEqual(beyond, dict(count=2, records=[2, 8]))


class SmallAndDegenerateSamples(unittest.TestCase):
    def test_no_values(self):
        result = summarize_numbers([])
        self.assertEqual(result['n'], 0)
        self.assertTrue(all(value is None for value in result['statistics'].values()))
        self.assertEqual(set(result['not_available'].values()), {'no_values'})
        self.assertIsNone(result['outliers'])

    def test_one_value(self):
        result = summary(7)
        statistics, missing = result['statistics'], result['not_available']
        self.assertEqual((statistics['mean'], statistics['median'], statistics['range']), (7, 7, 0))
        self.assertEqual((statistics['population_variance'], statistics['population_standard_deviation']), (0, 0))
        for name in ('sample_variance', 'sample_standard_deviation', 'standard_error_of_mean',
                     'coefficient_of_variation'):
            self.assertEqual(missing[name], 'needs_two_values')
        self.assertEqual(missing['skewness'], 'no_variation')

    def test_constant_values_have_zero_spread_and_no_shape(self):
        result = summary(4, 4, 4, 4)
        statistics, missing = result['statistics'], result['not_available']
        self.assertEqual((statistics['sample_variance'], statistics['sample_standard_deviation'],
                          statistics['median_absolute_deviation'], statistics['coefficient_of_variation']),
                         (0, 0, 0, 0))
        for name in ('skewness', 'adjusted_skewness', 'kurtosis', 'excess_kurtosis'):
            self.assertEqual(missing[name], 'no_variation')
            self.assertIsNone(statistics[name])

    def test_two_values_have_no_adjusted_skewness(self):
        result = summary(1, 2)
        self.assertEqual(result['not_available']['adjusted_skewness'], 'needs_three_values')
        self.assertEqual(result['statistics']['skewness'], 0)

    def test_constant_values_name_the_reason_that_applies_to_the_adjusted_skewness(self):
        # G1 is defined for n >= 3 (NIST 1.3.5.11); below that, the count is the reason, from 3 on, the lack of spread
        for n, reason in ((1, 'needs_three_values'), (2, 'needs_three_values'), (3, 'no_variation'), (5, 'no_variation')):
            with self.subTest(n=n):
                self.assertEqual(summary(*[4] * n)['not_available']['adjusted_skewness'], reason)

    def test_coefficient_of_variation_needs_values_on_a_scale_with_a_true_zero(self):
        self.assertEqual(summary(-1, 3)['not_available']['coefficient_of_variation'], 'negative_values')
        self.assertEqual(summary(-3, -1)['not_available']['coefficient_of_variation'], 'negative_values')
        self.assertEqual(summary(0, 0)['not_available']['coefficient_of_variation'], 'mean_is_zero')
        self.assertEqual(summary(0, 2)['statistics']['coefficient_of_variation'], math.sqrt(2))

    def test_nearly_identical_values_do_not_cancel(self):
        base = Decimal('123456789012.345678')
        texts = [str(base + Decimal(step) / 10 ** 6) for step in (1, 2, 3, 4, 5)]
        result = summary(*texts)['statistics']
        self.assertEqual(result['sample_variance'], 2.5e-12)
        self.assertEqual(result['skewness'], 0)

    def test_values_at_the_edges_of_floating_point(self):
        huge = summary('1e308', '1e308')
        self.assertEqual(huge['statistics']['mean'], 1e308)
        self.assertEqual(huge['not_available']['sum'], 'too_large_to_represent')
        spread = summary('-1e308', '1e308')
        self.assertEqual(spread['not_available']['sample_variance'], 'too_large_to_represent')
        self.assertEqual(spread['statistics']['sample_standard_deviation'], root(Fraction(2) * 10 ** 616))
        tiny = summary('1e-320', '3e-320')
        self.assertEqual(tiny['statistics']['mean'], 2e-320)
        self.assertEqual(tiny['not_available']['sample_variance'], 'too_small_to_represent')
        self.assertEqual(tiny['statistics']['skewness'], 0)
        beyond = summary('1e400', '3e400')
        self.assertEqual(beyond['not_available']['mean'], 'too_large_to_represent')
        self.assertEqual(beyond['statistics']['coefficient_of_variation'], root(Fraction(1, 2)))

    def test_negative_and_skewed_values(self):
        result = summary(*([-1000] * 3 + [1] * 50 + [2] * 10))['statistics']
        self.assertLess(result['skewness'], -3)
        self.assertEqual(result['median'], 1)
        self.assertEqual(result['minimum'], -1000)


class NistReferenceDatasets(unittest.TestCase):
    """Certified mean and standard deviation (denominator n - 1) of all nine univariate datasets, to the
    15 significant digits that NIST prints."""

    def test_certified_values(self):
        for dataset in NIST['datasets']:
            result = summarize_numbers(readings(*dataset['values']))
            certified = dataset['certified']
            with self.subTest(dataset=dataset['name']):
                self.assertEqual(result['n'], len(dataset['values']))
                for name, statistic in (('mean', 'mean'), ('standard_deviation', 'sample_standard_deviation')):
                    value = result['statistics'][statistic]
                    expected = Decimal(certified[name])
                    if certified['exact']:
                        self.assertEqual(value, float(expected))
                    else:
                        self.assertEqual(Decimal(f'{value:.15g}'), Decimal(f'{expected:.15g}'))

    def test_the_values_are_those_nist_published(self):
        """The fixture's description says how its hashes were taken: each value right-aligned to the line width
        and ended by CR LF, as in the data section of the file served by NIST."""
        def data_section(values, width):
            return ''.join(f'{value:>{width}}\r\n' for value in values).encode('ascii')

        for dataset in NIST['datasets']:
            with self.subTest(dataset=dataset['name']):
                section = data_section(dataset['values'], dataset['data_line_width'])
                self.assertEqual(hashlib.sha256(section).hexdigest(), dataset['data_section_sha256'])
                changed = [dataset['values'][0] + '1', *dataset['values'][1:]]
                self.assertNotEqual(hashlib.sha256(data_section(changed, dataset['data_line_width'])).hexdigest(),
                                    dataset['data_section_sha256'])


if __name__ == '__main__':
    unittest.main()
