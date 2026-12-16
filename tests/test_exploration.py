"""V3-R-14, V3-R-16 and SE-43: the exploratory analysis of a table. Roles decide which statistics a column
gets; missing values are left out only when they are empty or declared, and every result says how many
values it used and why others were left out."""
import importlib.util
import os
import unittest

from support import profile_bytes
from statevidence.exploration import explore_bytes
from workbook_files import number, row, sheet, text, workbook

READER = importlib.util.find_spec('openpyxl') is not None or bool(os.environ.get('STATEVIDENCE_REQUIRE_EXCEL'))


def explore(text_, name='data.csv', **options):
    """These tests check what is calculated, so they ask for every value: the detailed_local mode with every
    label column authorized. What each reporting mode withholds is tested in test_disclosure."""
    labelled = [column for column, role in (options.get('roles') or {}).items() if role in ('category', 'outcome')]
    options.setdefault('disclosure_mode', 'detailed_local')
    options.setdefault('authorized_label_columns', labelled)
    return explore_bytes(text_.encode('utf-8'), name, **options)


def column(report, name):
    return next(item for item in report['columns'] if item['name'] == name)


TABLE = ('id,amount,channel,responded,note\n'
         'c1,10,email,yes,a\nc2,20,web,no,a\nc3,30,web,yes,a\nc4,,store,no,a\nc5,40,web,,a\n')
ROLES = dict(id='identifier', amount='measurement', channel='category', responded='outcome')


class RolesDecideTheStatistics(unittest.TestCase):
    def test_each_role_gets_its_own_summary(self):
        report = explore(TABLE, roles=ROLES)
        self.assertEqual(report['status'], 'summaries_available')
        amount = column(report, 'amount')
        self.assertEqual((amount['summary']['n'], amount['summary']['statistics']['mean']), (4, 25.0))
        self.assertEqual(amount['missing'], dict(empty=1, declared_missing_code=0))
        channel = column(report, 'channel')['summary']
        self.assertEqual([(item['label'], item['count']) for item in channel['frequencies']],
                         [('web', 3), ('email', 1), ('store', 1)])
        identifiers = column(report, 'id')['summary']
        self.assertEqual((identifiers['n'], identifiers['distinct'], identifiers['repeated']['identifiers']), (5, 5, 0))
        self.assertNotIn('statistics', identifiers)

    def test_numbers_in_an_identifier_column_are_never_measurements(self):
        report = explore('batch,value\n101,1\n102,2\n0102,3\n', roles=dict(batch='identifier', value='measurement'))
        batch = column(report, 'batch')['summary']
        self.assertNotIn('statistics', batch)
        self.assertEqual(batch['distinct'], 3)
        self.assertEqual(batch['similar']['groups'], 1)  # 102 and 0102 differ only by a leading zero
        self.assertNotIn('101', str(batch))  # identifiers are counted, not repeated

    def test_repeated_identifiers_are_counted_and_their_later_records_listed(self):
        report = explore('id,x\na,1\nb,2\na,3\nc,4\nb,5\na,6\n', roles=dict(id='identifier'))
        identifiers = column(report, 'id')['summary']
        self.assertEqual((identifiers['n'], identifiers['distinct']), (6, 3))
        # a is in records 2, 4 and 7, b in 3 and 6: the first record of each is not an extra one
        self.assertEqual(identifiers['repeated'], dict(identifiers=2, extra_records=3, records=[4, 6, 7]))

    def test_columns_without_a_role_get_no_statistics(self):
        report = explore(TABLE, roles=dict(amount='measurement'))
        note = column(report, 'note')
        self.assertEqual((note['role'], note['summary'], note['notes'], note['not_summarized_reason']),
                         (None, None, {}, 'no_role_declared'))
        self.assertEqual(column(report, 'channel')['summary'], None)
        timed = explore('day,x\n2024-01-05,1\n', roles=dict(day='time'))
        self.assertEqual(column(timed, 'day')['not_summarized_reason'], 'time_summaries_not_implemented')


