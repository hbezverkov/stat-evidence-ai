"""Find repeated records, and keys that repeat or differ only in ways that often come from typing.

Nothing is merged or removed. Whether two records are the same thing is the user's decision.
"""
from collections import defaultdict

from .customer_ids import SIMPLIFICATIONS, simplify

LISTED_EXAMPLES = 10
LISTED_RECORDS = 10


def report_duplicates(header, records, key_columns=()):
    """records: [(record number, cells)]."""
    identical = repeated_groups(records, tuple)
    trimmed = repeated_groups(records, lambda cells: tuple(cell.strip() for cell in cells))
    only_trimmed = [group for group in trimmed if group not in identical]
    return dict(identical_extra_records=extra_records(identical),
                identical_after_trimming_extra_records=extra_records(trimmed) - extra_records(identical),
                examples=[dict(records=group[:LISTED_RECORDS]) for group in identical[:LISTED_EXAMPLES]],
                examples_after_trimming=[dict(records=group[:LISTED_RECORDS])
                                         for group in only_trimmed[:LISTED_EXAMPLES]],
                key=report_key(header, records, key_columns) if key_columns else None)


def repeated_groups(records, make_key):
    groups = defaultdict(list)
    for number, cells in records:
        groups[make_key(cells)].append(number)
    return [numbers for numbers in groups.values() if len(numbers) > 1]


def extra_records(groups):
    return sum(len(group) - 1 for group in groups)


def report_key(header, records, key_columns):
    positions = [key_position(header, column) for column in key_columns]
    records_by_key, missing = defaultdict(list), 0
    for number, cells in records:
        if len(cells) != len(header):
            continue  # it is not known which cell belongs to which column
        key = tuple(cells[position].strip() for position in positions)
        if all(key):
            records_by_key[key].append(number)
        else:
            missing += 1
    groups = similar_key_groups(records_by_key)
    return dict(columns=list(key_columns), missing_keys=missing,
                duplicate_key_extra_records=extra_records(records_by_key.values()),
                similar_key_groups=len(groups), examples=groups[:LISTED_EXAMPLES])


def key_position(header, column, option='key'):
    positions = [position for position, name in enumerate(header) if name.strip() == column.strip()]
    if len(positions) != 1:
        raise ValueError(f'A {option} must name exactly one column of the header; {column!r} names {len(positions)}')
    return positions[0]


def similar_key_groups(records_by_key):
    groups = defaultdict(list)
    for key in records_by_key:
        groups[simplify_key(key)].append(key)
    return [dict(records=sorted(number for key in keys for number in records_by_key[key])[:LISTED_RECORDS],
                 differ_in=find_differences(keys))
            for keys in groups.values() if len(keys) > 1]


def simplify_key(key, skipped=()):
    return tuple(simplify(part, skipped) for part in key)


def find_differences(keys):
    """The differences that keep the keys apart; if no single one does, each that alone makes them equal."""
    needed = [name for name in SIMPLIFICATIONS if len({simplify_key(key, (name,)) for key in keys}) > 1]
    return needed or [name for name, remove in SIMPLIFICATIONS.items()
                      if len({tuple(map(remove, key)) for key in keys}) == 1]
