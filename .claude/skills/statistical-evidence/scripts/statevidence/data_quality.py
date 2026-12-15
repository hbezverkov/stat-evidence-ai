"""The data quality report: can a file be read as a table, and what must the user look at or decide first?

The report describes; it never changes, removes, fills in or converts data. Where a value or the
structure of the file can be read in more than one way, it asks for a decision instead of guessing.
Each decision the user makes is an option of profile_file and is recorded in the report.
"""
import hashlib
from collections import Counter
from pathlib import Path, PurePath
from typing import NamedTuple

from . import __version__
from .amounts import NUMBER_FORMATS
from .cell_values import DATE_ORDERS, PROBLEM_KINDS, classify, has_hidden_characters
from .column_profile import PERSONAL_KINDS, profile_column
from .customer_ids import remove_hidden_characters
from .delimited_table import DELIMITERS, MAX_CELLS, MAX_COLUMNS, MAX_RECORDS, read_table
from .duplicate_records import report_duplicates
from .input_file import DECLARABLE_ENCODINGS, FileProblem, checked, decode_text, identify_format, read_file
from .personal_data import column_name_suggests_personal_data
from .quality_findings import SEVERITIES, make_finding, make_rejection
from .untrusted_text import LISTED_FLAGS, display, display_column, reason_to_flag
from .workbook_check import inspect_archive

CONTRACT_VERSION = '1.0.0'
SCOPE = ('This report describes the file. It repeats no cell values and does not estimate or test anything. '
         'A pattern found here is a reason to look closer, not a result.')
LISTED_LOCATIONS = 10
DECISIONS_BEFORE_READING = ('encoding_unknown', 'ambiguous_delimiter')
EXPECTED_FORMATS = {'.csv': 'text', '.tsv': 'text', '.txt': 'text', '.tab': 'text', '.xlsx': 'excel_workbook',
                    '.xlsm': 'excel_workbook', '.xlsb': 'excel_workbook', '.xls': 'ole2', '.ods': 'opendocument',
                    '.zip': 'zip_archive', '.pdf': 'pdf', '.gz': 'gzip'}
VALUE_LIKE = ('number', 'percent', 'date', 'datetime')
# Findings about cells of a column, with the category of the column profile they count.
CELL_FINDINGS = (('blank_cells', 'blank'), ('whitespace_only_cells', 'whitespace_only'),
                 ('possible_missing_codes', 'possible_missing_code'), ('spreadsheet_errors', 'spreadsheet_error'),
                 ('ambiguous_number_format', 'ambiguous_number_format'),
                 ('other_number_format', 'other_number_format'), ('ambiguous_date_order', 'ambiguous_date_order'),
                 ('other_date_order', 'other_date_order'), ('two_digit_years', 'two_digit_year'),
                 ('impossible_dates', 'impossible_date'), ('non_finite_numbers', 'non_finite_number'),
                 ('hidden_characters', 'hidden_characters'), ('formula_like_cells', 'formula_like'),
                 ('surrounding_spaces', 'surrounding_spaces'), ('leading_zeros', 'leading_zeros'))
WORKBOOK_FINDINGS = (('workbook_macros', 'macros'), ('workbook_external_links', 'external_links'),
                     ('workbook_data_connections', 'data_connections'),
                     ('workbook_embedded_objects', 'embedded_objects'))


class Limits(NamedTuple):
    max_bytes: int = 25 * 1024 * 1024
    max_columns: int = MAX_COLUMNS
    max_records: int = MAX_RECORDS
    max_cells: int = MAX_CELLS
    max_archive_entries: int = 10_000
    max_archive_bytes: int = 500 * 1024 * 1024
    max_compression_ratio: int = 200


LIMITS = Limits()


def profile_file(path, encoding=None, delimiter=None, number_format=None, date_order=None, key=(), limits=LIMITS):
    """Each option records a decision of the user. Unknown options raise ValueError, a missing file OSError;
    every other problem with the file is part of the report."""
    path = Path(path)
    return profile(path.name, lambda: read_file(path, limits.max_bytes),
                   encoding, delimiter, number_format, date_order, key, limits)


def profile_bytes(data, file_name, encoding=None, delimiter=None, number_format=None, date_order=None, key=(),
                  limits=LIMITS):
    """The same report for data already in memory, such as an upload."""
    return profile(file_name, lambda: checked(data, limits.max_bytes),
                   encoding, delimiter, number_format, date_order, key, limits)


