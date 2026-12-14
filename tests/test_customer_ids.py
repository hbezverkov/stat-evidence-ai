"""F-13: IDs that may or may not be the same customer are reported, never merged or ignored."""
import tempfile
import unittest
from pathlib import Path

from support import HEADER, audit_rows, customer, run_cli, run_cli_json
from statevidence.customer_ids import CONFIRMABLE_DIFFERENCES, parse_distinct_ids

WITHHELD = dict(n=None, mean=None, median=None)


def audit_ids(*customer_ids, **options):
    """Audit one row per ID. Quotes keep spaces inside the cell."""
    return audit_rows(*(customer(f'"{customer_id}"') for customer_id in customer_ids), **options)


class AmbiguousIds(unittest.TestCase):
    def assert_ambiguous(self, differences, *customer_ids):
        report = audit_ids(*customer_ids)
        self.assertEqual(report['rates_blocked_reasons'], ['ambiguous_ids'])
        self.assertTrue(report['customer_rates_blocked'])
        self.assertIsNone(report['overall'])
        self.assertEqual(report['groups'], {})
        self.assertEqual(report['observed_amounts'], WITHHELD)
        self.assertEqual(report['customer_ids']['examples'][0]['differ_in'], differences)

    def test_letter_case(self):
        """v0.2.0-rc.1 counted c1 and C1 as two customers without a warning."""
        self.assert_ambiguous(['letter_case'], 'c1', 'C1', 'C2')

    def test_leading_zeros(self):
        self.assert_ambiguous(['leading_zeros'], '001', '1')
        self.assert_ambiguous(['leading_zeros'], 'C001', 'C1')
        self.assert_ambiguous(['leading_zeros'], 'A-07', 'A-7')

    def test_decimal_zeros_from_a_spreadsheet_or_data_tool(self):
        self.assert_ambiguous(['decimal_zeros'], '1001', '1001.0')

    def test_characters_that_look_the_same(self):
        self.assert_ambiguous(['hidden_characters'], 'C1', 'C1\u200b')
        self.assert_ambiguous(['hidden_characters'], 'C1', 'C1\x01')
        self.assert_ambiguous(['hidden_characters'], 'C1', '\uff231')
        self.assert_ambiguous(['hidden_characters'], 'Zoe\u0308', 'Zoë')

    def test_several_differences_at_once(self):
        self.assert_ambiguous(['letter_case', 'leading_zeros'], 'c001', 'C1')

    def test_either_of_two_differences_explains_the_collision(self):
        """The Kelvin sign equals K by Unicode normalisation and also by letter case."""
        self.assert_ambiguous(['hidden_characters', 'letter_case'], '\u212a1', 'K1')
        self.assert_ambiguous(['letter_case'], '\u212a1', 'K1', 'k1')

    def test_different_customers_are_left_alone(self):
        for pair in (('C1', 'C2'), ('C10', 'C1'), ('C100', 'C1'), ('100', '1'), ('100', '10'), ('1001', '1001.5'),
                     ('A-1', 'A1'), ('0', '10'), ('C1.0', 'C1')):
            with self.subTest(pair=pair):
                report = audit_ids(*pair)
                self.assertFalse(report['customer_rates_blocked'])
                self.assertEqual(report['warnings'], [])


class RepeatedIds(unittest.TestCase):
    def count(self, *customer_ids):
        report = audit_ids(*customer_ids)
        self.assertEqual(report['rates_blocked_reasons'], ['duplicate_or_missing_ids'])
        ids = report['customer_ids']
        return (report['duplicate_id_extra_rows'], ids['identical_extra_rows'],
                ids['identical_after_trimming_extra_rows'])

    def test_exact_duplicates(self):
        self.assertEqual(self.count('C001', 'C001'), (1, 1, 0))
        self.assertEqual(self.count('C001', 'C001', 'C001'), (2, 2, 0))

    def test_surrounding_spaces(self):
        self.assertEqual(self.count('C001', 'C001 '), (1, 0, 1))
        self.assertEqual(self.count('C001', '\tC001', 'C001', 'C001 '), (3, 1, 2))
        self.assertEqual(self.count('C001', 'C001', 'C001 '), (2, 1, 1))

    def test_missing_ids_are_not_copies_of_each_other(self):
        report = audit_ids('', ' ', 'C1')
        self.assertEqual(report['missing_ids'], 2)
        self.assertEqual(report['duplicate_id_extra_rows'], 0)
        self.assertEqual(report['customer_ids']['identical_after_trimming_extra_rows'], 0)
        self.assertEqual(report['customer_ids']['ambiguous_groups'], 0)

    def test_repeated_and_ambiguous_ids_are_both_reported(self):
        report = audit_ids('C1', 'C1', 'c1')
        self.assertEqual(report['rates_blocked_reasons'], ['duplicate_or_missing_ids', 'ambiguous_ids'])
        self.assertEqual(report['amount_parsing']['withheld_reasons'],
                         ['duplicate_or_missing_ids', 'ambiguous_ids'])


