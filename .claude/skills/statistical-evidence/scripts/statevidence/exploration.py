"""Exploratory analysis of a table: what the declared columns hold, and what is missing, odd or undecided.

The table is read as the data quality report reads it (data_quality.profile), and the report is part of
the result. A column is summarised by the role the user declares for it: a measurement by the statistics
of its numbers, a category or outcome by the frequencies of its labels, an identifier by counts only.
The engine never guesses a role, so a column without one is described by the data quality report alone.

Nothing is removed, corrected, imputed or converted. An empty cell is left out of a statistic and
counted. Any other cell that is not a value of the column's role is left out only if the user declares
its text as a missing code; otherwise the column's statistics are withheld until the user decides. Every
statistic states its n, the cells left out and why.
"""
from collections import Counter, defaultdict
from pathlib import Path

from . import __version__
from . import categorical, descriptive
from .amounts import DECIMAL_MARKS
from .cell_values import classify
from .customer_ids import group_similar_ids
from .data_quality import LIMITS, decisions, profile
from .disclosure import OPTIONS as DISCLOSURE_OPTIONS, Disclosure
from .duplicate_records import key_position
from .exact_numbers import MAX_LENGTH, in_supported_range, read_decimal
from .input_file import checked, read_file
from .outcomes import SMALL_GROUP_KNOWN_OUTCOMES
from .untrusted_text import display, reason_to_flag

CONTRACT_VERSION = '1.1.0'
PROFILE_OPTIONS = ('encoding', 'delimiter', 'number_format', 'date_order', 'key', 'sheet', 'header_row', 'roles')
GROUPING_ROLES = ('category', 'outcome', 'identifier')
LABEL_ROLES = ('category', 'outcome')
MAX_GROUPS = 50
SMALL_GROUP = SMALL_GROUP_KNOWN_OUTCOMES
LISTED_RECORDS = 10
LISTED_PATTERNS = 10
# Findings of the data quality report that concern single columns; the analysis accounts for them itself.
COLUMN_DECISIONS = ('ambiguous_number_format', 'other_number_format', 'mixed_number_formats',
                    'ambiguous_date_order', 'other_date_order', 'mixed_date_orders', 'two_digit_years',
                    'role_values_do_not_fit')
PROBLEMS = {'possible_missing_code': 'undeclared_missing_code', 'spreadsheet_error': 'spreadsheet_error',
            'non_finite_number': 'non_finite_number', 'ambiguous_number_format': 'ambiguous_number_format',
            'other_number_format': 'other_number_format'}
SCOPE = ('This report describes the table as it is. It estimates and tests nothing, and says nothing about '
         'the population the data came from. Potential outliers are flagged, never removed.')
NOT_ESTABLISHED = ('accuracy', 'completeness', 'representativeness', 'independence_of_records',
                   'suitability_for_a_method', 'fitness_for_a_decision')
STATUS_MEANINGS = {
    'rejected': 'The file was not read. The data quality report says why.',
    'decisions_required': 'Some statistics are withheld until the user decides; required_decisions lists '
                          'what and how.',
    'summaries_available': 'Every summary that the declared roles call for was calculated. Check the data '
                           'quality findings and the notes before relying on them.',
}
RESOLUTIONS = {
    'table_needs_decision': 'Resolve the decisions of the data quality report first.',
    'not_a_number': 'Correct these cells in a copy of the file. If they mark missing values, declare their text '
                    'as a missing code of the column instead.',
    'undeclared_missing_code': 'If these cells mark missing values, declare their text as a missing code; '
                               'otherwise correct them in a copy of the file.',
    'spreadsheet_error': 'Correct the formulas in a copy of the workbook, or declare the error text as a missing '
                         'code if the cells mark missing values.',
    'non_finite_number': 'Correct these cells in a copy of the file: they are infinite or too large to compute '
                         'with.',
    'ambiguous_number_format': 'Ask the user how the file writes numbers and declare it as the number format.',
    'other_number_format': 'Check the declared number format with the user, or correct these cells in a copy.',
    'outside_supported_range': 'Check these numbers: their power of ten lies outside -400 to 400.',
    'too_many_characters': f'Check these cells: numbers of more than {MAX_LENGTH} characters are not read.',
    'mixed_numbers_and_percentages': 'Some cells are percentages and others plain numbers. Make them one kind '
                                     'in a copy of the file.',
    'mixed_currencies': 'The numbers have different currency symbols. Split the column by currency, or convert '
                        'it in a copy with documented rates.',
    'mixed_number_formats': 'Some numbers can only be read with a decimal point and others only with a decimal '
                            'comma. Declare the number format mixed if the user confirms both are intended.',
    'too_many_groups': 'Group by a column with fewer distinct values, or raise the limit on groups.',
}
LIMITATIONS = (
    'Records are taken as given: duplicates are counted in every statistic unless the user removes them in a '
    'copy of the file.',
    'Each number is read as the decimal it shows; each result is rounded once to the nearest double-precision '
    'number. Accuracy beyond the tested conditions is not claimed.',
    'Columns with the time role are profiled but not summarised; summaries of dates are not implemented.',
    'Labels are shown on one line and shortened to 60 characters, so two long labels can look the same.',
    'Similar labels and identifiers are reported, never merged; only the user can say whether they are the same.',
    'Cells that look like missing codes, such as NA, count as missing only when the user declares them.')
