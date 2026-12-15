"""The data quality report: can a file be read as a table, and what must the user look at or decide first?

The report describes; it never changes, removes, fills in or converts data. Where a value or the
structure of the file can be read in more than one way, it asks for a decision instead of guessing.
Each decision the user makes is an option of profile_file and is recorded in the report.

A report is not a verdict on the data. Its fields say whether the file could be read and what the checks
found; none of them shows that the data is accurate, complete, suitable for a method or fit for a decision.
"""
import hashlib
from collections import Counter
from pathlib import Path, PurePath
from typing import NamedTuple

from . import __version__
from .amounts import NUMBER_FORMATS
from .cell_values import DATE_ORDERS, PROBLEM_KINDS, classify, has_hidden_characters
from .column_profile import PERSONAL_KINDS, VALUE_LIKE, profile_column
from .column_roles import assign_roles, check_roles
from .customer_ids import remove_hidden_characters
from .delimited_table import DELIMITERS, MAX_CELLS, MAX_COLUMNS, MAX_RECORDS, read_table
from .duplicate_records import report_duplicates
from .input_file import DECLARABLE_ENCODINGS, FileProblem, checked, decode_text, identify_format, read_file
from .personal_data import column_name_suggests_personal_data
from .quality_findings import SEVERITIES, make_finding, make_rejection
from .untrusted_text import LISTED_FLAGS, display, display_column, reason_to_flag
from .workbook_archive import declared_parts
from .workbook_check import inspect_archive, refuse_document_types

CONTRACT_VERSION = '1.0.0'
SCOPE = ('This report describes the file. It repeats no cell values and does not estimate or test anything. '
         'A pattern found here is a reason to look closer, not a result.')
NOT_ESTABLISHED = ('accuracy', 'completeness', 'suitability_for_a_method', 'fitness_for_a_decision')
STATUS_MEANINGS = {
    'rejected': 'The file was not profiled. The rejection says why and what to do.',
    'decisions_required': 'Something in the file can be read in more than one way. The user must decide before '
                          'the table is read or analysed.',
    'review_recommended': 'The file was profiled. The findings are facts to check with the user before an '
                          'analysis.',
    'no_findings': 'The file was profiled and the checks found nothing to report. That does not show that the data '
                   'is accurate, complete or suitable for an analysis.',
}
LISTED_LOCATIONS = 10
DECISIONS_BEFORE_READING = ('encoding_unknown', 'ambiguous_delimiter', 'worksheet_choice_required',
                            'worksheet_not_found', 'header_row_empty')
EXPECTED_FORMATS = {'.csv': 'text', '.tsv': 'text', '.txt': 'text', '.tab': 'text', '.xlsx': 'excel_workbook',
                    '.xlsm': 'excel_workbook', '.xlsb': 'excel_binary_workbook', '.xls': 'ole2',
                    '.ods': 'opendocument', '.zip': 'zip_archive', '.pdf': 'pdf', '.gz': 'gzip'}
NOT_FOR_TEXT = ('sheet', 'header_row')  # options that a kind of file cannot use
NOT_FOR_WORKBOOKS = ('encoding', 'delimiter')
# Findings about cells of a column, with the category of the column profile they count.
CELL_FINDINGS = (('blank_cells', 'blank'), ('whitespace_only_cells', 'whitespace_only'),
                 ('possible_missing_codes', 'possible_missing_code'), ('spreadsheet_errors', 'spreadsheet_error'),
                 ('ambiguous_number_format', 'ambiguous_number_format'),
                 ('other_number_format', 'other_number_format'), ('ambiguous_date_order', 'ambiguous_date_order'),
                 ('other_date_order', 'other_date_order'), ('two_digit_years', 'two_digit_year'),
                 ('impossible_dates', 'impossible_date'), ('non_finite_numbers', 'non_finite_number'),
                 ('hidden_characters', 'hidden_characters'), ('formula_like_cells', 'formula_like'),
                 ('surrounding_spaces', 'surrounding_spaces'), ('leading_zeros', 'leading_zeros'),
                 ('values_stored_as_text', 'value_stored_as_text'))
