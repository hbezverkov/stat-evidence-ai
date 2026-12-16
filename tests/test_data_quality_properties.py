"""Generated files: properties of the data quality report that must hold for any input.

The generators are seeded, so every run checks the same files and a failure can be repeated.
Counts are checked against values computed here from the generated table, not by the engine.
"""
import csv
import io
import json
import random
import unittest
from collections import Counter

from support import engine, profile_bytes  # noqa: F401  (engine makes the statevidence package importable)
from statevidence.cell_values import classify

STATUSES = ('no_findings', 'review_recommended', 'decisions_required', 'rejected')
DELIMITERS = {'comma': ',', 'semicolon': ';', 'tab': '\t', 'pipe': '|'}
ENCODINGS = ('utf-8', 'utf-8-sig', 'utf-16')
CELLS = ('', ' ', 'NA', '#N/A', '12', '-3.5', '1,5', '1.234', '2024-03-05', '05/03/2024', '13/03/2024', 'yes',
         'abc', 'a, b', 'x;y', 'p|q', 'line\nbreak', 'say "hi"', '=1+2', '007', '€5', 'ana@example.com', '  pad  ',
         'z​z', 'Ünïcödé', '1e999', '5%', 'QZX')


def generate(rng):
    """A header of 2 to 6 plain names and 0 to 30 records. Plain names make the delimiter identifiable."""
    width = rng.randint(2, 6)
    header = [f'col{position}' for position in range(1, width + 1)]
    records = [[rng.choice(CELLS) + (str(rng.randint(0, 99)) if rng.random() < 0.1 else '') for _ in header]
               for _ in range(rng.randint(0, 30))]
    return header, records


def write(header, records, delimiter='comma', encoding='utf-8'):
    buffer = io.StringIO(newline='')
    csv.writer(buffer, delimiter=DELIMITERS[delimiter], lineterminator='\r\n').writerows([header, *records])
    return buffer.getvalue().encode(encoding)


class GeneratedTables(unittest.TestCase):
    def setUp(self):
        self.tables = [generate(random.Random(seed)) for seed in range(40)]

    def test_every_record_and_cell_is_accounted_for(self):
        for header, records in self.tables:
            report = profile_bytes(write(header, records))
            self.assertEqual(report['table'], dict(records=len(records), profiled_records=len(records),
                                                   columns=len(header), blank_lines=0))
            for position, column in enumerate(report['columns']):
                cells = [record[position] for record in records]
                accounted = (column['blank'] + column['whitespace_only'] + sum(column['possible_missing_codes'].values())
                             + sum(column['spreadsheet_errors'].values()) + sum(column['value_kinds'].values()))
                self.assertEqual((column['cells'], accounted), (len(cells), len(cells)))
                self.assertEqual(column['blank'], cells.count(''))

    def test_cells_arrive_in_their_columns_unchanged(self):
        for header, records in self.tables:
            report = profile_bytes(write(header, records))
            for position, column in enumerate(report['columns']):
                kinds = Counter(classify(record[position]).kind for record in records)
                expected = {kind: count for kind, count in kinds.items()
                            if kind not in ('blank', 'whitespace_only', 'possible_missing_code', 'spreadsheet_error')}
                self.assertEqual(column['value_kinds'], expected)

    def test_duplicates_match_a_count_made_here(self):
        for header, records in self.tables:
            duplicates = profile_bytes(write(header, records))['duplicates']
            identical = len(records) - len({tuple(record) for record in records})
            trimmed = len(records) - len({tuple(cell.strip() for cell in record) for record in records})
            self.assertEqual((duplicates['identical_extra_records'],
                              duplicates['identical_after_trimming_extra_records']), (identical, trimmed - identical))

    def test_the_delimiter_and_encoding_do_not_change_what_is_found(self):
        for header, records in self.tables[:15]:
            reference = profile_bytes(write(header, records))
            for delimiter in DELIMITERS:
                for encoding in ENCODINGS:
                    with self.subTest(delimiter=delimiter, encoding=encoding):
                        report = profile_bytes(write(header, records, delimiter, encoding))
                        self.assertEqual(report['input']['delimiter'], {'value': delimiter, 'source': 'detected'})
                        for part in ('status', 'table', 'columns', 'duplicates', 'findings'):
                            self.assertEqual(report[part], reference[part], part)

    def test_reports_repeat_no_cell_text_and_are_the_same_each_time(self):
        for header, records in self.tables:
            data = write(header, records)
            report = profile_bytes(data)
            self.assertNotIn('QZX', json.dumps(report))
            self.assertEqual(report, profile_bytes(data))


class RandomBytes(unittest.TestCase):
    """Damaged or hostile files give a report, never a crash."""

    PREFIXES = (b'', b'PK\x03\x04', b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1', b'\xef\xbb\xbf', b'\xff\xfe', b'\xfe\xff',
                b'\xff\xfe\x00\x00', b'a,b\n', b'"', b'%PDF-')

    def test_random_bytes(self):
        rng = random.Random(2026)
        for _ in range(300):
            data = rng.choice(self.PREFIXES) + rng.randbytes(rng.randint(0, 400))
            with self.subTest(data=data[:20]):
                report = profile_bytes(data)
                self.assertIn(report['status'], STATUSES)
                json.dumps(report, allow_nan=False)

    def test_random_text(self):
        rng = random.Random(2027)
        alphabet = 'ab1 ,;|\t"\'\n\r=@#-.%€​‮\x1f'
        for _ in range(300):
            text = ''.join(rng.choice(alphabet) for _ in range(rng.randint(1, 200)))
            with self.subTest(text=text[:30]):
                report = profile_bytes(text.encode('utf-8'))
                self.assertIn(report['status'], STATUSES)
                json.dumps(report, allow_nan=False)


if __name__ == '__main__':
    unittest.main()
