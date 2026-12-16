"""V3-R-14, V3-R-15 and V3-R-23: the versioned schemas of the exploration report, the distribution report and
interface 1.2.0.

Reports made from many tables, including random ones with random roles, missing codes and reporting modes, are
checked against the schemas with a validator that does not come from the engine. The schemas' lists of codes are
checked against the engine's; requests of interfaces 1.0.0 and 1.1.0 are checked to stay valid, and reports with
nothing withheld to match the published exploration contract 1.0.0.
"""
import base64
import copy
import importlib.util
import os
import random
import unittest

from json_schema_subset import errors, load
from support import ROOT
from workbook_files import formula, number, row, sheet, table, text, workbook
from statevidence import descriptive, disclosure, distributions, exploration
from statevidence.customer_ids import CONFIRMABLE_DIFFERENCES
from statevidence.distributions import DISTRIBUTIONS, FUNCTIONS, distribution_report
from statevidence.exploration import explore_bytes
from statevidence.interface import INTERFACE_VERSION, MESSAGES, OPERATION_OPTIONS, OPERATIONS, handle

SCHEMAS = ROOT / '.claude/skills/statistical-evidence/scripts/statevidence/schemas'
READER = importlib.util.find_spec('openpyxl') is not None or bool(os.environ.get('STATEVIDENCE_REQUIRE_EXCEL'))
EXPLORATION = load(SCHEMAS, 'exploration-1.1.0.schema.json')
PUBLISHED_EXPLORATION = load(SCHEMAS, 'exploration-1.0.0.schema.json')
DISTRIBUTION = load(SCHEMAS, 'distribution-1.0.0.schema.json')
REQUEST, RESPONSE = (load(SCHEMAS, 'interface-request-1.2.0.schema.json'),
                     load(SCHEMAS, 'interface-response-1.2.0.schema.json'))
REQUEST_1_1, RESPONSE_1_1 = (load(SCHEMAS, 'interface-request-1.1.0.schema.json'),
                             load(SCHEMAS, 'interface-response-1.1.0.schema.json'))
OLD_REQUEST = load(SCHEMAS, 'interface-request-1.0.0.schema.json')
ROLES = ('identifier', 'measurement', 'category', 'outcome', 'time', None)
CELLS = ('1', '2', '2', '-3.5', '1,5', '1.234', '1e3', '1e500', '0', '', ' ', 'NA', '#N/A', '$5', '€6', '7%', 'x',
         'X', 'x ', 'inf', 'nan', '=cmd', 'a​', 'é', '0012', '12.0', '9' * 30, 'b' * 70, '05/03/2024', '"a\nb"')


def explore(data, name='data.csv', **options):
    return explore_bytes(data, name, **options)


def schema_errors(report, schema=EXPLORATION):
    return errors(report, schema, SCHEMAS)


def random_table(generator):
    """A table with random cells, random roles, random missing codes and a random column to group by."""
    width = generator.randrange(1, 5)
    names = [f'c{position}' for position in range(width)]
    lines = [','.join(names)] + [','.join(generator.choice(CELLS) for _ in names)
                                 for _ in range(generator.randrange(0, 12))]
    roles = {name: role for name in names if (role := generator.choice(ROLES))}
    options = dict(roles=roles, missing_codes={name: [generator.choice(('NA', '-', '999'))] for name in names
                                               if generator.random() < 0.3},
                   missing_codes_all_columns=['#N/A'] if generator.random() < 0.3 else [],
                   percentile_method=generator.choice(descriptive.PERCENTILE_METHODS),
                   rare_count=generator.randrange(1, 4), max_categories=generator.randrange(1, 4),
                   max_groups=generator.randrange(1, 4))
    grouping = [name for name, role in roles.items() if role in exploration.GROUPING_ROLES]
    if grouping and generator.random() < 0.6:
        options['group_by'] = generator.choice(grouping)
    return '\n'.join(lines).encode('utf-8') + b'\n', options


