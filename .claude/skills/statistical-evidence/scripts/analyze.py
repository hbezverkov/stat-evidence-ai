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


def outcome(value):
    value = value.strip().lower()
    return value if value in ('yes', 'no') else ('unknown' if not value else 'invalid')


def rate_summary(values):
    c = Counter(values)
    y, n, u, i = (c[k] for k in ('yes', 'no', 'unknown', 'invalid'))
    total = y + n + u + i
    known = y + n
    return dict(total=total, yes=y, no=n, unknown=u, invalid=i,
                known_denominator=known, observed_rate=y / known if known else None,
                all_row_rate_bounds=[y / total, (y + u + i) / total] if total else None)


def audit(path):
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
    blocked = bool(duplicate_count or missing_ids)
    warnings = []
    if blocked: warnings.append('Resolve duplicate/missing IDs before reporting customer-level rates.')
    if missing['purchase_amount']: warnings.append('Missing amounts were not imputed as zero.')
    if any(outcome(r['responded']) in ('unknown', 'invalid') for r in rows):
        warnings.append('Unknown/invalid outcomes excluded from observed rates; inspect bounds.')
    if invalid_days or invalid_amounts: warnings.append('Invalid numeric cells require review.')
    if negative_amounts: warnings.append('Negative purchase amounts require business review.')
    if not rows: warnings.append('No data rows; rates undefined.')
    overall = rate_summary(outcome(r['responded']) for r in rows)
    groups = {}
    if not blocked:
        for field in GROUPS:
            values = defaultdict(list)
            for row in rows:
                values[row[field] or None].append(outcome(row['responded']))
            groups[field] = [{'group': label, **rate_summary(v)} for label, v in
                             sorted(values.items(), key=lambda item: (item[0] is None, item[0] or ''))]
    return dict(rows=len(rows), columns=len(fields), missing=missing,
                duplicate_id_extra_rows=duplicate_count, missing_ids=missing_ids,
                invalid_days=invalid_days, invalid_amounts=invalid_amounts,
                negative_amounts=negative_amounts, customer_rates_blocked=blocked,
                outcome_counts={k: overall[k] for k in ('yes','no','unknown','invalid')},
                overall=None if blocked else overall, groups=groups,
                observed_amounts=dict(n=len(amounts), mean=statistics.mean(amounts) if amounts else None,
                                      median=statistics.median(amounts) if amounts else None),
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


def fisher(a, na, b, nb):
    validate_counts(a, na)
    validate_counts(b, nb)
    if na + nb > 10000:
        raise ValueError('Exact implementation capped at 10,000 total units; use a reviewed library for larger samples')
    successes = a+b
    lo, hi = max(0, successes-nb), min(na, successes)
    def weight(x): return math.comb(na,x)*math.comb(nb,successes-x)
    obs = weight(a)
    return sum(w for x in range(lo,hi+1) if (w:=weight(x)) <= obs) / math.comb(na+nb,successes)


def compare(a, na, b, nb, independent_units=False):
    if not independent_units:
        raise ValueError('Confirm independent units before applying this method')
    validate_counts(a,na); validate_counts(b,nb)
    pa,pb = a/na,b/nb
    return dict(a=dict(success=a,total=na,rate=pa,wilson_95=wilson(a,na)),
                b=dict(success=b,total=nb,rate=pb,wilson_95=wilson(b,nb)),
                difference_percentage_points=100*(pb-pa), relative_lift=(pb-pa)/pa if pa else None,
                fisher_two_sided_p=fisher(a,na,b,nb),
                limitations=['Independence asserted, not verified.', 'Arm intervals are not an interval for the difference.',
                             'No sequential or multiplicity correction; causal interpretation requires credible design.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    p = subs.add_parser('audit'); p.add_argument('csv_path')
    p = subs.add_parser('ab')
    for arg in ('a-success','a-total','b-success','b-total'): p.add_argument('--'+arg,type=int,required=True)
    p.add_argument('--independent-units',action='store_true')
    args = parser.parse_args()
    try:
        result = audit(args.csv_path) if args.command == 'audit' else compare(args.a_success,args.a_total,args.b_success,args.b_total,args.independent_units)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError,csv.Error) as e:
        parser.exit(2, f'Error: {e}\n')

if __name__ == '__main__': main()