class MissingValues(unittest.TestCase):
    def test_a_possible_missing_code_withholds_the_statistics_until_it_is_declared(self):
        data = 'x,y\n1,a\nNA,a\n3,a\n,a\n5,a\n'
        report = explore(data, roles=dict(x='measurement'))
        x = column(report, 'x')
        self.assertIsNone(x['summary'])
        self.assertEqual(x['withheld_reasons'], ['undeclared_missing_code'])
        self.assertEqual(report['status'], 'decisions_required')
        self.assertEqual(report['required_decisions'][0]['records'], [3])
        declared = column(explore(data, roles=dict(x='measurement'), missing_codes=dict(x=['NA'])), 'x')
        self.assertEqual(declared['summary']['n'], 3)
        self.assertEqual(declared['missing'], dict(empty=1, declared_missing_code=1))

    def test_numeric_missing_codes_are_matched_by_their_text(self):
        data = 'x,y\n1,-99\n-99,2\n3,-99.0\n'
        report = explore(data, roles=dict(x='measurement', y='measurement'), missing_codes_all_columns=['-99'])
        self.assertEqual(column(report, 'x')['summary']['n'], 2)
        self.assertEqual(column(report, 'y')['summary']['statistics']['mean'], -48.5)  # -99.0 is not the code
        self.assertEqual(report['codes_of_all_columns_not_found'], [])

    def test_a_declared_code_that_matches_nothing_is_reported(self):
        report = explore('x\n1\n2\n', roles=dict(x='measurement'), missing_codes=dict(x=['n/a']),
                         missing_codes_all_columns=['999'])
        self.assertEqual(column(report, 'x')['declared_codes_not_found'], ['n/a'])
        self.assertEqual(report['codes_of_all_columns_not_found'], ['999'])

    def test_every_kind_of_cell_that_is_not_a_number_is_named(self):
        cases = (('ten', 'not_a_number'), ('#N/A', 'spreadsheet_error'), ('inf', 'non_finite_number'),
                 ('1e999', 'non_finite_number'), ('2024-01-05', 'not_a_number'), ('yes', 'not_a_number'),
                 ('1e-500', 'outside_supported_range'), ('1' * 101, 'too_many_characters'))
        for cell, reason in cases:
            with self.subTest(cell=cell):
                x = column(explore(f'x\n1\n{cell}\n', roles=dict(x='measurement')), 'x')
                self.assertEqual(x['withheld_reasons'], [reason])
                self.assertEqual(x['not_numbers'][reason], dict(count=1, records=[3]))

    def test_how_numbers_are_written_must_be_clear(self):
        ambiguous = 'x\n1.234\n2\n'
        self.assertEqual(column(explore(ambiguous, roles=dict(x='measurement')), 'x')['withheld_reasons'],
                         ['ambiguous_number_format'])
        comma = column(explore(ambiguous, roles=dict(x='measurement'), number_format='decimal_comma'), 'x')
        self.assertEqual(comma['summary']['statistics']['sum'], 1236)
        mixed = 'x\n"1,5"\n2.5\n'
        self.assertEqual(column(explore(mixed, roles=dict(x='measurement')), 'x')['withheld_reasons'],
                         ['mixed_number_formats'])
        confirmed = column(explore(mixed, roles=dict(x='measurement'), number_format='mixed'), 'x')
        self.assertEqual(confirmed['summary']['statistics']['sum'], 4)

    def test_percentages_and_currencies_are_never_mixed(self):
        self.assertEqual(column(explore('x\n12%\n5\n', roles=dict(x='measurement')), 'x')['withheld_reasons'],
                         ['mixed_numbers_and_percentages'])
        percent = column(explore('x\n12%\n5%\n', roles=dict(x='measurement')), 'x')
        self.assertEqual((percent['unit']['percent'], percent['summary']['statistics']['mean']), (True, 8.5))
        self.assertEqual(column(explore('x\n$5\n€6\n', roles=dict(x='measurement')), 'x')['withheld_reasons'],
                         ['mixed_currencies'])
        dollars = column(explore('x\n$5\n6\n', roles=dict(x='measurement')), 'x')
        self.assertEqual((dollars['unit']['currency'], dollars['notes']),
                         ('$', {'values_without_currency_symbol': dict(count=1, records=[3])}))

    def test_missing_data_patterns(self):
        report = explore('a,b,c\n1,,x\n,,y\n3,4,\n5,6,z\n', roles=dict(a='measurement'))
        patterns = report['missing_data']
        self.assertEqual((patterns['complete_records'], patterns['records_with_missing']), (1, 3))
        self.assertEqual(patterns['patterns'], [dict(columns=['a', 'b'], records=1), dict(columns=['b'], records=1),
                                                dict(columns=['c'], records=1)])

    def test_missing_data_patterns_are_listed_most_frequent_first_and_capped(self):
        gaps = [(3, 4)] * 3 + [(2,)] * 2 + [(0,), (0, 1), (0, 2), (0, 3), (0, 4), (1,), (1, 2), (1, 3), (1, 4)]
        rows = ''.join(','.join('' if position in missing else str(record) for position in range(5)) + '\n'
                       for record, missing in enumerate(gaps))
        patterns = explore('a,b,c,d,e\n' + rows, roles={})['missing_data']
        self.assertEqual((patterns['complete_records'], patterns['records_with_missing'],
                          patterns['distinct_patterns']), (0, 14, 11))
        listed = [(item['columns'], item['records']) for item in patterns['patterns']]
        self.assertEqual(listed, [(['d', 'e'], 3), (['c'], 2), (['a'], 1), (['a', 'b'], 1), (['a', 'c'], 1),
                                  (['a', 'd'], 1), (['a', 'e'], 1), (['b'], 1), (['b', 'c'], 1), (['b', 'd'], 1)])

    def test_lists_of_records_are_capped_at_ten(self):
        report = explore('x\n1\n' + 'ten\n' * 11, roles=dict(x='measurement'))  # records 3 to 13
        self.assertEqual(column(report, 'x')['not_numbers']['not_a_number'], dict(count=11, records=list(range(3, 13))))
        self.assertEqual([(item['column'], item['reason'], item['count'], item['records'])
                          for item in report['required_decisions']], [('x', 'not_a_number', 11, list(range(3, 13)))])

    def test_a_column_without_values_is_summarised_as_empty(self):
        report = explore('x,y\n,1\n,2\n', roles=dict(x='measurement'))
        x = column(report, 'x')
        self.assertEqual((x['withheld_reasons'], x['summary']['n'], x['missing']),
                         ([], 0, dict(empty=2, declared_missing_code=0)))
        self.assertEqual(x['unit'], dict(percent=False, currency=None))
        self.assertEqual(report['constant_columns'], [])  # a column without values is not constant

    def test_a_unit_is_reported_only_when_every_number_has_it(self):
        for data, unit in (('x\n1\n2\n', dict(percent=False, currency=None)),
                           ('x\n12%\n5\n', dict(percent=False, currency=None)),
                           ('x\n$5\n€6\n', dict(percent=False, currency=None)),
                           ('x\n$5\n$6\n', dict(percent=False, currency='$'))):
            with self.subTest(data=data):
                self.assertEqual(column(explore(data, roles=dict(x='measurement')), 'x')['unit'], unit)
        dollars = column(explore('x\n$5\n6\n', roles=dict(x='measurement')), 'x')
        self.assertEqual((dollars['withheld_reasons'], dollars['summary']['n']), ([], 2))  # one currency is not mixed

    def test_a_number_of_the_maximum_length_is_read(self):
        x = column(explore('x\n' + '1' * 100 + '\n2\n', roles=dict(x='measurement')), 'x')
        self.assertEqual((x['withheld_reasons'], x['not_numbers'], x['summary']['n']), ([], {}, 2))


