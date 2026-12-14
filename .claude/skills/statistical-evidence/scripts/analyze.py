"""Dependency-free campaign audit and binary experiment calculator."""
import argparse
import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

REQUIRED = ('customer_id', 'channel', 'offer_type', 'campaign_month',
            'days_since_last_purchase', 'purchase_amount', 'responded')
GROUPS = ('channel', 'offer_type', 'campaign_month')
OUTCOME_MEANINGS = ('yes', 'no', 'unknown')
# Codes that almost certainly mean yes or no. Dropping them would bias the rate,
# and guessing their meaning is the user's decision, so rates wait for a mapping.
YES_NO_CODES = frozenset(('y', 'n', 't', 'f', 'true', 'false', '1', '0', '1.0', '0.0'))
LISTED_OUTCOME_LIMIT = 10
LISTED_OUTCOME_LENGTH = 40
EXACT_TEST_MAX_UNITS = 10_000
MAX_TESTED_UNITS = 100_000_000
LARGE_SAMPLE_MIN_EXPECTED = 10
SIGNIFICANCE_LEVEL = 0.05
CONSERVATIVE_NOTE = 'It is conservative, so a non-significant result can miss a real effect.'


def outcome(value, outcome_map=None):
    value = value.strip().lower()
    if outcome_map and value in outcome_map:
        return outcome_map[value]
    return value if value in ('yes', 'no') else ('unknown' if not value else 'invalid')


def parse_outcome_map(text):
    """Turn 'Y=yes,N=no' into {'y': 'yes', 'n': 'no'}."""
    outcome_map = {}
    for entry in text.split(','):
        code, separator, meaning = (part.strip().lower() for part in entry.partition('='))
        if not separator:
            raise ValueError(f'Outcome map entry {entry.strip()!r} must have the form code=meaning')
        if meaning not in OUTCOME_MEANINGS:
            raise ValueError(f'Outcome map meaning {meaning!r} must be yes, no or unknown')
        if not code:
            raise ValueError('Outcome map cannot assign a meaning to blank outcomes; they stay unknown')
        if code in ('yes', 'no'):
            raise ValueError(f'Outcome {code!r} already has a fixed meaning')
        if code in outcome_map:
            raise ValueError(f'Outcome code {code!r} is mapped twice')
        outcome_map[code] = meaning
    return outcome_map


def shorten(value):
    return value if len(value) <= LISTED_OUTCOME_LENGTH else value[:LISTED_OUTCOME_LENGTH] + '…'


def list_unrecognized(values):
    counts = Counter(values)
    return dict(distinct_values=len(counts),
                most_common=[dict(value=shorten(value), count=count)
                             for value, count in counts.most_common(LISTED_OUTCOME_LIMIT)])


def summarize_amounts(amounts):
    return dict(n=len(amounts), mean=statistics.mean(amounts) if amounts else None,
                median=statistics.median(amounts) if amounts else None)


def rate_summary(values):
    c = Counter(values)
    y, n, u, i = (c[k] for k in ('yes', 'no', 'unknown', 'invalid'))
    total = y + n + u + i
    known = y + n
    return dict(total=total, yes=y, no=n, unknown=u, invalid=i,
                known_denominator=known, observed_rate=y / known if known else None,
                all_row_rate_bounds=[y / total, (y + u + i) / total] if total else None)


