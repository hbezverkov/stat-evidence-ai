"""E11 of M3 (ADR-17): what a report may show of the data it describes, in three modes.

privacy_preserving, the default, withholds labels, groups and categories of fewer than k records (and the next
smallest, when only one would be), summaries of fewer than k values, and values of single records: the
minimum, the maximum, modes, percentiles equal to them, and the record numbers of potential outliers.
standard_analytical shows the labels of the columns the caller authorizes and everything else but those record
numbers; detailed_local also shows them and marks the report local_only. Shown values keep their exact values.
"""
import unittest

import support  # noqa: F401  makes the engine importable
from statevidence import disclosure
from statevidence.exploration import explore_bytes

ROLES = dict(id='identifier', amount='measurement', channel='category', small='measurement')


def table(rows=26):
    """amount is 1..24 then 500 twice; channel has a, b and c with 3 records; small has 4 values."""
    lines = ['id,amount,channel,small']
    for number in range(1, rows + 1):
        channel = 'c' if number <= 3 else 'a' if number <= 14 else 'b'
        lines.append(f'r{number},{number if number < 25 else 500},{channel},{number if number <= 4 else ""}')
    return ('\n'.join(lines) + '\n').encode()


def explore(data=None, **options):
    return explore_bytes(table() if data is None else data, 'data.csv', roles=options.pop('roles', ROLES), **options)


def column(report, name):
    return next(item for item in report['columns'] if item['name'] == name)


def withheld(report):
    return {(entry['column'], entry['item'], entry['reason']): entry['count']
            for entry in report['disclosure']['withheld']}


AUTHORIZED = dict(authorized_label_columns=['channel'])


class Modes(unittest.TestCase):
    def test_privacy_preserving_is_the_default_and_the_report_says_so(self):
        report = explore()
        self.assertEqual(report['contract_version'], '1.1.0')
        described = report['disclosure']
        self.assertEqual((described['mode'], described['threshold'], described['local_only'],
                          described['authorized_label_columns']), ('privacy_preserving', 10, False, []))
        self.assertEqual(described['limitations'], list(disclosure.LIMITATIONS))

    def test_options_are_checked_before_the_file_is_read(self):
        for options in (dict(disclosure_mode='open'), dict(AUTHORIZED), dict(disclosure_threshold=9),
                        dict(disclosure_mode='standard_analytical', authorized_label_columns=['nowhere']),
                        dict(disclosure_mode='standard_analytical', authorized_label_columns=['amount']),
                        dict(disclosure_mode='detailed_local', authorized_label_columns=['id']),
                        dict(disclosure_mode='standard_analytical', authorized_label_columns='channel'),
                        dict(disclosure_mode='standard_analytical', authorized_label_columns={'channel': True}),
                        dict(disclosure_mode='standard_analytical', authorized_label_columns=[' ']),
                        dict(disclosure_mode='standard_analytical', authorized_label_columns=[3])):
            with self.subTest(options=options), self.assertRaises(ValueError):
                explore(**options)

    def test_shown_values_keep_their_exact_values(self):
        private, detailed = (column(explore(disclosure_mode=mode), 'amount')['summary']
                             for mode in ('privacy_preserving', 'detailed_local'))
        for name in ('sum', 'mean', 'median', 'sample_standard_deviation', 'first_quartile', 'skewness'):
            self.assertEqual(private['statistics'][name], detailed['statistics'][name], name)
        self.assertEqual(private['outliers']['fences'], detailed['outliers']['fences'])


class Labels(unittest.TestCase):
    def test_labels_are_withheld_unless_the_column_is_authorized(self):
        for options in (dict(), dict(disclosure_mode='standard_analytical'),
                        dict(disclosure_mode='detailed_local')):
            summary = column(explore(**options), 'channel')['summary']
            with self.subTest(options=options):
                self.assertEqual({item['label'] for item in summary['frequencies']}, {None})
                self.assertEqual(summary['most_frequent']['labels'], [])
        report = explore(disclosure_mode='standard_analytical', **AUTHORIZED)
        summary = column(report, 'channel')['summary']
        self.assertEqual([item['label'] for item in summary['frequencies']], ['b', 'a', 'c'])
        self.assertEqual(report['disclosure']['authorized_label_columns'], ['channel'])
        self.assertNotIn(('channel', 'labels', 'label_not_authorized'), withheld(report))
        self.assertIn(('channel', 'labels', 'label_not_authorized'), withheld(explore()))

    def test_categories_are_given_by_rank_and_count(self):
        summary = column(explore(disclosure_mode='standard_analytical'), 'channel')['summary']
        self.assertEqual([item['count'] for item in summary['frequencies']], [12, 11, 3])

    def test_small_categories_are_withheld_with_the_next_smallest(self):
        report = explore()
        summary = column(report, 'channel')['summary']
        self.assertEqual([item['count'] for item in summary['frequencies']], [12, None, None])
        self.assertEqual([item['share'] for item in summary['frequencies']][1:], [None, None])
        self.assertEqual((summary['n'], summary['categories']), (26, 3))
        self.assertIsNone(summary['rare_categories']['records'])
        found = withheld(report)
        self.assertEqual((found[('channel', 'category_counts', 'below_disclosure_threshold')],
                          found[('channel', 'category_counts', 'complementary')]), (1, 1))

    def test_a_raised_threshold_withholds_more(self):
        summary = column(explore(disclosure_threshold=12), 'channel')['summary']
        self.assertEqual([item['count'] for item in summary['frequencies']], [12, None, None])
        summary = column(explore(disclosure_threshold=13), 'channel')['summary']
        self.assertEqual([item['count'] for item in summary['frequencies']], [None, None, None])
        self.assertIsNone(summary['most_frequent']['count'])