ASSUMPTIONS_NOT_CHECKED = (
    'The records are independent of each other.',
    'The records represent the population that a decision concerns.',
    'Each column measures what its name says, in one unit and on one scale.')


def explore_file(path, limits=LIMITS, **options):
    """Options: those of data_quality.profile_file, and missing_codes ({column: [code, ...]}),
    missing_codes_all_columns ([code, ...]), group_by (a column), percentiles, percentile_method,
    rare_count, max_categories and max_groups. Unknown options raise TypeError, bad values ValueError."""
    path = Path(path)
    return explore(path.name, lambda: read_file(path, limits.max_bytes), limits, options)


def explore_bytes(data, file_name, limits=LIMITS, **options):
    return explore(file_name, lambda: checked(data, limits.max_bytes), limits, options)


def explore(file_name, load, limits, options):
    shown = Disclosure(**{name: options[name] for name in DISCLOSURE_OPTIONS if name in options})
    choices = Choices(**{name: value for name, value in options.items()
                         if name not in PROFILE_OPTIONS and name not in DISCLOSURE_OPTIONS})
    decided = decisions(**{name: options.get(name) for name in PROFILE_OPTIONS if name != 'key'},
                        key=options.get('key', ()))
    analysis = {}

    def analyse(header, records, kinds):
        table = Analysis(header, records, kinds, decided, choices)
        analysis.update(table.run(shown.resolve(header, table.roles)))

    quality = profile(file_name, load, limits, decided, analyse)
    return assemble(quality, analysis, choices, shown)


class Choices:
    """The user's choices for the analysis, checked before the file is read."""

    def __init__(self, missing_codes=None, missing_codes_all_columns=(), group_by=None,
                 percentiles=descriptive.DEFAULT_PERCENTILES, percentile_method='hyndman_fan_6',
                 rare_count=categorical.RARE_COUNT, max_categories=categorical.MAX_CATEGORIES, max_groups=MAX_GROUPS):
        self.missing_codes = {column: check_codes(codes, f'Missing codes of column {column!r}')
                              for column, codes in check_mapping(missing_codes).items()}
        self.all_columns = check_codes(missing_codes_all_columns, 'Missing codes of all columns')
        if group_by is not None and not (isinstance(group_by, str) and group_by.strip()):
            raise ValueError('Group by names one column of the header')
        self.group_by = group_by
        self.percentiles = tuple(percentiles)
        self.percentile_method = percentile_method
        descriptive.check_percentile_request(self.percentiles, percentile_method)
        categorical.check_whole_number('The rare count', rare_count)
        categorical.check_whole_number('The number of listed categories', max_categories)
        categorical.check_whole_number('The number of groups', max_groups)
        self.rare_count, self.max_categories, self.max_groups = rare_count, max_categories, max_groups

    def describe(self):
        return dict(missing_codes={column: list(codes) for column, codes in self.missing_codes.items()},
                    missing_codes_all_columns=list(self.all_columns), group_by=self.group_by,
                    percentiles=list(self.percentiles), percentile_method=self.percentile_method,
                    rare_count=self.rare_count, max_categories=self.max_categories, max_groups=self.max_groups)


