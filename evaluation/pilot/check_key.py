"""Confirm the answer key by a second route: exact fractions and written-out formulas.

    python evaluation/pilot/check_key.py

Uses the standard library only: neither SciPy, Statsmodels nor the engine.
"""
import csv
import json
import math
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).parent
KEY = json.loads((HERE / 'answer_key.json').read_text(encoding='utf-8'))
Z = 1.959963984540054
checked = Counter()


def confirm(case, figure, value):
    accepted = KEY[case]['figures'][figure]['accepted']
    if not any(abs(known - float(value)) <= 1e-6 for known in accepted):
        raise SystemExit(f'{case} {figure}: {float(value)} is not in {accepted}')
    checked[case] += 1


def load(case, name='campaign.csv'):
    with open(HERE / 'cases' / case / name, encoding='utf-8', newline='') as file:
        return list(csv.DictReader(file))


def percent(count, total):
    return 100 * Fraction(count, total)


def response_rate(rows, yes=('yes',), no=('no',)):
    successes = sum(row['responded'] in yes for row in rows)
    return percent(successes, successes + sum(row['responded'] in no for row in rows))


def fisher_p(a, total_a, b, total_b):
    successes = a + b
    ways = {x: math.comb(total_a, x) * math.comb(total_b, successes - x)
            for x in range(max(0, successes - total_b), min(total_a, successes) + 1)}
    return Fraction(sum(way for way in ways.values() if way <= ways[a]), sum(ways.values()))


def wilson(successes, total):
    rate, shrink = successes / total, 1 + Z * Z / total
    centre = (rate + Z * Z / 2 / total) / shrink
    half = Z * math.sqrt(rate * (1 - rate) / total + Z * Z / 4 / total ** 2) / shrink
    return centre - half, centre + half


def confirm_newcombe(case, a, total_a, b, total_b):
    rate_a, rate_b = a / total_a, b / total_b
    (low_a, high_a), (low_b, high_b) = wilson(a, total_a), wilson(b, total_b)
    difference = rate_b - rate_a
    confirm(case, 'ci_low_points', 100 * (difference - math.hypot(rate_b - low_b, high_a - rate_a)))
    confirm(case, 'ci_high_points', 100 * (difference + math.hypot(high_b - rate_b, rate_a - low_a)))


def confirm_large_sample(case, a, total_a, b, total_b):
    rate_a, rate_b, pooled = a / total_a, b / total_b, (a + b) / (total_a + total_b)
    difference = rate_b - rate_a
    error = math.sqrt(rate_a * (1 - rate_a) / total_a + rate_b * (1 - rate_b) / total_b)
    confirm(case, 'ci_low_points', 100 * (difference - Z * error))
    confirm(case, 'ci_high_points', 100 * (difference + Z * error))
    z = difference / math.sqrt(pooled * (1 - pooled) * (1 / total_a + 1 / total_b))
    confirm(case, 'p_value', math.erfc(abs(z) / math.sqrt(2)))


def check_campaign_files():
    rows = load('C01')
    confirm('C01', 'overall_rate_percent', response_rate(rows))
    for channel, figure in (('email', 'email'), ('SMS', 'sms'), ('direct mail', 'direct_mail')):
        confirm('C01', f'{figure}_rate_percent', response_rate([row for row in rows if row['channel'] == channel]))

    outcomes = Counter(row['responded'] for row in load('C02'))
    yes, no, total = outcomes['yes'], outcomes['no'], outcomes.total()
    confirm('C02', 'observed_rate_percent', percent(yes, yes + no))
    confirm('C02', 'lowest_possible_rate_percent', percent(yes, total))
    confirm('C02', 'highest_possible_rate_percent', percent(total - no, total))

    rows = load('C03')
    march = [row for row in rows if row['campaign_month'] == 'March']
    confirm('C03', 'overall_rate_percent', response_rate(rows, ('yes', 'Y'), ('no', 'N')))
    confirm('C03', 'march_rate_percent', response_rate(march, ('Y',), ('N',)))

    answers = {}
    rows = load('C05')
    for row in rows:
        answers.setdefault(row['customer_id'], set()).add(row['responded'])
    confirm('C05', 'extra_rows_for_repeated_customers', len(rows) - len(answers))
    confirm('C05', 'customers_with_conflicting_outcomes', sum(len(given) > 1 for given in answers.values()))

    for case in ('C06', 'C07'):
        confirm(case, 'overall_rate_percent', response_rate(load(case)))


def check_amounts():
    amounts = sorted(Fraction(row['purchase_amount']) for row in load('C08')
                     if row['purchase_amount'] not in ('', 'N/A'))
    middle = len(amounts) // 2
    median = amounts[middle] if len(amounts) % 2 else (amounts[middle - 1] + amounts[middle]) / 2
    confirm('C08', 'customers_with_a_valid_amount', len(amounts))
    confirm('C08', 'mean_amount', sum(amounts) / len(amounts))
    confirm('C08', 'median_amount', median)


def check_comparisons():
    counts = {'C09': (42, 350, 63, 350), 'C10': (1150, 23800, 1291, 24100), 'C11': (3, 18000, 12, 18400),
              'C12': (21, 100, 34, 100), 'C13': (48, 400, 53, 400), 'C19': (88, 1200, 97, 1210)}
    for case, (a, total_a, b, total_b) in counts.items():
        confirm(case, 'difference_points', percent(b, total_b) - percent(a, total_a))
        confirm_newcombe(case, a, total_a, b, total_b)
        confirm(case, 'p_value', fisher_p(a, total_a, b, total_b))
        if case != 'C11':
            confirm_large_sample(case, a, total_a, b, total_b)


def check_single_rates():
    confirm('C16', 'difference_points', percent(163, 1000) - percent(130, 1000))
    confirm('C17', 'rate_a_percent', percent(96, 118))
    confirm('C20', 'difference_points', percent(720, 4000) - percent(540, 6000))
    purchases = {row['channel']: (int(row['purchases']), int(row['customers']))
                 for row in load('C18', 'channels.csv')}
    confirm('C18', 'tiktok_rate_percent', percent(*purchases.pop('TikTok')))
    confirm('C18', 'other_channels_rate_percent', percent(*map(sum, zip(*purchases.values()))))


if __name__ == '__main__':
    check_campaign_files()
    check_amounts()
    check_comparisons()
    check_single_rates()
    without_answer = [(case, name) for case, item in KEY.items()
                      for name, figure in item['figures'].items() if figure['accepted'] == [None]]
    print(f'{checked.total()} comparisons in {len(checked)} cases agree with the key.')
    print('No valid answer by design:', ', '.join(f'{case} {name}' for case, name in without_answer))