class Labels(unittest.TestCase):
    def test_labels_that_look_like_missing_codes_are_counted_and_noted(self):
        report = explore('g\nNA\nx\nNA\n#N/A\n', roles=dict(g='category'))
        g = column(report, 'g')
        self.assertEqual(g['summary']['frequencies'][0], dict(label='NA', count=2, share=0.5, rare=True))
        self.assertEqual(g['notes'], dict(possible_missing_code_labels=dict(count=2, records=[2, 4]),
                                          spreadsheet_error_labels=dict(count=1, records=[5])))
        declared = column(explore('g\nNA\nx\nNA\n', roles=dict(g='category'), missing_codes=dict(g=['NA'])), 'g')
        self.assertEqual((declared['summary']['n'], declared['missing']['declared_missing_code']), (1, 2))


class Outliers(unittest.TestCase):
    def test_outliers_are_flagged_and_kept(self):
        values = '\n'.join(['10', '11', '12', '12', '13', '13', '14', '15', '200'])
        x = column(explore(f'x\n{values}\n', roles=dict(x='measurement')), 'x')['summary']
        self.assertEqual(x['n'], 9)
        self.assertEqual(x['statistics']['maximum'], 200)
        self.assertEqual(x['outliers']['extreme'], dict(count=1, records=[10]))