def check_mapping(missing_codes):
    if missing_codes is None:
        return {}
    if not isinstance(missing_codes, dict) or not all(isinstance(column, str) for column in missing_codes):
        raise ValueError('Missing codes are given per column, as {column: [code, ...]}')
    return missing_codes


def check_codes(codes, what):
    if not isinstance(codes, (list, tuple)) or not all(isinstance(code, str) and code.strip() for code in codes):
        raise ValueError(f'{what} must be a list of texts that are not empty')
    return tuple(dict.fromkeys(code.strip() for code in codes))


class Analysis:
    def __init__(self, header, records, kinds, decided, choices):
        self.header, self.decided, self.choices = header, decided, choices
        width = len(header)
        self.rows = [(number, cells, record_kinds) for (number, cells), record_kinds
                     in zip(records, kinds if kinds is not None else [None] * len(records)) if len(cells) == width]
        self.roles = {key_position(header, column, 'role'): role for column, role in decided['roles'].items()}
        self.codes = {key_position(header, column, 'missing code'): codes
                      for column, codes in choices.missing_codes.items()}
        self.number_columns = {}
        self.group_position = None if choices.group_by is None else key_position(header, choices.group_by, 'group by')
        if self.group_position is not None and self.roles.get(self.group_position) not in GROUPING_ROLES:
            raise ValueError('Group by a column whose declared role is category, outcome or identifier')

    def codes_of(self, position):
        return (*self.codes.get(position, ()), *self.choices.all_columns)

    def cell(self, row, position):
        """(text as written, its Cell): the kind the workbook stores, or the kind read from the text."""
        _, cells, record_kinds = row
        raw = cells[position]
        stored = record_kinds[position] if record_kinds else None
        return raw, stored or classify(raw, self.decided['number_format'], self.decided['date_order']), bool(stored)

    def missing(self, raw, position):
        """'empty', 'declared_missing_code' or None."""
        text = raw.strip()
        if not text:
            return 'empty'
        return 'declared_missing_code' if text in self.codes_of(position) else None

    def run(self, shown):
        """The summaries, as the reporting mode shown may show them."""
        self.shown = shown
        columns = [self.describe_column(position, name) for position, name in enumerate(self.header)]
        present = {row[1][position].strip() for row in self.rows for position in range(len(self.header))}
        return dict(columns=columns, missing_data=self.missing_data(), constant_columns=self.constant_columns(),
                    grouped=self.grouped(columns) if self.group_position is not None else None,
                    codes_of_all_columns_not_found=[code for code in self.choices.all_columns if code not in present])

    def describe_column(self, position, name):
        role = self.roles.get(position)
        column = dict(position=position + 1, name=display(name), role=role, cells=len(self.rows),
                      not_summarized_reason=None)
        if role == 'measurement':
            numbers = NumberColumn(self, position)
            column.update(numbers.describe())
            self.number_columns[position] = numbers
            self.disclose(column, lambda summary: self.shown.numbers(summary, column['name']))
        elif role in LABEL_ROLES:
            column.update(self.describe_labels(position))
            self.disclose(column, lambda summary: self.shown.labels(summary, column['name'],
                                                                    self.shown.labels_shown(position)))
        elif role == 'identifier':
            column.update(self.describe_identifiers(position))
        else:
            column.update(missing=self.count_missing(position), summary=None, withheld_reasons=[], notes={},
                          not_summarized_reason='time_summaries_not_implemented' if role == 'time' else
                          'no_role_declared')
        column['declared_codes_not_found'] = self.unused_codes(position) if position in self.codes else []
        return column

    @staticmethod
    def disclose(column, shown):
        if column['summary'] is not None:
            column['summary'] = shown(column['summary'])
            if column['summary'] is None:
                column['not_summarized_reason'] = 'below_disclosure_threshold'

    def count_missing(self, position):
        counts = Counter(self.missing(row[1][position], position) for row in self.rows)
        return dict(empty=counts['empty'], declared_missing_code=counts['declared_missing_code'])

    def unused_codes(self, position):
        present = {row[1][position].strip() for row in self.rows}
        return [code for code in self.codes[position] if code not in present]

    def describe_labels(self, position):
        labels, notes = [], Located()
        for row in self.rows:
            raw, cell, _ = self.cell(row, position)
            if self.missing(raw, position):
                continue
            labels.append(raw)
            if cell.kind in ('possible_missing_code', 'spreadsheet_error'):
                notes.add(f'{cell.kind}_labels', row[0])
        summary = categorical.summarize_labels(labels, self.choices.rare_count, self.choices.max_categories)
        return dict(missing=self.count_missing(position), summary=summary, withheld_reasons=[],
                    notes=notes.describe())

    def describe_identifiers(self, position):
        records = defaultdict(list)
        for row in self.rows:
            raw = row[1][position]
            if not self.missing(raw, position):
                records[raw.strip()].append(row[0])
        repeated = [numbers for numbers in records.values() if len(numbers) > 1]
        similar = group_similar_ids(list(records), ())
        summary = dict(n=sum(map(len, records.values())), distinct=len(records),
                       repeated=dict(identifiers=len(repeated), extra_records=sum(len(group) - 1 for group in repeated),
                                     records=sorted(number for group in repeated for number in group[1:])[:LISTED_RECORDS]),
                       similar=dict(groups=len(similar),
                                    records=[sorted(number for identifier in group for number in records[identifier])
                                             [:LISTED_RECORDS] for group in similar[:LISTED_RECORDS]]),
                       policy='Compared as text after removing surrounding spaces; never converted to numbers, '
                              'never merged. Values are not repeated in the report.')
        return dict(missing=self.count_missing(position), summary=summary, withheld_reasons=[], notes={})

    def missing_data(self):
        patterns = Counter(tuple(position for position in range(len(self.header))
                                 if self.missing(row[1][position], position)) for row in self.rows)
        complete = patterns.pop((), 0)
        listed = sorted(patterns.items(), key=lambda item: (-item[1], item[0]))[:LISTED_PATTERNS]
        return dict(complete_records=complete, records_with_missing=sum(patterns.values()),
                    distinct_patterns=len(patterns),
                    patterns=[dict(columns=[display(self.header[position]) for position in pattern], records=count)
                              for pattern, count in listed],
                    rule='A cell is missing if it is empty or its text is a declared missing code.')

    def constant_columns(self):
        constant = []
        for position, name in enumerate(self.header):
            values = {row[1][position].strip() for row in self.rows if not self.missing(row[1][position], position)}
            if len(values) == 1:
                constant.append(display(name))
        return constant

    def grouped(self, columns):
        position = self.group_position
        as_written = self.roles[position] != 'identifier'  # identifiers are compared without surrounding spaces
        labels = {row[0]: row[1][position] if as_written else row[1][position].strip() for row in self.rows
                  if not self.missing(row[1][position], position)}
        sizes = Counter(labels.values())
        result = dict(group_by=display(self.header[position]), groups=len(sizes),
                      records_without_group=len(self.rows) - len(labels), small_group_rule=f'fewer than {SMALL_GROUP} '
                      'values in the group (a convention of this project)', withheld_reasons=[], columns=[])
        if len(sizes) > self.choices.max_groups:
            result['withheld_reasons'] = ['too_many_groups']
            return result
        order = sorted(sizes, key=lambda label: (-sizes[label], label))
        groups = self.disclosed_groups(order, sizes)
        for column in columns:
            if column['position'] - 1 == position or column['role'] not in ('measurement', *LABEL_ROLES):
                continue
            if column['summary'] is None:
                result['columns'].append(dict(column=column['name'], role=column['role'], groups=[],
                                              withheld_reasons=list(column['withheld_reasons'])))
            elif column['role'] == 'measurement':
                result['columns'].append(self.grouped_numbers(column, labels, groups))
            elif column['role'] in LABEL_ROLES:
                result['columns'].append(self.grouped_labels(column, labels, groups))
        return result

    def disclosed_groups(self, order, sizes):
        """[(label, its entry as shown, whether the group is withheld)] in order of size. Group labels are shown
        only for an authorized column, never for an identifier."""
        position, shown = self.group_position, self.shown
        name = display(self.header[position])
        labels_shown = self.roles[position] != 'identifier' and shown.labels_shown(position)
        if order and not labels_shown:
            shown.withhold('group_labels', 'individual_value' if self.roles[position] == 'identifier' else
                           'label_not_authorized', name)
        hidden = shown.suppressed([sizes[label] for label in order])
        for index, reason in sorted(hidden.items()):
            shown.withhold('groups', reason, name)
        return [(label, group_label(label) if labels_shown else dict(group=None), index in hidden)
                for index, label in enumerate(order)]

    def grouped_numbers(self, column, labels, groups):
        numbers = self.number_columns[column['position'] - 1]
        readings, records, left_out = defaultdict(list), defaultdict(list), defaultdict(Counter)
        for record, reading in zip(numbers.records, numbers.readings):
            if record in labels:
                readings[labels[record]].append(reading)
                records[labels[record]].append(record)
        for record, reason in numbers.left_out:
            if record in labels:
                left_out[labels[record]][reason] += 1
        described = []
        for label, item, hidden in groups:
            summary = descriptive.summarize_numbers(readings[label], records[label], self.choices.percentiles,
                                                    self.choices.percentile_method)
            missing = dict(empty=left_out[label]['empty'],
                           declared_missing_code=left_out[label]['declared_missing_code'])
            described.append(dict(item, small_group=summary['n'] < SMALL_GROUP, missing=None if hidden else missing,
                                  summary=None if hidden else
                                  self.shown.numbers(summary, column['name'], 'group_summaries')))
        return dict(column=column['name'], role='measurement', groups=described, withheld_reasons=[])

    def grouped_labels(self, column, labels, groups):
        position = column['position'] - 1
        by_group = defaultdict(list)
        for row in self.rows:
            raw = row[1][position]
            if row[0] in labels and not self.missing(raw, position):
                by_group[labels[row[0]]].append(raw)
        described = []
        for label, item, hidden in groups:
            summary = categorical.summarize_labels(by_group[label], self.choices.rare_count,
                                                   self.choices.max_categories)
            described.append(dict(item, small_group=summary['n'] < SMALL_GROUP, summary=None if hidden else
                                  self.shown.labels(summary, column['name'], self.shown.labels_shown(position),
                                                    'group_summaries')))
        return dict(column=column['name'], role=column['role'], groups=described, withheld_reasons=[])


