"""Say what kind of value a cell holds, without deciding what an ambiguous value means.

A cell that can be read in two ways, such as 1.234 or 05/03/2024, is reported as ambiguous until the
user declares the number format or the date order. Nothing is converted, corrected or left out here.
Possible missing-value codes such as NA are only reported: they can be real values, such as a region.
"""
import datetime
import re
import unicodedata
from typing import NamedTuple

from .amounts import DECIMAL_MARKS, NUMBER_FORMATS, PATTERNS, read_amount, separate_marks

DATE_ORDERS = ('day_first', 'month_first')
SPREADSHEET_ERRORS = frozenset({'#N/A', '#DIV/0!', '#VALUE!', '#REF!', '#NAME?', '#NUM!', '#NULL!', '#SPILL!',
                                '#CALC!', '#GETTING_DATA'})
POSSIBLE_MISSING_CODES = frozenset({'na', 'n/a', 'n.a.', 'nan', 'null', 'none', 'nil', 'missing', '-', '--', '?', '.'})
NON_FINITE_WORDS = frozenset({'inf', '+inf', '-inf', 'infinity', '+infinity', '-infinity'})
YES_NO_WORDS = frozenset({'yes', 'no', 'true', 'false', 'y', 'n'})
# Kinds that need a decision or a correction, with the kind the cell would otherwise have.
PROBLEM_KINDS = {'ambiguous_number_format': 'number', 'other_number_format': 'number',
                 'non_finite_number': 'number', 'ambiguous_date_order': 'date', 'other_date_order': 'date',
                 'two_digit_year': 'date', 'impossible_date': 'date'}
# OWASP, CSV Injection: a spreadsheet may run a cell that starts with one of these as a formula.
FORMULA_STARTS = ('=', '+', '-', '@', '\t', '\r', '\n', '＝', '＋', '－', '＠')
VISIBLE_CONTROLS = '\t\n\r'

YEAR_FIRST = re.compile(r'(\d{4})([-/.])(\d{1,2})\2(\d{1,2})', re.ASCII)
YEAR_LAST = re.compile(r'(\d{1,2})([-/.])(\d{1,2})\2(\d{4}|\d{2})', re.ASCII)
DATE_TIME = re.compile(r'(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.\d{1,9})?)?(?:Z|[-+]\d{2}:?\d{2})?',
                       re.ASCII)
LEADING_ZERO = re.compile(r'[-+]?0\d', re.ASCII)


class Cell(NamedTuple):
    kind: str
    readable_as: str | None = None  # the only number format or date order that reads the cell
    currency: str = ''


def classify(cell, number_format=None, date_order=None):
    check_options(number_format, date_order)
    text = cell.strip()
    if not text:
        return Cell('whitespace_only' if cell else 'blank')
    folded = text.casefold()
    if text.upper() in SPREADSHEET_ERRORS:
        return Cell('spreadsheet_error')
    if folded in POSSIBLE_MISSING_CODES:
        return Cell('possible_missing_code')
    if folded in NON_FINITE_WORDS:
        return Cell('non_finite_number')
    if folded in YES_NO_WORDS:
        return Cell('yes_no')
    return read_number(text, number_format) or read_date(text, date_order) or Cell('text')


def check_options(number_format, date_order):
    if number_format is not None and number_format not in NUMBER_FORMATS:
        raise ValueError(f'Unknown number format {number_format!r}; use {", ".join(NUMBER_FORMATS)}')
    if date_order is not None and date_order not in DATE_ORDERS:
        raise ValueError(f'Unknown date order {date_order!r}; use {", ".join(DATE_ORDERS)}')


def read_number(text, number_format):
    """The rules of the amounts column of v0.2.0, for any number. A trailing % makes a percentage."""
    percent = text.endswith('%')
    body = text[:-1].rstrip() if percent else text
    amount = read_amount(body, number_format)
    if amount.problem is None:
        only = list(amount.readings) if len(amount.readings) == 1 else [None]
        return Cell('percent' if percent else 'number', only[0], amount.currency)
    if amount.problem in ('ambiguous_number_format', 'other_number_format'):
        return Cell(amount.problem, currency=amount.currency)
    return Cell('non_finite_number') if too_large(body) else None


def too_large(text):
    """Written as a number, but beyond the largest float, such as 1e999."""
    sign, _, digits = separate_marks(text)
    return sign is not None and any(PATTERNS[name].fullmatch(digits) for name in DECIMAL_MARKS)


def read_date(text, date_order):
    if match := DATE_TIME.fullmatch(text):
        year, month, day, hour, minute, second = (int(part or 0) for part in match.groups())
        valid = is_date(year, month, day) and hour < 24 and minute < 60 and second < 60
        return Cell('datetime' if valid else 'impossible_date')
    if match := YEAR_FIRST.fullmatch(text):
        year, _, month, day = match.groups()
        return Cell('date' if is_date(int(year), int(month), int(day)) else 'impossible_date')
    if match := YEAR_LAST.fullmatch(text):
        return read_day_and_month(*match.groups(), date_order)
    return None


def read_day_and_month(first, _, second, year, date_order):
    if len(year) == 2:
        return Cell('two_digit_year')
    first, second, year = int(first), int(second), int(year)
    orders = [order for order, (day, month) in (('day_first', (first, second)), ('month_first', (second, first)))
              if is_date(year, month, day)]
    if not orders:
        return Cell('impossible_date')
    only = orders[0] if len(orders) == 1 else None
    if date_order is not None:
        return Cell('date', only) if date_order in orders else Cell('other_date_order')
    if only is None and first != second:
        return Cell('ambiguous_date_order')
    return Cell('date', only)


def is_date(year, month, day):
    try:
        datetime.date(year, month, day)
    except ValueError:
        return False
    return True


def has_leading_zeros(text):
    return LEADING_ZERO.match(text) is not None


def is_formula_like(cell, kind):
    """Text that a spreadsheet may run. Numbers such as -5 start the same way but are not formulas."""
    return kind == 'text' and cell.startswith(FORMULA_STARTS)


def has_hidden_characters(cell):
    """Control and format characters that do not show, such as zero-width spaces. Tabs and line breaks show."""
    return not cell.isprintable() and any(unicodedata.category(character) in ('Cc', 'Cf')
                                          and character not in VISIBLE_CONTROLS for character in cell)
