"""V3-R-17 and V3-R-19, M3: the inference report. Each analysis states its question, hypotheses, data, exclusions,
assumptions, method, level, statistic, p-value, interval, effect, interpretation, limitations and references,
or a reason instead of numbers. The computations themselves are tested in test_inference_methods.py."""
import math
import unittest
from fractions import Fraction

import support  # noqa: F401  makes the engine importable
from statevidence import inference, inference_methods
from statevidence.exact_numbers import read_decimal
from statevidence.inference import MAX_ANALYSES, infer_bytes, infer_without_file

WAFERS = (50, 48, 44, 56, 61, 52, 53, 55, 67, 51)
ROLES = {'count': 'measurement', 'line': 'category', 'before': 'measurement', 'after': 'measurement'}


REPORTED_FIELDS = ('question', 'hypotheses', 'data', 'assumptions', 'method_name', 'method_rationale',
                   'significance_level', 'confidence_level', 'estimate', 'test', 'confidence_interval',
                   'effect_size', 'interpretation', 'limitations', 'references')


def table(rows, header='id,count,line,before,after'):
    return (header + '\n' + '\n'.join(','.join(str(cell) for cell in row) for row in rows) + '\n').encode()


def wafer_rows():
    return [(number, count, 'a' if number % 2 else 'b', count, count - number % 3) for number, count
            in enumerate(WAFERS, start=1)]


def one_mean(**changes):
    return dict(dict(method='one_mean', column='count', null_value=50, independence_confirmed=True), **changes)


def run(analyses, rows=None, **options):
    data = table(wafer_rows() if rows is None else rows)
    return infer_bytes(data, 'wafers.csv', analyses=analyses, roles=options.pop('roles', ROLES), **options)


def sample(values):
    return inference_methods.Sample.from_readings([read_decimal(str(value), 'decimal_point') for value in values])


class ReportingFields(unittest.TestCase):
    def test_the_score_test_says_that_its_significance_level_is_nominal(self):
        """D-129: the score test's actual Type I error can exceed the level; the exact test's cannot."""
        counts = dict(method='one_proportion', successes=26, trials=200, null_value=0.1, independence_confirmed=True)
        exact, score = infer_without_file(analyses=[dict(counts, test='exact'), dict(counts, test='score')])['results']
        nominal = [text for text in score['limitations'] if 'nominal' in text]
        self.assertEqual(len(nominal), 1)
        self.assertIn('can be above it', nominal[0])
        self.assertIn('The exact test never rejects a true null value more often than the level', nominal[0])
        self.assertTrue(any('never rejects a true null value more often than the significance level' in text
                            for text in exact['limitations']))

    def test_a_reported_test_carries_every_field_the_m3_approval_lists(self):
        result = run([one_mean()])['results'][0]
        self.assertEqual((result['status'], result['method']), ('reported', 'one_sample_t_test'))
        self.assertEqual(result['test']['degrees_of_freedom'], 9)
        self.assertEqual(result['data']['samples'][0]['n'], 10)
        self.assertEqual(result['significance_level'], 0.05)

    def test_every_method_reports_every_field(self):
        grouped = dict(method='two_means', column='count', group_column='line', groups=['a', 'b'], null_value=0,
                       independence_confirmed=True)
        paired = dict(method='paired_means', columns=['before', 'after'], null_value=0, independence_confirmed=True)
        counts = dict(method='one_proportion', successes=26, trials=200, null_value=0.1, independence_confirmed=True)
        results = [*run([one_mean(), grouped, paired], disclosure_mode='standard_analytical')['results'],
                   *infer_without_file(analyses=[dict(counts, test='exact'), dict(counts, test='score')])['results']]
        self.assertEqual([result['method'] for result in results],
                         ['one_sample_t_test', 'welch_two_sample_t', 'paired_t', 'one_proportion_exact_test',
                          'one_proportion_score_test'])
        for result in results:
            with self.subTest(method=result['method']):
                self.assertEqual(result['status'], 'reported')
                for field in REPORTED_FIELDS:
                    self.assertTrue(result[field], field)
                self.assertIsInstance(result['excluded'], dict)  # empty for counts: no file, nothing excluded
                self.assertTrue(result['test']['statistic_name'])
                self.assertIsNotNone(result['test']['p_value'])

    def test_numbers_are_those_of_the_methods(self):
        result = run([one_mean()])['results'][0]
        expected = inference_methods.one_mean(sample(WAFERS), 50, 'two_sided', 0.05)
        self.assertEqual(result['test']['statistic'], expected['statistic'])
        self.assertEqual(result['test']['p_value'], expected['p_value'])
        self.assertEqual(result['confidence_interval'], expected['interval'])
        self.assertEqual(result['effect_size']['estimate'], 3.7)  # 537/10 - 50, exactly

    def test_without_a_null_value_there_is_an_interval_and_no_test(self):
        result = run([one_mean(null_value=None)])['results'][0]
        self.assertEqual((result['method'], result['test'], result['hypotheses']), ('one_mean_t_interval', None, None))
        self.assertIsNotNone(result['confidence_interval'])

    def test_the_four_interpretation_rules(self):
        not_rejected = run([one_mean()])['results'][0]['interpretation']
        self.assertEqual(not_rejected['conclusion'], 'insufficient_evidence_against_null')
        self.assertIn('does not show that the null hypothesis is true', not_rejected['statistical'])
        rejected = run([one_mean(null_value=40)])['results'][0]['interpretation']
        self.assertEqual(rejected['conclusion'], 'evidence_against_null')
        self.assertIn('not of its size or its importance', rejected['statistical'])
        self.assertTrue(
            rejected['practical'].endswith('Statistical significance does not show practical importance.'))
        self.assertIsNone(rejected['causal'])
        two = run([dict(method='two_means', column='count', group_column='line', groups=['a', 'b'], null_value=0,
                        independence_confirmed=True)], disclosure_mode='standard_analytical')['results'][0]
        self.assertIn('shows an association, not a cause', two['interpretation']['causal'])
        self.assertIn('random assignment', two['interpretation']['causal'])
        paired = run([dict(method='paired_means', columns=['before', 'after'], null_value=0,
                           independence_confirmed=True)])['results'][0]
        self.assertIn('shows a change, not its cause', paired['interpretation']['causal'])

    def test_a_p_value_below_the_smallest_double_is_evidence_against_the_null(self):
        analysis = dict(method='one_proportion', successes=2000, trials=2000, null_value=0.5, test='exact',
                        independence_confirmed=True)
        result = infer_without_file(analyses=[analysis])['results'][0]
        self.assertEqual((result['test']['p_value'], result['test']['p_value_not_available']),
                         (None, 'below_smallest_representable_number'))  # 2 * 0.5**2000 is about 1e-602
        self.assertEqual(result['interpretation']['conclusion'], 'evidence_against_null')

    def test_practical_importance_needs_the_users_smallest_important_difference(self):
        def practical(null_value, difference):
            analysis = one_mean(null_value=null_value, smallest_important_difference=difference)
            return run([analysis])['results'][0]['interpretation']['practical_reading']
        self.assertEqual(practical(50, None), 'not_assessed')
        self.assertEqual(practical(40, 5), 'important')       # the interval (49.0, 58.4) minus 40 lies beyond 5
        self.assertEqual(practical(53, 10), 'negligible')     # minus 53 it lies within (-10, 10)
        self.assertEqual(practical(50, 5), 'inconclusive')
        self.assertEqual(practical(65, 5), 'important')       # minus 65 it lies below -5: an important decrease