WORKBOOK_FINDINGS = (('workbook_data_connections', 'data_connections'),
                     ('workbook_embedded_objects', 'embedded_objects'))


class Limits(NamedTuple):
    max_bytes: int = 25 * 1024 * 1024
    max_columns: int = MAX_COLUMNS
    max_records: int = MAX_RECORDS
    max_cells: int = MAX_CELLS
    max_archive_entries: int = 10_000
    max_archive_bytes: int = 500 * 1024 * 1024
    max_compression_ratio: int = 200
    max_part_bytes: int = 64 * 1024 * 1024  # each part of a workbook that its reader holds in memory
    max_workbook_elements: int = 500_000  # XML elements that the reader of a workbook turns into objects


LIMITS = Limits()


def profile_file(path, encoding=None, delimiter=None, number_format=None, date_order=None, key=(), limits=LIMITS,
                 sheet=None, header_row=None, roles=None):
    """Each option records a decision of the user. Unknown options raise ValueError, a missing file OSError;
    every other problem with the file is part of the report."""
    path = Path(path)
    return profile(path.name, lambda: read_file(path, limits.max_bytes), limits,
                   decisions(encoding, delimiter, number_format, date_order, key, sheet, header_row, roles))


def profile_bytes(data, file_name, encoding=None, delimiter=None, number_format=None, date_order=None, key=(),
                  limits=LIMITS, sheet=None, header_row=None, roles=None):
    """The same report for data already in memory, such as an upload."""
    return profile(file_name, lambda: checked(data, limits.max_bytes), limits,
                   decisions(encoding, delimiter, number_format, date_order, key, sheet, header_row, roles))


def decisions(encoding, delimiter, number_format, date_order, key, sheet, header_row, roles):
    """The user's decisions, as the report records them."""
    return dict(encoding=encoding, delimiter=delimiter, number_format=number_format, date_order=date_order,
                key=list(key), sheet=sheet, header_row=header_row, roles=dict(roles or {}))


def profile(file_name, load, limits, decided, analyse=None):
    """analyse(header, records, kinds), if given, is called once the table has been read and profiled, while
    its records are in memory; the exploratory analysis uses it to read the same table."""
    check_options(decided)
    name = PurePath(file_name).name
    report = dict(report='data_quality', contract_version=CONTRACT_VERSION, engine_version=__version__,
                  processing=None, status=None, status_meaning=None, summary=None, scope=SCOPE,
                  not_established=list(NOT_ESTABLISHED),
                  input=dict(file_name=display(name), extension=display(PurePath(name).suffix.casefold()), bytes=None,
                             sha256=None, format=None, encoding=None, delimiter=None),
                  decisions=decided, limits=limits._asdict(), table=None, columns=[], duplicates=None,
                  workbook=None, rejection=None, findings=[])
    try:
        read_and_profile(load, report, limits, analyse)
    except FileProblem as problem:
        if problem.code in DECISIONS_BEFORE_READING:
            report['findings'].append(make_finding(problem.code, details=problem.details))
        else:
            report['rejection'] = make_rejection(problem.code, problem.details)
            if report['input']['bytes'] is None:
                report['input']['bytes'] = problem.details.get('bytes')
    return finish(report)


def check_options(decided):
    for name, allowed in (('encoding', DECLARABLE_ENCODINGS), ('delimiter', DELIMITERS),
                          ('number_format', NUMBER_FORMATS), ('date_order', DATE_ORDERS)):
        value = decided[name]
        if value is not None and value not in allowed:
            raise ValueError(f'Unknown {name.replace("_", " ")} {value!r}; use {", ".join(allowed)}')
    if not all(isinstance(column, str) for column in decided['key']):
        raise ValueError('A key names its columns by their names')
    sheet, header_row = decided['sheet'], decided['header_row']
    if sheet is not None and not (isinstance(sheet, str) and sheet):
        raise ValueError(f'A worksheet is chosen by its name, not {sheet!r}')
    if header_row is not None and (type(header_row) is not int or header_row < 1):
        raise ValueError(f'The header row must be a row number from 1, not {header_row!r}')
    check_roles(decided['roles'])


