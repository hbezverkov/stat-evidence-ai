"""Facts about one worksheet that the reader of its values does not give, read with the standard library.

openpyxl reads either the formulas or the results a spreadsheet saved, not both in one pass, and does not
report merged or hidden cells when it reads only values. This scan of the worksheet's XML finds them,
and counts the cells, so that a cell the reader skipped is noticed. It reads no values.

It also measures, before the reader starts, the work the reader would do and what it would hold in
memory. The reader goes through every position of a row up to its last cell, even an empty formatted
one. Its XML parser keeps every element of a row until the row ends, every row until the worksheet ends,
and every element outside the rows until the end, many of them as objects. A cell or row beyond the
largest worksheet a spreadsheet allows is refused, and so are more rows than it allows or a row of more
elements than its cells could need, so that a small file cannot make the reader go through billions of
positions or hold millions of elements. The elements outside the rows are counted, for the limit on the
elements of the whole workbook.
"""
import re
from typing import NamedTuple
from xml.parsers import expat

from .input_file import FileProblem

MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
LISTED = 10
CHUNK = 64 * 1024
LAST_ROW, LAST_COLUMN = 1_048_576, 16_384  # the largest worksheet that Excel allows: A1 to XFD1048576
ROW_ELEMENTS = 16 * LAST_COLUMN  # each cell of a full row could hold a value, a formula and text runs
ROW_TAG = f'{MAIN} row'
REFERENCE = re.compile(r'([A-Z]{1,3})([0-9]{1,7})')
CELL_RANGE = re.compile(r'[A-Z]{1,3}[0-9]{1,7}(:[A-Z]{1,3}[0-9]{1,7})?')  # only ranges of this form are listed


class SheetFacts(NamedTuple):
    cells: int
    formulas: int
    formula_cells: list  # the first LISTED, such as 'B3'
    formulas_without_result: int
    formulas_without_result_cells: list
    merged_ranges: int
    merged_examples: list
    hidden_rows: int
    hidden_row_numbers: list
    hidden_columns: int
    widest_row: int  # the column of the last cell of the widest row
    positions: int  # for each row, the positions up to its last cell, empty ones included
    elements_outside_rows: int


def scan_worksheet(stream):
    """stream: the worksheet part, opened from the archive."""
    scan = Scan()
    parser = expat.ParserCreate(namespace_separator=' ')
    parser.StartDoctypeDeclHandler = scan.refuse_document_type
    parser.StartElementHandler = scan.start
    parser.EndElementHandler = scan.end
    parser.CharacterDataHandler = scan.characters
    parser.buffer_text = True
    try:
        while chunk := stream.read(CHUNK):
            parser.Parse(chunk, False)
        parser.Parse(b'', True)
    except expat.ExpatError:
        raise FileProblem('damaged_workbook', reason='worksheet_not_well_formed') from None
    return scan.facts()