def random_reporting_mode(generator, roles):
    """A random reporting mode and random authorized label columns. They come from a generator of their own, so
    that a seed gives the same tables as before the reporting modes were added."""
    chosen = dict(disclosure_mode=generator.choice(disclosure.MODES))
    labelled = [name for name, role in roles.items() if role in disclosure.LABEL_ROLES]
    if chosen['disclosure_mode'] != 'privacy_preserving' and labelled:
        chosen['authorized_label_columns'] = generator.sample(labelled, generator.randrange(0, len(labelled) + 1))
    return chosen


def as_published(report):
    """A report of contract 1.1.0 in the detailed_local mode with every label column authorized, as 1.0.0."""
    return {name: '1.0.0' if name == 'contract_version' else value for name, value in report.items()
            if name != 'disclosure'}


class ExplorationSchema(unittest.TestCase):
    def test_the_schema_lists_the_codes_the_engine_uses(self):
        definitions, fields = EXPLORATION['$defs'], EXPLORATION['properties']
        self.assertEqual(fields['status']['enum'], list(exploration.STATUS_MEANINGS))
        self.assertEqual(fields['not_established']['const'], list(exploration.NOT_ESTABLISHED))
        self.assertEqual(fields['contract_version']['const'], exploration.CONTRACT_VERSION)
        self.assertEqual(EXPLORATION['$id'].rsplit(':', 1)[1], exploration.CONTRACT_VERSION)
        self.assertEqual(list(definitions['numeric_summary']['properties']['statistics']['properties']),
                         list(descriptive.STATISTICS))
        reasons = fields['required_decisions']['items']['properties']['reason']['enum']
        self.assertEqual(sorted(reasons), sorted(exploration.RESOLUTIONS))
        self.assertEqual(sorted(definitions['withheld']['items']['enum']),
                         sorted(set(exploration.RESOLUTIONS) - {'too_many_groups'}))
        problems = definitions['measurement_column']['properties']['not_numbers']['properties']
        self.assertTrue(set(exploration.PROBLEMS.values()) <= set(problems))
        differ_in = definitions['label_summary']['properties']['similar_labels']['properties']['examples']
        self.assertEqual(differ_in['items']['properties']['differ_in']['items']['enum'], list(CONFIRMABLE_DIFFERENCES))
        self.assertEqual(sorted(fields['decisions']['properties']),
                         sorted([*exploration.PROFILE_OPTIONS, *exploration.Choices().describe()]))

    def test_reports_of_declared_tables_match_the_schema(self):
        table_ = (b'id,amount,channel,responded,day,note\nc1,10,email,yes,2024-01-02,a\nc2,NA,web,no,2024-01-03,a\n'
                  b'C1,1e3,web,Y,2024-01-04,a\nc4,,store,NA,2024-01-05,a\nc5,x,web,,2024-01-06,a\n')
        roles = dict(id='identifier', amount='measurement', channel='category', responded='outcome', day='time')
        cases = (dict(), dict(roles=roles), dict(roles=roles, missing_codes={'amount': ['NA', 'x']}, group_by='channel'),
                 dict(roles=roles, missing_codes_all_columns=['NA', 'x'], group_by='id', max_groups=1),
                 dict(roles=roles, missing_codes={'amount': ['NA', 'x']}, group_by='responded', percentiles=[2.5, 50],
                      percentile_method='hyndman_fan_7', rare_count=1, max_categories=1),
                 dict(roles=dict(roles, amount='measurement'), number_format='decimal_comma'))
        for options in cases:
            with self.subTest(options=options):
                self.assertEqual(schema_errors(explore(table_, **options)), [])

    def test_reports_of_files_it_cannot_read_match_the_schema(self):
        for data in (b'', b'%PDF-1.7', b'a,b\n1\n1,2,3\n', b'Amount,amount\n1,2\n', b'd\n05/03/2024\n'):
            with self.subTest(data=data):
                self.assertEqual(schema_errors(explore(data)), [])

    def test_reports_of_random_tables_match_the_schema(self):
        generator, modes = random.Random(20261216), random.Random(1217)
        statuses = set()
        for _ in range(300):
            data, options = random_table(generator)
            options.update(random_reporting_mode(modes, options['roles']))
            with self.subTest(data=data, options=options):
                report = explore(data, **options)
                statuses.add(report['status'])
                self.assertEqual(schema_errors(report), [])
        self.assertEqual(statuses, {'decisions_required', 'summaries_available'})

    @unittest.skipUnless(READER, 'openpyxl is not installed (requirements/excel.txt)')
    def test_reports_of_workbooks_match_the_schema(self):
        book = workbook(('Data', sheet(row(1, text('A1', 'amount'), text('B1', 'group')),
                                       row(2, number('A2', 1.5), text('B2', 'a')),
                                       row(3, formula('A3', 'A2+1'), text('B3', 'b')),
                                       row(4, text('A4', '#DIV/0!'), text('B4', 'a')))))
        for options in (dict(), dict(roles=dict(amount='measurement', group='category'), group_by='group')):
            with self.subTest(options=options):
                self.assertEqual(schema_errors(explore(book, 'book.xlsx', **options)), [])
        self.assertEqual(schema_errors(explore(workbook(('Data', table(['a'])), macro=True,
                                                         extra={'xl/vbaProject.bin': b'\x00'}), 'book.xlsm')), [])

    def test_reports_with_nothing_withheld_still_match_the_published_contract(self):
        """Backward compatibility: the 1.0.0 schema stays as published and still describes these reports."""
        generator = random.Random(1216)
        for _ in range(150):
            data, options = random_table(generator)
            labelled = [name for name, role in options['roles'].items() if role in disclosure.LABEL_ROLES]
            options.update(disclosure_mode='detailed_local', authorized_label_columns=labelled)
            if options.get('group_by') and options['roles'][options['group_by']] == 'identifier':
                del options['group_by']  # 1.0.0 showed identifier values as group labels; 1.1.0 never does
            with self.subTest(data=data, options=options):
                report = explore(data, **options)
                self.assertEqual(report['disclosure']['withheld'], [])
                self.assertEqual(errors(as_published(report), PUBLISHED_EXPLORATION, SCHEMAS), [])

    def test_a_changed_report_does_not_match(self):
        report = explore(b'id,amount,channel\nc1,1,a\nc2,2,b\n',
                         roles=dict(id='identifier', amount='measurement', channel='category'), group_by='channel',
                         disclosure_mode='detailed_local', authorized_label_columns=['channel'])
        self.assertEqual(schema_errors(report), [])
        changes = (lambda r: r.update(extra=1), lambda r: r.update(status='ok'), lambda r: r.pop('scope'),
                   lambda r: r['columns'][1]['summary']['statistics'].update(mean='1'),
                   lambda r: r['columns'][1]['summary']['statistics'].pop('mean'),
                   lambda r: r['columns'][1]['summary']['not_available'].update(mean='unknown'),
                   lambda r: r['columns'][0]['summary'].update(values=['c1']),
                   lambda r: r['columns'][2]['summary']['frequencies'][0].update(count=-1),
                   lambda r: r['columns'][1].update(role='category'),
                   lambda r: r['columns'][1].update(withheld_reasons=['made_up']),
                   lambda r: r['grouped']['columns'][0]['groups'][0].pop('missing'),
                   lambda r: r['data_quality'].update(status='fine'),
                   lambda r: r.update(not_established=[]))
        for index, change in enumerate(changes):
            with self.subTest(change=index):
                changed = copy.deepcopy(report)
                change(changed)
                self.assertNotEqual(schema_errors(changed), [])


