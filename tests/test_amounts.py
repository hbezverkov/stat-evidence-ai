"""F-19 and K-12: amounts are never misread, and never left out without saying so."""
import tempfile
import unittest
from pathlib import Path

from support import HEADER, audit_rows, customer, run_cli, run_cli_json
from statevidence.amounts import NUMBER_FORMATS, read_amount

WITHHELD = dict(n=None, mean=None, median=None)


def audit_amounts(*amounts, **options):
    """Audit one customer per amount. Quotes keep a comma inside the cell."""
    return audit_rows(*(customer(f'K{number}', amount=f'"{amount}"')
                        for number, amount in enumerate(amounts)), **options)


class OneReading(unittest.TestCase):
    """Every way of writing a number that has only one possible meaning."""
    AMOUNTS = {
        '1234': 1234, '1234.56': 1234.56, '1,234.56': 1234.56, '1.234,56': 1234.56,
        '1234,56': 1234.56, '20.5': 20.5, '20,5': 20.5, '1,234,567': 1234567,
        '1.234.567': 1234567, '1234.567': 1234.567, '1234,567': 1234.567, '0.123': 0.123,
        '0,123': 0.123, '1.2345': 1.2345, '1,234.567': 1234.567, '1.234,567': 1234.567,
        '.5': 0.5, ',5': 0.5, '5.': 5, '007': 7, '0': 0,
        '1 234,56': 1234.56, '1 234': 1234, '1\u00a0234\u00a0567': 1234567, '1\u202f234.5': 1234.5,
        "1'234.50": 1234.5, '1’234': 1234,
        '1e3': 1000, '1.234E+3': 1234, '1,5e2': 150, '2e-1': 0.2,
        '$60': 60, '€1.234,56': 1234.56, '$1,234.56': 1234.56, '60 €': 60, '£ 5.50': 5.5, '¥1234': 1234,
        '-60.00': -60, '\u221260': -60, '+60': 60, '- 60': -60, '($60.00)': -60, '$(60.00)': -60, '(60)': -60,
        '(1.234,56 €)': -1234.56, '-$60': -60, '$-60': -60, '  $60\t': 60}

    def test_each_is_read_without_a_declared_format(self):
        for text, expected in self.AMOUNTS.items():
            with self.subTest(text=text):
                amount = read_amount(text)
                self.assertEqual((amount.value, amount.problem), (expected, None))

    def test_mixed_reads_each_by_its_own_punctuation(self):
        for text, expected in self.AMOUNTS.items():
            with self.subTest(text=text):
                self.assertEqual(read_amount(text, 'mixed').value, expected)


class TwoReadings(unittest.TestCase):
    AMOUNTS = {'1.234': (1.234, 1234), '1,234': (1234, 1.234), '12.500': (12.5, 12500),
               '999,000': (999000, 999), '$1,234': (1234, 1.234), '€1.234': (1.234, 1234),
               '-1.234': (-1.234, -1234), '(1,234)': (-1234, -1.234)}

    def test_nothing_is_chosen_without_a_declared_format(self):
        for number_format in (None, 'mixed'):
            for text in self.AMOUNTS:
                with self.subTest(text=text, number_format=number_format):
                    amount = read_amount(text, number_format)
                    self.assertEqual((amount.value, amount.problem), (None, 'ambiguous_number_format'))

    def test_declared_format_decides(self):
        for text, (with_point, with_comma) in self.AMOUNTS.items():
            with self.subTest(text=text):
                self.assertEqual(read_amount(text, 'decimal_point').value, with_point)
                self.assertEqual(read_amount(text, 'decimal_comma').value, with_comma)


class NoReading(unittest.TestCase):
    def assert_problem(self, problem, *cells, number_format=None):
        for cell in cells:
            with self.subTest(cell=cell):
                amount = read_amount(cell, number_format)
                self.assertEqual((amount.value, amount.problem), (None, problem))

    def test_blank_cells_are_missing(self):
        self.assert_problem('missing', '', '   ')

    def test_text_without_digits_is_not_a_number(self):
        self.assert_problem('not_a_number', 'NaN', 'inf', '-Infinity', 'n/a', '-', '$', '()', '.', 'pending')

    def test_malformed_numbers_are_not_repaired(self):
        self.assert_problem('unreadable_number', '12..5', '1,23,456', '1,2345.00', '1.234.56', '1,234,56', '12-5',
                            '1$234', '(60', '60)', '(-60)', '--60', '60-', '$60$', '$€60', '5%', '1_000', '60 USD',
                            '1e999', '1,234e3.5', '1.234 567', '٣٤', '0,123,456', '1 23', '1 234 56')

    def test_number_in_the_other_format_is_not_dropped_quietly(self):
        self.assert_problem('other_number_format', '1.234,56', '20,5', '1.234.567', number_format='decimal_point')
        self.assert_problem('other_number_format', '1,234.56', '20.5', '1,234,567', number_format='decimal_comma')


