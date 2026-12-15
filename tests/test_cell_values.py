"""SE-17, SE-40: what kind of value a cell holds, and which cells cannot be read without the user."""
import unittest

from support import engine  # noqa: F401  (makes the statevidence package importable)
from statevidence.cell_values import (
    classify, has_hidden_characters, has_leading_zeros, is_formula_like)
from statevidence.personal_data import column_name_suggests_personal_data, personal_data_kinds


def kind(cell, **options):
    return classify(cell, **options).kind


class MissingAndSpecialValues(unittest.TestCase):
    def test_empty_and_space_only_cells_are_told_apart(self):
        self.assertEqual([kind(''), kind('   '), kind(' ')], ['blank', 'whitespace_only', 'whitespace_only'])

    def test_spreadsheet_errors_are_recognised_in_any_case(self):
        for cell in ('#N/A', '#DIV/0!', '#VALUE!', '#REF!', '#NAME?', '#NUM!', '#NULL!', '#n/a', ' #SPILL! '):
            with self.subTest(cell=cell):
                self.assertEqual(kind(cell), 'spreadsheet_error')

    def test_common_missing_value_codes_are_only_possible_codes(self):
        for cell in ('NA', 'n/a', 'N.A.', 'NaN', 'NULL', 'None', 'nil', 'missing', '-', '--', '?', '.'):
            with self.subTest(cell=cell):
                self.assertEqual(kind(cell), 'possible_missing_code')

    def test_words_that_are_often_real_categories_are_text(self):
        for cell in ('unknown', 'Not applicable', 'North America', 'N'):
            with self.subTest(cell=cell):
                self.assertNotEqual(kind(cell), 'possible_missing_code')

    def test_infinity_is_reported_as_a_number_that_cannot_be_used(self):
        for cell in ('inf', '-Infinity', '+INF', '1e999', '-1e400'):
            with self.subTest(cell=cell):
                self.assertEqual(kind(cell), 'non_finite_number')


class Numbers(unittest.TestCase):
    def test_plain_numbers(self):
        for cell in ('12', '-3.5', '+7', '0', '1.5e3', '$1,200.00', '(60)', '1 234,5 €'):
            with self.subTest(cell=cell):
                self.assertEqual(kind(cell), 'number')

    def test_a_number_readable_in_one_format_only_says_which(self):
        self.assertEqual(classify('1,5').readable_as, 'decimal_comma')
        self.assertEqual(classify('1.5').readable_as, 'decimal_point')
        self.assertIsNone(classify('12').readable_as)

    def test_a_number_readable_in_two_ways_is_ambiguous_until_the_format_is_declared(self):
        self.assertEqual(kind('1.234'), 'ambiguous_number_format')
        self.assertEqual(kind('1,234'), 'ambiguous_number_format')
        self.assertEqual(kind('1.234', number_format='decimal_point'), 'number')
        self.assertEqual(kind('1.234', number_format='decimal_comma'), 'number')
        self.assertEqual(kind('1.234', number_format='mixed'), 'ambiguous_number_format')

    def test_a_number_that_does_not_fit_the_declared_format_is_reported(self):
        self.assertEqual(kind('1,5', number_format='decimal_point'), 'other_number_format')
        self.assertEqual(kind('1.5', number_format='decimal_comma'), 'other_number_format')

    def test_the_currency_symbol_is_recorded(self):
        self.assertEqual(classify('€12').currency, '€')
        self.assertEqual(classify('12').currency, '')

    def test_percentages(self):
        self.assertEqual(kind('12%'), 'percent')
        self.assertEqual(classify('12,5 %').readable_as, 'decimal_comma')
        self.assertEqual(kind('1.234%'), 'ambiguous_number_format')
        self.assertEqual(kind('%'), 'text')

    def test_codes_with_digits_are_text(self):
        for cell in ('A123', '12abc', 'v1.2.3', '1-2', '12:30'):
            with self.subTest(cell=cell):
                self.assertEqual(kind(cell), 'text')

    def test_leading_zeros(self):
        self.assertEqual([has_leading_zeros(cell) for cell in ('007', '-01', '0', '0.5', '0,5', '10', 'A007')],
                         [True, True, False, False, False, False, False])