class Scan:
    def __init__(self):
        self.row = self.column = 0
        self.cells = self.formulas = self.without_result = self.merged = self.hidden_rows = self.hidden_columns = 0
        self.widest = self.positions = self.row_width = 0
        self.depth = self.rows = self.row_elements = self.outside = 0
        self.row_depth = None  # the depth of the open row, which holds its elements until it ends
        self.formula_cells, self.without_result_cells, self.merged_examples, self.hidden_row_numbers = [], [], [], []
        self.cell = None  # [column, row, has formula, has result] of the open cell
        self.in_value = False

    def refuse_document_type(self, *_):
        raise FileProblem('unsafe_workbook_xml', part='worksheet')

    def start(self, tag, attributes):
        self.count(tag)
        namespace, _, name = tag.rpartition(' ')
        if namespace != MAIN:
            return
        if name == 'row':
            self.start_row(attributes)
        elif name == 'c':
            self.start_cell(attributes)
        elif name == 'f' and self.cell:
            self.cell[2] = True
        elif name == 'v' and self.cell:
            self.in_value = True
        elif name == 'mergeCell':
            self.merged += 1
            reference = attributes.get('ref', '')
            if CELL_RANGE.fullmatch(reference):
                add_example(self.merged_examples, reference)
        elif name == 'col' and is_true(attributes.get('hidden')):
            self.hidden_columns += column_span(attributes)

    def start_row(self, attributes):
        self.end_row()
        self.row = within_sheet(number_attribute(attributes.get('r'), self.row + 1), LAST_ROW)
        self.column = 0
        if is_true(attributes.get('hidden')):
            self.hidden_rows += 1
            add_example(self.hidden_row_numbers, self.row)

    def count(self, tag):
        self.depth += 1
        if self.row_depth is not None:
            self.row_elements += 1
            if self.row_elements > ROW_ELEMENTS:
                raise FileProblem('damaged_workbook', reason='too_many_elements_in_a_row')
        elif tag == ROW_TAG:
            self.row_depth = self.depth
            self.rows += 1
            if self.rows > LAST_ROW:
                raise FileProblem('damaged_workbook', reason='too_many_rows')
        else:
            self.outside += 1

    def end_row(self):
        self.positions += self.row_width
        self.widest = max(self.widest, self.row_width)
        self.row_width = 0

    def start_cell(self, attributes):
        self.cells += 1
        self.column = within_sheet(cell_column(attributes.get('r'), self.column + 1), LAST_COLUMN)
        self.row_width = max(self.row_width, self.column)
        self.cell = [self.column, self.row, False, False]

    def characters(self, text):
        if self.in_value and text:
            self.cell[3] = True

    def end(self, tag):
        if self.depth == self.row_depth:
            self.row_depth, self.row_elements = None, 0
        self.depth -= 1
        name = tag.rpartition(' ')[2]
        if name == 'v':
            self.in_value = False
        elif name == 'c' and self.cell:
            self.end_cell(*self.cell)
            self.cell = None

    def end_cell(self, column, row, has_formula, has_result):
        if not has_formula:
            return
        reference = letters(column) + str(row)
        self.formulas += 1
        add_example(self.formula_cells, reference)
        if not has_result:
            self.without_result += 1
            add_example(self.without_result_cells, reference)

    def facts(self):
        self.end_row()
        return SheetFacts(self.cells, self.formulas, self.formula_cells, self.without_result,
                          self.without_result_cells, self.merged, self.merged_examples, self.hidden_rows,
                          self.hidden_row_numbers, self.hidden_columns, self.widest, self.positions,
                          self.outside)


def add_example(examples, example):
    if len(examples) < LISTED:
        examples.append(example)


def is_true(value):
    return value in ('1', 'true')


def number_attribute(value, default):
    """A whole number, also when written as 5.0, as openpyxl accepts it."""
    if value is None:
        return default
    try:
        number = float(value)
    except ValueError:
        raise FileProblem('damaged_workbook', reason='invalid_reference') from None
    if not number.is_integer():
        raise FileProblem('damaged_workbook', reason='invalid_reference')
    return int(number)


def cell_column(reference, default):
    if reference is None:
        return default
    match = REFERENCE.fullmatch(reference)
    if not match:
        raise FileProblem('damaged_workbook', reason='invalid_reference')
    return column_number(match.group(1))


def column_number(name):
    number = 0
    for letter in name:
        number = number * 26 + ord(letter) - 64
    return number


def letters(number):
    name = ''
    while number:
        number, remainder = divmod(number - 1, 26)
        name = chr(65 + remainder) + name
    return name


def within_sheet(number, last):
    if not 1 <= number <= last:
        raise FileProblem('damaged_workbook', reason='invalid_reference')
    return number


def column_span(attributes):
    first = within_sheet(number_attribute(attributes.get('min'), 1), LAST_COLUMN)
    last = within_sheet(number_attribute(attributes.get('max'), first), LAST_COLUMN)
    return max(last - first + 1, 0)