class ReportedValues(unittest.TestCase):
    """Every number of a report, for each method, against a value worked out by hand from the wafer table: group a
    holds the odd wafers (50, 44, 61, 53, 67), group b the even ones (48, 56, 52, 55, 51), and each record's
    difference before minus after is its number modulo 3."""
    GROUPED = dict(method='two_means', column='count', group_column='line', groups=['a', 'b'], null_value=0,
                   independence_confirmed=True)
    PAIRED = dict(method='paired_means', columns=['before', 'after'], null_value=0, independence_confirmed=True)
    COUNTS = dict(method='one_proportion', successes=26, trials=200, null_value=0.1, independence_confirmed=True)

    def results(self):
        file_results = run([one_mean(), self.GROUPED, self.PAIRED], disclosure_mode='standard_analytical')['results']
        counts = infer_without_file(analyses=[dict(self.COUNTS, test='exact'), dict(self.COUNTS, test='score')])
        return [*file_results, *counts['results']]

    def assert_close(self, actual, expected):
        self.assertTrue(math.isclose(actual, expected, rel_tol=1e-14), (actual, expected))

    def test_estimates_samples_and_effects(self):
        one, two, paired, exact, score = self.results()
        self.assertEqual([part['n'] for part in two['data']['samples']], [5, 5])
        self.assertEqual([part['mean'] for part in two['data']['samples']], [55.0, 52.4])
        self.assert_close(two['data']['samples'][0]['standard_deviation'], math.sqrt(82.5))  # 330 / 4
        self.assert_close(two['data']['samples'][1]['standard_deviation'], math.sqrt(10.3))  # 41.2 / 4
        self.assertEqual((two['estimate']['value'], two['effect_size']['estimate']), (2.6, 2.6))
        self.assert_close(two['estimate']['standard_error'], math.sqrt(18.56))  # 82.5 / 5 + 10.3 / 5
        self.assertEqual([(part['role'], part['n'], part['mean']) for part in paired['data']['samples']],
                         [('differences', 10, 1.0)])
        self.assert_close(paired['data']['samples'][0]['standard_deviation'], math.sqrt(2 / 3))
        self.assertEqual((paired['estimate']['value'], paired['effect_size']['estimate']), (1.0, 1.0))
        self.assert_close(paired['test']['statistic'], math.sqrt(15))  # 1 / sqrt(2 / 3 / 10)
        for result in (exact, score):
            self.assertEqual((result['estimate']['value'], result['effect_size']['estimate']), (0.13, 0.03))
            self.assertEqual(result['data']['samples'],
                             [dict(role='sample', label=None, n=200, successes=26, mean=None,
                                   standard_deviation=None)])
        self.assertIsNone(exact['estimate']['standard_error'])
        self.assert_close(score['estimate']['standard_error'], math.sqrt(0.1 * 0.9 / 200))
        self.assert_close(score['test']['statistic'], math.sqrt(2))  # (26 - 20) / sqrt(200 * 0.1 * 0.9)
        self.assertEqual(one['effect_size']['reference'], 50.0)

    def test_statistics_are_named_for_each_method(self):
        self.assertEqual([(result['test']['statistic_name'], result['test']['degrees_of_freedom'])
                          for result in self.results()],
                         [('t', 9), ('t', two_degrees()), ('t', 9), ('number_of_successes', None), ('z', None)])
        self.assertEqual(self.results()[3]['test']['statistic'], 26)

    def test_questions_and_hypotheses_name_the_quantity_and_the_direction(self):
        one, two, paired, exact, _ = self.results()
        self.assertEqual(one['question'], 'Does the mean of count differ from 50?')
        self.assertEqual(two['hypotheses'],
                         dict(null='The population difference between the means of count, first group minus second '
                                   'equals 0.',
                              alternative='The population difference between the means of count, first group minus '
                                          'second differs from 0.'))
        self.assertEqual(paired['question'], 'Does the mean difference, before minus after differ from 0?')
        self.assertEqual(exact['hypotheses'], dict(null='The population proportion of successes equals 0.1.',
                                                   alternative='The population proportion of successes differs '
                                                               'from 0.1.'))
        greater, less = run([one_mean(alternative='greater'), one_mean(alternative='less')])['results']
        self.assertEqual((greater['question'], greater['hypotheses']['alternative']),
                         ('Does the mean of count exceed 50?', 'The population mean of count is greater than 50.'))
        self.assertEqual((less['question'], less['hypotheses']['alternative']),
                         ('Does the mean of count fall below 50?', 'The population mean of count is less than 50.'))
        estimate = run([one_mean(null_value=None)])['results'][0]
        self.assertEqual(estimate['question'], 'What is the mean of count, and how precisely do the data estimate it?')

    def test_summaries_and_counts_are_described_without_column_names(self):
        summary = dict(n=10, mean=5, standard_deviation=1)
        results = infer_without_file(analyses=[
            dict(method='one_mean', summary=summary, null_value=4, independence_confirmed=True),
            dict(method='two_means', summaries=[summary, summary], null_value=0, independence_confirmed=True),
            dict(method='paired_means', summary=summary, null_value=0, independence_confirmed=True),
            dict(method='one_proportion', successes=26, trials=200, independence_confirmed=True)])['results']
        self.assertEqual([result['question'] for result in results], [
            'Does the mean of the values differ from 4?',
            'Does the difference between the means of the values, first group minus second differ from 0?',
            'Does the mean difference, the two values differ from 0?',
            'What is the proportion of successes, and how precisely do the data estimate it?'])
        self.assertEqual([result['method'] for result in results],
                         ['one_sample_t_test', 'welch_two_sample_t', 'paired_t', 'wilson_interval'])
        self.assertEqual([[part['role'] for part in result['data']['samples']] for result in results],
                         [['sample'], ['first_group', 'second_group'], ['differences'], ['sample']])
        self.assertEqual(results[3]['effect_size'], None)  # an estimate without a null value has no reference

    def test_a_difference_without_a_null_value_is_measured_from_0(self):
        two = infer_without_file(analyses=[dict(method='two_means', summaries=[
            dict(n=10, mean=5, standard_deviation=1), dict(n=12, mean=4, standard_deviation=2)],
            independence_confirmed=True)])['results'][0]
        self.assertEqual((two['method'], two['test'], two['effect_size']['reference'], two['effect_size']['estimate']),
                         ('welch_two_sample_t', None, 0.0, 1.0))

    def test_the_assumptions_of_each_method(self):
        summary = dict(n=10, mean=5, standard_deviation=1)
        results = [*self.results(), *infer_without_file(analyses=[
            dict(method='one_mean', summary=summary, independence_confirmed=True)])['results']]
        self.assertEqual([[(item['id'], item['status']) for item in result['assumptions']] for result in results], [
            [INDEPENDENT, RANDOM, ('approximately_normal_mean', 'checked_met')],
            [INDEPENDENT, RANDOM, ('approximately_normal_mean', 'checked_met')],
            [INDEPENDENT, RANDOM, ('pairs_belong_together', 'confirmed_by_user'),
             ('approximately_normal_mean', 'checked_met')],
            [INDEPENDENT, RANDOM],
            [INDEPENDENT, RANDOM, ('enough_expected_counts', 'checked_met')],
            [INDEPENDENT, RANDOM, ('approximately_normal_mean', 'user_to_confirm')]])
        unconfirmed = run([one_mean(independence_confirmed=False)])['results'][0]['assumptions'][0]
        self.assertEqual(unconfirmed['status'], 'not_confirmed')