def profile(file_name, load, encoding, delimiter, number_format, date_order, key, limits):
    check_options(encoding, delimiter, number_format, date_order)
    name = PurePath(file_name).name
    report = dict(report='data_quality', contract_version=CONTRACT_VERSION, engine_version=__version__,
                  status=None, summary=None, scope=SCOPE,
                  input=dict(file_name=display(name), extension=display(PurePath(name).suffix.casefold()), bytes=None,
                             sha256=None, format=None, encoding=None, delimiter=None),
                  decisions=dict(encoding=encoding, delimiter=delimiter, number_format=number_format,
                                 date_order=date_order, key=list(key)),
                  limits=limits._asdict(), table=None, columns=[], duplicates=None, workbook=None,
                  rejection=None, findings=[])
    try:
        read_and_profile(load(), report, limits)
    except FileProblem as problem:
        if problem.code in DECISIONS_BEFORE_READING:
            report['findings'].append(make_finding(problem.code, details=problem.details))
        else:
            report['rejection'] = make_rejection(problem.code, problem.details)
            if report['input']['bytes'] is None:
                report['input']['bytes'] = problem.details.get('bytes')
    return finish(report)


def check_options(encoding, delimiter, number_format, date_order):
    for value, allowed, name in ((encoding, DECLARABLE_ENCODINGS, 'encoding'), (delimiter, DELIMITERS, 'delimiter'),
                                 (number_format, NUMBER_FORMATS, 'number format'),
                                 (date_order, DATE_ORDERS, 'date order')):
        if value is not None and value not in allowed:
            raise ValueError(f'Unknown {name} {value!r}; use {", ".join(allowed)}')


def read_and_profile(data, report, limits):
    source = report['input']
    source.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), format=identify_format(data))
    if source['format'] == 'zip':
        report['workbook'] = inspect_archive(data, limits.max_archive_entries, limits.max_archive_bytes,
                                             limits.max_compression_ratio)
        source['format'] = report['workbook']['format']
        report['findings'] += [make_finding(code) for code, feature in WORKBOOK_FINDINGS if report['workbook'][feature]]
        raise FileProblem('workbook_not_read' if source['format'] == 'excel_workbook' else 'unsupported_format',
                          format=source['format'])
    if source['format'] == 'ole2':
        raise FileProblem('legacy_or_protected_office_file')
    if source['format'] != 'text':
        raise FileProblem('unsupported_format', format=source['format'])
    decisions = report['decisions']
    text, source['encoding'] = decode_text(data, decisions['encoding'])
    table = read_table(text, decisions['delimiter'], max_columns=limits.max_columns,
                       max_records=limits.max_records, max_cells=limits.max_cells)
    source['delimiter'] = table.delimiter
    profile_table(report, table)


def profile_table(report, table):
    decisions = report['decisions']
    width = len(table.header)
    regular = [(number, cells) for number, cells in table.records if len(cells) == width]
    columns = [profile_column(position, name, [(number, cells[position - 1]) for number, cells in regular],
                              decisions['number_format'], decisions['date_order'])
               for position, name in enumerate(table.header, 1)]
    report['table'] = dict(records=len(table.records), profiled_records=len(regular), columns=width,
                           blank_lines=len(table.blank_lines))
    report['columns'] = [column.describe() for column in columns]
    report['duplicates'] = report_duplicates(table.header, table.records, decisions['key'])
    report['findings'] += [*structure_findings(table, width), *header_findings(table.header),
                           *column_findings(columns, decisions), *duplicate_findings(report['duplicates'])]


def structure_findings(table, width):
    ragged = [dict(record=number, cells=len(cells)) for number, cells in table.records if len(cells) != width]
    empty = [dict(record=number) for number, cells in table.records if not any(cell.strip() for cell in cells)]
    single = ([dict(record=number) for number, cells in table.records
               if table.delimiter['source'] == 'single_column' and contains_delimiter(cells[0])])
    yield from found('ragged_records', ragged)
    yield from found('empty_records', empty)
    if not table.records:
        yield make_finding('no_records')
    yield from found('delimiter_in_single_column', single)
    yield from found('blank_lines', [dict(line=line) for line in table.blank_lines])


def contains_delimiter(cell):
    return classify(cell).kind == 'text' and any(mark in cell for mark in DELIMITERS.values())


