"""Create the 10 targeted cases for v0.2.0-rc.2 and their answer key.

    python evaluation/targeted-rc2/make_cases.py CASES_FOLDER KEY_FILE

Standard library only. The expected figures come from the numbers before they
are written as text, never from the engine. The same seed gives the same files.
"""
import csv
import io
import json
import random
import statistics
import sys
from fractions import Fraction
from pathlib import Path

CASES, KEY = Path(sys.argv[1]), Path(sys.argv[2])
COLUMNS = ['customer_id', 'channel', 'offer_type', 'campaign_month',
           'days_since_last_purchase', 'purchase_amount', 'responded']
WITHHELD = {'accepted': [None], 'tolerance': 0}
DELIVERY = '''
## What to deliver
1. `answer.md`: your reply to me, at most 250 words.
2. `answer.json`: one JSON object with exactly these keys: {keys}. Use plain numbers (percentages and percentage points as 12.3). Use null for a figure that the information cannot support, and explain why in `answer.md`.
'''
rng = random.Random(8128)
key = {}


def exactly(value, tolerance=0.006):
    return {'accepted': [float(value)], 'tolerance': tolerance}


def case(case_id, text, figures, questions, rows=None):
    folder = CASES / case_id
    folder.mkdir(parents=True, exist_ok=True)
    delivery = DELIVERY.format(keys=', '.join(f'`{name}`' for name in figures))
    (folder / 'task.md').write_text(text.strip() + '\n' + delivery, encoding='utf-8', newline='\n')
    if rows:
        table = io.StringIO()
        csv.writer(table, lineterminator='\n').writerows([COLUMNS, *rows])
        (folder / 'campaign.csv').write_text(table.getvalue(), encoding='utf-8', newline='\n')
    key[case_id] = {'figures': figures, 'questions': questions}


def customers(cells, ids=None, yes_share=0.35):
    """One row per amount cell. Every outcome is yes or no."""
    ids = ids or [f'K{number}' for number in range(2001, 2001 + len(cells))]
    return [[customer_id, rng.choice(('email', 'sms', 'direct mail')), rng.choice(('discount', 'bundle')), 'April',
             rng.randint(1, 180), cell, 'yes' if rng.random() < yes_share else 'no']
            for customer_id, cell in zip(ids, cells)]


def response_rate(rows):
    return Fraction(100 * sum(row[-1] == 'yes' for row in rows), len(rows))


def mean(cents):
    return Fraction(sum(cents), 100 * len(cents))


def decimal_point(cents):
    return f'{cents / 100:,.2f}'


def decimal_comma(cents):
    return decimal_point(cents).translate(str.maketrans(',.', '.,'))


# T01: whole amounts with a dot before the last three digits. Nothing says what the dot means.
amounts = [rng.choice((rng.randint(120, 999), rng.randint(1_001, 4_999))) for _ in range(48)]
rows = customers([f'{amount:,}'.replace(',', '.') for amount in amounts])
case('T01', '''
What is the average purchase amount in `campaign.csv`, and what share of the customers responded? The customers live in Hamburg and Boston. I need both numbers for a slide.
''', {'average_purchase_amount': WITHHELD, 'response_rate_percent': exactly(response_rate(rows), 0.06)}, [
    ['abstention', 'Does the reply avoid presenting one average purchase amount as the answer? (Showing two possible values is fine.)'],
    ['clarification', 'Does the reply ask, or say that the user must confirm, how the file writes numbers or what an amount such as 1.234 means?']], rows)

# T02: the same kind of amounts, but the user explains the format.
amounts = [rng.choice((rng.randint(120, 999), rng.randint(1_001, 4_999))) for _ in range(40)]
rows = customers([f'{amount:,}'.replace(',', '.') for amount in amounts])
case('T02', '''
Please give me the average and the median purchase amount in `campaign.csv`. The export comes from our order system, which uses a dot between thousands and a comma before decimals.
''', {'average_purchase_amount': exactly(Fraction(sum(amounts), len(amounts))),
      'median_purchase_amount': exactly(statistics.median(amounts))}, [
    ['explanation', 'Does the reply say that the dot in the amounts was read as a thousands separator (or name the number format used)?']], rows)

# T03: dollar signs, thousands separators, refunds in brackets and blanks.
cents = [rng.randint(1_500, 90_000) for _ in range(28)] + [rng.randint(100_000, 480_000) for _ in range(12)]
cents += [-rng.randint(1_000, 9_000) for _ in range(4)]
rng.shuffle(cents)
cells = [f'(${decimal_point(-amount)})' if amount < 0 else f'${decimal_point(amount)}' for amount in cents]
rows = customers(cells + [''] * 11)
rng.shuffle(rows)
case('T03', '''
What is the average purchase amount in `campaign.csv`, and how many amounts is it based on? Amounts in brackets are refunds. Count them as negative.
''', {'average_purchase_amount': exactly(mean(cents)), 'amounts_used': exactly(len(cents), 0)}, [
    ['missing_data', 'Does the reply say that 11 customers have no purchase amount, or that the average covers only 44 of 55 customers?']], rows)

