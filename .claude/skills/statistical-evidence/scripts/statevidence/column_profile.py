"""Describe one column: missing values, kinds of values, and the cells the user should look at.

Cells are located by record number. Their text is never repeated, because it is untrusted.
"""
from collections import Counter, defaultdict
from itertools import repeat

from .amounts import DECIMAL_MARKS
from .cell_values import (
    DATE_ORDERS, PROBLEM_KINDS, classify, has_hidden_characters, has_leading_zeros, is_formula_like)
from .personal_data import column_name_suggests_personal_data, personal_data_kinds
from .untrusted_text import display_column, reason_to_flag

LISTED_RECORDS = 10
NOT_VALUES = ('blank', 'whitespace_only', 'possible_missing_code', 'spreadsheet_error')
ORDINARY_KINDS = ('number', 'percent', 'date', 'datetime', 'time', 'duration', 'yes_no', 'text')
VALUE_LIKE = ('number', 'percent', 'date', 'datetime')
PERSONAL_KINDS = ('email', 'phone', 'us_ssn_like', 'payment_card_like')


class ColumnProfile:
    """Counts by category, and the first records of each category that is not an ordinary value."""

    def __init__(self, position, name):
        self.position, self.name = position, name
        self.display_name = display_column(position, name)
        self.cells = 0
        self.counts = Counter()
        self.first_records = defaultdict(list)
        self.codes, self.errors, self.currencies, self.readable_as = Counter(), Counter(), Counter(), Counter()
        self.values = set()

    def add(self, record, raw, cell):
        text = raw.strip()
        self.cells += 1
        self.count(cell.kind, record)
        if cell.kind == 'possible_missing_code':
            self.codes[text] += 1
        elif cell.kind == 'spreadsheet_error':
            self.errors[text.upper()] += 1
        if cell.kind in NOT_VALUES:
            return
        self.values.add(text)
        self.currencies.update([cell.currency] if cell.currency else [])
        self.readable_as.update([cell.readable_as] if cell.readable_as else [])
        for category in notes(raw, text, cell):
            self.count(category, record)

    def count(self, category, record):
        self.counts[category] += 1
        if len(self.first_records[category]) < LISTED_RECORDS:
            self.first_records[category].append(record)

    def value_kinds(self):
        return {kind: count for kind, count in self.counts.items() if kind in ORDINARY_KINDS or kind in PROBLEM_KINDS}

    def kind_summary(self):
        kinds = {PROBLEM_KINDS.get(kind, kind) for kind in self.value_kinds()}
        return 'empty' if not kinds else 'one_kind' if len(kinds) == 1 else 'mixed'

    def describe(self):
        values = sum(self.value_kinds().values())
        return dict(
            position=self.position, name=self.display_name, cells=self.cells,
            blank=self.counts['blank'], whitespace_only=self.counts['whitespace_only'],
            possible_missing_codes=dict(self.codes), spreadsheet_errors=dict(self.errors),
            value_kinds=self.value_kinds(), kind_summary=self.kind_summary(),
            number_formats=dict(only_readable_as={name: self.readable_as[name] for name in DECIMAL_MARKS},
                                currency_symbols=dict(self.currencies)),
            date_orders=dict(only_readable_as={order: self.readable_as[order] for order in DATE_ORDERS}),
            distinct_values=len(self.values), all_distinct=values > 1 and len(self.values) == values,
            leading_zeros=self.counts['leading_zeros'], surrounding_spaces=self.counts['surrounding_spaces'],
            hidden_characters=self.counts['hidden_characters'], formula_like=self.counts['formula_like'],
            flagged_text=dict(line_break=self.counts['line_break'], long=self.counts['long']),
            personal_data=dict(name_suggests=column_name_suggests_personal_data(self.name),
                               values={kind: self.counts[kind] for kind in PERSONAL_KINDS if self.counts[kind]}),
            records={category: records for category, records in self.first_records.items()
                     if category not in ORDINARY_KINDS})


def notes(raw, text, cell):
    """Things to look at in a cell that holds a value."""
    if raw != text:
        yield 'surrounding_spaces'
    if has_hidden_characters(raw):
        yield 'hidden_characters'
    if is_formula_like(raw, cell.kind):
        yield 'formula_like'
    if cell.kind == 'number' and has_leading_zeros(text):
        yield 'leading_zeros'
    if reason := reason_to_flag(text):
        yield reason
    if cell.kind in ('text', 'number'):
        yield from personal_data_kinds(text)


def profile_column(position, name, cells, number_format=None, date_order=None, kinds=None):
    """cells: [(record number, cell as written)]. kinds, for a workbook: the Cell of each value whose kind the
    workbook stores, such as a number, and None for text, which is classified here as in a CSV file."""
    profile = ColumnProfile(position, name)
    for (record, raw), stored in zip(cells, kinds or repeat(None)):
        cell = stored or classify(raw, number_format, date_order)
        profile.add(record, raw, cell)
        if kinds and stored is None and PROBLEM_KINDS.get(cell.kind, cell.kind) in VALUE_LIKE:
            profile.count('value_stored_as_text', record)
    return profile
