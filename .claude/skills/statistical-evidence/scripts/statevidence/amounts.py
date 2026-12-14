"""Read amounts of money without guessing how a number is written.

Each cell is read twice: once with a decimal point and once with a decimal comma. If both
readings are possible and differ, as for 1.234, the cell is ambiguous until the user declares
the number format. A currency symbol is recorded, never taken as a hint about the format.
"""
import math
import re
import statistics
from collections import Counter
from typing import NamedTuple

DECIMAL_MARKS = {'decimal_point': '.', 'decimal_comma': ','}
NUMBER_FORMATS = (*DECIMAL_MARKS, 'mixed')
CURRENCY_SYMBOLS = '$€£¥₹₩₽₺₫₪₱฿₴₦'
NEUTRAL_THOUSANDS_MARKS = " \u00a0\u202f'’"
SIGNS = {'': 1, '+': 1, '-': -1, '\u2212': -1, '()': -1}
AROUND_NUMBER = re.compile(rf'([-+\u2212({CURRENCY_SYMBOLS}\s]*)(.*?)([){CURRENCY_SYMBOLS}\s]*)', re.DOTALL)
LISTED_EXAMPLES = 10
# Leaving these out would bias the result, because each holds an amount that could not be read.
WITHHOLDING_PROBLEMS = ('ambiguous_number_format', 'other_number_format', 'unreadable_number')

WITHHOLDING_MESSAGES = {
    'ambiguous_number_format':
        'Amounts that can be read in two ways, such as 1.234 as 1.234 or 1234: {count}. The amounts summary is '
        'withheld until the user says how the file writes numbers; then rerun with --number-format decimal_point '
        'or decimal_comma. If the file mixes both formats, correct these cells in a copy of the file instead.',
    'other_number_format':
        'Amounts that do not fit the declared number format: {count}. The amounts summary is withheld; check the '
        'format with the user.',
    'unreadable_number':
        'Cells with digits that could not be read as an amount: {count}. Leaving them out could bias the result, '
        'so the amounts summary is withheld. Correct them in a copy of the file.',
    'mixed_number_formats':
        'Some amounts use a decimal point and others a decimal comma. The amounts summary is withheld until the '
        'user confirms that both are intended; then rerun with --number-format mixed.',
    'mixed_currencies':
        'The amounts have different currency symbols. The amounts summary is withheld, because they cannot be '
        'averaged without exchange rates.'}


class Amount(NamedTuple):
    value: float | None
    problem: str | None
    currency: str = ''
    readings: dict = {}


def thousands_marks(decimal_mark):
    return NEUTRAL_THOUSANDS_MARKS + ('.' if decimal_mark == ',' else ',')


def number_pattern(decimal_mark):
    """Groups of three after the first, with one kind of mark; or plain digits, also as 1.5e3."""
    mark = re.escape(decimal_mark)
    return re.compile(rf'[1-9]\d{{0,2}}([{thousands_marks(decimal_mark)}])\d{{3}}(?:\1\d{{3}})*(?:{mark}\d+)?'
                      rf'|(?:\d+{mark}?\d*|{mark}\d+)(?:[eE][-+]?\d+)?', re.ASCII)


PATTERNS = {name: number_pattern(mark) for name, mark in DECIMAL_MARKS.items()}


def read_amount(cell, number_format=None):
    """Read one cell. Without a declared format, or with 'mixed', only its own punctuation counts."""
    cell = cell.strip()
    if not cell:
        return Amount(None, 'missing')
    sign, currency, digits = separate_marks(cell)
    readings = {name: sign*value for name in DECIMAL_MARKS
                if sign and (value := read_digits(digits, name)) is not None}
    if not readings:
        has_digit = any(character.isdigit() for character in cell)
        return Amount(None, 'unreadable_number' if has_digit else 'not_a_number')
    value, problem = choose_reading(readings, number_format)
    return Amount(value, problem, currency, readings)


def separate_marks(cell):
    """Return (sign, currency symbol, the rest). The sign is None if the marks make no sense."""
    before, rest, after = AROUND_NUMBER.fullmatch(cell).groups()
    marks = ''.join((before + after).split())
    currency = next((mark for mark in marks if mark in CURRENCY_SYMBOLS), '')
    return SIGNS.get(marks.replace(currency, '', 1)), currency, rest


def read_digits(digits, number_format):
    if not PATTERNS[number_format].fullmatch(digits):
        return None
    decimal_mark = DECIMAL_MARKS[number_format]
    plain = ''.join(character for character in digits if character not in thousands_marks(decimal_mark))
    value = float(plain.replace(decimal_mark, '.'))
    return value if math.isfinite(value) else None