class Numbers(unittest.TestCase):
    def test_values_of_single_records_are_withheld(self):
        report = explore()
        summary = column(report, 'amount')['summary']
        for name in ('minimum', 'maximum', 'range'):
            self.assertIsNone(summary['statistics'][name], name)
            self.assertEqual(summary['not_available'][name], 'withheld_for_disclosure')
        self.assertIsNone(summary['modes'])
        by_percent = {item['percent']: item for item in summary['percentiles']}
        for percent in (1, 95, 99):  # 95 equals the maximum without being flagged at_extreme_value
            self.assertIsNone(by_percent[percent]['value'], percent)
            self.assertEqual(by_percent[percent]['not_available'], 'withheld_for_disclosure')
        self.assertEqual(by_percent[50]['value'], 13.5)
        self.assertEqual(summary['outliers']['extreme'], dict(count=2, records=[]))
        found = withheld(report)
        for item in ('extreme_values', 'modes', 'outlier_records'):
            self.assertIn(('amount', item, 'individual_value'), found)

    def test_a_summary_of_fewer_values_than_the_threshold_is_withheld(self):
        small = column(explore(), 'small')
        self.assertEqual((small['summary'], small['not_summarized_reason']), (None, 'below_disclosure_threshold'))
        self.assertEqual(small['missing'], dict(empty=22, declared_missing_code=0))
        self.assertEqual(column(explore(disclosure_mode='standard_analytical'), 'small')['summary']['n'], 4)

    def test_record_numbers_of_outliers_only_in_the_detailed_local_mode(self):
        standard = column(explore(disclosure_mode='standard_analytical'), 'amount')['summary']
        self.assertEqual((standard['statistics']['maximum'], standard['outliers']['extreme']['records']), (500.0, []))
        report = explore(disclosure_mode='detailed_local')
        self.assertEqual(column(report, 'amount')['summary']['outliers']['extreme']['records'], [26, 27])
        self.assertTrue(report['disclosure']['local_only'])


class Groups(unittest.TestCase):
    def grouped(self, **options):
        report = explore(group_by='channel', **options)
        return report, next(item for item in report['grouped']['columns'] if item['column'] == 'amount')['groups']

    def test_small_groups_are_withheld_with_the_next_smallest(self):
        report, groups = self.grouped()
        self.assertEqual([group['group'] for group in groups], [None, None, None])
        self.assertEqual([group['summary'] is None for group in groups], [False, True, True])
        self.assertEqual([group['missing'] is None for group in groups], [False, True, True])
        found = withheld(report)
        self.assertEqual((found[('channel', 'groups', 'below_disclosure_threshold')],
                          found[('channel', 'groups', 'complementary')]), (1, 1))

    def test_groups_are_shown_in_the_other_modes_with_authorized_labels(self):
        _, groups = self.grouped(disclosure_mode='standard_analytical', **AUTHORIZED)
        self.assertEqual([(group['group'], group['summary']['n']) for group in groups],
                         [('b', 12), ('a', 11), ('c', 3)])

    def test_an_unauthorized_category_or_outcome_column_withholds_its_labels_as_not_authorized(self):
        for role in ('category', 'outcome'):
            with self.subTest(role=role):
                report = explore(group_by='channel', roles=dict(ROLES, channel=role))
                self.assertIn(('channel', 'group_labels', 'label_not_authorized'), withheld(report))
                self.assertNotIn(('channel', 'group_labels', 'individual_value'), withheld(report))

    def test_identifier_values_are_never_shown(self):
        report = explore(group_by='id', disclosure_mode='detailed_local', **AUTHORIZED)
        groups = report['grouped']['columns'][0]['groups']
        self.assertEqual({group['group'] for group in groups}, {None})
        self.assertIn(('id', 'group_labels', 'individual_value'), withheld(report))