class Dates(unittest.TestCase):
    def test_year_first_dates_are_unambiguous(self):
        for cell in ('2024-03-05', '2024/03/05', '2024.3.5', '2024-3-5'):
            with self.subTest(cell=cell):
                self.assertEqual(classify(cell), ('date', None, ''))

    def test_date_times(self):
        for cell in ('2024-03-05T10:30', '2024-03-05 10:30:15', '2024-03-05T10:30:15.250Z', '2024-03-05T10:30+01:00'):
            with self.subTest(cell=cell):
                self.assertEqual(kind(cell), 'datetime')

    def test_impossible_dates_are_reported(self):
        for cell in ('2024-02-30', '2023-02-29', '2024-13-01', '2024-03-05T24:00', '2024-03-05T10:60', '31/31/2024',
                     '0000-01-01'):
            with self.subTest(cell=cell):
                self.assertEqual(kind(cell), 'impossible_date')

    def test_a_leap_day_is_a_date(self):
        self.assertEqual(kind('2024-02-29'), 'date')
        self.assertEqual(kind('29/02/2024'), 'date')

    def test_day_and_month_that_can_swap_are_ambiguous(self):
        for cell in ('05/03/2024', '05.03.2024', '05-03-2024', '1/2/2024'):
            with self.subTest(cell=cell):
                self.assertEqual(kind(cell), 'ambiguous_date_order')

    def test_the_same_day_and_month_is_not_ambiguous(self):
        self.assertEqual(classify('05/05/2024'), ('date', None, ''))
        self.assertEqual(classify('5/05/2024'), ('date', None, ''))

    def test_a_day_above_12_shows_the_order(self):
        self.assertEqual(classify('13/03/2024'), ('date', 'day_first', ''))
        self.assertEqual(classify('03/13/2024'), ('date', 'month_first', ''))

    def test_a_declared_order_resolves_and_checks(self):
        self.assertEqual(kind('05/03/2024', date_order='day_first'), 'date')
        self.assertEqual(kind('05/03/2024', date_order='month_first'), 'date')
        self.assertEqual(kind('13/03/2024', date_order='month_first'), 'other_date_order')
        self.assertEqual(kind('03/13/2024', date_order='day_first'), 'other_date_order')

    def test_two_digit_years_are_ambiguous_whatever_the_order(self):
        for options in ({}, {'date_order': 'day_first'}):
            with self.subTest(options=options):
                self.assertEqual(kind('5/3/24', **options), 'two_digit_year')
                self.assertEqual(kind('13/03/24', **options), 'two_digit_year')

    def test_unknown_options_are_refused(self):
        for options in ({'date_order': 'year_first'}, {'number_format': 'comma'}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                classify('05/03/2024', **options)


class OtherKinds(unittest.TestCase):
    def test_yes_no_words(self):
        for cell in ('yes', 'No', 'TRUE', 'false', 'y', 'N'):
            with self.subTest(cell=cell):
                self.assertEqual(kind(cell), 'yes_no')

    def test_text(self):
        self.assertEqual(kind('North America'), 'text')

    def test_surrounding_spaces_do_not_change_the_kind(self):
        self.assertEqual(kind('  12  '), 'number')
        self.assertEqual(kind(' 2024-03-05 '), 'date')


class FormulaLikeCells(unittest.TestCase):
    """OWASP, CSV Injection: cells a spreadsheet may run as formulas."""

    def test_cells_that_start_like_a_formula(self):
        for cell in ('=1+2', '+1 555 0100', '@SUM(A1)', '-2+3+cmd|x', '\t=1', '\r=1', '\n=1', '＝1+2', '='):
            with self.subTest(cell=cell):
                self.assertTrue(is_formula_like(cell, kind(cell)))

    def test_numbers_missing_codes_and_ordinary_text_are_not_formulas(self):
        for cell in ('-5', '+7', '-1.234', '-', '--', '-inf', ' =1', 'abc', 'a=b'):
            with self.subTest(cell=cell):
                self.assertFalse(is_formula_like(cell, kind(cell)))


class HiddenCharacters(unittest.TestCase):
    def test_invisible_and_control_characters_are_found(self):
        for cell in ('a​b', '﻿id', 'abc‮', 'a\x07b', 'a­b'):
            with self.subTest(cell=repr(cell)):
                self.assertTrue(has_hidden_characters(cell))

    def test_ordinary_text_tabs_line_breaks_and_spaces_are_not_hidden(self):
        for cell in ('abc', 'a\tb', 'a\nb', 'a\r\nb', 'café', 'a b', ''):
            with self.subTest(cell=repr(cell)):
                self.assertFalse(has_hidden_characters(cell))


class PersonalData(unittest.TestCase):
    def test_values_that_look_personal(self):
        cases = {'ana@example.com': ['email'], 'write to ana.lee+x@mail.example.org today': ['email'],
                 '+44 20 7946 0958': ['phone'], '(555) 010-0199': ['phone'], '555-010-0199': ['phone'],
                 '123-45-6789': ['us_ssn_like'], '4111 1111 1111 1111': ['payment_card_like'],
                 '4111111111111111': ['payment_card_like']}
        for cell, kinds in cases.items():
            with self.subTest(cell=cell):
                self.assertEqual(personal_data_kinds(cell), kinds)

    def test_values_that_do_not_look_personal(self):
        for cell in ('4111 1111 1111 1112', '2024-03-05', '1234567', 'abc@def', 'C-001', '12.5', '1,234,567,890'):
            with self.subTest(cell=cell):
                self.assertEqual(personal_data_kinds(cell), [])

    def test_column_names(self):
        for name in ('Email', 'e-mail', 'First Name', 'last_name', 'Date of Birth', 'DOB', 'phone_number', 'SSN',
                     'Street Address', 'zip code', 'IBAN'):
            with self.subTest(name=name):
                self.assertTrue(column_name_suggests_personal_data(name))
        for name in ('customer_id', 'product_name', 'channel', 'purchase_amount', 'region'):
            with self.subTest(name=name):
                self.assertFalse(column_name_suggests_personal_data(name))


if __name__ == '__main__':
    unittest.main()