class IdReport(unittest.TestCase):
    def test_groups_rows_and_records_are_counted(self):
        ids = audit_ids('c1', 'C2', 'C1', '007', '7', '07', 'C9')['customer_ids']
        self.assertEqual((ids['ambiguous_groups'], ids['ambiguous_rows']), (2, 5))
        self.assertEqual(ids['ambiguous_differences'], dict(letter_case=1, leading_zeros=1))
        self.assertEqual(ids['examples'], [dict(records=[2, 4], differ_in=['letter_case']),
                                           dict(records=[5, 6, 7], differ_in=['leading_zeros'])])

    def test_ten_examples_with_ten_records_are_enough(self):
        ids = [name for number in range(1, 13) for name in (f'c{number}', f'C{number}')]
        self.assertEqual(len(audit_ids(*ids)['customer_ids']['examples']), 10)
        padded = ['0'*zeros + '1' for zeros in range(12)]
        self.assertEqual(audit_ids(*padded)['customer_ids']['examples'][0]['records'], list(range(2, 12)))

    def test_policy_is_recorded_even_for_clean_data(self):
        ids = audit_ids('C1', 'C2')['customer_ids']
        self.assertIn('Compared as text', ids['policy'])
        self.assertIn('never merged', ids['policy'])
        self.assertEqual(ids['confirmed_distinct'], [])
        self.assertEqual((ids['ambiguous_groups'], ids['examples']), (0, []))

    def test_warning_names_the_difference_and_the_option(self):
        warning = ' '.join(audit_ids('c1', 'C1')['warnings'])
        self.assertIn('letter_case', warning)
        self.assertIn('--distinct-ids', warning)


class ConfirmedDistinctIds(unittest.TestCase):
    def test_confirmed_difference_allows_rates_and_is_recorded(self):
        report = audit_ids('c1', 'C1', 'C2', distinct_ids=['letter_case'])
        self.assertEqual(report['overall']['known_denominator'], 3)
        self.assertEqual(report['observed_amounts']['n'], 3)
        self.assertEqual(report['customer_ids']['confirmed_distinct'], ['letter_case'])
        self.assertEqual(report['warnings'], [])

    def test_other_differences_still_block(self):
        report = audit_ids('c1', 'C1', '001', '1', distinct_ids=['letter_case'])
        self.assertEqual(report['rates_blocked_reasons'], ['ambiguous_ids'])
        self.assertEqual(report['customer_ids']['ambiguous_differences'], dict(leading_zeros=1))

    def test_repeated_ids_cannot_be_confirmed_away(self):
        report = audit_ids('C1', 'C1 ', distinct_ids=CONFIRMABLE_DIFFERENCES)
        self.assertEqual(report['rates_blocked_reasons'], ['duplicate_or_missing_ids'])

    def test_option_is_parsed_and_checked(self):
        self.assertEqual(parse_distinct_ids(' letter_case, leading_zeros '), ['letter_case', 'leading_zeros'])
        for text in ('', 'case', 'letter_case,'):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, 'letter_case'):
                parse_distinct_ids(text)

    def test_unknown_difference_is_refused_from_python(self):
        with self.assertRaisesRegex(ValueError, 'spelling'):
            audit_ids('C1', distinct_ids=['spelling'])

    def test_command_line_passes_the_option_on(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'campaign.csv'
            path.write_text('\n'.join((HEADER, customer('c1'), customer('C1', 'no'))) + '\n', encoding='utf-8')
            self.assertIsNone(run_cli_json('audit', path)['overall'])
            confirmed = run_cli_json('audit', path, '--distinct-ids', 'letter_case')
            self.assertEqual(confirmed['overall']['observed_rate'], 0.5)
            status, _, message = run_cli('audit', path, '--distinct-ids', 'case')
        self.assertEqual(status, 2)
        self.assertIn('leading_zeros', message)


if __name__ == '__main__':
    unittest.main()
