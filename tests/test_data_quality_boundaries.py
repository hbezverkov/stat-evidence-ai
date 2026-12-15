"""Edges of the data quality report: limits, listed locations, times, check digits and archive sizes.

Added after the mutation test of 2026-12-15 showed boundaries that no test fixed. Expected values
come from the specification and from published test numbers, not from running the engine.
"""
import hashlib
import io
import os
import stat
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from support import finding, profile_bytes, profile_text
from statevidence.cell_values import classify
from statevidence.data_quality import LIMITS
from statevidence.delimited_table import read_table
from statevidence.duplicate_records import report_duplicates
from statevidence.input_file import FileProblem, read_file
from statevidence.personal_data import passes_luhn_check, personal_data_kinds
from statevidence.workbook_check import archive_format, check_size

MIB = 1024 * 1024


def problem(function, *arguments, **options):
    try:
        function(*arguments, **options)
    except FileProblem as caught:
        return caught.code, caught.details
    return None


def archive(names):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as written:
        for name in names:
            written.writestr(name, '')
    return buffer.getvalue()


def part(size, compressed):
    return types.SimpleNamespace(file_size=size, compress_size=compressed)


class DocumentedDefaults(unittest.TestCase):
    def test_default_limits_are_the_documented_ones(self):
        self.assertEqual(LIMITS._asdict(), dict(
            max_bytes=25 * MIB, max_columns=1_000, max_records=500_000, max_cells=2_000_000,
            max_archive_entries=10_000, max_archive_bytes=500 * MIB, max_compression_ratio=200,
            max_part_bytes=64 * MIB, max_workbook_elements=500_000))

    def test_options_are_checked_before_the_file(self):
        for options in ({'encoding': 'rot13'}, {'delimiter': 'colon'}, {'number_format': 'comma'},
                        {'date_order': 'year_first'}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                profile_bytes(b'', **options)


class ListedLocations(unittest.TestCase):
    def test_ten_locations_are_listed_and_all_are_counted(self):
        for blanks, listed in ((9, 9), (10, 10), (12, 10)):
            with self.subTest(blanks=blanks):
                report = profile_text('a,b\n' + ',x\n' * blanks)
                self.assertEqual((finding(report, 'blank_cells')['count'], len(finding(report, 'blank_cells')['locations'])),
                                 (blanks, listed))
                self.assertEqual(report['columns'][0]['records']['blank'], list(range(2, 2 + listed)))

    def test_locations_from_several_columns_are_listed_up_to_ten(self):
        blank = finding(profile_text('a,b,c\n' + ',,x\n' * 6), 'blank_cells')
        self.assertEqual((blank['count'], len(blank['locations'])), (12, 10))

    def test_ten_duplicate_groups_with_ten_records_are_listed(self):
        records = [(number, ['x']) for number in range(2, 14)]
        records += [(number, [f'g{number // 2}']) for number in range(14, 36)]
        duplicates = report_duplicates(['v'], records, ['v'])
        self.assertEqual(len(duplicates['examples']), 10)
        self.assertEqual(duplicates['examples'][0]['records'], list(range(2, 12)))
        self.assertEqual((duplicates['identical_extra_records'], duplicates['key']['duplicate_key_extra_records']),
                         (11 + 11, 11 + 11))

    def test_ten_similar_key_groups_with_ten_records_are_listed(self):
        keys = ['a' if number % 2 else 'A' for number in range(12)]  # one group of 12 records
        keys += [key for group in range(10) for key in (f'k{group}', f'K{group}')]  # 10 groups of 2
        records = list(enumerate([[key] for key in keys], 2))
        key = report_duplicates(['id'], records, ['id'])['key']
        self.assertEqual((key['similar_key_groups'], len(key['examples'])), (11, 10))
        self.assertEqual(key['examples'][0]['records'], list(range(2, 12)))


class Times(unittest.TestCase):
    def test_times_at_their_limits(self):
        for text, kind in (('2024-03-05T23:59:59', 'datetime'), ('2024-03-05T00:00', 'datetime'),
                           ('2024-03-05T25:00', 'impossible_date'), ('2024-03-05T10:61', 'impossible_date'),
                           ('2024-03-05T10:30:60', 'impossible_date'), ('2024-03-05T10:30:61', 'impossible_date')):
            with self.subTest(text=text):
                self.assertEqual(classify(text).kind, kind)


class ColumnCounts(unittest.TestCase):
    def test_leading_zeros_are_counted_for_numbers_only(self):
        report = profile_text('d,t,n\n05/05/2024,007abc,007\n')
        self.assertEqual([column['leading_zeros'] for column in report['columns']], [0, 0, 1])

    def test_all_distinct_needs_at_least_two_values(self):
        report = profile_text('a,b,c,e\n1,1,,x\n2,1,,\n')
        self.assertEqual([column['all_distinct'] for column in report['columns']], [True, False, False, False])

    def test_more_than_256_distinct_values_are_all_distinct(self):
        # Python keeps one object for each small integer only, so counts above 256 test comparison by value.
        column = profile_text('a\n' + '\n'.join(map(str, range(300))) + '\n')['columns'][0]
        self.assertEqual((column['distinct_values'], column['all_distinct']), (300, True))

    def test_spaces_on_either_side_count(self):
        self.assertEqual(profile_text('a\nx \n y\nz\n')['columns'][0]['surrounding_spaces'], 2)


class Findings(unittest.TestCase):
    def test_a_rejected_file_keeps_its_size_and_checksum(self):
        data = b'a\n"x\n'
        report = profile_bytes(data)
        self.assertEqual(report['rejection']['code'], 'malformed_csv')
        self.assertEqual((report['input']['bytes'], report['input']['sha256']),
                         (len(data), hashlib.sha256(data).hexdigest()))

    def test_an_empty_file_has_zero_bytes(self):
        report = profile_bytes(b'')
        self.assertEqual((report['input']['bytes'], report['rejection']['details']), (0, {'bytes': 0}))

    def test_compressed_files_are_unsupported_not_office_files(self):
        for data, name in ((b'\x1f\x8b\x08\x00', 'gzip'), (b"7z\xbc\xaf'\x1c\x00", '7z')):
            with self.subTest(name=name):
                rejection = profile_bytes(data)['rejection']
                self.assertEqual((rejection['code'], rejection['details']), ('unsupported_format', {'format': name}))

    def test_a_delimiter_in_a_cell_of_a_table_with_columns_is_not_a_single_column_finding(self):
        self.assertIsNone(finding(profile_text('a,b\nx;y,1\n'), 'delimiter_in_single_column'))

    def test_a_cell_of_only_a_tab_is_blank_not_a_hidden_column(self):
        report = profile_text('a\n\t\nx\n')
        self.assertEqual(report['input']['delimiter']['source'], 'single_column')
        self.assertIsNone(finding(report, 'delimiter_in_single_column'))

    def test_one_order_one_currency_and_an_empty_column_are_not_mixed(self):
        report = profile_text('d,m,e,v\n13/03/2024,€5,,1\n14/03/2024,€6,,2\n')
        for code in ('mixed_date_orders', 'mixed_currencies', 'mixed_value_kinds'):
            self.assertIsNone(finding(report, code), code)

    def test_flagged_names_and_cells_are_counted_together(self):
        # 2 names and 3 cells: a total of 5 tells addition apart from other ways of combining the counts.
        report = profile_text('x' * 70 + ',' + 'y' * 70 + ',c\n1,2,"l1\nl2"\n3,4,"m1\nm2"\n5,6,"n1\nn2"\n')
        flagged = finding(report, 'flagged_text')
        self.assertEqual(flagged['count'], 5)
        self.assertEqual(flagged['locations'], [{'record': 1, 'column': 'column 1', 'reason': 'long'},
                                                {'record': 1, 'column': 'column 2', 'reason': 'long'},
                                                {'record': 2, 'column': 'c', 'reason': 'line_break'},
                                                {'record': 3, 'column': 'c', 'reason': 'line_break'},
                                                {'record': 4, 'column': 'c', 'reason': 'line_break'}])

    def test_repeated_records_are_located_by_the_repeat(self):
        self.assertEqual(finding(profile_text('a\nx\nx\n'), 'duplicate_records')['locations'], [{'record': 3}])
        self.assertEqual(finding(profile_text('a\nx\n x\n'), 'duplicate_records_after_trimming')['locations'],
                         [{'record': 3}])

    def test_repeats_after_trimming_exclude_identical_repeats(self):
        # 4 repeats after trimming, 1 of them identical: 4 - 1 = 3 differs from 4 >> 1 and 4 ^ 1.
        duplicates = profile_text('a\nx\nx\n x\nx \n  x\n')['duplicates']
        self.assertEqual((duplicates['identical_extra_records'], duplicates['identical_after_trimming_extra_records']),
                         (1, 3))

    def test_a_table_of_more_than_256_columns_is_profiled(self):
        header = ','.join(f'c{position}' for position in range(300))
        record = ','.join(map(str, range(300)))
        report = profile_text(f'{header}\n{record}\n{record}\n', key=['c0'])
        self.assertEqual([item['code'] for item in report['findings']], ['duplicate_records', 'duplicate_keys'])
        self.assertEqual(report['columns'][299]['distinct_values'], 1)
        self.assertEqual(report['duplicates']['key']['duplicate_key_extra_records'], 1)

    def test_a_workbook_named_csv_is_reported(self):
        report = profile_bytes(archive(['xl/workbook.xml']), name='data.csv')
        self.assertEqual(finding(report, 'extension_does_not_match_content')['details'],
                         {'extension': '.csv', 'format': 'excel_workbook'})

    def test_a_finding_without_a_count_counts_once(self):
        self.assertEqual(finding(profile_text('1,2\n3,4\n'), 'header_looks_like_data')['count'], 1)


class Table(unittest.TestCase):
    def test_a_quote_error_under_one_delimiter_leaves_the_other(self):
        self.assertEqual(read_table('a,b;c\n1,"2;3"x\n').delimiter, {'value': 'semicolon', 'source': 'detected'})

    def test_a_header_that_no_delimiter_can_read_is_malformed_not_ambiguous(self):
        rejection = profile_text('a' * 140_000 + ',b\n1,2\n')['rejection']
        self.assertEqual((rejection['code'], rejection['details']['record']), ('malformed_csv', 1))

    def test_candidates_are_given_with_the_width_of_the_header(self):
        # Under the comma, record 2 is wider than the header before the quote error in record 3.
        ambiguous = finding(profile_text('a,b;c\n1,2,3;4\n"x\n'), 'ambiguous_delimiter')
        self.assertEqual(ambiguous['details'], {'candidates': {'comma': 2, 'semicolon': 2}})

    def test_a_malformed_record_is_numbered_from_the_header(self):
        self.assertEqual(problem(read_table, 'a\n1\n"x\n')[1]['record'], 3)

    def test_cells_are_added_up(self):
        self.assertEqual(problem(read_table, 'a,b,c\n1,2,3\n', max_cells=5), ('too_many_cells', {'limit': 5}))
        self.assertIsNone(problem(read_table, 'a,b,c\n1,2,3\n', max_cells=6))


class Keys(unittest.TestCase):
    def test_records_of_another_width_have_no_key_and_do_not_stop_the_count(self):
        key = profile_text('id,v\n1,2\n1,2,3\n9\n1,4\n', key=['id'])['duplicates']['key']
        self.assertEqual(key['duplicate_key_extra_records'], 1)

    def test_one_difference_is_named(self):
        key = profile_text('id\nA1\na1\n', key=['id'])['duplicates']['key']
        self.assertEqual((key['similar_key_groups'], key['examples']),
                         (1, [{'records': [2, 3], 'differ_in': ['letter_case']}]))

    def test_differences_that_each_suffice_are_all_named(self):
        # Either removing the decimal zeros or the leading zeros makes 1.0 and 1.00 equal.
        key = profile_text('id\n1.0\n1.00\n', key=['id'])['duplicates']['key']
        self.assertEqual(key['examples'], [{'records': [2, 3], 'differ_in': ['decimal_zeros', 'leading_zeros']}])


class PersonalData(unittest.TestCase):
    def test_published_check_digit_examples(self):
        # Test card numbers published by payment networks, and the usual worked example of the Luhn check.
        for digits in ('5555555555554444', '4012888888881881', '378282246310005', '6011111111111117', '79927398713'):
            with self.subTest(digits=digits):
                self.assertTrue(passes_luhn_check(digits))
        for digits in ('79927398710', '4012888888881882', '5555555555554440'):
            with self.subTest(digits=digits):
                self.assertFalse(passes_luhn_check(digits))

    def test_card_numbers_with_spaces(self):
        self.assertEqual(personal_data_kinds('5555 5555 5555 4444'), ['payment_card_like'])

    def test_values_shorter_than_ten_characters_are_not_checked_for_numbers(self):
        self.assertEqual(personal_data_kinds('+123456789'), ['phone'])
        self.assertEqual(personal_data_kinds('+12345678'), [])


class ArchiveSizes(unittest.TestCase):
    def test_compression_ratio_is_checked_above_one_mebibyte(self):
        self.assertIsNone(problem(check_size, [part(MIB, 1)], 10, 10 * MIB, 200))
        self.assertEqual(problem(check_size, [part(MIB + 1, 1)], 10, 10 * MIB, 200)[0], 'archive_exceeds_limits')

    def test_a_ratio_of_exactly_the_limit_is_accepted(self):
        self.assertIsNone(problem(check_size, [part(200 * 6_000, 6_000)], 10, 10 * MIB, 200))
        self.assertEqual(problem(check_size, [part(200 * 6_000 + 1, 6_000)], 10, 10 * MIB, 200)[1]['reason'],
                         'compression_ratio')

    def test_a_part_that_claims_no_compressed_bytes(self):
        self.assertEqual(problem(check_size, [part(2 * MIB, 0)], 10, 10 * MIB, 200)[1]['reason'],
                         'compression_ratio')

    def test_small_parts_and_moderate_ratios_are_accepted(self):
        self.assertIsNone(problem(check_size, [part(1_000, 1)], 10, 10 * MIB, 200))
        self.assertIsNone(problem(check_size, [part(2 * MIB, MIB)], 10, 10 * MIB, 200))

    def test_a_part_declaring_no_or_one_compressed_byte_is_judged_as_one_byte(self):
        size = MIB + MIB // 2
        self.assertIsNone(problem(check_size, [part(size, 0)], 10, 10 * MIB, 2 * MIB))
        self.assertEqual(problem(check_size, [part(size, 1)], 10, 10 * MIB, MIB)[1]['reason'], 'compression_ratio')

    def test_parts_and_sizes_at_their_limits(self):
        parts = [part(5, 5), part(5, 5)]
        self.assertIsNone(problem(check_size, parts, 2, 10, 200))
        self.assertEqual(problem(check_size, parts, 1, 10, 200)[1]['reason'], 'entries')
        self.assertEqual(problem(check_size, parts, 2, 9, 200)[1]['reason'], 'uncompressed_bytes')

    def test_opendocument_needs_both_parts(self):
        self.assertEqual([archive_format(names) for names in ({'mimetype'}, {'content.xml'},
                                                              {'mimetype', 'content.xml'}, {'xl/workbook.bin'})],
                         ['zip_archive', 'zip_archive', 'opendocument', 'excel_binary_workbook'])


class GrowingFile(unittest.TestCase):
    def test_a_file_that_grows_after_the_size_check_is_refused_not_cut(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'grows.csv'
            path.write_bytes(b'a\n' * 10)
            size_at_check = os.stat_result((stat.S_IFREG | 0o644, 0, 0, 0, 0, 0, 3, 0, 0, 0))
            with mock.patch.object(type(path), 'stat', return_value=size_at_check):
                found = problem(read_file, path, 7)
        # Reading stops one byte after the limit, so the size is reported as at least that.
        self.assertEqual(found, ('file_too_large', {'bytes': 8, 'limit_bytes': 7}))


if __name__ == '__main__':
    unittest.main()