class DistributionSchema(unittest.TestCase):
    PARAMETERS = {'normal': {'mean': 1, 'standard_deviation': 2}, 't': {'degrees_of_freedom': 3},
                  'chi_square': {'degrees_of_freedom': 4},
                  'f': {'numerator_degrees_of_freedom': 2, 'denominator_degrees_of_freedom': 5},
                  'binomial': {'trials': 10, 'probability': 0.3}}

    def test_the_schema_lists_the_distributions_functions_and_parameters(self):
        fields = DISTRIBUTION['properties']
        self.assertEqual(fields['distribution']['enum'], list(DISTRIBUTIONS))
        self.assertEqual(fields['function']['enum'], list(FUNCTIONS))
        self.assertEqual(sorted(fields['parameters']['properties']),
                         sorted({name for names in DISTRIBUTIONS.values() for name in names}))
        self.assertEqual(fields['contract_version']['const'], distributions.CONTRACT_VERSION)

    def test_every_function_of_every_distribution_matches_the_schema(self):
        self.assertEqual(sorted(self.PARAMETERS), sorted(DISTRIBUTIONS))
        for name, parameters in self.PARAMETERS.items():
            for function in FUNCTIONS:
                if function == 'probability' and name != 'binomial':
                    continue
                value = 0.25 if 'quantile' in function else 3
                with self.subTest(name=name, function=function):
                    self.assertEqual(schema_errors(distribution_report(name, function, parameters, value),
                                                   DISTRIBUTION), [])

    def test_a_changed_report_does_not_match(self):
        report = distribution_report('t', 'quantile', {'degrees_of_freedom': 3}, 0.975)
        for change in (dict(result=None), dict(function='density'), dict(parameters={'df': 3}), dict(extra=1)):
            with self.subTest(change=change):
                self.assertNotEqual(schema_errors(dict(report, **change), DISTRIBUTION), [])