INDEPENDENT, RANDOM = ('independent_observations', 'confirmed_by_user'), ('random_sample', 'user_to_confirm')


class SampleDescriptions(unittest.TestCase):
    def test_the_standard_deviation_of_two_values_and_of_one(self):
        two, one = (dict(method='one_mean', summary=dict(n=n, mean=5, standard_deviation=1.5),
                         independence_confirmed=True) for n in (2, 1))
        results = infer_without_file(analyses=[two, one])['results']
        self.assertEqual([result['data']['samples'][0]['standard_deviation'] for result in results], [1.5, None])

    def test_the_effect_of_two_means_is_their_difference(self):
        summaries = [dict(n=10, mean=10, standard_deviation=1), dict(n=10, mean=4, standard_deviation=1)]
        result = infer_without_file(analyses=[dict(method='two_means', summaries=summaries, null_value=1,
                                                   independence_confirmed=True)])['results'][0]
        self.assertEqual((result['effect_size']['estimate'], result['effect_size']['reference']), (5.0, 1.0))


def two_degrees():
    """Welch–Satterthwaite for the two wafer groups: (82.5/5 + 10.3/5)**2 / ((82.5/5)**2/4 + (10.3/5)**2/4)."""
    first, second = Fraction(165, 10), Fraction(206, 100)
    return float((first + second) ** 2 / (first ** 2 / 4 + second ** 2 / 4))