def read_and_profile(load, report, limits, analyse=None):
    data = load()  # held only here, so that it can be freed once the text is decoded
    source = report['input']
    source.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), format=identify_format(data))
    if source['format'] == 'zip':
        read_workbook(data, report, limits, analyse)
        return
    if source['format'] == 'ole2':
        raise FileProblem('legacy_or_protected_office_file')
    if source['format'] != 'text':
        raise FileProblem('unsupported_format', format=source['format'])
    decided = report['decisions']
    report['findings'] += unused_options(decided, NOT_FOR_TEXT)
    text, source['encoding'] = decode_text(data, decided['encoding'])
    del data  # the bytes and the text are freed as soon as they are not needed, to lower the peak memory
    table = read_table(text, decided['delimiter'], max_columns=limits.max_columns,
                       max_records=limits.max_records, max_cells=limits.max_cells)
    del text
    source['delimiter'] = table.delimiter
    report['findings'] += structure_findings(table, len(table.header))
    describe_table(report, table.header, table.records, 1)
    report['table']['blank_lines'] = len(table.blank_lines)
    if analyse:
        analyse(table.header, table.records, None)


def read_workbook(data, report, limits, analyse=None):
    """The archive is checked first; the worksheet is read only if every check passes."""
    from .workbook_reader import read_worksheet  # imported here: it needs the optional package openpyxl
    source, decided = report['input'], report['decisions']
    workbook = report['workbook'] = inspect_archive(data, limits.max_archive_entries, limits.max_archive_bytes,
                                                    limits.max_compression_ratio)
    source['format'] = workbook['format']
    report['findings'] += [make_finding(code) for code, feature in WORKBOOK_FINDINGS if workbook[feature]]
    if workbook['format'] != 'excel_workbook':
        raise FileProblem('unsupported_format', format=workbook['format'])
    refuse_macros_and_links(workbook)
    refuse_document_types(data)
    add_declared_parts(workbook, report['findings'], declared_parts(data, limits))
    report['findings'] += unused_options(decided, NOT_FOR_WORKBOOKS)
    sheet = read_worksheet(data, decided['sheet'], decided['header_row'], limits)
    workbook.update(sheet.facts)
    report['findings'] += empty_record_findings(sheet.records)
    describe_table(report, sheet.header, sheet.records, sheet.facts['header_row'], sheet.kinds)
    report['findings'] += [make_finding(code, count, locations[:LISTED_LOCATIONS])
                           for code, count, locations in sheet.findings if count]
    if analyse:
        analyse(sheet.header, sheet.records, sheet.kinds)


def add_declared_parts(workbook, findings, declared):
    """Parts found by what declares them, whatever their names (K-40): data connections and embedded objects are
    reported, macros and links refused."""
    findings += [make_finding(code) for code, feature in WORKBOOK_FINDINGS if declared[feature] and not workbook[feature]]
    for feature, found in declared.items():
        workbook[feature] = workbook[feature] or found
    refuse_macros_and_links(workbook)


def refuse_macros_and_links(workbook):
    if workbook['macros']:
        raise FileProblem('macro_enabled_workbook')
    if workbook['external_links']:
        raise FileProblem('workbook_with_external_links')


def unused_options(decided, names):
    unused = [name for name in names if decided[name] is not None]
    return [make_finding('decision_not_used', details=dict(options=', '.join(unused)))] if unused else []