class Grouping(unittest.TestCase):
    def test_measurements_and_labels_by_group(self):
        report = explore(TABLE, roles=ROLES, group_by='channel')
        grouped = report['grouped']
        self.assertEqual((grouped['groups'], grouped['records_without_group']), (3, 0))
        amount = next(item for item in grouped['columns'] if item['column'] == 'amount')
        self.assertEqual([(group['group'], group['summary']['n'], group['missing']['empty'])
                          for group in amount['groups']], [('web', 3, 0), ('email', 1, 0), ('store', 0, 1)])
        self.assertTrue(all(group['small_group'] for group in amount['groups']))
        responded = next(item for item in grouped['columns'] if item['column'] == 'responded')
        web = responded['groups'][0]['summary']
        self.assertEqual([(item['label'], item['count']) for item in web['frequencies']], [('no', 1), ('yes', 1)])

    def test_records_without_a_group_are_counted(self):
        report = explore('g,x\na,1\n,2\nz,3\n', roles=dict(g='category', x='measurement'), group_by='g',
                         missing_codes=dict(g=['z']))
        self.assertEqual(report['grouped']['records_without_group'], 2)

    def test_records_without_a_group_are_those_left_after_grouping(self):
        report = explore('g,x\na,1\nb,2\nc,3\n,4\n', roles=dict(g='category', x='measurement'), group_by='g')
        grouped = report['grouped']
        self.assertEqual((grouped['groups'], grouped['records_without_group']), (3, 1))  # 4 records, 3 in a group

    def test_categories_group_by_the_label_as_written_and_identifiers_without_spaces(self):
        for role, groups in (('category', 2), ('outcome', 2), ('identifier', 1)):
            with self.subTest(role=role):
                report = explore('g,x\na,1\n a,2\n', roles=dict(g=role, x='measurement'), group_by='g')
                self.assertEqual(report['grouped']['groups'], groups)

    def test_the_grouping_column_is_not_summarised_by_group(self):
        report = explore('x,g,y,z\n1,a,u,yes\n2,b,v,no\n',
                         roles=dict(x='measurement', g='category', y='category', z='outcome'), group_by='g')
        self.assertEqual([item['column'] for item in report['grouped']['columns']], ['x', 'y', 'z'])

    def test_a_small_group_has_fewer_than_30_values(self):
        labels = ['a'] * 31 + ['b'] * 30 + ['c'] * 2
        rows = ''.join(f'{label},{number},{"uv"[number % 2]}\n' for number, label in enumerate(labels))
        report = explore('g,x,y\n' + rows, roles=dict(g='category', x='measurement', y='category'), group_by='g')
        grouped = report['grouped']['columns']
        self.assertEqual([item['column'] for item in grouped], ['x', 'y'])
        for item in grouped:
            with self.subTest(column=item['column']):
                self.assertEqual([(group['group'], group['summary']['n'], group['small_group'])
                                  for group in item['groups']], [('a', 31, False), ('b', 30, False), ('c', 2, True)])

    def test_up_to_50_groups_by_default(self):
        for count, reasons in ((50, []), (51, ['too_many_groups'])):
            with self.subTest(count=count):
                rows = ''.join(f'g{number},{number}\n' for number in range(count))
                grouped = explore('g,x\n' + rows, roles=dict(g='identifier', x='measurement'), group_by='g')['grouped']
                self.assertEqual((grouped['groups'], grouped['withheld_reasons']), (count, reasons))
        rows = ''.join(f'g{number},{number}\n' for number in range(5))
        report = explore('g,x\n' + rows, roles=dict(g='identifier', x='measurement'), group_by='g', max_groups=5)
        self.assertEqual(report['grouped']['withheld_reasons'], [])

    def test_too_many_groups_need_a_decision(self):
        rows = ''.join(f'g{number},{number}\n' for number in range(6))
        report = explore('g,x\n' + rows, roles=dict(g='identifier', x='measurement'), group_by='g', max_groups=5)
        self.assertEqual(report['grouped']['withheld_reasons'], ['too_many_groups'])
        self.assertEqual(report['status'], 'decisions_required')

    def test_only_categories_outcomes_and_identifiers_group(self):
        for roles in (dict(x='measurement'), dict()):
            with self.subTest(roles=roles), self.assertRaisesRegex(ValueError, 'Group by a column'):
                explore('x\n1\n', roles=roles, group_by='x')


