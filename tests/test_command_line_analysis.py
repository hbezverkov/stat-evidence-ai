"""V3-R-14, V3-R-15 and M3 on the command line: analyze.py explore, analyze.py distribution and analyze.py infer.

The command line passes the user's decisions to the engine unchanged and prints its report; it adds no
calculation of its own.
"""
import json
import pathlib
import tempfile
import unittest

from support import run_cli, run_cli_json
from statevidence.distributions import distribution_report
from statevidence.exploration import explore_file
from statevidence.inference import infer_file, infer_without_file

TABLE = 'id,amount,channel\nc1,10,email\nc2,NA,web\nc3,12.5,web\nc4,,store\n'


class Explore(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = pathlib.Path(folder.name) / 'data.csv'
        self.path.write_text(TABLE, encoding='utf-8')

    def test_the_options_reach_the_engine_unchanged(self):
        printed = run_cli_json('explore', self.path, '--role', 'id=identifier', '--role', 'amount=measurement',
                               '--role', 'channel=category', '--missing-code', 'amount=NA', '--missing-code-all', '-',
                               '--group-by', 'channel', '--percentiles', '2.5,50,90', '--percentile-method',
                               'hyndman_fan_7', '--rare-count', '2', '--max-categories', '3', '--max-groups', '4',
                               '--key', 'id', '--number-format', 'decimal_point', '--disclosure-mode',
                               'detailed_local', '--authorize-labels', 'channel', '--disclosure-threshold', '11')
        expected = explore_file(self.path, roles=dict(id='identifier', amount='measurement', channel='category'),
                                missing_codes={'amount': ['NA']}, missing_codes_all_columns=['-'], group_by='channel',
                                percentiles=[2.5, 50, 90], percentile_method='hyndman_fan_7', rare_count=2,
                                max_categories=3, max_groups=4, key=['id'], number_format='decimal_point',
                                disclosure_mode='detailed_local', authorized_label_columns=['channel'],
                                disclosure_threshold=11)
        self.assertEqual(printed, json.loads(json.dumps(expected)))
        amount = printed['columns'][1]
        self.assertEqual((amount['summary']['n'], amount['missing']), (2, dict(empty=1, declared_missing_code=1)))

    def test_without_options_it_only_describes(self):
        printed = run_cli_json('explore', self.path)
        self.assertEqual(printed['status'], 'summaries_available')
        self.assertEqual({column['not_summarized_reason'] for column in printed['columns']}, {'no_role_declared'})

    def test_a_column_name_may_contain_an_equals_sign_but_a_code_may_not(self):
        self.path.write_text('a=b\nNA\n1\n', encoding='utf-8')
        printed = run_cli_json('explore', self.path, '--role', 'a=b=measurement', '--missing-code', 'a=b=NA')
        self.assertEqual(printed['decisions']['missing_codes'], {'a=b': ['NA']})
        self.assertEqual(printed['columns'][0]['missing']['declared_missing_code'], 1)

    def test_bad_options_end_with_a_message(self):
        cases = ((('--missing-code', 'NA'), 'COLUMN=CODE'), (('--missing-code', 'amount=NA', '--missing-code', 'amount='),
                                                              'COLUMN=CODE'),
                 (('--percentiles', '50,x'), 'number'), (('--percentiles', '0'), 'between 0 and 100'),
                 (('--rare-count', '0'), 'at least 1'), (('--group-by', 'amount', '--role', 'amount=measurement'),
                                                          'Group by'))
        for arguments, words in cases:
            with self.subTest(arguments=arguments):
                status, stdout, stderr = run_cli('explore', self.path, *arguments)
                self.assertEqual((status, stdout), (2, ''))
                self.assertIn(words, stderr)


class Infer(unittest.TestCase):
    ANALYSIS = '{"method": "one_mean", "column": "amount", "null_value": 10, "independence_confirmed": true}'
    COUNTS = ('{"method": "one_proportion", "successes": 26, "trials": 200, "null_value": 0.1, '
              '"independence_confirmed": true}')

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = pathlib.Path(folder.name) / 'data.csv'
        self.path.write_text(TABLE, encoding='utf-8')

    def test_the_options_reach_the_engine_unchanged(self):
        printed = run_cli_json('infer', self.path, '--role', 'amount=measurement', '--missing-code', 'amount=NA',
                               '--analysis', self.ANALYSIS, '--analysis', self.COUNTS, '--significance-level', '0.1',
                               '--adjustment', 'bonferroni', '--disclosure-mode', 'standard_analytical')
        expected = infer_file(self.path, roles={'amount': 'measurement'}, missing_codes={'amount': ['NA']},
                              analyses=[json.loads(self.ANALYSIS), json.loads(self.COUNTS)], significance_level=0.1,
                              adjustment='bonferroni', disclosure_mode='standard_analytical')
        self.assertEqual(printed, json.loads(json.dumps(expected)))
        self.assertEqual(printed['multiple_comparisons']['per_analysis_significance_level'], 0.05)

    def test_summaries_and_counts_need_no_file(self):
        printed = run_cli_json('infer', '--analysis', self.COUNTS)
        self.assertEqual(printed, json.loads(json.dumps(infer_without_file(analyses=[json.loads(self.COUNTS)]))))

    def test_bad_requests_end_with_a_message(self):
        cases = (((), 'at least one analysis'), (('--analysis', '{"method": '), 'JSON'),
                 (('--analysis', '[1]'), 'object'), (('--analysis', self.ANALYSIS), 'need a file'),
                 (('--analysis', self.COUNTS, '--significance-level', '0.9'), 'from 0.001 to 0.5'),
                 (('--analysis', self.COUNTS, '--adjustment', 'holm'), 'invalid choice'),
                 (('--analysis', '{"method": "one_mean", "method": "one_proportion"}'), 'more than once'),
                 (('--analysis', self.COUNTS.replace('0.1', 'NaN')), 'not a JSON number'),
                 (('--analysis', self.COUNTS, '--authorize-labels', 'channel'), 'standard_analytical'))
        for arguments, words in cases:
            with self.subTest(arguments=arguments):
                status, stdout, stderr = run_cli('infer', *arguments)
                self.assertEqual((status, stdout), (2, ''))
                self.assertIn(words, stderr)

    def test_a_message_names_the_analysis_by_its_number_from_1_and_the_first_name_repeated(self):
        repeated = '{"null_value": 1, "method": "one_mean", "null_value": 2, "method": "one_mean"}'
        status, stdout, stderr = run_cli('infer', '--analysis', self.COUNTS, '--analysis', repeated)
        self.assertEqual((status, stdout), (2, ''))
        self.assertIn("Analysis 2 names 'method' more than once", stderr)


class Distribution(unittest.TestCase):
    def test_the_engine_result_is_printed(self):
        printed = run_cli_json('distribution', 't', 'upper_quantile', '0.025', '--parameter', 'degrees_of_freedom=10')
        self.assertEqual(printed, distribution_report('t', 'upper_quantile', {'degrees_of_freedom': 10}, 0.025))
        self.assertEqual(run_cli_json('distribution', 'normal', 'quantile', '0.5')['result'], 0)

    def test_parameters_keep_whole_numbers_whole(self):
        printed = run_cli_json('distribution', 'binomial', 'probability', '3', '--parameter', 'trials=10',
                               '--parameter', 'probability=0.5')
        self.assertEqual((printed['parameters'], printed['value']), ({'trials': 10, 'probability': 0.5}, 3))
        self.assertAlmostEqual(printed['result'], 120 / 1024, delta=1e-15)

    def test_bad_requests_end_with_a_message(self):
        cases = ((('t', 'quantile', '0.5'), 'needs the parameter'), (('gamma', 'quantile', '0.5'), 'invalid choice'),
                 (('normal', 'quantile', '1.5'), 'above 0 and below 1'), (('normal', 'quantile', 'inf'), 'finite'),
                 (('normal', 'quantile', '0.5', '--parameter', 'mean'), 'NAME=VALUE'),
                 (('normal', 'quantile', '0.5', '--parameter', 'mean=x'), 'number'),
                 (('binomial', 'quantile', '0.5', '--parameter', 'trials=100001', '--parameter', 'probability=0.5'),
                  'too close to call'))
        for arguments, words in cases:
            with self.subTest(arguments=arguments):
                status, stdout, stderr = run_cli('distribution', *arguments)
                self.assertEqual((status, stdout), (2, ''))
                self.assertIn(words, stderr)


if __name__ == '__main__':
    unittest.main()
