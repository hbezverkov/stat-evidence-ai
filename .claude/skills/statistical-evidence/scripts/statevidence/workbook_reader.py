"""Read one worksheet of an .xlsx workbook as a table, with the optional packages openpyxl and defusedxml.

The workbook has passed the checks of workbook_check first, and each part is measured again before
openpyxl parses it (see workbook_archive). openpyxl reads it in read-only mode and returns the results
the spreadsheet saved: no formula is calculated, no macro run, no link opened and no
image decoded. Each value keeps the kind the workbook stores, so a number stays a number and an ID stored
as text keeps its leading zeros. Where the workbook shows a value differently from what it stores, as
with 02134 for 2134, the difference is reported and never applied. The cells openpyxl returns are
counted against an independent scan of the worksheet, so that a cell it skipped cannot go unnoticed.
"""
import contextlib
import datetime
import io
import math
import re
import warnings
from collections import defaultdict
from decimal import Decimal
from typing import NamedTuple

from .cell_values import SPREADSHEET_ERRORS, Cell
from .input_file import FileProblem
from .untrusted_text import display, display_column
from .workbook_archive import STRINGS, WHOLE, CheckedArchive
from .workbook_sheet import LISTED

SUPPORTED_VERSION = '3.1.'  # the openpyxl release line that was reviewed (ADR-11)
BLANK, NUMBER, NON_FINITE = Cell('blank'), Cell('number'), Cell('non_finite_number')
YES_NO, ERROR, TEXT = Cell('yes_no'), Cell('spreadsheet_error'), Cell('text')
DATE, DATE_TIME, TIME, DURATION = Cell('date'), Cell('datetime'), Cell('time'), Cell('duration')
FIRST_RELIABLE_DATE = datetime.datetime(1900, 3, 1)  # the 1900 date system counts a 29 February 1900
LONGEST_EXACT_NUMBER = 10 ** 15  # spreadsheets keep about 15 significant digits
FORMAT_LITERALS = re.compile(r'"[^"]*"|\\.|\[[^\]]*\]|_.|\*.')
DATE_WARNING = re.compile(r'Cell ([A-Z]{1,3}[0-9]{1,7}) is marked as a date but the serial value')


class Worksheet(NamedTuple):
    header: list
    records: list  # [(row number, cells as text)]
    kinds: list  # for each record, the Cell of each value whose kind the workbook stores; None for text
    facts: dict
    findings: list  # [(code, count, locations)]


def excel_reader():
    """openpyxl, if it can be used safely; otherwise a FileProblem that says what is missing."""
    try:
        import openpyxl
    except ImportError:
        raise FileProblem('excel_reader_unavailable', missing='openpyxl') from None
    if not openpyxl.__version__.startswith(SUPPORTED_VERSION):
        raise FileProblem('excel_reader_unavailable', missing=f'openpyxl {SUPPORTED_VERSION}x')
    if not openpyxl.DEFUSEDXML:  # defusedxml is missing, or turned off with OPENPYXL_DEFUSEDXML
        raise FileProblem('excel_reader_unavailable', missing='defusedxml')
    return openpyxl


def read_worksheet(data, sheet, header_row, limits):
    openpyxl = excel_reader()
    from openpyxl.cell.read_only import EMPTY_CELL
    from openpyxl.reader import drawings
    with warnings.catch_warnings(record=True) as caught, without_images(drawings):
        warnings.simplefilter('always')
        try:
            book = load_workbook(data, limits)
            try:
                chosen, sheets = choose_sheet(book, sheet)
                scan = book._archive.worksheet_facts(chosen._worksheet_path)
                check_work(scan, limits)
                table = Rows(header_row, limits, book.epoch == datetime.datetime(1899, 12, 30), EMPTY_CELL)
                table.read(chosen)
            finally:
                book.close()
        except (FileProblem, MemoryError):
            raise
        except Exception:  # openpyxl raises many kinds of errors for damaged files; their text is not reported
            raise FileProblem('damaged_workbook', reason='not_readable') from None
    if table.cells_seen != scan.cells:
        raise FileProblem('damaged_workbook', reason='cells_skipped_by_reader', cells=scan.cells,
                          cells_read=table.cells_seen)
    facts = dict(reader=dict(package='openpyxl', version=openpyxl.__version__), sheets=sheets,
                 sheet=display(chosen.title), date_system=1900 if table.date_system_1900 else 1904,
                 header_row=table.header_row, rows_before_header=table.rows_before_header,
                 trailing_empty_rows=len(table.pending_empty), cells=scan.cells, formulas=scan.formulas,
                 formulas_without_saved_results=scan.formulas_without_result, merged_ranges=scan.merged_ranges,
                 hidden_rows=scan.hidden_rows, hidden_columns=scan.hidden_columns)
    return Worksheet(table.header, table.records, table.kinds, facts,
                     sheet_findings(scan) + table.findings() + date_warnings(caught))