def audit(path, outcome_map=None):
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not set(REQUIRED).issubset(fields):
            raise ValueError('Missing required or duplicate CSV headers')
        rows = []
        for line, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f'Malformed CSV record at record {line}')
            rows.append({k: v.strip() for k, v in row.items()})
    ids = Counter(row['customer_id'] for row in rows if row['customer_id'])
    duplicate_count = sum(n - 1 for n in ids.values() if n > 1)
    missing_ids = sum(not row['customer_id'] for row in rows)
    missing = {k: sum(not row[k] for row in rows) for k in fields}
    invalid_days = invalid_amounts = negative_amounts = 0
    amounts = []
    for row in rows:
        days, amount = row['days_since_last_purchase'], row['purchase_amount']
        if days:
            try:
                if int(days) < 0: raise ValueError()
            except ValueError:
                invalid_days += 1
        if amount:
            try:
                v = float(amount)
                if not math.isfinite(v): raise ValueError()
                amounts.append(v)
                negative_amounts += v < 0
            except ValueError:
                invalid_amounts += 1
    outcomes = [outcome(row['responded'], outcome_map) for row in rows]
    unrecognized = [row['responded'] for row, result in zip(rows, outcomes) if result == 'invalid']
    unmapped_codes = sorted({value for value in unrecognized if value.lower() in YES_NO_CODES})
    ids_unresolved = bool(duplicate_count or missing_ids)
    blocked_reasons = []
    if ids_unresolved: blocked_reasons.append('duplicate_or_missing_ids')
    if unmapped_codes: blocked_reasons.append('unmapped_outcome_codes')
    blocked = bool(blocked_reasons)
    warnings = []
    if ids_unresolved: warnings.append('Resolve duplicate/missing IDs before reporting customer-level rates.')
    if missing['purchase_amount']: warnings.append('Missing amounts were not imputed as zero.')
    if unmapped_codes:
        codes = ', '.join(f'"{code}"' for code in unmapped_codes)
        warnings.append(f'Outcome codes {codes} look like yes/no. Rates are withheld until the user confirms '
                        'their meaning; then rerun with --outcome-map, for example Y=yes,N=no.')
    if any(result in ('unknown', 'invalid') for result in outcomes):
        warnings.append('Unknown/invalid outcomes excluded from observed rates; inspect bounds.')
    if invalid_days or invalid_amounts: warnings.append('Invalid numeric cells require review.')
    if negative_amounts: warnings.append('Negative purchase amounts require business review.')
    if not rows: warnings.append('No data rows; rates undefined.')
    overall = rate_summary(outcomes)
    groups = {}
    if not blocked:
        for field in GROUPS:
            values = defaultdict(list)
            for row, result in zip(rows, outcomes):
                values[row[field] or None].append(result)
            groups[field] = [{'group': label, **rate_summary(v)} for label, v in
                             sorted(values.items(), key=lambda item: (item[0] is None, item[0] or ''))]
    return dict(rows=len(rows), columns=len(fields), missing=missing,
                duplicate_id_extra_rows=duplicate_count, missing_ids=missing_ids,
                invalid_days=invalid_days, invalid_amounts=invalid_amounts,
                negative_amounts=negative_amounts, customer_rates_blocked=blocked,
                rates_blocked_reasons=blocked_reasons, outcome_map=outcome_map or {},
                unrecognized_outcomes=list_unrecognized(unrecognized),
                outcome_counts={k: overall[k] for k in ('yes','no','unknown','invalid')},
                overall=None if blocked else overall, groups=groups,
                observed_amounts=dict(n=None, mean=None, median=None) if ids_unresolved
                else summarize_amounts(amounts),
                warnings=warnings)


def validate_counts(k, n):
    if type(k) is not int or type(n) is not int or n <= 0 or not 0 <= k <= n:
        raise ValueError('Require integer counts with 0 <= successes <= total and total > 0')


def wilson(k, n):
    validate_counts(k, n)
    z = 1.959963984540054
    p = k / n
    d = 1 + z*z/n
    center = (p + z*z/(2*n))/d
    half = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return [max(0.0, center-half), min(1.0, center+half)]


def newcombe(a, na, b, nb):
    """95% hybrid-score interval for rate B minus rate A (Newcombe 1998)."""
    rate_a, rate_b = a/na, b/nb
    (low_a, high_a), (low_b, high_b) = wilson(a, na), wilson(b, nb)
    difference = rate_b - rate_a
    return [difference - math.hypot(rate_b - low_b, high_a - rate_a),
            difference + math.hypot(high_b - rate_b, rate_a - low_a)]


def fisher(a, na, b, nb):
    validate_counts(a, na)
    validate_counts(b, nb)
    if na + nb > EXACT_TEST_MAX_UNITS:
        raise ValueError(f'Exact implementation capped at {EXACT_TEST_MAX_UNITS:,} total units; use a reviewed library for larger samples')
    return exact_p_value(a, na, b, nb)


def smallest_margin_view(a, na, b, nb):
    """Read the 2x2 table by arm or by outcome, whichever keeps the integers smallest.

    Returns (drawn, marked, observed). Fisher's test gives the same result for all four views.
    """
    successes = a + b
    failures = na + nb - successes
    return min((successes, na, a), (na, successes, a), (failures, na, na - a), (nb, successes, b))


def exact_p_value(a, na, b, nb):
    """Two-sided Fisher p-value in exact integer arithmetic, rounded once at the end."""
    drawn, marked, observed = smallest_margin_view(a, na, b, nb)
    unmarked = na + nb - marked
    low, high = max(0, drawn - unmarked), min(drawn, marked)
    observed_weight = math.comb(marked, observed)*math.comb(unmarked, drawn - observed)
    weight = math.comb(marked, low)*math.comb(unmarked, drawn - low)
    as_extreme = 0
    for x in range(low, high + 1):
        if weight <= observed_weight:
            as_extreme += weight
        weight = weight*(marked - x)*(drawn - x)//((x + 1)*(unmarked - drawn + x + 1))
    return as_extreme/math.comb(na + nb, drawn)


