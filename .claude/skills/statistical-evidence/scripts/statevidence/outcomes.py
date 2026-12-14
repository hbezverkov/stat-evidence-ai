"""Interpret response outcomes and turn them into rates."""
from collections import Counter

from .proportions import wilson
from .untrusted_text import display

MEANINGS = ('yes', 'no', 'unknown')
# Codes that almost certainly mean yes or no. Dropping them would bias the rate,
# and guessing their meaning is the user's decision, so rates wait for a mapping.
YES_NO_CODES = frozenset(('y', 'n', 't', 'f', 'true', 'false', '1', '0', '1.0', '0.0'))
LISTED_VALUES = 10
# The 95% interval can be wider than 17 points either way below this size.
SMALL_GROUP_KNOWN_OUTCOMES = 30


def classify_outcome(value, outcome_map=None):
    """Return yes, no, unknown (blank) or invalid (not recognised)."""
    value = value.strip().lower()
    if outcome_map and value in outcome_map:
        return outcome_map[value]
    if not value:
        return 'unknown'
    return value if value in ('yes', 'no') else 'invalid'


def parse_outcome_map(text):
    """Turn 'Y=yes,N=no' into {'y': 'yes', 'n': 'no'}."""
    outcome_map = {}
    for entry in text.split(','):
        code, separator, meaning = (part.strip().lower() for part in entry.partition('='))
        if not separator:
            raise ValueError(f'Outcome map entry {entry.strip()!r} must have the form code=meaning')
        check_mapping(code, meaning)
        if code in outcome_map:
            raise ValueError(f'Outcome code {code!r} is mapped twice')
        outcome_map[code] = meaning
    return outcome_map


def check_mapping(code, meaning):
    if meaning not in MEANINGS:
        raise ValueError(f'Outcome map meaning {meaning!r} must be yes, no or unknown')
    if not code:
        raise ValueError('Outcome map cannot assign a meaning to blank outcomes; they stay unknown')
    if code in ('yes', 'no'):
        raise ValueError(f'Outcome {code!r} already has a fixed meaning')


def unmapped_yes_no_codes(unrecognized):
    return sorted({value for value in unrecognized if value.lower() in YES_NO_CODES})


def list_unrecognized(unrecognized):
    counts = Counter(unrecognized)
    return dict(distinct_values=len(counts),
                most_common=[dict(value=display(value), count=count)
                             for value, count in counts.most_common(LISTED_VALUES)])


def rate_summary(outcomes):
    """Observed rate among known outcomes, with bounds that cover every row."""
    counts = Counter(outcomes)
    yes, no, unknown, invalid = (counts[kind] for kind in ('yes', 'no', 'unknown', 'invalid'))
    known = yes + no
    total = known + unknown + invalid
    return dict(total=total, yes=yes, no=no, unknown=unknown, invalid=invalid,
                known_denominator=known, observed_rate=yes / known if known else None,
                observed_rate_wilson_95=wilson(yes, known) if known else None,
                all_row_rate_bounds=[yes / total, (yes + unknown + invalid) / total] if total else None)