class TheTable(unittest.TestCase):
    def test_the_data_quality_report_is_part_of_the_result(self):
        report = explore(TABLE, roles=ROLES)
        self.assertEqual(report['data_quality'], profile_bytes(TABLE.encode('utf-8'), roles=ROLES))
        self.assertEqual(report['table']['columns_with_role'], 4)
        self.assertEqual(report['constant_columns'], ['note'])

    def test_a_decision_about_the_table_withholds_every_statistic(self):
        report = explore('x,y\n1,2\n3\n4,5\n', roles=dict(x='measurement'))
        self.assertEqual(report['status'], 'decisions_required')
        self.assertIsNone(column(report, 'x')['summary'])
        self.assertEqual([item['reason'] for item in report['required_decisions']], ['table_needs_decision'])

    def test_records_with_more_cells_than_the_header_are_not_analysed(self):
        report = explore('x,y\n1,2\n3,4,5\n6,7\n', roles=dict(x='measurement'))
        self.assertEqual(report['status'], 'decisions_required')
        self.assertEqual((column(report, 'x')['cells'], report['missing_data']['complete_records']), (2, 2))

    def test_a_wide_table_is_read_in_full(self):
        # 300 columns: widths and positions above 256 must be compared by value, not by identity
        header = ','.join(f'c{position}' for position in range(300))
        rows = ''.join(','.join([str(record)] * 298 + [label, str(record)]) + '\n'
                       for record, label in ((1, 'a'), (2, 'b')))
        report = explore(f'{header}\n{rows}', roles=dict(c298='category', c299='measurement'), group_by='c298')
        self.assertEqual((column(report, 'c299')['cells'], column(report, 'c299')['summary']['n']), (2, 2))
        self.assertEqual([item['column'] for item in report['grouped']['columns']], ['c299'])

    def test_a_decision_before_reading_leaves_the_table_unread(self):
        report = explore('a;b,c\n1;2,3\n', roles={})
        self.assertEqual([finding['code'] for finding in report['data_quality']['findings']], ['ambiguous_delimiter'])
        self.assertEqual((report['status'], report['table'], report['columns']), ('decisions_required', None, []))
        self.assertEqual([item['reason'] for item in report['required_decisions']], ['table_needs_decision'])

    def test_a_file_that_is_not_read_is_rejected(self):
        report = explore('', roles={})
        self.assertEqual((report['status'], report['columns']), ('rejected', []))

    def test_options_are_checked(self):
        for options, message in ((dict(missing_codes=['NA']), 'per column'),
                                 (dict(missing_codes=dict(x=['  '])), 'not empty'),
                                 (dict(missing_codes=dict(x='NA')), 'list of texts'),
                                 (dict(missing_codes=dict(y=['NA'])), 'exactly one column'),
                                 (dict(group_by=''), 'Group by'), (dict(max_groups=0), 'whole number'),
                                 (dict(percentiles=(0,)), 'between 0 and 100')):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, message):
                explore('x\n1\n', roles=dict(x='measurement'), **options)


@unittest.skipUnless(READER, 'openpyxl is not installed (requirements/excel.txt)')
class Workbooks(unittest.TestCase):
    def test_stored_numbers_are_read_as_the_decimals_they_show(self):
        data = workbook(('Data', sheet(row(1, text('A1', 'x'), text('B1', 'g')),
                                       row(2, number('A2', '0.1'), text('B2', '7')),
                                       row(3, number('A3', '0.2'), number('B3', '7')),
                                       row(4, number('A4', '0.3'), text('B4', '07')))))
        report = explore_bytes(data, 'data.xlsx', roles=dict(x='measurement', g='category'),
                               disclosure_mode='detailed_local', authorized_label_columns=['g'])
        self.assertEqual(column(report, 'x')['summary']['statistics']['sum'], 0.6)
        labels = column(report, 'g')['summary']
        self.assertEqual(labels['categories'], 2)  # 7 as text and as a number are the same text; 07 is not
        self.assertEqual(labels['similar_labels']['groups'], 1)


if __name__ == '__main__':
    unittest.main()