def load_workbook(data, limits):
    """openpyxl's load_workbook in read-only mode, with an archive that measures each part before openpyxl
    parses it. openpyxl reads the shared strings and chart sheets through the same call as the worksheets it
    reads as streams, so those two are marked."""
    from openpyxl.reader.excel import ExcelReader

    class Reader(ExcelReader):
        def read_strings(self):
            with self.archive.reading(STRINGS):
                super().read_strings()

        def read_chartsheet(self, sheet, rel):
            with self.archive.reading(WHOLE):
                super().read_chartsheet(sheet, rel)

    reader = Reader(io.BytesIO(data), read_only=True, keep_vba=False, data_only=True, keep_links=False)
    reader.archive.close()
    reader.archive = CheckedArchive(data, limits)
    reader.read()
    return reader.wb


@contextlib.contextmanager
def without_images(drawings):
    """openpyxl decodes images of chart sheets with Pillow, if Pillow is installed; nothing here needs them."""
    saved = drawings.PILImage
    drawings.PILImage = False
    try:
        yield
    finally:
        drawings.PILImage = saved


def choose_sheet(book, name):
    sheets = [dict(name=display(worksheet.title), visibility=worksheet.sheet_state) for worksheet in book.worksheets]
    if not sheets:
        raise FileProblem('no_worksheet')
    titles = [worksheet.title for worksheet in book.worksheets]
    if len(set(titles)) < len(titles):  # Excel allows no two worksheets one name; a choice would be a guess
        raise FileProblem('damaged_workbook', reason='repeated_worksheet_name')
    if name is None:
        if len(sheets) == 1:
            return book.worksheets[0], sheets
        raise FileProblem('worksheet_choice_required', sheets=sheets)
    matches = [worksheet for worksheet in book.worksheets if worksheet.title == name]
    if not matches:
        raise FileProblem('worksheet_not_found', sheets=sheets)
    return matches[0], sheets


def check_work(scan, limits):
    """The limits on columns and cells apply to every position the reader goes through, before it starts."""
    if scan.widest_row > limits.max_columns:
        raise FileProblem('too_many_columns', columns=scan.widest_row, limit=limits.max_columns)
    if scan.positions > limits.max_cells:
        raise FileProblem('too_many_cells', limit=limits.max_cells)