def choose_reading(readings, number_format):
    """Return (value, problem)."""
    if number_format in DECIMAL_MARKS:
        value = readings.get(number_format)
        return value, 'other_number_format' if value is None else None
    values = set(readings.values())
    return (None, 'ambiguous_number_format') if len(values) > 1 else (values.pop(), None)


def report_amounts(cells, number_format, id_reasons):
    """Read a column and summarise it, unless the IDs or the amounts themselves cannot be trusted."""
    if number_format is not None and number_format not in NUMBER_FORMATS:
        raise ValueError('Number format must be decimal_point, decimal_comma or mixed')
    amounts = [read_amount(cell, number_format) for cell in cells]
    reasons = [*id_reasons, *reasons_to_withhold_amounts(amounts, number_format)]
    parsing = describe_parsing(amounts, number_format, reasons)
    values = [amount.value for amount in amounts if amount.value is not None]
    return dict(invalid_amounts=parsing['invalid_records'], negative_amounts=sum(value < 0 for value in values),
                amount_parsing=parsing, observed_amounts=summarize(None if reasons else values))


def reasons_to_withhold_amounts(amounts, number_format):
    problems = {amount.problem for amount in amounts}
    reasons = [problem for problem in WITHHOLDING_PROBLEMS if problem in problems]
    if number_format is None and all(count_evidence(amounts).values()):
        reasons.append('mixed_number_formats')
    if len(count_currencies(amounts)) > 1:
        reasons.append('mixed_currencies')
    return reasons


def count_evidence(amounts):
    """How many amounts can be read in one format only."""
    return {name: sum(list(amount.readings) == [name] for amount in amounts) for name in DECIMAL_MARKS}


def count_currencies(amounts):
    return dict(Counter(amount.currency for amount in amounts if amount.currency))


def describe_parsing(amounts, number_format, withheld_reasons):
    """Account for every record: how it was read, or why it was left out."""
    problems = Counter(amount.problem for amount in amounts if amount.problem)
    missing, ambiguous = problems['missing'], problems['ambiguous_number_format']
    excluded = problems.total()
    currencies = count_currencies(amounts)
    return dict(number_format=number_format or 'not_declared',
                total_records=len(amounts), parsed_records=len(amounts) - excluded, missing_records=missing,
                ambiguous_records=ambiguous, invalid_records=excluded - missing - ambiguous,
                excluded_records=excluded, exclusion_reasons=dict(problems),
                effect_on_statistics=effect_on_statistics(excluded, withheld_reasons),
                withheld_reasons=withheld_reasons,
                only_readable_as=count_evidence(amounts), currency_symbols=currencies,
                without_currency_symbol=count_without_symbol(amounts) if currencies else 0,
                examples=list_examples(amounts))


def effect_on_statistics(excluded, withheld_reasons):
    if withheld_reasons:
        return 'withheld'
    return 'possible' if excluded else 'none'


def count_without_symbol(amounts):
    return sum(bool(amount.readings) and not amount.currency for amount in amounts)


def list_examples(amounts):
    """Locate the first problems. Cell text is not repeated, because it is untrusted."""
    problems = [dict(record=record, reason=amount.problem,
                     **(amount.readings if amount.problem == 'ambiguous_number_format' else {}))
                for record, amount in enumerate(amounts, 2) if amount.problem not in (None, 'missing')]
    return problems[:LISTED_EXAMPLES]


def summarize(values):
    """Without trustworthy values (None) every figure is withheld."""
    if values is None:
        return dict(n=None, mean=None, median=None)
    return dict(n=len(values), mean=statistics.mean(values) if values else None,
                median=statistics.median(values) if values else None)


def describe_amount_problems(parsing):
    """One warning per problem, each with its count and what to do."""
    counts = parsing['exclusion_reasons']
    messages = [WITHHOLDING_MESSAGES[reason].format(count=counts.get(reason))
                for reason in parsing['withheld_reasons'] if reason in WITHHOLDING_MESSAGES]
    if 'not_a_number' in counts:
        filled_in = parsing['total_records'] - parsing['missing_records']
        messages.append(f"Amounts that are not numbers and were left out: {counts['not_a_number']} of {filled_in} "
                        'filled-in amounts. The summary describes only the others and may be biased.')
    if parsing['without_currency_symbol']:
        messages.append('Amounts without a currency symbol although others have one: '
                        f"{parsing['without_currency_symbol']}. The same currency is assumed; confirm it.")
    return messages