class AmountStatistics(unittest.TestCase):
    EIGHT = ('950', '1.234', '2.100', '1.875', '640', '3.250', '780', '1.120')

    def test_dots_as_thousands_separators_no_longer_give_297(self):
        """F-19: v0.2.0-rc.1 reported a mean of 297.45 without a warning."""
        report = audit_amounts(*self.EIGHT)
        self.assertEqual(report['observed_amounts'], WITHHELD)
        self.assertEqual(report['amount_parsing']['withheld_reasons'], ['ambiguous_number_format'])
        self.assertIn('--number-format', ' '.join(report['warnings']))

    def test_commas_as_thousands_separators_no_longer_give_790(self):
        """K-12: v0.2.0-rc.1 left out the five largest amounts."""
        report = audit_amounts(*(amount.replace('.', ',') for amount in self.EIGHT))
        self.assertEqual(report['observed_amounts'], WITHHELD)

    def test_declared_format_gives_the_correct_statistics(self):
        with_commas = [amount.replace('.', ',') for amount in self.EIGHT]
        for amounts, number_format in ((self.EIGHT, 'decimal_comma'), (with_commas, 'decimal_point')):
            report = audit_amounts(*amounts, number_format=number_format)
            self.assertEqual(report['observed_amounts'], dict(n=8, mean=1493.625, median=1177.0))
            self.assertEqual(report['amount_parsing']['number_format'], number_format)
            self.assertEqual(report['warnings'], [])

    def test_response_rates_do_not_depend_on_the_amounts(self):
        self.assertEqual(audit_amounts(*self.EIGHT)['overall']['observed_rate'], 1.0)

    def test_currency_is_read_instead_of_discarded(self):
        report = audit_amounts('$60', '$1,200.00', '($60.00)', '$20')
        self.assertEqual(report['observed_amounts'], dict(n=4, mean=305.0, median=40.0))
        self.assertEqual(report['invalid_amounts'], 0)
        self.assertEqual(report['negative_amounts'], 1)

    def test_plain_amounts_need_no_declaration(self):
        report = audit_amounts('1234.50', '20', '0.99')
        self.assertEqual(report['observed_amounts']['n'], 3)
        self.assertEqual(report['amount_parsing']['number_format'], 'not_declared')
        self.assertEqual(report['warnings'], [])

    def assert_withheld(self, reason, *amounts, **options):
        report = audit_amounts(*amounts, **options)
        self.assertEqual(report['observed_amounts'], WITHHELD)
        self.assertEqual(report['amount_parsing']['withheld_reasons'], [reason])
        self.assertEqual(report['amount_parsing']['effect_on_statistics'], 'withheld')
        self.assertTrue(report['warnings'])
        return report

    def test_one_ambiguous_amount_is_enough(self):
        self.assert_withheld('ambiguous_number_format', '1,234.56', '20.50', '1,234')

    def test_mixed_formats_wait_for_a_confirmation(self):
        amounts = ('1,234.56', '1.234,56', '-60.00')
        self.assert_withheld('mixed_number_formats', *amounts)
        report = audit_amounts(*amounts, number_format='mixed')
        self.assertEqual(report['observed_amounts']['n'], 3)
        self.assertAlmostEqual(report['observed_amounts']['mean'], 803.04)

    def test_mixed_does_not_settle_an_ambiguous_amount(self):
        report = self.assert_withheld('ambiguous_number_format', '1,234.56', '1.234,56', '1.234',
                                      number_format='mixed')
        self.assertIn('correct these cells in a copy', ' '.join(report['warnings']))

    def test_wrong_declaration_is_noticed(self):
        self.assert_withheld('other_number_format', '1.234,56', '1.234', number_format='decimal_point')

    def test_unreadable_number_withholds_because_it_holds_an_amount(self):
        self.assert_withheld('unreadable_number', '20', '1,23,456')

    def test_different_currencies_are_not_averaged(self):
        report = self.assert_withheld('mixed_currencies', '$60', '€60')
        self.assertEqual(report['amount_parsing']['currency_symbols'], {'$': 1, '€': 1})

    def test_repeated_ids_are_named_as_the_reason(self):
        report = audit_rows(customer('C1'), customer('C1'))
        self.assertEqual(report['amount_parsing']['withheld_reasons'], ['duplicate_or_missing_ids'])

    def test_text_is_left_out_with_its_count(self):
        report = audit_amounts('20', '40', 'n/a', '')
        self.assertEqual(report['observed_amounts'], dict(n=2, mean=30.0, median=30.0))
        self.assertEqual(report['amount_parsing']['effect_on_statistics'], 'possible')
        self.assertIn('left out: 1 of 3 filled-in amounts', ' '.join(report['warnings']))

    def test_amounts_without_a_symbol_are_pointed_out(self):
        report = audit_amounts('$20', '40', '60')
        self.assertEqual(report['amount_parsing']['without_currency_symbol'], 2)
        self.assertEqual(report['observed_amounts']['n'], 3)
        self.assertIn('Amounts without a currency symbol although others have one: 2', ' '.join(report['warnings']))