def group_label(label):
    item = dict(group=display(label))
    if reason := reason_to_flag(label):
        item['flag'] = reason
    return item


class Located:
    """Counts by reason, with the first records of each."""

    def __init__(self):
        self.counts, self.records = Counter(), defaultdict(list)

    def add(self, reason, record):
        self.counts[reason] += 1
        if len(self.records[reason]) < LISTED_RECORDS:
            self.records[reason].append(record)

    def describe(self):
        return {reason: dict(count=count, records=self.records[reason]) for reason, count in self.counts.items()}


class NumberColumn:
    """The numbers of a measurement column, and every cell that is not one."""

    def __init__(self, analysis, position):
        self.readings, self.records, self.left_out = [], [], []
        self.problems, self.kinds, self.currencies = Located(), Counter(), Counter()
        self.readable_as, self.without_currency = Counter(), Located()
        declared = analysis.decided['number_format']
        for row in analysis.rows:
            raw, cell, stored = analysis.cell(row, position)
            if missing := analysis.missing(raw, position):
                self.left_out.append((row[0], missing))
            elif cell.kind in ('number', 'percent'):
                self.add_number(row[0], raw.strip(), cell, 'decimal_point' if stored else
                                declared if declared in DECIMAL_MARKS else cell.readable_as or 'decimal_point')
            else:
                self.problems.add(PROBLEMS.get(cell.kind, 'not_a_number'), row[0])
        self.missing = dict(empty=sum(reason == 'empty' for _, reason in self.left_out),
                            declared_missing_code=sum(reason == 'declared_missing_code' for _, reason in self.left_out))
        self.mixed = [reason for reason, applies in (
            ('mixed_numbers_and_percentages', len(self.kinds) > 1), ('mixed_currencies', len(self.currencies) > 1),
            ('mixed_number_formats', declared is None and all(self.readable_as[name] for name in DECIMAL_MARKS)))
            if applies]
        self.analysis, self.position = analysis, position

    def add_number(self, record, text, cell, number_format):
        body = text[:-1].rstrip() if cell.kind == 'percent' else text
        if len(body) > MAX_LENGTH:
            self.problems.add('too_many_characters', record)
            return
        reading = read_decimal(body, number_format)
        if reading is None or not in_supported_range(reading):
            self.problems.add('outside_supported_range' if reading else 'not_a_number', record)
            return
        self.readings.append(reading)
        self.records.append(record)
        self.kinds[cell.kind] += 1
        if cell.currency:
            self.currencies[cell.currency] += 1
        else:
            self.without_currency.add('values_without_currency_symbol', record)
        if cell.readable_as:
            self.readable_as[cell.readable_as] += 1

    def describe(self):
        withheld = [*self.problems.counts, *self.mixed]
        choices = self.analysis.choices
        summary = None if withheld else descriptive.summarize_numbers(self.readings, self.records, choices.percentiles,
                                                                      choices.percentile_method)
        unit = dict(percent=set(self.kinds) == {'percent'},
                    currency=next(iter(self.currencies)) if len(self.currencies) == 1 else None)
        notes = self.without_currency.describe() if self.currencies else {}
        return dict(missing=self.missing, not_numbers=self.problems.describe(), unit=unit, summary=summary,
                    withheld_reasons=withheld, notes=notes)