class SmallGroupsShown(unittest.TestCase):
    """The report says whether it shows anything of fewer records than the threshold, which only the
    standard_analytical and detailed_local modes do (D-128)."""

    def test_a_small_count_is_noted_only_in_the_modes_that_show_it(self):
        for mode, noted in (('privacy_preserving', False), ('standard_analytical', True), ('detailed_local', True)):
            with self.subTest(mode=mode):
                shown = disclosure.Disclosure(mode)
                self.assertEqual(shown.below_threshold(9), not noted)
                self.assertIs(shown.describe()['small_groups_shown'], noted)

    def test_a_count_at_the_threshold_is_not_small(self):
        shown = disclosure.Disclosure('standard_analytical')
        shown.below_threshold(10)
        shown.suppressed([10, 25])
        self.assertIs(shown.describe()['small_groups_shown'], False)

    def test_a_small_category_or_group_count_is_noted(self):
        shown = disclosure.Disclosure('standard_analytical')
        self.assertEqual(shown.suppressed([12, 9]), {})
        self.assertIs(shown.describe()['small_groups_shown'], True)

    def test_the_threshold_raised_by_the_caller_decides_what_is_small(self):
        shown = disclosure.Disclosure('standard_analytical', disclosure_threshold=20)
        shown.below_threshold(15)
        self.assertIs(shown.describe()['small_groups_shown'], True)

    def test_an_exploration_says_whether_it_shows_small_groups(self):
        self.assertIs(explore(group_by='channel')['disclosure']['small_groups_shown'], False)
        report = explore(group_by='channel', disclosure_mode='standard_analytical', **AUTHORIZED)
        self.assertIs(report['disclosure']['small_groups_shown'], True)

    def test_a_report_without_a_small_count_shows_none(self):
        data = ('amount\n' + '\n'.join(str(number) for number in range(1, 31)) + '\n').encode()
        report = explore(data, roles=dict(amount='measurement'), disclosure_mode='standard_analytical')
        self.assertIs(report['disclosure']['small_groups_shown'], False)


class Bookkeeping(unittest.TestCase):
    """The list of withheld items, and the counts that could undo a suppression."""

    def test_similar_labels_are_withheld_with_the_other_labels(self):
        rows = ['id,channel'] + [f'r{n},{"North" if n % 2 else "north"}' for n in range(1, 25)]
        report = explore(('\n'.join(rows) + '\n').encode(), roles=dict(id='identifier', channel='category'))
        similar = column(report, 'channel')['summary']['similar_labels']
        self.assertEqual(similar, dict(groups=1, examples=[dict(labels=[], differ_in=['letter_case'])]))

    def test_an_item_withheld_again_is_counted_in_its_entry(self):
        shown = disclosure.Disclosure()
        for column_name in ('channel', 'channel', 'region'):
            shown.withhold('labels', 'label_not_authorized', column_name)
        self.assertEqual([(entry['column'], entry['count']) for entry in shown.withheld],
                         [('channel', 2), ('region', 1)])

    def test_one_small_count_is_withheld_with_the_next_smallest_and_the_later_of_equal_ones(self):
        shown, below = disclosure.Disclosure(), 'below_disclosure_threshold'
        self.assertEqual(shown.suppressed([12, 15, 20]), {})
        self.assertEqual(shown.suppressed([20, 12, 12, 3]), {3: below, 2: 'complementary'})
        self.assertEqual(shown.suppressed([20, 4, 3]), {1: below, 2: below})
        self.assertEqual(shown.suppressed([3]), {0: below})
        self.assertEqual(disclosure.Disclosure('standard_analytical').suppressed([20, 3]), {})

    def test_the_count_of_the_most_frequent_label_is_withheld_only_when_its_category_is(self):
        def summary(counts):
            return dict(frequencies=[dict(count=count, share=count / sum(counts)) for count in counts],
                        rare_categories=dict(records=0), unlisted=dict(records=0),
                        most_frequent=dict(labels=[], count=counts[0]))
        kept, hidden = summary([30, 20, 3]), summary([12, 3])
        disclosure.Disclosure().withhold_small_categories(kept, 'channel')
        disclosure.Disclosure().withhold_small_categories(hidden, 'channel')
        self.assertEqual((kept['most_frequent']['count'], hidden['most_frequent']['count']), (30, None))

    def test_extremes_are_withheld_even_when_no_percentile_lies_on_one(self):
        def withhold(*values):
            shown = disclosure.Disclosure()
            summary = dict(statistics=dict(minimum=1, maximum=9, range=8), not_available={}, modes=None,
                           percentiles=[dict(value=value, at_extreme_value=False) for value in values])
            shown.withhold_single_values(summary, 'amount')
            return [item['value'] for item in summary['percentiles']], [entry['item'] for entry in shown.withheld]
        self.assertEqual(withhold(5, 9), ([5, None], ['extreme_values']))  # 9 is the maximum
        self.assertEqual(withhold(5), ([5], ['extreme_values']))

    def test_authorized_columns_are_named_before_the_file_is_read(self):
        described = disclosure.Disclosure('standard_analytical', ['channel']).describe()
        self.assertEqual(described['authorized_label_columns'], ['channel'])


if __name__ == '__main__':
    unittest.main()