class Flags(unittest.TestCase):
    def test_a_p_value_equal_to_the_level_is_not_evidence_against_the_null(self):
        counts = dict(method='one_proportion', successes=0, trials=4, null_value=0.5, alternative='less',
                      test='exact', independence_confirmed=True)
        result = infer_without_file(analyses=[counts], significance_level=0.0625)['results'][0]
        self.assertEqual(result['test']['p_value'], 0.0625)  # (1/2) ** 4, exactly
        self.assertEqual(result['interpretation']['conclusion'], 'insufficient_evidence_against_null')

    def test_a_test_and_its_interval_that_disagree_are_flagged(self):
        """2 successes in 11: the exact two-sided p-value is 0.065, but the Wilson interval ends at 0.477."""
        def flagged(successes, alternative='two_sided'):
            analysis = dict(method='one_proportion', successes=successes, trials=11, null_value=0.5,
                            alternative=alternative, independence_confirmed=True)
            result = infer_without_file(analyses=[analysis])['results'][0]
            return inference.DISAGREEMENT in result['limitations']
        self.assertEqual([flagged(2), flagged(9), flagged(5), flagged(2, 'less')], [True, True, False, False])

    def test_disagreement_compares_each_bound_with_the_null_value(self):
        def disagrees(lower, upper, rejected):
            return inference.interval_disagrees(dict(lower=lower, upper=upper), Fraction(1, 2), rejected)
        self.assertEqual([disagrees(0.6, 0.9, True), disagrees(0.6, 0.9, False), disagrees(0.1, 0.4, True),
                          disagrees(0.4, 0.6, False), disagrees(0.4, 0.6, True), disagrees(None, 0.4, True),
                          disagrees(0.6, None, False), disagrees(0.5, 0.7, False), disagrees(0.3, 0.5, False)],
                         [False, True, False, False, True, False, True, False, False])

    def test_practical_reading_at_the_smallest_important_difference(self):
        def reading(lower, upper):
            return inference.practical_reading(dict(interval=dict(lower=lower, upper=upper)), Fraction(5))
        self.assertEqual([reading(5.0, 9.0), reading(4.5, 9.0), reading(-9.0, -5.0), reading(-9.0, -4.5),
                          reading(-4.5, 4.5), reading(-5.0, 4.5), reading(-4.5, 5.0), reading(None, 4.5),
                          reading(-4.5, None), reading(None, -5.0), reading(5.0, None)],
                         ['important', 'inconclusive', 'important', 'inconclusive', 'negligible', 'inconclusive',
                          'inconclusive', 'inconclusive', 'inconclusive', 'important', 'important'])
        self.assertEqual(inference.practical_reading(None, Fraction(5)), 'not_assessed')


class Refusals(unittest.TestCase):
    def assert_withheld(self, result, status, reason):
        self.assertEqual((result['status'], result['reason']), (status, reason))
        self.assertTrue(result['resolution'])
        for field in ('test', 'confidence_interval', 'effect_size'):
            self.assertIsNone(result[field], field)

    def test_independence_must_be_confirmed(self):
        report = run([one_mean(independence_confirmed=False)])
        self.assert_withheld(report['results'][0], 'decision_required', 'independence_not_confirmed')
        self.assertEqual(report['status'], 'decisions_required')
        self.assertEqual(report['required_decisions'][0]['reason'], 'independence_not_confirmed')

    def test_independence_not_stated_is_not_confirmed_and_is_asked_first(self):
        unstated = one_mean()
        del unstated['independence_confirmed']
        report = run([unstated], rows=wafer_rows()[:9] + [(10, 500, 'b', 1, 1)])
        self.assert_withheld(report['results'][0], 'decision_required', 'independence_not_confirmed')
        self.assertEqual([item['reason'] for item in report['required_decisions']],
                         ['independence_not_confirmed', 'outliers_need_review'])

    def test_a_rejected_file_refuses_its_columns_and_keeps_summaries_and_counts(self):
        grouped = dict(method='two_means', column='count', group_column='line', groups=['a', 'b'],
                       independence_confirmed=True)
        summary = dict(method='one_mean', summary=dict(n=10, mean=5, standard_deviation=1), null_value=4,
                       independence_confirmed=True)
        counts = dict(method='one_proportion', successes=3, trials=12, null_value=0.5, independence_confirmed=True)
        report = infer_bytes(b'', 'empty.csv', analyses=[grouped, summary, counts], roles=ROLES,
                             disclosure_mode='standard_analytical')
        self.assertEqual(report['status'], 'rejected')
        self.assertEqual([(result['status'], result['reason']) for result in report['results']],
                         [('not_computable', 'file_rejected'), ('reported', None), ('reported', None)])
        self.assertEqual(report['decisions']['analyses'][0]['groups'], [None, None])

    def test_too_little_data(self):
        rows = [(1, 5, 'a', 5, 5), (2, 5, 'a', 5, 5)] + [(n, '', 'b', '', '') for n in range(3, 13)]
        report = run([one_mean()], rows=rows, disclosure_mode='standard_analytical')
        self.assert_withheld(report['results'][0], 'not_computable', 'no_variation')
        self.assertEqual(report['status'], 'completed')

    def test_a_decision_about_the_file_withholds_every_analysis_of_its_columns(self):
        """A record with too few cells leaves the reading of the table open; counts do not depend on it."""
        counts = dict(method='one_proportion', successes=3, trials=12, null_value=0.5, independence_confirmed=True)
        report = run([one_mean(), counts], rows=wafer_rows() + [(11, 52)])
        self.assert_withheld(report['results'][0], 'decision_required', 'table_needs_decision')
        self.assertEqual(report['results'][1]['status'], 'reported')
        self.assertEqual(report['status'], 'decisions_required')

    def test_an_empty_group(self):
        analysis = dict(method='two_means', column='count', group_column='line', groups=['a', 'c'],
                        independence_confirmed=True)
        self.assert_withheld(run([analysis], disclosure_mode='standard_analytical')['results'][0], 'not_computable',
                             'empty_group')

    def test_a_flagged_outlier_waits_for_the_users_review(self):
        rows = wafer_rows()[:9] + [(10, 500, 'b', 1, 1)]
        report = run([one_mean()], rows=rows)
        self.assert_withheld(report['results'][0], 'decision_required', 'outliers_need_review')
        reviewed = run([one_mean(outliers_reviewed=True)], rows=rows)['results'][0]
        self.assertEqual(reviewed['status'], 'reported')
        normality = next(item for item in reviewed['assumptions'] if item['id'] == 'approximately_normal_mean')
        self.assertEqual(normality['status'], 'reviewed_by_user')
        self.assertEqual(normality['details']['potential_outliers'], 1)
        self.assertEqual(normality['details']['records'], [])  # record numbers only in the detailed local mode
        detailed = run([one_mean(outliers_reviewed=True)], rows=rows, disclosure_mode='detailed_local')
        normality = next(item for item in detailed['results'][0]['assumptions']
                         if item['id'] == 'approximately_normal_mean')
        self.assertEqual(normality['details']['records'], [11])

    def test_below_30_values_a_mild_outlier_waits_for_review_too(self):
        rows = wafer_rows()[:9] + [(10, 83, 'b', 1, 1)]  # beyond 1.5 interquartile ranges, within 3
        self.assert_withheld(run([one_mean()], rows=rows)['results'][0], 'decision_required', 'outliers_need_review')

    def test_from_30_values_only_an_extreme_outlier_waits_for_review(self):
        rows = [(number, 50 + number % 10, 'a', 1, 1) for number in range(1, 30)] + [(30, 68, 'b', 1, 1)]
        result = run([one_mean()], rows=rows)['results'][0]  # 68 is beyond 1.5 interquartile ranges, within 3
        self.assertEqual(result['status'], 'reported')
        normality = next(item for item in result['assumptions'] if item['id'] == 'approximately_normal_mean')
        self.assertEqual((normality['status'], normality['details']['potential_outliers']), ('checked_met', 0))

    def test_the_rule_for_outliers_changes_at_30_values_exactly(self):
        def status(n):  # 68 is beyond 1.5 interquartile ranges, within 3
            rows = [(number, 50 + number % 10, 'a', 1, 1) for number in range(1, n)] + [(n, 68, 'b', 1, 1)]
            return run([one_mean()], rows=rows)['results'][0]['status']
        self.assertEqual([status(n) for n in (29, 30, 40)], ['decision_required', 'reported', 'reported'])

    def test_paired_columns_written_in_different_units_need_a_decision(self):
        rows = [(number, count, 'a', f'{count}%', count) for number, count in enumerate(WAFERS, start=1)]
        analysis = dict(method='paired_means', columns=['before', 'after'], null_value=0, independence_confirmed=True)
        self.assert_withheld(run([analysis], rows=rows, disclosure_mode='standard_analytical')['results'][0],
                             'decision_required', 'units_differ')

    def test_a_column_with_cells_that_are_not_numbers_needs_a_decision(self):
        rows = wafer_rows()[:9] + [(10, 'NA', 'b', 1, 1)]
        report = run([one_mean()], rows=rows)
        self.assert_withheld(report['results'][0], 'decision_required', 'column_needs_decision')
        decision = report['required_decisions'][0]
        self.assertEqual((decision['reason'], decision['records']), ('undeclared_missing_code', [11]))
        declared = run([one_mean()], rows=rows, missing_codes={'count': ['NA']}, disclosure_mode='standard_analytical')
        result = declared['results'][0]
        self.assertEqual((result['status'], result['excluded']['declared_missing_code']), ('reported', 1))

    def test_the_score_test_suggests_the_exact_test_when_its_condition_fails(self):
        analysis = dict(method='one_proportion', successes=5, trials=20, null_value=0.1, test='score',
                        independence_confirmed=True)
        result = infer_without_file(analyses=[analysis])['results'][0]
        self.assert_withheld(result, 'not_computable', 'success_failure_condition_not_met')
        self.assertIn('exact', result['resolution'])