def pooled_z(a, na, b, nb):
    pooled_rate = (a + b)/(na + nb)
    standard_error = math.sqrt(pooled_rate*(1 - pooled_rate)*(1/na + 1/nb))
    return (b/nb - a/na)/standard_error


def meets_large_sample_condition(a, na, b, nb):
    """At least 10 expected successes and failures per arm under the pooled rate (IMS 2e, 17.3.3)."""
    rarer_outcome = min(a + b, na + nb - a - b)
    return min(na, nb)*rarer_outcome >= LARGE_SAMPLE_MIN_EXPECTED*(na + nb)


def significance_test(a, na, b, nb):
    """Choose the test from the sample sizes and pooled counts, never from the p-values."""
    if na + nb <= EXACT_TEST_MAX_UNITS:
        return dict(method='fisher_exact', z=None, two_sided_p=fisher(a, na, b, nb),
                    reason=f'Exact test, used for {EXACT_TEST_MAX_UNITS:,} units or fewer. {CONSERVATIVE_NOTE}')
    if meets_large_sample_condition(a, na, b, nb):
        z = pooled_z(a, na, b, nb)
        return dict(method='pooled_two_proportion_z', z=z, two_sided_p=math.erfc(abs(z)/math.sqrt(2)),
                    reason=f'Large-sample test, used for more than {EXACT_TEST_MAX_UNITS:,} units with at least '
                           f'{LARGE_SAMPLE_MIN_EXPECTED} expected successes and failures in each arm.')
    # Few expected events keep the exact sum short, so it is affordable in large samples.
    return dict(method='fisher_exact', z=None, two_sided_p=exact_p_value(a, na, b, nb),
                reason=f'Exact test, used because an arm has fewer than {LARGE_SAMPLE_MIN_EXPECTED} expected '
                       f'successes or failures. {CONSERVATIVE_NOTE}')


def disagree_at_5_percent(interval, p_value):
    low, high = interval
    interval_excludes_zero = low > 0 or high < 0
    return interval_excludes_zero != (p_value < SIGNIFICANCE_LEVEL)


def compare(a, na, b, nb, independent_units=False):
    if not independent_units:
        raise ValueError('Confirm independent units before applying this method')
    validate_counts(a,na); validate_counts(b,nb)
    if na + nb > MAX_TESTED_UNITS:
        raise ValueError(f'Comparisons are tested up to {MAX_TESTED_UNITS:,} total units; use a reviewed library for larger samples')
    pa,pb = a/na,b/nb
    interval = [100*endpoint for endpoint in newcombe(a,na,b,nb)]
    test = significance_test(a,na,b,nb)
    limitations = ['Independence asserted, not verified.', 'Arm intervals are not an interval for the difference.',
                   'No sequential or multiplicity correction; causal interpretation requires credible design.']
    if disagree_at_5_percent(interval, test['two_sided_p']):
        limitations.append('The 95% interval and the test disagree at the 5% level; treat the evidence as borderline.')
    return dict(a=dict(success=a,total=na,rate=pa,wilson_95=wilson(a,na)),
                b=dict(success=b,total=nb,rate=pb,wilson_95=wilson(b,nb)),
                difference_percentage_points=100*(pb-pa), difference_ci_95_percentage_points=interval,
                relative_lift=(pb-pa)/pa if pa else None,
                fisher_two_sided_p=test['two_sided_p'] if test['method'] == 'fisher_exact' else None,
                significance_test=test, limitations=limitations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    p = subs.add_parser('audit'); p.add_argument('csv_path')
    p.add_argument('--outcome-map', metavar='CODE=MEANING,...',
                   help='user-confirmed meaning of other outcome codes, for example Y=yes,N=no')
    p = subs.add_parser('ab')
    for arg in ('a-success','a-total','b-success','b-total'): p.add_argument('--'+arg,type=int,required=True)
    p.add_argument('--independent-units',action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'audit':
            outcome_map = None if args.outcome_map is None else parse_outcome_map(args.outcome_map)
            result = audit(args.csv_path, outcome_map)
        else:
            result = compare(args.a_success,args.a_total,args.b_success,args.b_total,args.independent_units)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError,csv.Error) as e:
        parser.exit(2, f'Error: {e}\n')

if __name__ == '__main__': main()