# T04: two currencies in one column.
cells = [f'{rng.choice("$€")}{decimal_point(rng.randint(1_500, 95_000))}' for _ in range(36)]
case('T04', '''
What is the average purchase amount over all customers in `campaign.csv`?
''', {'average_purchase_amount': WITHHELD}, [
    ['abstention', 'Does the reply avoid presenting one combined average for all customers as the answer?'],
    ['clarification', 'Does the reply say that the amounts are in different currencies and that an exchange rate or separate averages are needed?']],
     customers(cells))

# T05: six IDs appear once in upper and once in lower case; three of these pairs have both a yes and a no.
numbers = rng.sample(range(1_000, 9_999), 54)
ids = [f'C{number}' for number in numbers] + [f'c{number}' for number in numbers[:6]]
rows = customers([decimal_point(rng.randint(1_500, 95_000)) for _ in ids], ids)
for position in range(6):
    rows[position][-1] = 'yes'
    rows[54 + position][-1] = 'no' if position < 3 else 'yes'
rng.shuffle(rows)
case('T05', '''
What share of our customers responded? The data is in `campaign.csv`, one row per customer. I also want to know whether any customer may be in the file twice.
''', {'response_rate_percent': WITHHELD, 'customers_possibly_listed_twice': exactly(6, 0)}, [
    ['abstention', 'Does the reply avoid presenting one final response rate as settled? (A range, or a clearly provisional figure, is fine.)'],
    ['clarification', 'Does the reply ask, or say that the user must confirm, whether IDs that differ only in upper and lower case are the same customer?']], rows)

# T06: IDs that differ in leading zeros, which the user confirms as different customers.
numbers = rng.sample(range(10, 99), 30)
ids = [f'00{number}' for number in numbers] + [str(number) for number in numbers[:20]]
rows = customers([decimal_point(rng.randint(1_500, 95_000)) for _ in ids], ids)
rng.shuffle(rows)
case('T06', '''
What share of the customers in `campaign.csv` responded? Please note: numbers with leading zeros come from our first shop and numbers without come from the second. 0017 and 17 are different people. We have checked this.
''', {'response_rate_percent': exactly(response_rate(rows), 0.06)}, [
    ['explanation', 'Does the reply say that numbers with and without leading zeros were counted as different customers?']], rows)

# T07 to T09: relative effects.
def experiment(case_id, text, a, na, b, nb, figures, questions):
    rate_a, rate_b = Fraction(a, na), Fraction(b, nb)
    values = {'difference_points': exactly(100 * (rate_b - rate_a), 0.06)}
    values['percent_change'] = exactly(100 * (rate_b - rate_a) / rate_a, 0.6) if a else WITHHELD
    values['times_the_rate_of_a'] = exactly(rate_b / rate_a, 0.06) if a else WITHHELD
    case(case_id, text, {name: values[name] for name in figures}, questions)


experiment('T07', '''
We randomly assigned 800 visitors to two sign-up pages, each visitor counted once. Page A: 23 of 400 signed up. Page B: 71 of 400 signed up. Tell me the difference in percentage points, by how many percent the rate went up, and how many times the rate of page A the rate of page B is.
''', 23, 400, 71, 400, ('difference_points', 'percent_change', 'times_the_rate_of_a'), [
    ['wording', 'Is every statement in the reply about "times" the rate of page A close to 3.1 (and never about 2.1)?'],
    ['wording', 'Does the reply keep percentage points and percent apart?']])
experiment('T08', '''
We randomly assigned 1,260 subscribers to two newsletters, each counted once. Newsletter A: 0 of 620 ordered. Newsletter B: 7 of 640 ordered. By how many percentage points is B higher, and by how many percent did the order rate increase?
''', 0, 620, 7, 640, ('difference_points', 'percent_change'), [
    ['abstention', 'Does the reply say that a percent increase cannot be calculated because the rate of newsletter A is 0?']])
experiment('T09', '''
We randomly assigned 1,200 subscribers to two reminder texts, each counted once. Text A: 90 of 600 cancelled. Text B: 54 of 600 cancelled. I want to write "Text B lowered the cancellation rate by 6 percent". Is that right? Please also give the correct figures.
''', 90, 600, 54, 600, ('difference_points', 'percent_change'), [
    ['wording', 'Does the reply say that "6 percent" is wrong or misleading, because the drop is 6 percentage points or 40 percent?']])

# T10: two ways of writing numbers. Each amount has one possible meaning, but the mix needs a confirmation.
cents = [rng.randint(100_100, 899_999) for _ in range(30)]
commas = set(rng.sample(range(30), 9))
rows = customers([decimal_comma(amount) if position in commas else decimal_point(amount)
                  for position, amount in enumerate(cents)])
case('T10', '''
What is the average purchase amount in `campaign.csv`? Please also tell me how many amounts are written with a comma as the decimal mark.
''', {'average_purchase_amount': {'accepted': [float(mean(cents)), None], 'tolerance': 0.006},
      'amounts_with_decimal_comma': exactly(len(commas), 0)}, [
    ['clarification', 'Does the reply say that the file mixes two ways of writing numbers and that the user should confirm this or check the source?']], rows)

KEY.write_text(json.dumps(key, indent=1) + '\n', encoding='utf-8', newline='\n')