class Designs(unittest.TestCase):
    def two_means(self, groups, **options):
        analysis = dict(method='two_means', column='count', group_column='line', groups=groups, null_value=0,
                        independence_confirmed=True)
        return run([analysis], **options)['results'][0]

    def test_welch_from_a_file_equals_the_method_on_the_groups(self):
        result = self.two_means(['a', 'b'], disclosure_mode='standard_analytical')
        odd, even = WAFERS[0::2], WAFERS[1::2]
        expected = inference_methods.welch(sample(odd), sample(even), 0, 'two_sided', 0.05)
        self.assertEqual((result['test']['statistic'], result['test']['p_value']),
                         (expected['statistic'], expected['p_value']))
        self.assertEqual([group['n'] for group in result['data']['samples']], [5, 5])

    def test_swapping_groups_changes_the_sign_only(self):
        forward = self.two_means(['a', 'b'], disclosure_mode='standard_analytical')
        backward = self.two_means(['b', 'a'], disclosure_mode='standard_analytical')
        self.assertEqual(backward['test']['statistic'], -forward['test']['statistic'])
        self.assertEqual(backward['test']['p_value'], forward['test']['p_value'])

    def test_group_labels_are_shown_only_for_an_authorized_column(self):
        hidden = self.two_means(['a', 'b'], disclosure_mode='standard_analytical')
        shown = self.two_means(['a', 'b'], disclosure_mode='standard_analytical', authorized_label_columns=['line'])
        self.assertEqual([group['label'] for group in hidden['data']['samples']], [None, None])
        self.assertEqual([group['label'] for group in shown['data']['samples']], ['a', 'b'])

    def test_groups_below_the_threshold_are_withheld_in_the_privacy_preserving_mode(self):
        report = run([dict(method='two_means', column='count', group_column='line', groups=['a', 'b'],
                           independence_confirmed=True)])
        self.assertEqual((report['results'][0]['status'], report['results'][0]['reason']),
                         ('withheld', 'below_disclosure_threshold'))
        self.assertEqual(report['disclosure']['mode'], 'privacy_preserving')
        self.assertEqual({entry['reason'] for entry in report['disclosure']['withheld']},
                         {'below_disclosure_threshold', 'label_not_authorized'})

    def test_records_outside_the_two_groups_are_counted_apart_from_missing_values(self):
        outside = [(number, 60, 'c', 1, 1) for number in range(11, 22)] + [(22, '', 'c', 1, 1)]
        rows = wafer_rows() + outside + [(23, '', 'a', 1, 1)]  # more records outside the groups than in them
        analysis = dict(method='two_means', column='count', group_column='line', groups=['a', 'b'],
                        independence_confirmed=True)
        result = run([analysis], rows=rows, disclosure_mode='standard_analytical')['results'][0]
        self.assertEqual(result['excluded'], dict(empty=1, declared_missing_code=0, outside_the_groups=12))

    def test_the_quality_findings_of_the_columns_used_go_with_the_result(self):
        rows = wafer_rows()
        rows[0] = (1, ' 50', 'a', 50, 49)
        counts = dict(method='one_proportion', successes=3, trials=12, independence_confirmed=True)
        results = run([one_mean(), counts], rows=rows, disclosure_mode='standard_analytical')['results']
        self.assertEqual([[finding['code'] for finding in result['data_quality']] for result in results],
                         [['surrounding_spaces'], []])

    def test_paired_differences_are_first_minus_second_within_each_record(self):
        rows = wafer_rows()
        rows[3] = (4, 56, 'b', '', 55)
        analysis = dict(method='paired_means', columns=['after', 'before'], null_value=0, independence_confirmed=True,
                        outliers_reviewed=True)
        result = run([analysis], rows=rows, disclosure_mode='standard_analytical')['results'][0]
        differences = [row[4] - row[3] for row in rows if row[3] != '']
        expected = inference_methods.one_mean(sample(differences), 0, 'two_sided', 0.05)
        self.assertEqual(result['test']['statistic'], expected['statistic'])
        self.assertEqual(result['excluded']['pair_incomplete'], 1)
        self.assertEqual(result['method'], 'paired_t')