class Rows:
    """The rows of a worksheet: those before the header, the header, the records and empty rows at the end."""

    def __init__(self, header_row, limits, date_system_1900, empty_cell):
        self.declared_header_row, self.limits, self.empty_cell = header_row, limits, empty_cell
        self.date_system_1900 = date_system_1900
        self.header, self.header_row, self.rows_before_header = None, None, 0
        self.records, self.kinds, self.pending_empty = [], [], []
        self.cells_seen = 0
        self.notes = defaultdict(lambda: [0, []])  # finding code: [count, first locations]

    def read(self, worksheet):
        worksheet.reset_dimensions()  # the size a workbook declares can be wrong; every row is read
        for number, row in enumerate(worksheet.iter_rows(), 1):
            self.cells_seen += sum(cell is not self.empty_cell for cell in row)
            used = used_width(row)
            if self.header is None:
                self.read_header(number, row[:used])
            elif used:
                self.add_record(number, row[:used])
            else:
                self.pending_empty.append(number)
        if self.header is None:
            raise (FileProblem('header_row_empty', row=self.declared_header_row) if self.declared_header_row
                   else FileProblem('no_table'))
        self.give_every_record_the_same_width()

    def read_header(self, number, cells):
        declared = self.declared_header_row
        if number < declared if declared else not cells:
            self.rows_before_header += 1
            return
        if not cells:
            raise FileProblem('header_row_empty', row=number)
        self.header, self.header_row = [as_text(cell.value) for cell in cells], number

    def add_record(self, number, cells):
        if len(self.records) + len(self.pending_empty) >= self.limits.max_records:
            raise FileProblem('too_many_records', limit=self.limits.max_records)
        for empty in self.pending_empty:  # empty rows between records are records with blank cells
            self.records.append((empty, []))
            self.kinds.append([])
        self.pending_empty = []
        texts, kinds = [], []
        for position, cell in enumerate(cells, 1):
            text, kind = self.convert(cell, number, position)
            texts.append(text)
            kinds.append(kind)
        self.records.append((number, texts))
        self.kinds.append(kinds)

    def convert(self, cell, number, position):
        value = cell.value
        if value is None or value == '':
            return '', BLANK
        if isinstance(value, str):
            if cell.data_type == 'e':
                return (value, ERROR) if value.upper() in SPREADSHEET_ERRORS else (value, TEXT)
            return value, None
        if isinstance(value, bool):
            return ('TRUE' if value else 'FALSE'), YES_NO
        if isinstance(value, (int, float)):
            return self.number(value, cell.number_format, number, position)
        return self.date(value, number, position)

    def number(self, value, number_format, number, position):
        if isinstance(value, float) and not math.isfinite(value):
            return repr(value), NON_FINITE
        code = format_code(number_format)
        if '%' in code:
            self.note('percent_formatted_numbers', number, position)
        if zeros_added(value, code):
            self.note('zeros_added_by_format', number, position)
        if float(value).is_integer() and abs(value) >= LONGEST_EXACT_NUMBER:
            self.note('numbers_beyond_15_digits', number, position)
        return number_text(value), NUMBER

    def date(self, value, number, position):
        if isinstance(value, datetime.timedelta):
            return str(value), DURATION
        if isinstance(value, datetime.time):
            return value.isoformat(), TIME
        moment = value if isinstance(value, datetime.datetime) else datetime.datetime.combine(value, datetime.time())
        if self.date_system_1900 and moment < FIRST_RELIABLE_DATE:
            self.note('early_spreadsheet_dates', number, position)
        if moment.time() == datetime.time():
            return moment.date().isoformat(), DATE
        return moment.isoformat(), DATE_TIME

    def give_every_record_the_same_width(self):
        """A worksheet has no ragged records: a cell that is not written is blank."""
        width = max([len(self.header), *(len(texts) for _, texts in self.records)])
        self.header += [''] * (width - len(self.header))
        for (_, texts), kinds in zip(self.records, self.kinds):
            missing = width - len(texts)
            texts += [''] * missing
            kinds += [BLANK] * missing

    def note(self, code, number, position):
        count_and_records = self.notes[code]
        count_and_records[0] += 1
        if len(count_and_records[1]) < LISTED:
            count_and_records[1].append((number, position))

    def findings(self):
        def column(position):
            return display_column(position, self.header[position - 1] if position <= len(self.header) else '')
        return [(code, count, [dict(column=column(position), record=number) for number, position in first])
                for code, (count, first) in self.notes.items()]


def used_width(row):
    """The number of cells up to the last one that holds a value."""
    width = len(row)
    while width and row[width - 1].value in (None, ''):
        width -= 1
    return width


def as_text(value):
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'TRUE' if value else 'FALSE'
    if isinstance(value, (int, float)):
        return number_text(value)
    return value if isinstance(value, str) else str(value)


def number_text(value):
    """The shortest text that gives the stored number back, without an exponent: 1e-05 becomes 0.00001."""
    if isinstance(value, int):
        return str(value)
    text = repr(value)
    return format(Decimal(text), 'f') if 'e' in text else text


def format_code(number_format):
    """The section of a number format for positive numbers, without quoted text, colours or conditions."""
    return FORMAT_LITERALS.sub('', number_format or '').split(';')[0]


def zeros_added(value, code):
    """Whether the format shows leading zeros that the value does not have, as 00000 shows 2134 as 02134."""
    zeros = code.split('.')[0].count('0')
    return zeros > 1 and len(str(int(abs(value)))) < zeros


def sheet_findings(scan):
    return [('workbook_formulas', scan.formulas, [dict(cell=cell) for cell in scan.formula_cells]),
            ('formulas_without_saved_results', scan.formulas_without_result,
             [dict(cell=cell) for cell in scan.formulas_without_result_cells]),
            ('merged_cells', scan.merged_ranges, [dict(range=reference) for reference in scan.merged_examples]),
            ('hidden_rows', scan.hidden_rows, [dict(row=number) for number in scan.hidden_row_numbers]),
            ('hidden_columns', scan.hidden_columns, [])]


def date_warnings(caught):
    cells = [match.group(1) for warning in caught if (match := DATE_WARNING.match(str(warning.message)))]
    return [('dates_out_of_range', len(cells), [dict(cell=cell) for cell in cells[:LISTED]])]
