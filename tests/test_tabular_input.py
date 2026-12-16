"""SE-17: read a file as a table only when its encoding and delimiter are known, never by guessing."""
import pathlib
import tempfile
import unittest

from support import engine  # noqa: F401  (makes the statevidence package importable)
from statevidence.delimited_table import read_table
from statevidence.input_file import FileProblem, decode_text, identify_format, read_file


def problem(function, *arguments, **options):
    """Return the code and details of the FileProblem that the call raises."""
    try:
        function(*arguments, **options)
    except FileProblem as stop:
        return stop.code, stop.details
    raise AssertionError('no FileProblem raised')


class ReadingTheFile(unittest.TestCase):
    def write(self, data):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = pathlib.Path(folder.name) / 'data.csv'
        path.write_bytes(data)
        return path

    def test_an_empty_file_is_refused(self):
        self.assertEqual(problem(read_file, self.write(b''), max_bytes=10)[0], 'empty_file')

    def test_a_file_above_the_limit_is_refused_before_it_is_read(self):
        code, details = problem(read_file, self.write(b'a,b\n1,2\n'), max_bytes=7)
        self.assertEqual((code, details), ('file_too_large', {'bytes': 8, 'limit_bytes': 7}))

    def test_a_file_at_the_limit_is_read(self):
        self.assertEqual(read_file(self.write(b'a,b\n1,2\n'), max_bytes=8), b'a,b\n1,2\n')

    def test_a_missing_file_raises_os_error(self):
        with self.assertRaises(OSError):
            read_file(pathlib.Path(tempfile.gettempdir()) / 'no-such-statevidence-file.csv', max_bytes=10)

    def test_a_folder_is_not_read_on_any_system(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(OSError, 'Not a regular file'):
            read_file(folder, max_bytes=10)


class FileFormats(unittest.TestCase):
    def test_known_binary_formats_are_recognised_by_their_first_bytes(self):
        cases = {b'PK\x03\x04rest': 'zip', b'PK\x05\x06rest': 'zip', b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1rest': 'ole2',
                 b'%PDF-1.7': 'pdf', b'\x1f\x8b\x08': 'gzip', b'\x89PNG\r\n': 'png', b'\xff\xd8\xff\xe0': 'jpeg',
                 b'SQLite format 3\x00': 'sqlite', b"7z\xbc\xaf'\x1c": '7z'}
        for data, name in cases.items():
            with self.subTest(name=name):
                self.assertEqual(identify_format(data), name)

    def test_text_is_text(self):
        for data in (b'a,b\n', b'PK,id\n', b'MZ,code\n', b'\xef\xbb\xbfa,b\n', b'\xff\xfea\x00'):
            with self.subTest(data=data):
                self.assertEqual(identify_format(data), 'text')


class Encodings(unittest.TestCase):
    def test_utf8_is_read_when_every_byte_is_valid(self):
        self.assertEqual(decode_text('café,1\n'.encode()), ('café,1\n', {'value': 'utf-8', 'source': 'valid_utf8'}))

    def test_byte_order_marks_name_the_encoding_and_are_removed(self):
        text = 'id,name\n1,Zoë\n'
        for encoding, name in (('utf-8-sig', 'utf-8-sig'), ('utf-16', 'utf-16'), ('utf-32', 'utf-32')):
            with self.subTest(encoding=encoding):
                self.assertEqual(decode_text(text.encode(encoding)),
                                 (text, {'value': name, 'source': 'byte_order_mark'}))

    def test_other_encodings_are_never_guessed(self):
        code, details = problem(decode_text, 'id,city\n1,Málaga\n'.encode('cp1252'))
        self.assertEqual((code, details), ('encoding_unknown', {'first_invalid_byte': 11}))

    def test_a_declared_encoding_is_used(self):
        data = 'id,city\n1,Málaga\n'.encode('cp1252')
        self.assertEqual(decode_text(data, 'cp1252'), ('id,city\n1,Málaga\n', {'value': 'cp1252', 'source': 'declared'}))

    def test_bytes_that_do_not_fit_the_declared_encoding_are_refused(self):
        code, details = problem(decode_text, b'id\n\xff\n', 'utf-8')
        self.assertEqual((code, details), ('not_in_declared_encoding', {'encoding': 'utf-8', 'first_invalid_byte': 3}))

    def test_a_declared_encoding_must_agree_with_the_byte_order_mark(self):
        self.assertEqual(problem(decode_text, 'a\n'.encode('utf-16'), 'cp1252')[0],
                         'encoding_conflicts_with_byte_order_mark')
        self.assertEqual(decode_text('a\n'.encode('utf-8-sig'), 'utf-8')[0], 'a\n')
        self.assertEqual(decode_text('a\n'.encode('utf-16-le'), 'utf-16-le')[0], 'a\n')

    def test_undeclarable_encodings_are_refused(self):
        with self.assertRaises(ValueError):
            decode_text(b'a\n', 'rot13')

    def test_nul_bytes_without_a_byte_order_mark_are_refused(self):
        self.assertEqual(problem(decode_text, 'a,b\n'.encode('utf-16-le'))[0], 'binary_content')

    def test_nul_characters_in_the_text_are_refused(self):
        self.assertEqual(problem(decode_text, b'a\x00b\n', 'iso-8859-1')[0], 'nul_character')


class Delimiters(unittest.TestCase):
    def test_each_supported_delimiter_is_found(self):
        for name, mark in (('comma', ','), ('semicolon', ';'), ('tab', '\t'), ('pipe', '|')):
            with self.subTest(name=name):
                table = read_table(f'a{mark}b{mark}c\n1{mark}2{mark}3\n')
                self.assertEqual((table.delimiter, table.header), ({'value': name, 'source': 'detected'}, ['a', 'b', 'c']))

    def test_decimal_commas_do_not_hide_a_semicolon_delimiter(self):
        table = read_table('price;amount\n1,5;2,25\n3,0;4,75\n')
        self.assertEqual(table.delimiter['value'], 'semicolon')
        self.assertEqual(table.records, [(2, ['1,5', '2,25']), (3, ['3,0', '4,75'])])

    def test_two_delimiters_that_both_fit_need_a_decision(self):
        code, details = problem(read_table, 'a,b;c\n1,2;3\n')
        self.assertEqual((code, details), ('ambiguous_delimiter', {'candidates': {'comma': 2, 'semicolon': 2}}))

    def test_the_delimiter_that_gives_a_regular_table_is_chosen(self):
        table = read_table('a,b;c\n1,2\n3,4\n')
        self.assertEqual(table.delimiter['value'], 'comma')

    def test_the_delimiter_is_chosen_from_the_first_1000_records(self):
        table = read_table('a,b;c\n' + '1,2\n' * 1000 + '3;4\n')
        self.assertEqual((table.delimiter['value'], table.records[-1]), ('comma', (1002, ['3;4'])))
        self.assertEqual(problem(read_table, 'a,b;c\n' + '1,2\n' * 999 + '3;4\n')[0], 'ambiguous_delimiter')

    def test_a_declared_delimiter_is_used(self):
        table = read_table('a,b;c\n1,2;3\n', 'semicolon')
        self.assertEqual((table.delimiter, table.header), ({'value': 'semicolon', 'source': 'declared'}, ['a,b', 'c']))

    def test_a_single_column_is_not_split_at_any_delimiter(self):
        table = read_table('name\nSmith, John\n"Lee; Ana"\nKim|Jo\tX\n')
        self.assertEqual((table.delimiter, table.header), ({'value': None, 'source': 'single_column'}, ['name']))
        self.assertEqual(table.records, [(2, ['Smith, John']), (3, ['Lee; Ana']), (4, ['Kim|Jo\tX'])])

    def test_a_single_column_with_rare_control_characters(self):
        text = 'name\na\x1fb\x1e\x1d\x1c\ue000\n'
        self.assertEqual(read_table(text).records, [(2, ['a\x1fb\x1e\x1d\x1c\ue000'])])

    def test_unknown_delimiter_names_are_refused(self):
        with self.assertRaises(ValueError):
            read_table('a,b\n', 'colon')


class Records(unittest.TestCase):
    def test_record_1_is_the_header_and_blank_lines_are_reported_by_line(self):
        table = read_table('\na,b\n1,2\n\n3,4\n')
        self.assertEqual(table.records, [(2, ['1', '2']), (3, ['3', '4'])])
        self.assertEqual(table.blank_lines, [1, 4])

    def test_quoted_cells_may_hold_delimiters_quotes_and_line_breaks(self):
        table = read_table('id,note\n1,"a, ""b""\nc"\n2,d\n')
        self.assertEqual(table.records, [(2, ['1', 'a, "b"\nc']), (3, ['2', 'd'])])

    def test_records_of_another_width_are_kept_as_they_are(self):
        table = read_table('a,b,c\n1,2\n1,2,3,4\n1,2,3\n')
        self.assertEqual(table.records, [(2, ['1', '2']), (3, ['1', '2', '3', '4']), (4, ['1', '2', '3'])])

    def test_line_endings_of_all_kinds(self):
        for text in ('a,b\r\n1,2\r\n', 'a,b\r1,2\r', 'a,b\n1,2'):
            with self.subTest(text=repr(text)):
                self.assertEqual(read_table(text).records, [(2, ['1', '2'])])

    def test_an_unclosed_quote_is_refused(self):
        code, details = problem(read_table, 'a,b\n1,"2\n3,4\n', 'comma')
        self.assertEqual(code, 'malformed_csv')
        self.assertEqual(details['record'], 2)

    def test_text_after_a_closing_quote_is_refused(self):
        self.assertEqual(problem(read_table, 'a,b\n1,"2"x\n', 'comma')[0], 'malformed_csv')

    def test_a_file_without_any_record_is_refused(self):
        for text in ('', '\n\n', '\r\n'):
            with self.subTest(text=repr(text)):
                self.assertEqual(problem(read_table, text)[0], 'no_table')


class Limits(unittest.TestCase):
    def test_too_many_columns(self):
        code, details = problem(read_table, 'a,b,c\n1,2,3\n', max_columns=2)
        self.assertEqual((code, details), ('too_many_columns', {'columns': 3, 'limit': 2}))

    def test_too_many_records(self):
        code, details = problem(read_table, 'a\n1\n2\n3\n', max_records=2)
        self.assertEqual((code, details), ('too_many_records', {'limit': 2}))

    def test_too_many_cells(self):
        self.assertEqual(problem(read_table, 'a,b\n1,2\n3,4\n', max_cells=5)[0], 'too_many_cells')

    def test_the_limits_themselves_are_allowed(self):
        table = read_table('a,b\n1,2\n3,4\n', max_columns=2, max_records=2, max_cells=6)
        self.assertEqual(len(table.records), 2)


if __name__ == '__main__':
    unittest.main()