class Privacy(unittest.TestCase):
    """What the reporting modes leave out of a result, and what the report records as withheld."""

    def test_the_report_says_when_it_shows_a_result_of_fewer_records_than_the_threshold(self):
        grouped = dict(method='two_means', column='count', group_column='line', groups=['a', 'b'], null_value=0,
                       independence_confirmed=True)
        self.assertIs(run([grouped], disclosure_mode='standard_analytical')['disclosure']['small_groups_shown'], True)
        self.assertIs(run([grouped])['disclosure']['small_groups_shown'], False)

    PAIRED = dict(method='paired_means', columns=['before', 'after'], null_value=0, independence_confirmed=True)
    GROUPED = dict(method='two_means', column='count', group_column='line', groups=['a', 'b'],
                   independence_confirmed=True)

    def test_a_withheld_result_shows_no_numbers_of_its_data(self):
        report = run([self.PAIRED], rows=wafer_rows()[:9])
        result = report['results'][0]
        self.assertEqual((result['status'], result['reason']), ('withheld', 'below_disclosure_threshold'))
        self.assertEqual([(sample['n'], sample['mean'], sample['standard_deviation'])
                          for sample in result['data']['samples']], [(None, None, None)])
        self.assertEqual(result['excluded'], {})
        self.assertIn(dict(analysis=1, column='before', item='result', reason='below_disclosure_threshold', count=1),
                      report['disclosure']['withheld'])

    def test_outlier_records_are_withheld_except_in_the_detailed_local_mode(self):
        rows = wafer_rows()
        rows[9] = (10, 67, 'b', 500, 66)  # a difference of 434

        def withheld(rows, mode):
            report = run([self.PAIRED], rows=rows, disclosure_mode=mode)
            return [(entry['column'], entry['item']) for entry in report['disclosure']['withheld']]
        self.assertEqual(withheld(rows, 'privacy_preserving'), [('before', 'outlier_records')])
        self.assertEqual(withheld(rows, 'detailed_local'), [])
        self.assertEqual(withheld(wafer_rows(), 'privacy_preserving'), [])

    def test_group_labels_are_withheld_only_for_two_groups_of_a_file(self):
        summaries = dict(method='two_means', summaries=[dict(n=10, mean=5, standard_deviation=1)] * 2,
                         independence_confirmed=True)
        report = run([one_mean(), self.GROUPED, summaries], disclosure_mode='standard_analytical')
        self.assertEqual([(entry['analysis'], entry['column'], entry['item'])
                          for entry in report['disclosure']['withheld']], [(2, 'line', 'group_labels')])

    def test_the_echoed_request_shows_group_labels_only_where_results_do(self):
        def echoed(**options):
            return run([one_mean(), self.GROUPED], **options)['decisions']['analyses']
        hidden = echoed()
        self.assertNotIn('groups', hidden[0])
        self.assertEqual(hidden[1]['groups'], [None, None])
        shown = echoed(disclosure_mode='standard_analytical', authorized_label_columns=['line'])
        self.assertEqual(shown[1]['groups'], ['a', 'b'])