def assemble(quality, analysis, choices, shown):
    report = dict(report='exploration', contract_version=CONTRACT_VERSION, engine_version=__version__,
                  status=None, status_meaning=None, scope=SCOPE, not_established=list(NOT_ESTABLISHED),
                  decisions=dict(quality['decisions'], **choices.describe()), table=None, columns=[],
                  missing_data=None, constant_columns=[], duplicates=None, grouped=None,
                  codes_of_all_columns_not_found=[], required_decisions=[],
                  conventions=dict(numbers=descriptive.CONVENTIONS, labels=categorical.CONVENTIONS),
                  limitations=list(LIMITATIONS), assumptions_not_checked=list(ASSUMPTIONS_NOT_CHECKED),
                  data_quality=quality, disclosure=None)
    if quality['status'] == 'rejected':
        return finish(report, 'rejected', shown)
    if not analysis:
        report['required_decisions'] = [dict(column=None, reason='table_needs_decision', count=None, records=[],
                                             resolution=RESOLUTIONS['table_needs_decision'])]
        return finish(report, 'decisions_required', shown)
    report.update(analysis, table=dict(quality['table'], columns_with_role=sum(column['role'] is not None
                                                                              for column in analysis['columns'])),
                  duplicates={name: quality['duplicates'][name] for name in ('identical_extra_records',
                                                                             'identical_after_trimming_extra_records')})
    if any(finding['severity'] == 'decision' and finding['code'] not in COLUMN_DECISIONS
           for finding in quality['findings']):
        withhold_all(report)
    report['required_decisions'] = required_decisions(report)
    return finish(report, 'decisions_required' if report['required_decisions'] else 'summaries_available', shown)


