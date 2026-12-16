"""V3-R-24: the application interface. A request in, a response out, with no AI service and no network."""
import base64
import json
import pathlib
import tempfile
import unittest
from unittest import mock

import support  # noqa: F401  makes the statevidence package importable when this file runs alone
from statevidence import interface
from statevidence.data_quality import LIMITS
from statevidence.interface import handle

CSV = b'id,amount\nc1,10\nc2,12\n'


def request(content=CSV, file_name='data.csv', **options):
    return dict(operation='data_quality_profile',
                input=dict(content_base64=base64.b64encode(content).decode('ascii'), file_name=file_name),
                options=options)


def error_of(response):
    return response['error']['code'], response['error']['field']


class Success(unittest.TestCase):
    def test_a_profile_of_content(self):
        response = handle(request(key=['id'], roles={'amount': 'measurement'}))
        self.assertEqual((response['ok'], response['error'], response['operation'], response['interface_version']),
                         (True, None, 'data_quality_profile', interface.INTERFACE_VERSION))
        self.assertEqual(interface.INTERFACE_VERSION, '1.2.0')
        report = response['result']
        self.assertEqual((report['status'], report['input']['file_name'], report['decisions']['key']),
                         ('no_findings', 'data.csv', ['id']))
        json.dumps(response, allow_nan=False)

    def test_a_rejected_file_is_still_a_processed_request(self):
        response = handle(request(b'%PDF-1.7'))
        self.assertEqual((response['ok'], response['result']['status'], response['result']['processing']),
                         (True, 'rejected', 'rejected'))

    def test_options_set_to_null_are_not_decisions(self):
        report = handle(request(encoding=None, key=None, roles=None, header_row=None))['result']
        self.assertEqual((report['decisions']['key'], report['decisions']['roles']), ([], {}))

    def test_a_path_only_where_the_caller_allows_it(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / 'data.csv'
            path.write_bytes(CSV)
            given = dict(operation='data_quality_profile', input=dict(path=str(path)))
            self.assertEqual(error_of(handle(given)), ('paths_not_allowed', 'input.path'))
            self.assertEqual(handle(given, allow_paths=True)['result']['input']['sha256'],
                             handle(request())['result']['input']['sha256'])
            given['input']['path'] = str(path.with_name('missing.csv'))
            self.assertEqual(error_of(handle(given, allow_paths=True)), ('file_not_found', 'input.path'))
            given['input']['path'] = folder
            self.assertEqual(error_of(handle(given, allow_paths=True)), ('file_not_readable', 'input.path'))

    def test_the_caller_sets_the_limits(self):
        report = handle(request(), limits=LIMITS._replace(max_records=1))['result']
        self.assertEqual((report['rejection']['code'], report['limits']['max_records']), ('too_many_records', 1))


class Errors(unittest.TestCase):
    def test_requests_of_the_wrong_form(self):
        cases = (([], ('invalid_request', None)), (dict(request(), extra=1), ('invalid_request', 'extra')),
                 (dict(request(), operation='fit_model'), ('unknown_operation', 'operation')),
                 (dict(request(), operation=['x']), ('unknown_operation', 'operation')),
                 (dict(request(), input=None), ('invalid_request', 'input')),
                 (dict(request(), input=dict(path='a', file_name='b')), ('invalid_request', 'input')),
                 (dict(request(), input=dict(content_base64='', file_name='a')),
                  ('invalid_request', 'input.content_base64')),
                 (dict(request(), input=dict(content_base64='YQ==', file_name=7)), ('invalid_request', 'input.file_name')),
                 (dict(request(), input=dict(content_base64='not base64!', file_name='a')),
                  ('invalid_request', 'input.content_base64')),
                 (dict(request(), input=dict(content_base64='YWJj!', file_name='a')),  # 'abc' if '!' were dropped
                  ('invalid_request', 'input.content_base64')),
                 (dict(request(), zz=1, extra=1), ('invalid_request', 'extra')),
                 (dict(request(), options=[]), ('invalid_request', 'options')),
                 (request(weight='x'), ('invalid_request', 'options.weight')),
                 (request(key='id'), ('invalid_request', 'options.key')),
                 (request(header_row='2'), ('invalid_request', 'options.header_row')))
        for given, expected in cases:
            with self.subTest(given=given):
                response = handle(given)
                self.assertEqual((response['ok'], response['result'], error_of(response)), (False, None, expected))
                json.dumps(response, allow_nan=False)

    def test_an_unknown_operation_is_not_echoed(self):
        response = handle(dict(request(), operation='x' * 500))
        self.assertIsNone(response['operation'])
        self.assertNotIn('xxxx', json.dumps(response))

    def test_option_values_the_engine_refuses(self):
        for options, words in ((dict(encoding='latin-9'), 'Unknown encoding'), (dict(key=['missing']), 'names 0'),
                               (dict(roles={'id': 'weight'}), 'Unknown role'), (dict(header_row=0), 'header row'),
                               (dict(header_row=True), 'header row'), (dict(key=[1]), 'by their names')):
            with self.subTest(options=options):
                response = handle(request(**options))
                self.assertEqual(error_of(response), ('invalid_option', 'options'))
                self.assertIn(words, response['error']['message'])

    def test_content_beyond_the_limit_is_refused_before_it_is_decoded(self):
        limits = LIMITS._replace(max_bytes=30)
        self.assertTrue(handle(request(b'a' * 30), limits=limits)['ok'])
        self.assertTrue(handle(request(b'a' * 31), limits=LIMITS._replace(max_bytes=31))['ok'])  # 44 characters
        with mock.patch.object(interface.base64, 'b64decode', side_effect=AssertionError('decoded')):
            response = handle(request(b'a' * 31), limits=limits)
        self.assertEqual(error_of(response), ('input_too_large', 'input.content_base64'))
        self.assertIn('30 bytes', response['error']['message'])

    def test_engine_faults_are_reported_without_their_text(self):
        for raised, code in ((MemoryError(), 'insufficient_memory'), (RuntimeError('secret cell value'), 'internal_error')):
            with self.subTest(code=code), mock.patch.object(interface, 'profile_bytes', side_effect=raised):
                response = handle(request())
                self.assertEqual(error_of(response), (code, None))
                self.assertNotIn('secret', json.dumps(response))

    def test_long_messages_are_shortened(self):
        """To 300 characters, as ADR-15 says."""
        response = handle(request(key=['k' * 1000]))
        self.assertEqual(len(response['error']['message']), 300)


def exploration(content=CSV, **options):
    return dict(request(content, **options), operation='exploratory_analysis')


def distribution(**options):
    return dict(operation='probability_distribution', options=options)


class Operations(unittest.TestCase):
    """Interface 1.1.0 adds an exploratory analysis of a file and a probability distribution without a file."""

    def test_an_exploration_of_content(self):
        response = handle(exploration(roles={'amount': 'measurement', 'id': 'identifier'},
                                      missing_codes={'amount': ['NA']}, disclosure_mode='standard_analytical'))
        report = response['result']
        self.assertEqual((response['ok'], response['operation'], report['report'], report['status']),
                         (True, 'exploratory_analysis', 'exploration', 'summaries_available'))
        self.assertEqual(report['columns'][1]['summary']['statistics']['mean'], 11)
        json.dumps(response, allow_nan=False)

    def test_requests_decoded_from_json_text(self):
        """A caller sends JSON text, so the operation names are new strings, not the constants of this file."""
        reports = dict(data_quality_profile='data_quality', exploratory_analysis='exploration',
                       probability_distribution='probability_distribution')
        for made in (request(), exploration(roles={'amount': 'measurement'}),
                     distribution(distribution='normal', function='quantile', value=0.975)):
            decoded = json.loads(json.dumps(made))
            with self.subTest(operation=decoded['operation']):
                response = handle(decoded)
                self.assertEqual((response['ok'], response['result']['report']),
                                 (True, reports[made['operation']]))

    def test_each_operation_takes_only_its_own_options(self):
        self.assertEqual(error_of(handle(request(group_by='id'))), ('invalid_request', 'options.group_by'))
        self.assertEqual(error_of(handle(exploration(rare_count='5'))), ('invalid_request', 'options.rare_count'))
        self.assertEqual(error_of(handle(exploration(rare_count=0))), ('invalid_option', 'options'))
        self.assertEqual(error_of(handle(distribution(distribution='t', function='quantile', value=0.9, key=['a']))),
                         ('invalid_request', 'options.key'))

    def test_a_distribution_without_a_file(self):
        response = handle(distribution(distribution='normal', function='quantile', value=0.975))
        # The double nearest the exact quantile of the double 0.975, found with an 80-digit erf: the exact
        # quantile lies 0.13 of a unit in the last place above it. 1.959963984540054 belongs to the decimal 0.975.
        self.assertEqual((response['ok'], response['operation'], response['result']['result']),
                         (True, 'probability_distribution', 1.9599639845400538))
        given = dict(distribution(distribution='normal', function='quantile', value=0.975), input=request()['input'])
        self.assertEqual(error_of(handle(given)), ('invalid_request', 'input'))

    def test_distribution_requests_the_engine_refuses(self):
        cases = ((dict(distribution='normal', function='quantile', value='0.5'), ('invalid_request', 'options.value')),
                 (dict(distribution='normal', function='quantile'), ('invalid_option', 'options')),
                 (dict(distribution='normal', function='quantile', value=True), ('invalid_option', 'options')),
                 (dict(distribution='gamma', function='quantile', value=0.5), ('invalid_option', 'options')),
                 (dict(distribution='t', function='quantile', value=0.5, parameters={'degrees_of_freedom': 0.1}),
                  ('invalid_option', 'options')),
                 (dict(distribution='binomial', function='quantile', value=0.5,
                       parameters={'trials': 100_001, 'probability': 0.5}), ('not_computable', 'options')))
        for options, expected in cases:
            with self.subTest(options=options):
                response = handle(distribution(**options))
                self.assertEqual((response['ok'], error_of(response)), (False, expected))
        self.assertIn('too close to call', handle(distribution(**cases[-1][0]))['error']['message'])


def inference(content=CSV, **options):
    if content is None:
        return dict(operation='statistical_inference', options=options)
    return dict(request(content, **options), operation='statistical_inference')


COUNTS = dict(method='one_proportion', successes=26, trials=200, null_value=0.1, alternative='greater', test='score',
              independence_confirmed=True)


class Inference(unittest.TestCase):
    """Interface 1.2.0 adds statistical_inference, with a file or, for summaries and counts, without one, and the
    reporting modes of exploratory_analysis. A request of 1.1.0 is still valid."""

    def test_an_inference_of_content_is_the_engine_s_report(self):
        from statevidence.inference import infer_bytes
        options = dict(roles={'amount': 'measurement'}, disclosure_mode='standard_analytical',
                       analyses=[dict(method='one_mean', column='amount', null_value=10, independence_confirmed=True)])
        response = handle(inference(**options))
        self.assertEqual((response['ok'], response['operation'], response['result']['report']),
                         (True, 'statistical_inference', 'inference'))
        self.assertEqual(response['result'], infer_bytes(CSV, 'data.csv', **options))
        json.dumps(response, allow_nan=False)

    def test_summaries_and_counts_need_no_file(self):
        response = handle(inference(None, analyses=[COUNTS], significance_level=0.05, adjustment='bonferroni'))
        self.assertEqual((response['ok'], response['result']['results'][0]['status']), (True, 'reported'))

    def test_a_request_read_from_json_text_is_handled_alike(self):
        """Names read from JSON are new strings, so the operation must be compared by value."""
        response = handle(json.loads(json.dumps(inference(None, analyses=[COUNTS]))))
        self.assertEqual((response['ok'], response['result']['results'][0]['status']), (True, 'reported'))

    def test_inference_requests_the_engine_refuses(self):
        cases = ((inference(None, analyses=[COUNTS], significance_level='0.05'), ('invalid_request',
                                                                                  'options.significance_level')),
                 (inference(None, analyses=COUNTS), ('invalid_request', 'options.analyses')),
                 (inference(None, analyses=[COUNTS], group_by='x'), ('invalid_request', 'options.group_by')),
                 (inference(None, analyses=[]), ('invalid_option', 'options')),
                 (inference(None, analyses=[dict(COUNTS, method='regression')]), ('invalid_option', 'options')),
                 (inference(None, analyses=[dict(method='one_mean', column='amount')]), ('invalid_option', 'options')),
                 (inference(None, analyses=[COUNTS], disclosure_threshold=5), ('invalid_option', 'options')))
        for given, expected in cases:
            with self.subTest(given=given):
                response = handle(given)
                self.assertEqual((response['ok'], error_of(response)), (False, expected))

    def test_the_reporting_modes_of_an_exploration(self):
        table = b'id,channel\n' + b''.join(b'c%d,%s\n' % (n, b'a' if n % 2 else b'b') for n in range(30))
        private = handle(exploration(table, roles={'channel': 'category'}))['result']
        shown = handle(exploration(table, roles={'channel': 'category'}, disclosure_mode='standard_analytical',
                                   authorized_label_columns=['channel']))['result']
        self.assertEqual([item['label'] for item in private['columns'][1]['summary']['frequencies']], [None, None])
        self.assertEqual([item['label'] for item in shown['columns'][1]['summary']['frequencies']], ['a', 'b'])
        self.assertEqual(error_of(handle(exploration(table, disclosure_threshold='10'))),
                         ('invalid_request', 'options.disclosure_threshold'))


if __name__ == '__main__':
    unittest.main()
