"""Split decoded text into records, with a delimiter that the file shows or the user declares.

Record 1 is the header. Blank lines are not records; they are reported by line number.
Records of another width are kept as they are, never padded or cut.
"""
import csv
import io
from typing import NamedTuple

from .input_file import FileProblem

DELIMITERS = {'comma': ',', 'semicolon': ';', 'tab': '\t', 'pipe': '|'}
SAMPLE_RECORDS = 1000  # records read per delimiter to find the right one
MAX_COLUMNS = 1_000
MAX_RECORDS = 500_000
MAX_CELLS = 2_000_000


class Table(NamedTuple):
    header: list
    records: list  # [(record number, cells)]
    blank_lines: list
    delimiter: dict


def read_table(text, delimiter=None, *, max_columns=MAX_COLUMNS, max_records=MAX_RECORDS, max_cells=MAX_CELLS):
    if delimiter is not None and delimiter not in DELIMITERS:
        raise ValueError(f'Unknown delimiter {delimiter!r}; use {", ".join(DELIMITERS)}')
    if not text.strip('\r\n'):
        raise FileProblem('no_table')
    if delimiter is not None:
        mark, found = DELIMITERS[delimiter], dict(value=delimiter, source='declared')
    else:
        mark, found = choose_delimiter(text)
    header, records, blank_lines = split(text, mark, max_columns, max_records, max_cells)
    return Table(header, records, blank_lines, found)


def choose_delimiter(text):
    """The delimiter that splits the header; if several do, the only one that gives every record the same width."""
    shapes = {name: sample_shape(text, mark) for name, mark in DELIMITERS.items()}
    splitting = {name: shape for name, shape in shapes.items() if shape[0] > 1}
    if not splitting:
        return unused_character(text), dict(value=None, source='single_column')
    regular = [name for name, (_, same_width) in splitting.items() if same_width]
    chosen = list(splitting) if len(splitting) == 1 else regular
    if len(chosen) != 1:
        raise FileProblem('ambiguous_delimiter', candidates={name: width for name, (width, _) in splitting.items()})
    return DELIMITERS[chosen[0]], dict(value=chosen[0], source='detected')


def sample_shape(text, mark):
    """(width of the header, whether the sampled records all have it). A header that cannot be read has width 0."""
    widths = []
    try:
        for cells in reader(text, mark):
            if cells:
                widths.append(len(cells))
            if len(widths) > SAMPLE_RECORDS:
                break
    except csv.Error:
        return (widths[0], False) if widths else (0, False)
    return widths[0], len(set(widths)) == 1


def unused_character(text):
    """A one-column file is split at a character that does not occur in it, so that no cell is split."""
    return next(character for character in map(chr, range(0xE000, 0xF900)) if character not in text)


def reader(text, mark):
    return csv.reader(io.StringIO(text, newline=''), delimiter=mark, strict=True)


def split(text, mark, max_columns, max_records, max_cells):
    rows, blank_lines, cells_read = [], [], 0
    lines = reader(text, mark)
    try:
        for cells in lines:
            if not cells:
                blank_lines.append(lines.line_num)
                continue
            check_limits(rows, cells, cells_read, max_columns, max_records, max_cells)
            cells_read += len(cells)
            rows.append(cells)
    except csv.Error as error:
        raise FileProblem('malformed_csv', record=len(rows) + 1, line=lines.line_num, reason=str(error)) from None
    return rows[0], list(enumerate(rows[1:], 2)), blank_lines


def check_limits(rows, cells, cells_read, max_columns, max_records, max_cells):
    if len(cells) > max_columns:
        raise FileProblem('too_many_columns', columns=len(cells), limit=max_columns)
    if len(rows) > max_records:  # rows holds the header and the records read so far
        raise FileProblem('too_many_records', limit=max_records)
    if cells_read + len(cells) > max_cells:
        raise FileProblem('too_many_cells', limit=max_cells)