def describe_table(report, header, records, header_record, kinds=None):
    """Profile the columns of the records that have one cell per column, and look for duplicate records.
    kinds: for a worksheet, the kinds of value the workbook stores, one list per record; every record of a
    worksheet has one cell per column. Duplicates are looked for before the columns are profiled, and each
    column reads the records one at a time, so that these steps do not need their memory at the same time."""
    decided, width = report['decisions'], len(header)
    duplicates = report_duplicates(header, records, decided['key'])
    columns = [profile_column(position, name,
                              ((number, cells[position - 1]) for number, cells in records if len(cells) == width),
                              decided['number_format'], decided['date_order'],
                              kinds and (record_kinds[position - 1] for record_kinds in kinds))
               for position, name in enumerate(header, 1)]
    assigned, misfits = assign_roles(decided['roles'], header, columns)
    report['table'] = dict(records=len(records), profiled_records=sum(len(cells) == width for _, cells in records),
                           columns=width, blank_lines=0)
    report['columns'] = [dict(column.describe(), role=assigned.get(column.position - 1)) for column in columns]
    report['duplicates'] = duplicates
    report['findings'] += [*header_findings(header), *column_findings(columns, decided, header_record),
                           *duplicate_findings(duplicates)]
    report['findings'] += found('role_values_do_not_fit', [dict(column=name, count=count) for name, count in misfits],
                                count=sum(count for _, count in misfits))


def structure_findings(table, width):
    ragged = [dict(record=number, cells=len(cells)) for number, cells in table.records if len(cells) != width]
    single = ([dict(record=number) for number, cells in table.records
               if table.delimiter['source'] == 'single_column' and contains_delimiter(cells[0])])
    yield from found('ragged_records', ragged)
    yield from empty_record_findings(table.records)
    yield from found('delimiter_in_single_column', single)
    yield from found('blank_lines', [dict(line=line) for line in table.blank_lines])


def empty_record_findings(records):
    yield from found('empty_records', [dict(record=number) for number, cells in records
                                       if not any(cell.strip() for cell in cells)])
    if not records:
        yield make_finding('no_records')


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


def column_findings(columns, decided, header_record):
    for code, category in CELL_FINDINGS:
        yield from found(code, [dict(column=column.display_name, record=record)
                                for column in columns for record in column.first_records[category]],
                         count=sum(column.counts[category] for column in columns))
    yield from mixed_findings(columns, decided)
    personal = [dict(column=column.display_name, record=record, kind=kind) for column in columns
                for record, kind in sorted((record, kind) for kind in PERSONAL_KINDS
                                           for record in column.first_records[kind])]
    yield from found('possible_personal_data', personal,
                     count=sum(column.counts[kind] for column in columns for kind in PERSONAL_KINDS))
    yield from flagged_text(columns, header_record)


def mixed_findings(columns, decided):
    checks = (('mixed_number_formats', lambda column: decided['number_format'] is None
               and column.readable_as['decimal_point'] and column.readable_as['decimal_comma']),
              ('mixed_date_orders', lambda column: decided['date_order'] is None
               and column.readable_as['day_first'] and column.readable_as['month_first']),
              ('mixed_currencies', lambda column: len(column.currencies) > 1),
              ('mixed_value_kinds', lambda column: column.kind_summary() == 'mixed'))
    for code, applies in checks:
        yield from found(code, [dict(column=column.display_name) for column in columns if applies(column)])


def flagged_text(columns, header_record):
    """Column names are located in the header: record 1 of a CSV file, the header row of a worksheet."""
    flags = [dict(record=header_record, column=f'column {column.position}', reason=reason)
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
    report['processing'] = ('rejected' if report['rejection'] else 'waiting_for_decision' if report['table'] is None
                            else 'profiled')
    report['status'] = ('rejected' if report['rejection'] else 'decisions_required' if severities['decision']
                        else 'review_recommended' if severities['review'] else 'no_findings')
    report['status_meaning'] = STATUS_MEANINGS[report['status']]
    return report
