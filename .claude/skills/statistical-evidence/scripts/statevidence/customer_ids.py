"""Check customer IDs as text. Uncertain matches are reported, never merged or ignored.

Two IDs are ambiguous if they become equal once differences that often come from typing or
from another program are removed. Only the user knows whether they are the same customer.
"""
import re
import unicodedata
from collections import Counter, defaultdict

POLICY = ('Compared as text after removing surrounding spaces. Values are never converted to numbers and '
          'never merged. Differences in differ_in make two IDs ambiguous unless listed in confirmed_distinct.')
INVISIBLE_CATEGORIES = ('Cc', 'Cf')  # control and format characters
LISTED_EXAMPLES = 10
LISTED_RECORDS = 10


def remove_hidden_characters(customer_id):
    """Use one form for characters that look the same, and drop invisible ones."""
    normalized = unicodedata.normalize('NFKC', customer_id)
    return ''.join(character for character in normalized
                   if unicodedata.category(character) not in INVISIBLE_CATEGORIES).strip()


def remove_decimal_zeros(customer_id):
    return re.sub(r'^(\d+)\.0+$', r'\1', customer_id)


def remove_leading_zeros(customer_id):
    return re.sub(r'(?<!\d)0+(?=\d)', '', customer_id)


SIMPLIFICATIONS = {'hidden_characters': remove_hidden_characters, 'letter_case': str.casefold,
                   'decimal_zeros': remove_decimal_zeros, 'leading_zeros': remove_leading_zeros}
CONFIRMABLE_DIFFERENCES = tuple(SIMPLIFICATIONS)


def parse_distinct_ids(text):
    return check_distinct_ids([difference.strip() for difference in text.split(',')])


def check_distinct_ids(differences):
    for difference in differences:
        if difference not in SIMPLIFICATIONS:
            raise ValueError(f'Unknown ID difference {difference!r}; use {", ".join(SIMPLIFICATIONS)}')
    return list(differences)


def report_ids(raw_ids, confirmed_distinct=()):
    """Return the ID part of the audit report."""
    confirmed = check_distinct_ids(confirmed_distinct)
    records = defaultdict(list)
    for record, customer_id in enumerate(raw_ids, 2):
        records[customer_id.strip()].append(record)
    missing = len(records.pop('', []))
    identical = sum(count - 1 for raw_id, count in Counter(raw_ids).items() if raw_id.strip())
    repeated = sum(len(copies) - 1 for copies in records.values())
    return dict(missing_ids=missing, duplicate_id_extra_rows=repeated,
                customer_ids=dict(policy=POLICY, confirmed_distinct=confirmed, identical_extra_rows=identical,
                                  identical_after_trimming_extra_rows=repeated - identical,
                                  **describe_ambiguity(records, confirmed)))


def describe_ambiguity(records, confirmed):
    """Count and locate the groups of IDs that may be one customer. The IDs themselves are not repeated."""
    groups = [dict(records=sorted(record for customer_id in ids for record in records[customer_id]),
                   differ_in=find_differences(ids, confirmed))
              for ids in group_similar_ids(records, confirmed)]
    return dict(ambiguous_groups=len(groups), ambiguous_rows=sum(len(group['records']) for group in groups),
                ambiguous_differences=dict(Counter(difference for group in groups
                                                   for difference in group['differ_in'])),
                examples=[dict(group, records=group['records'][:LISTED_RECORDS])
                          for group in groups[:LISTED_EXAMPLES]])


def group_similar_ids(customer_ids, confirmed):
    groups = defaultdict(list)
    for customer_id in customer_ids:
        groups[simplify(customer_id, skipped=confirmed)].append(customer_id)
    return [ids for ids in groups.values() if len(ids) > 1]


def simplify(customer_id, skipped=()):
    for difference, remove in SIMPLIFICATIONS.items():
        if difference not in skipped:
            customer_id = remove(customer_id)
    return customer_id


def find_differences(ids, confirmed):
    """Name the differences that must be removed to make the IDs equal.

    If no single one is needed because several have the same effect, name each that is enough.
    """
    open_differences = [difference for difference in SIMPLIFICATIONS if difference not in confirmed]
    needed = [difference for difference in open_differences
              if len({simplify(customer_id, (*confirmed, difference)) for customer_id in ids}) > 1]
    return needed or [difference for difference in open_differences
                      if len(set(map(SIMPLIFICATIONS[difference], ids))) == 1]


def reasons_to_distrust_ids(report):
    reasons = []
    if report['missing_ids'] or report['duplicate_id_extra_rows']:
        reasons.append('duplicate_or_missing_ids')
    if report['customer_ids']['ambiguous_groups']:
        reasons.append('ambiguous_ids')
    return reasons


def describe_id_problems(report):
    problems = []
    if report['missing_ids'] or report['duplicate_id_extra_rows']:
        problems.append('Resolve duplicate/missing IDs before reporting customer-level rates.')
    differences = ', '.join(report['customer_ids']['ambiguous_differences'])
    if differences:
        problems.append(f"Groups of IDs that may be the same customer: {report['customer_ids']['ambiguous_groups']}, "
                        f'differing only in {differences}. Rates and the amounts summary are withheld. If the user '
                        f'confirms that they are different customers, rerun with --distinct-ids {differences}. '
                        'If they are the same customer, combine the rows in a copy of the file.')
    return problems