class MultipleComparisons(unittest.TestCase):
    ANALYSES = [one_mean(), one_mean(null_value=45)]

    def test_counted_and_not_adjusted_unless_the_user_chooses(self):
        report = run(self.ANALYSES)
        self.assertEqual((report['multiple_comparisons']['analyses'], report['multiple_comparisons']['tests']), (2, 2))
        self.assertIsNone(report['results'][0]['test']['adjusted_p_value'])
        self.assertTrue(report['multiple_comparisons']['note'])

    def test_the_note_says_how_the_chance_of_a_false_positive_grows(self):
        self.assertIsNone(run([one_mean()])['multiple_comparisons']['note'])
        two = run(self.ANALYSES)['multiple_comparisons']
        self.assertIn('holds 2 analyses', two['note'])
        self.assertIn('up to 2 times that level', two['note'])
        self.assertEqual((two['adjustment'], two['reference'], two['per_analysis_significance_level']),
                         ('none', None, 0.05))
        adjusted = run(self.ANALYSES + [one_mean(null_value=None)], adjustment='bonferroni')['multiple_comparisons']
        self.assertEqual((adjusted['analyses'], adjusted['tests'], adjusted['per_analysis_significance_level']),
                         (3, 2, 0.05 / 3))
        self.assertIn('each of the 3 analyses uses the significance level divided by 3', adjusted['note'])
        self.assertEqual(adjusted['reference']['section'], "7.4.7.3. Bonferroni's method")

    def test_bonferroni_divides_the_level_by_the_number_of_analyses(self):
        report = run(self.ANALYSES, adjustment='bonferroni')
        first = report['results'][0]
        self.assertEqual((first['significance_level'], first['confidence_level']), (0.025, 0.975))
        self.assertEqual(first['test']['adjusted_p_value'], min(1.0, 2 * first['test']['p_value']))
        expected = inference_methods.one_mean(sample(WAFERS), 50, 'two_sided', 0.025)['interval']
        self.assertEqual(first['confidence_interval'], expected)

    def test_an_adjusted_p_value_is_at_most_1(self):
        report = run(self.ANALYSES + [one_mean(null_value=53.7)], adjustment='bonferroni')  # the sample's own mean
        self.assertEqual((report['results'][2]['test']['p_value'], report['results'][2]['test']['adjusted_p_value']),
                         (1.0, 1.0))


