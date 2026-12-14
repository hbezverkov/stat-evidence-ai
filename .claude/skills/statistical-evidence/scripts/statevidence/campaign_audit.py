"""Audit a campaign file: data quality first, then response rates if they can be trusted."""
from collections import defaultdict

from .amounts import describe_amount_problems, report_amounts
from .campaign_file import read_campaign
from .customer_ids import describe_id_problems, reasons_to_distrust_ids, report_ids
from .outcomes import (
    SMALL_GROUP_KNOWN_OUTCOMES, classify_outcome, list_unrecognized, rate_summary, unmapped_yes_no_codes)
from .untrusted_text import display, display_column, flag_text

GROUPS = ('channel', 'offer_type', 'campaign_month')


def audit(path, outcome_map=None, number_format=None, distinct_ids=()):
    """Check IDs, outcomes and amounts. Each option records what the user confirmed about the file."""
    columns, rows, raw_ids = read_campaign(path)
    quality = check_quality(columns, rows)
    ids = report_ids(raw_ids, distinct_ids)
    id_reasons = reasons_to_distrust_ids(ids)
    outcomes = [classify_outcome(row['responded'], outcome_map) for row in rows]
    unrecognized = [row['responded'] for row, result in zip(rows, outcomes) if result == 'invalid']
    codes = unmapped_yes_no_codes(unrecognized)
    reasons = [*id_reasons, *(['unmapped_outcome_codes'] if codes else [])]
    rates = report_rates(rows, outcomes, reasons)
    amounts = report_amounts([row['purchase_amount'] for row in rows], number_format, id_reasons)
    return dict(rows=len(rows), columns=len(columns), **quality, **ids, **rates, **amounts,
                outcome_map=outcome_map or {}, unrecognized_outcomes=list_unrecognized(unrecognized),
                flagged_text=flag_text(columns, rows, (*GROUPS, 'responded')),
                warnings=[*describe_id_problems(ids),
                          *describe_problems(quality, codes, rates['outcome_counts'], amounts),
                          *describe_amount_problems(amounts['amount_parsing'])])


def check_quality(columns, rows):
    return dict(missing={display_column(position, column): sum(not row[column] for row in rows)
                         for position, column in enumerate(columns, 1)},
                invalid_days=sum(not is_day_count(row['days_since_last_purchase']) for row in rows))


def is_day_count(cell):
    """Blank cells are missing, which is counted separately, so they pass here."""
    try:
        return not cell or int(cell) >= 0
    except ValueError:
        return False


def report_rates(rows, outcomes, reasons):
    """Response rates for all rows and for each group, unless there are reasons to withhold them."""
    overall = rate_summary(outcomes)
    groups = {} if reasons else group_rates(rows, outcomes)
    return dict(customer_rates_blocked=bool(reasons), rates_blocked_reasons=reasons,
                outcome_counts={kind: overall[kind] for kind in ('yes', 'no', 'unknown', 'invalid')},
                overall=None if reasons else overall,
                groups=groups, group_notes=describe_groups(groups))


def group_rates(rows, outcomes):
    """Rates for each value of each grouping column; rows without a value form the last group."""
    tables = {}
    for column in GROUPS:
        members = defaultdict(list)
        for row, result in zip(rows, outcomes):
            members[row[column] or None].append(result)
        labels = sorted(members, key=lambda label: (label is None, label or ''))
        tables[column] = [describe_group(label, members[label]) for label in labels]
    return tables


def describe_group(label, outcomes):
    summary = rate_summary(outcomes)
    return dict(group=label and display(label), **summary,
                small_group=summary['known_denominator'] < SMALL_GROUP_KNOWN_OUTCOMES)


def describe_groups(tables):
    notes = []
    small = sum(group['small_group'] for groups in tables.values() for group in groups)
    if small:
        subject = '1 group has' if small == 1 else f'{small} groups have'
        notes.append(f'{subject} fewer than {SMALL_GROUP_KNOWN_OUTCOMES} known outcomes (small_group). '
                     'Those rates are very uncertain; do not rank them.')
    if any(len(groups) > 1 for groups in tables.values()):
        notes.append('Comparing many groups increases false positives. Treat differences between groups '
                     'as questions for a planned test, not as findings.')
    return notes


def describe_problems(quality, codes, outcome_counts, amounts):
    listed_codes = ', '.join(f'"{code}"' for code in codes)
    problems = (
        (quality['missing']['purchase_amount'], 'Missing amounts were not imputed as zero.'),
        (codes, f'Outcome codes {listed_codes} look like yes/no. Rates are withheld until the user confirms '
                'their meaning; then rerun with --outcome-map, for example Y=yes,N=no.'),
        (outcome_counts['unknown'] or outcome_counts['invalid'],
         'Unknown/invalid outcomes excluded from observed rates; inspect bounds.'),
        (quality['invalid_days'] or amounts['invalid_amounts'], 'Invalid numeric cells require review.'),
        (amounts['negative_amounts'], 'Negative purchase amounts require business review.'),
        (not sum(outcome_counts.values()), 'No data rows; rates undefined.'))
    return [message for applies, message in problems if applies]
