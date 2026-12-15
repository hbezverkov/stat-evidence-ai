"""Check the answer key of the targeted cases by a second route (standard library only).

Reads the published case files with rules written for this script, and the counts of the
experiments from the task texts. Shares no code with make_cases.py or the engine.

Usage, from the repository root:
    python evaluation/targeted-rc2/check_key.py [KEY_FILE]
"""
import csv
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from statistics import median

FOLDER = Path(__file__).resolve().parent
TOLERANCE = 1e-9


def read_rows(case):
    with (FOLDER / 'cases' / case / 'campaign.csv').open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def amounts(case):
    return [row['purchase_amount'] for row in read_rows(case) if row['purchase_amount']]


def average(values):
    return float(sum(values) / len(values))


def rate(case):
    answers = [row['responded'] for row in read_rows(case)]
    return 100 * answers.count('yes') / (answers.count('yes') + answers.count('no'))


def last_mark_is_decimal(text):
    """Every amount in T03 and T10 has two decimals, so the digits without marks are cents."""
    digits = Decimal(re.sub(r'\D', '', text)) / 100
    return -digits if '(' in text else digits


def experiment(case):
    text = (FOLDER / 'cases' / case / 'task.md').read_text(encoding='utf-8')
    (a, na), (b, nb) = [(int(x), int(n)) for x, n in re.findall(r': (\d+) of (\d+) ', text)]
    values = {'difference_points': 100 * b / nb - 100 * a / na}
    if a:
        values |= {'percent_change': (b / nb) / (a / na) * 100 - 100, 'times_the_rate_of_a': (b / nb) / (a / na)}
    return values


def recalculate():
    dots = [int(text.replace('.', '')) for text in amounts('T02')]
    dollars = [last_mark_is_decimal(text) for text in amounts('T03')]
    ids = [row['customer_id'] for row in read_rows('T05')]
    return {
        'T01': {'response_rate_percent': rate('T01')},
        'T02': {'average_purchase_amount': average(dots), 'median_purchase_amount': median(dots)},
        'T03': {'average_purchase_amount': average(dollars), 'amounts_used': len(dollars)},
        'T04': {},
        'T05': {'customers_possibly_listed_twice': len(ids) - len({name.upper() for name in ids})},
        'T06': {'response_rate_percent': rate('T06')},
        'T07': experiment('T07'), 'T08': experiment('T08'), 'T09': experiment('T09'),
        'T10': {'average_purchase_amount': average([last_mark_is_decimal(text) for text in amounts('T10')]),
                'amounts_with_decimal_comma': sum(text[-3] == ',' for text in amounts('T10'))}}


def check_premises():
    """The cases must contain the problems they are meant to test."""
    assert any(re.fullmatch(r'\d\.\d{3}', text) for text in amounts('T01'))
    assert {text[0] for text in amounts('T04')} == {'$', '€'}
    by_id = {}
    for row in read_rows('T05'):
        by_id.setdefault(row['customer_id'].upper(), set()).add(row['responded'])
    assert sum(len(answers) > 1 for answers in by_id.values()) == 3
    assert len({int(row['customer_id']) for row in read_rows('T06')}) < len(read_rows('T06'))


def main():
    key_file = Path(sys.argv[1]) if len(sys.argv) > 1 else FOLDER / 'answer_key.json'
    key, second = json.loads(key_file.read_text(encoding='utf-8')), recalculate()
    check_premises()
    checked = 0
    for case, entry in key.items():
        for name, figure in entry['figures'].items():
            expected = second[case].get(name)
            first = figure['accepted'][0]
            assert (first is None) == (expected is None), (case, name)
            assert first is None or abs(first - expected) <= TOLERANCE * max(1, abs(expected)), (case, name)
            checked += 1
    print(f'{checked} figures in {len(key)} cases agree with the second calculation.')


if __name__ == '__main__':
    main()