COUNTS = dict(method='one_proportion', successes=26, trials=200, null_value=0.1, independence_confirmed=True)


def content_request(operation, data=b'id,amount\nc1,10\nc2,12\n', **options):
    return dict(operation=operation, options=options,
                input=dict(content_base64=base64.b64encode(data).decode('ascii'), file_name='data.csv'))


class InterfaceSchemas(unittest.TestCase):
    def test_the_schemas_list_the_operations_options_and_error_codes(self):
        shapes = {shape['properties']['operation']['const']: shape for shape in REQUEST['oneOf']}
        self.assertEqual(list(shapes), list(OPERATIONS))
        for operation, shape in shapes.items():
            with self.subTest(operation=operation):
                self.assertEqual(sorted(shape['properties']['options']['properties']),
                                 sorted(OPERATION_OPTIONS[operation]))
        self.assertEqual(RESPONSE['oneOf'][-1]['properties']['error']['properties']['code']['enum'], list(MESSAGES))
        self.assertEqual([shape['properties']['operation']['const'] for shape in RESPONSE['oneOf'][:-1]],
                         list(OPERATIONS))

    def test_responses_match_the_schema(self):
        requests = (content_request('data_quality_profile'), content_request('exploratory_analysis'),
                    content_request('exploratory_analysis', roles={'amount': 'measurement', 'id': 'identifier'},
                                    group_by='id'),
                    content_request('exploratory_analysis', group_by=''), content_request('exploratory_analysis', weight=1),
                    dict(operation='probability_distribution',
                         options=dict(distribution='normal', function='quantile', value=0.975)),
                    dict(operation='probability_distribution',
                         options=dict(distribution='binomial', function='quantile', value=0.5,
                                      parameters=dict(trials=100_001, probability=0.5))),
                    dict(operation='probability_distribution', options=dict(distribution='normal')),
                    content_request('statistical_inference', roles={'amount': 'measurement'},
                                    analyses=[dict(method='one_mean', column='amount', independence_confirmed=True)]),
                    dict(operation='statistical_inference', options=dict(analyses=[COUNTS])),
                    dict(operation='statistical_inference', options=dict(analyses=[COUNTS], adjustment='holm')),
                    dict(operation='other'), [])
        for given in requests:
            with self.subTest(given=given):
                self.assertEqual(errors(handle(given), RESPONSE, SCHEMAS), [])

    def test_the_request_schema_agrees_with_the_interface_on_the_form(self):
        distribution = dict(distribution='t', function='quantile', value=0.975, parameters={'degrees_of_freedom': 9})
        valid = (content_request('data_quality_profile', key=['id']),
                 content_request('exploratory_analysis', roles={'amount': 'measurement'}, missing_codes={'amount': ['NA']},
                                 percentiles=[50], max_groups=None),
                 dict(operation='probability_distribution', options=distribution),
                 dict(operation='statistical_inference', options=dict(analyses=[COUNTS], significance_level=0.1)),
                 content_request('exploratory_analysis', disclosure_mode='detailed_local', disclosure_threshold=12))
        invalid = (content_request('data_quality_profile', group_by='id'),
                   dict(operation='statistical_inference', options=dict(analyses=[COUNTS], group_by='x')),
                   dict(operation='statistical_inference', options=dict(analyses=[COUNTS], significance_level='0.1')),
                   content_request('exploratory_analysis', disclosure_threshold='12'),
                   content_request('exploratory_analysis', rare_count='5'),
                   dict(content_request('exploratory_analysis'), input=dict(path='')),
                   dict(operation='probability_distribution', options=dict(distribution, value='0.975')),
                   dict(operation='probability_distribution', options=distribution,
                        input=content_request('data_quality_profile')['input']),
                   dict(operation='probability_distribution', options=dict(distribution, extra=1)))
        for given in valid:
            with self.subTest(given=given):
                self.assertEqual((errors(given, REQUEST, SCHEMAS), handle(given)['ok']), ([], True))
        for given in invalid:
            with self.subTest(given=given):
                self.assertNotEqual(errors(given, REQUEST, SCHEMAS), [])
                self.assertFalse(handle(given)['ok'])

    def test_requests_of_interface_1_0_0_are_valid_and_give_the_same_result(self):
        """Backward compatibility: only interface_version changes."""
        requests = (content_request('data_quality_profile'), content_request('data_quality_profile', key=['id'],
                                                                             roles={'amount': 'measurement'}),
                    dict(operation='data_quality_profile', input=dict(path='data.csv')))
        for given in requests:
            with self.subTest(given=given):
                self.assertEqual(errors(given, OLD_REQUEST, SCHEMAS), [])
                self.assertEqual(errors(given, REQUEST, SCHEMAS), [])
                response = handle(given)
                self.assertEqual(response['interface_version'], INTERFACE_VERSION)
                self.assertEqual(errors(dict(response, interface_version='1.0.0'),
                                        load(SCHEMAS, 'interface-response-1.0.0.schema.json'), SCHEMAS), [])

    def test_requests_of_interface_1_1_0_stay_valid(self):
        """Backward compatibility: a profile or a distribution gives the same result; an exploration gives contract
        1.1.0 of its report, which matches 1.0.0 when nothing is withheld (see ExplorationSchema)."""
        same = (content_request('data_quality_profile', key=['id']),
                dict(operation='probability_distribution', options=dict(distribution='normal', function='quantile',
                                                                       value=0.975)))
        for given in (*same, content_request('exploratory_analysis', roles={'amount': 'measurement'}, group_by=None)):
            with self.subTest(given=given):
                self.assertEqual(errors(given, REQUEST_1_1, SCHEMAS), [])
                self.assertEqual(errors(given, REQUEST, SCHEMAS), [])
                self.assertTrue(handle(given)['ok'])
        for given in same:
            with self.subTest(given=given):
                self.assertEqual(errors(dict(handle(given), interface_version='1.1.0'), RESPONSE_1_1, SCHEMAS), [])


if __name__ == '__main__':
    unittest.main()