def header_findings(header):
    names = list(enumerate(header, 1))
    stripped = Counter(name.strip() for name in header)
    folded = {}
    for _, name in names:
        folded.setdefault(look_alike(name), set()).add(name.strip())
    yield from found('duplicate_column_names', [column_location(position, name) for position, name in names
                                                if name.strip() and stripped[name.strip()] > 1])
    yield from found('similar_column_names', [column_location(position, name) for position, name in names
                                              if len(folded[look_alike(name)]) > 1])
    yield from found('hidden_characters_in_column_names', [column_location(position, name) for position, name in names
                                                           if has_hidden_characters(name)])
    yield from found('blank_column_names', [column_location(position, name) for position, name in names
                                            if not name.strip()])
    if all(PROBLEM_KINDS.get(kind, kind) in VALUE_LIKE for kind in (classify(name).kind for name in header)):
        yield make_finding('header_looks_like_data')
    yield from found('personal_data_column_names', [column_location(position, name) for position, name in names
                                                    if column_name_suggests_personal_data(name)])


def look_alike(name):
    """Names that look the same: letter case, look-alike and invisible characters and spaces removed."""
    return remove_hidden_characters(name).casefold()


def column_location(position, name):
    return dict(column=display_column(position, name), position=position)


def column_findings(columns, decisions):
    for code, category in CELL_FINDINGS:
        yield from found(code, [dict(column=column.display_name, record=record)
                                for column in columns for record in column.first_records[category]],
                         count=sum(column.counts[category] for column in columns))
    yield from mixed_findings(columns, decisions)
    personal = [dict(column=column.display_name, record=record, kind=kind) for column in columns
                for record, kind in sorted((record, kind) for kind in PERSONAL_KINDS
                                           for record in column.first_records[kind])]
    yield from found('possible_personal_data', personal,
                     count=sum(column.counts[kind] for column in columns for kind in PERSONAL_KINDS))
    yield from flagged_text(columns)


def mixed_findings(columns, decisions):
    checks = (('mixed_number_formats', lambda column: decisions['number_format'] is None
               and column.readable_as['decimal_point'] and column.readable_as['decimal_comma']),
              ('mixed_date_orders', lambda column: decisions['date_order'] is None
               and column.readable_as['day_first'] and column.readable_as['month_first']),
              ('mixed_currencies', lambda column: len(column.currencies) > 1),
              ('mixed_value_kinds', lambda column: column.kind_summary() == 'mixed'))
    for code, applies in checks:
        yield from found(code, [dict(column=column.display_name) for column in columns if applies(column)])


def flagged_text(columns):
    """Record 1 is the header, as in the campaign audit of v0.2.0."""
    flags = [dict(record=1, column=f'column {column.position}', reason=reason)
             for column in columns if (reason := reason_to_flag(column.name))]
    cells = sorted((record, column.position, reason) for column in columns for reason in ('line_break', 'long')
                   for record in column.first_records[reason])
    count = len(flags) + sum(column.counts[reason] for column in columns for reason in ('line_break', 'long'))
    flags += [dict(record=record, column=columns[position - 1].display_name, reason=reason)
              for record, position, reason in cells]
    yield from found('flagged_text', flags[:LISTED_FLAGS], count=count)


def duplicate_findings(duplicates):
    yield from found('duplicate_records', [dict(record=record) for group in duplicates['examples']
                                           for record in group['records'][1:]],
                     count=duplicates['identical_extra_records'])
    yield from found('duplicate_records_after_trimming', [dict(record=record)
                                                          for group in duplicates['examples_after_trimming']
                                                          for record in group['records'][1:]],
                     count=duplicates['identical_after_trimming_extra_records'])
    key = duplicates['key']
    if key is not None:
        for code, field in (('missing_keys', 'missing_keys'), ('duplicate_keys', 'duplicate_key_extra_records'),
                            ('similar_keys', 'similar_key_groups')):
            yield from found(code, [], count=key[field])


def found(code, locations, count=None):
    """A finding, if there is anything to report."""
    count = len(locations) if count is None else count
    if count:
        yield make_finding(code, count, locations[:LISTED_LOCATIONS])


def finish(report):
    source = report['input']
    expected = EXPECTED_FORMATS.get(source['extension'])
    if source['format'] and expected and expected != source['format']:
        report['findings'].append(make_finding('extension_does_not_match_content',
                                               details=dict(extension=source['extension'], format=source['format'])))
    report['findings'].sort(key=lambda finding: SEVERITIES.index(finding['severity']))
    severities = Counter(finding['severity'] for finding in report['findings'])
    report['summary'] = {severity: severities[severity] for severity in SEVERITIES}
    report['status'] = ('rejected' if report['rejection'] else 'decision_required' if severities['decision']
                        else 'review' if severities['review'] else 'ok')
    return report