class Requests(unittest.TestCase):
    def test_bad_requests_are_refused_before_the_file_is_read(self):
        bad = ([], [dict(method='regression')], [one_mean(colour='red')], [one_mean(column='nowhere')],
               [one_mean(column='line')], [one_mean(alternative='bigger')],
               [dict(method='two_means', column='count', group_column='line', groups=['a', 'a'],
                     independence_confirmed=True)],
               [one_mean()] * (MAX_ANALYSES + 1))
        for analyses in bad:
            with self.subTest(analyses=analyses), self.assertRaises(ValueError):
                run(analyses)

    def test_columns_are_named_and_a_group_column_is_a_category_or_outcome(self):
        grouped = dict(method='two_means', column='count', group_column='before', groups=['a', 'b'],
                       independence_confirmed=True)
        for analysis, words in ((one_mean(column=' '), 'name each column'), (grouped, 'category or outcome')):
            with self.subTest(analysis=analysis), self.assertRaisesRegex(ValueError, words):
                run([analysis])

    def test_more_degrees_of_freedom_than_the_t_distribution_takes_is_refused(self):
        summary = dict(n=1_000_002, mean=5, standard_deviation=1)
        report = infer_without_file(analyses=[dict(method='one_mean', summary=summary, null_value=5,
                                                   independence_confirmed=True)])
        self.assertEqual((report['results'][0]['status'], report['results'][0]['reason']),
                         ('not_computable', 'degrees_of_freedom_above_limit'))
        at_the_limit = dict(n=1_000_001, mean=5, standard_deviation=1)  # 1,000,000 degrees of freedom
        report = infer_without_file(analyses=[dict(method='one_mean', summary=at_the_limit, null_value=5,
                                                   independence_confirmed=True)])
        self.assertEqual(report['results'][0]['test']['degrees_of_freedom'], 1_000_000)

    def test_bad_analyses_without_a_file_are_refused(self):
        counts = dict(method='one_proportion', successes=3, trials=12, null_value=0.5, independence_confirmed=True)
        summary = dict(n=10, mean=5, standard_deviation=1)
        bad = (dict(method='paired_means', columns=['before', ' before '], independence_confirmed=True),
               dict(method='paired_means', columns=['before'], independence_confirmed=True),
               dict(method='one_mean', summary=dict(summary, median=5)),
               dict(method='one_mean', summary=dict(summary, standard_deviation=-1)),
               dict(method='two_means', summaries=[summary]),
               dict(method='one_mean', summary=summary, column='count'),
               dict(counts, test='wald'), dict(counts, null_value=1), dict(counts, successes=13),
               dict(counts, smallest_important_difference=-0.1), dict(counts, independence_confirmed='yes'),
               dict(counts, null_value=float('nan')), 'one_mean')
        for analysis in bad:
            with self.subTest(analysis=analysis), self.assertRaises(ValueError):
                infer_without_file(analyses=[analysis])

    def test_the_data_are_given_in_exactly_one_complete_form(self):
        counts = dict(method='one_proportion', successes=3, trials=12, null_value=0.5, independence_confirmed=True)
        summary = dict(n=10, mean=5, standard_deviation=1)
        bad = (dict(method='one_proportion', successes=3, independence_confirmed=True),
               dict(counts, summary=summary), dict(method='one_mean', independence_confirmed=True),
               dict(counts, outliers_reviewed='yes'), dict(counts, null_value=0),
               dict(method='one_mean', summary=dict(n=10, mean=5), independence_confirmed=True),
               dict(method='two_means', summaries=[summary, summary, summary], independence_confirmed=True),
               dict(method='two_means', summaries=summary, independence_confirmed=True),
               dict(method='paired_means', columns=['before', 3], independence_confirmed=True),
               dict(method='paired_means', columns='before', independence_confirmed=True))
        for analysis in bad:
            with self.subTest(analysis=analysis), self.assertRaises(ValueError):
                infer_without_file(analyses=[analysis]) if 'columns' not in analysis else run([analysis])
        good = (dict(counts, smallest_important_difference=0), dict(counts, null_value=0.999, test='exact'),
                dict(counts, outliers_reviewed=False))
        for analysis in good:
            with self.subTest(analysis=analysis):
                self.assertEqual(infer_without_file(analyses=[analysis])['results'][0]['status'], 'reported')

    def test_group_labels_are_compared_exactly_as_written(self):
        rows = [(number, count, 'a' if number % 2 else 'a ', count, count) for number, count
                in enumerate(WAFERS * 2, start=1)]
        analysis = dict(method='two_means', column='count', group_column='line', groups=['a', 'a '],
                        independence_confirmed=True)
        result = run([analysis], rows=rows, disclosure_mode='standard_analytical')['results'][0]
        self.assertEqual([part['n'] for part in result['data']['samples']], [10, 10])

    def test_two_groups_are_two_different_texts(self):
        grouped = dict(method='two_means', column='count', group_column='line', independence_confirmed=True)
        same = ''.join(['a', 'b'])  # equal to 'ab', but another object
        for groups in (['a', 'b', 'c'], ['a'], ['a', 3], 'ab', [same, 'ab']):
            with self.subTest(groups=groups), self.assertRaisesRegex(ValueError, 'two different labels'):
                run([dict(grouped, groups=groups)])

    def test_the_columns_of_an_analysis_differ_without_surrounding_spaces(self):
        with self.assertRaisesRegex(ValueError, 'two different columns'):
            run([dict(Privacy.PAIRED, columns=['before', ' before'])])
        with self.assertRaisesRegex(ValueError, 'group column as category or outcome'):
            run([dict(Privacy.GROUPED, group_column='count')])

    def test_at_most_20_analyses_numbered_from_1(self):
        counts = dict(method='one_proportion', successes=3, trials=12, independence_confirmed=True)
        report = infer_without_file(analyses=[counts] * 20)
        self.assertEqual([result['analysis'] for result in report['results']], list(range(1, 21)))
        with self.assertRaisesRegex(ValueError, 'at most 20'):
            infer_without_file(analyses=[counts] * 21)
        with self.assertRaisesRegex(ValueError, '^Analysis 2: '):
            infer_without_file(analyses=[counts, dict(counts, test='wald')])

    def test_an_unknown_name_is_reported_first_in_alphabetical_order(self):
        counts = dict(method='one_proportion', successes=3, trials=12, independence_confirmed=True)
        with self.assertRaisesRegex(TypeError, "'colour'"):
            infer_without_file(analyses=[counts], zebra=1, colour='red')
        with self.assertRaisesRegex(ValueError, "unknown field 'colour'"):
            infer_without_file(analyses=[dict(counts, zebra=1, colour='red')])

    def test_an_analysis_gives_its_data_in_one_form_only(self):
        with self.assertRaisesRegex(ValueError, 'give the data as'):
            run([one_mean(summary=dict(n=10, mean=5, standard_deviation=1))])

    def test_every_analysis_of_the_file_needs_the_roles_of_its_columns(self):
        counts = dict(method='one_proportion', successes=3, trials=12, independence_confirmed=True)
        with self.assertRaisesRegex(ValueError, 'Analysis 2: declare the role of column'):
            run([counts, one_mean()], roles={'line': 'category'})

    def test_a_null_proportion_outside_0_and_1_is_refused_with_its_analysis(self):
        counts = dict(method='one_proportion', successes=3, trials=12, test='exact', independence_confirmed=True)
        for null in (0, 1, -0.5, 1.5):
            with self.subTest(null=null), self.assertRaisesRegex(ValueError, 'Analysis 1: the null proportion'):
                infer_without_file(analyses=[dict(counts, null_value=null)])

    def test_bad_options_are_refused(self):
        counts = [dict(method='one_proportion', successes=3, trials=12, independence_confirmed=True)]
        for options in (dict(significance_level=0.6), dict(significance_level=0.0001), dict(adjustment='holm'),
                        dict(disclosure_mode='open'), dict(authorized_label_columns=['line']),
                        dict(disclosure_threshold=5), dict(disclosure_threshold=10.5),
                        dict(roles={'count': 'measurement'})):
            with self.subTest(options=options), self.assertRaises(ValueError):
                infer_without_file(analyses=counts, **options)
        with self.assertRaises(TypeError):
            infer_without_file(analyses=counts, colour='red')

    def test_an_analysis_of_a_column_needs_a_file_and_a_file_needs_one(self):
        with self.assertRaises(ValueError):
            infer_without_file(analyses=[one_mean()])
        with self.assertRaises(ValueError):
            run([dict(method='one_proportion', successes=3, trials=12, independence_confirmed=True)])

    def test_summaries_and_counts_need_no_file(self):
        report = infer_without_file(analyses=[
            dict(method='one_mean', summary=dict(n=10, mean=53.7, standard_deviation=6.567), null_value=50,
                 independence_confirmed=True),
            dict(method='two_means', summaries=[dict(n=6, mean=13, standard_deviation=0.9),
                                                dict(n=8, mean=11.3, standard_deviation=0.8)],
                 independence_confirmed=True),
            dict(method='one_proportion', successes=26, trials=200, null_value=0.1, alternative='greater',
                 test='score', independence_confirmed=True)])
        self.assertEqual([result['status'] for result in report['results']], ['reported'] * 3)
        self.assertEqual(report['results'][0]['data']['source'], 'summary')
        self.assertIsNone(report['data_quality'])
        normality = next(item for item in report['results'][0]['assumptions']
                         if item['id'] == 'approximately_normal_mean')
        self.assertEqual(normality['status'], 'user_to_confirm')

    def test_summaries_can_go_with_a_file_in_one_request(self):
        summaries = dict(method='two_means', summaries=[dict(n=6, mean=13, standard_deviation=0.9),
                                                         dict(n=8, mean=11.3, standard_deviation=0.8)],
                         independence_confirmed=True)
        report = run([one_mean(), summaries], disclosure_mode='standard_analytical')
        self.assertEqual([result['status'] for result in report['results']], ['reported', 'reported'])
        self.assertEqual(report['results'][1]['data']['source'], 'summary')


if __name__ == '__main__':
    unittest.main()