def withhold_all(report):
    for column in report['columns']:
        if column['role'] in (*LABEL_ROLES, 'measurement', 'identifier'):
            column.update(summary=None, withheld_reasons=['table_needs_decision'])
    if report['grouped']:
        report['grouped'].update(columns=[], withheld_reasons=['table_needs_decision'])


def required_decisions(report):
    needed = []
    for column in report['columns']:
        located = column.get('not_numbers', {})
        for reason in column['withheld_reasons']:
            found = located.get(reason, {})
            needed.append(dict(column=column['name'], reason=reason, count=found.get('count'),
                               records=found.get('records', []), resolution=RESOLUTIONS[reason]))
    grouped = report['grouped']
    if grouped and 'too_many_groups' in grouped['withheld_reasons']:
        needed.append(dict(column=grouped['group_by'], reason='too_many_groups', count=grouped['groups'], records=[],
                           resolution=RESOLUTIONS['too_many_groups']))
    if any(item['reason'] == 'table_needs_decision' for item in needed):
        needed = [dict(column=None, reason='table_needs_decision', count=None, records=[],
                       resolution=RESOLUTIONS['table_needs_decision'])]
    return needed


def finish(report, status, shown):
    report['disclosure'] = shown.describe()
    report['status'] = status
    report['status_meaning'] = STATUS_MEANINGS[status]
    return report