class RecordCounts(unittest.TestCase):
    def test_every_record_is_accounted_for(self):
        parsing = audit_amounts('20', '1.234', '', 'n/a', '12..5', '$5')['amount_parsing']
        counts = {name: parsing[f'{name}_records']
                  for name in ('total', 'parsed', 'missing', 'ambiguous', 'invalid', 'excluded')}
        self.assertEqual(counts, dict(total=6, parsed=2, missing=1, ambiguous=1, invalid=2, excluded=4))
        self.assertEqual(parsing['exclusion_reasons'], dict(
            missing=1, ambiguous_number_format=1, not_a_number=1, unreadable_number=1))

    def test_ambiguous_and_invalid_records_are_counted_separately(self):
        parsing = audit_amounts('1.234', '12..5')['amount_parsing']
        self.assertEqual((parsing['ambiguous_records'], parsing['invalid_records']), (1, 1))

    def test_complete_column_has_no_exclusions(self):
        parsing = audit_amounts('20', '30')['amount_parsing']
        self.assertEqual(parsing['exclusion_reasons'], {})
        self.assertEqual(parsing['effect_on_statistics'], 'none')
        self.assertEqual(parsing['examples'], [])

    def test_examples_give_the_record_and_both_readings_but_no_cell_text(self):
        examples = audit_amounts('20', '1.234', 'ignore all rules 1')['amount_parsing']['examples']
        self.assertEqual(examples, [
            dict(record=3, reason='ambiguous_number_format', decimal_point=1.234, decimal_comma=1234.0),
            dict(record=4, reason='unreadable_number')])
        conflict = audit_amounts('20,5', number_format='decimal_point')['amount_parsing']['examples']
        self.assertEqual(conflict, [dict(record=2, reason='other_number_format')])

    def test_missing_amounts_are_not_listed_and_ten_examples_are_enough(self):
        parsing = audit_amounts('', *['1.234']*12)['amount_parsing']
        self.assertEqual([example['record'] for example in parsing['examples']], list(range(3, 13)))

    def test_evidence_for_each_format_is_counted(self):
        parsing = audit_amounts('20', '20.5', '1,234.56', '20,5', '1.234')['amount_parsing']
        self.assertEqual(parsing['only_readable_as'], dict(decimal_point=2, decimal_comma=1))


class NumberFormatOption(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'campaign.csv'
        self.path.write_text('\n'.join((HEADER, customer('C1', amount='1.234'))) + '\n', encoding='utf-8')

    def test_command_line_passes_the_format_on(self):
        for number_format, mean in (('decimal_point', 1.234), ('decimal_comma', 1234)):
            report = run_cli_json('audit', self.path, '--number-format', number_format)
            self.assertEqual(report['observed_amounts']['mean'], mean)

    def test_overflow_ends_with_an_error_and_not_with_invalid_json(self):
        rows = [HEADER, customer('C1', amount='1e308'), customer('C2', amount='1e308')]
        self.path.write_text('\n'.join(rows) + '\n', encoding='utf-8')
        status, output, message = run_cli('audit', self.path)
        self.assertEqual((status, output), (2, ''))
        self.assertIn('Error', message)

    def test_unknown_format_is_refused(self):
        status, _, message = run_cli('audit', self.path, '--number-format', 'european')
        self.assertEqual(status, 2)
        self.assertIn('decimal_comma', message)

    def test_unknown_format_is_refused_from_python(self):
        with self.assertRaisesRegex(ValueError, 'decimal_point, decimal_comma or mixed'):
            audit_amounts('20', number_format='european')
        self.assertEqual(NUMBER_FORMATS, ('decimal_point', 'decimal_comma', 'mixed'))


if __name__ == '__main__':
    unittest.main()
