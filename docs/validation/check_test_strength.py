"""Does the test suite notice when the engine is broken?

Applies one deliberate fault at a time to a temporary copy of the repository and
runs the unit tests. A fault the tests do not notice marks behaviour that could
regress silently. The faults were hand-picked as plausible mistakes, so the
result is a list of gaps, not a general mutation score.

It exits with status 1 if a fault goes unnoticed. It also stops if a code fragment no
longer exists in the engine; update FAULTS then.

Usage, from the repository root (standard library only):
    python docs/validation/check_test_strength.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
ENGINE_PATH = '.claude/skills/statistical-evidence/scripts/analyze.py'

# (description, original fragment, faulty replacement)
FAULTS = [
    ('wilson: 90% interval instead of 95%', 'z = 1.959963984540054', 'z = 1.6448536269514722'),
    ('wilson: variance correction dropped', 'p*(1-p)/n + z*z/(4*n*n)', 'p*(1-p)/n'),
    ('wilson: lower endpoint forced to 0 for low rates',
     'return [max(0.0, center-half)', 'return [0.0 if k*4<=n else max(0.0, center-half)'),
    ('fisher: ties excluded', 'if weight <= observed_weight:', 'if weight < observed_weight:'),
    ('fisher: one-sided', 'for x in range(low, high + 1):', 'for x in range(low, observed + 1):'),
    ('fisher: table read by the wrong margin', '(nb, successes, b))', '(nb, successes, a))'),
    ('fisher: cap raised to 11,000', 'EXACT_TEST_MAX_UNITS = 10_000', 'EXACT_TEST_MAX_UNITS = 11_000'),
    ('compare: totals above the tested range accepted', 'if na + nb > MAX_TESTED_UNITS:', 'if False:'),
    ('compare: p-value ignores arm A', 'test = significance_test(a,na,b,nb)',
     'test = significance_test(b,nb,b,nb)'),
    ('compare: relative lift divided by the wrong arm', '(pb-pa)/pa if pa else None',
     '(pb-pa)/pb if pa else None'),
    ('compare: difference has the wrong sign', '100*(pb-pa)', '100*(pa-pb)'),
    ('compare: arm B shows the interval of arm A', 'wilson_95=wilson(b,nb)', 'wilson_95=wilson(a,na)'),
    ('compare: independence limitation removed',
     "limitations = ['Independence asserted, not verified.', 'Arm", "limitations = ['Arm"),
    ('validate_counts: successes may exceed total', 'not 0 <= k <= n', 'not 0 <= k'),
    ('validate_counts: non-integers accepted', 'type(k) is not int or type(n) is not int or ', ''),
    ('audit: duplicate rows miscounted', 'sum(n - 1 for n in ids.values() if n > 1)',
     'sum(n for n in ids.values() if n > 1)'),
    ('audit: duplicate headers accepted', 'len(fields) != len(set(fields)) or ', ''),
    ('audit: missing required headers accepted', ' or not set(REQUIRED).issubset(fields)', ''),
    ('audit: short rows accepted', 'None in row or any(v is None for v in row.values())', 'None in row'),
    ('audit: infinite amounts accepted', 'if not math.isfinite(v): raise ValueError()',
     'if v != v: raise ValueError()'),
    ('audit: median reports the mean', 'statistics.median(amounts)', 'statistics.mean(amounts)'),
    ('audit: bounds leave out invalid outcomes', '(y + u + i) / total', '(y + u) / total'),
    ('audit: missing-amount warning dropped', "if missing['purchase_amount']: warnings",
     'if False: warnings'),
    ('audit: duplicate-ID warning dropped', 'if ids_unresolved: warnings', 'if False: warnings'),
    ('audit: unknown-outcome warning dropped', "in ('unknown', 'invalid') for result in outcomes)",
     'in () for result in outcomes)'),
    ('audit: group rates shown despite duplicate IDs', 'if not blocked:', 'if True:'),
    ('audit: byte-order mark not stripped', "encoding='utf-8-sig'", "encoding='utf-8'"),
    ('cli: arms swapped',
     'compare(args.a_success,args.a_total,args.b_success,args.b_total,args.independent_units)',
     'compare(args.b_success,args.b_total,args.a_success,args.a_total,args.independent_units)'),
    ('cli: errors exit with status 0', "parser.exit(2, f'Error", "parser.exit(0, f'Error"),
    ('outcome codes: Y/N and 1/0 no longer withhold rates',
     "if unmapped_codes: blocked_reasons", "if False: blocked_reasons"),
    ('outcome codes: upper-case codes missed', 'if value.lower() in YES_NO_CODES', 'if value in YES_NO_CODES'),
    ('outcome codes: map ignored', 'if outcome_map and value in outcome_map:', 'if False:'),
    ('outcome codes: the word unknown treated as blank', "return value if value in ('yes', 'no') else",
     "return value if value in ('yes', 'no', 'unknown') else"),
    ('outcome codes: map not recorded', 'outcome_map=outcome_map or {}', 'outcome_map={}'),
    ('outcome codes: blank can be mapped to no', 'if not code:', 'if False:'),
    ('outcome codes: yes can be mapped to no', "if code in ('yes', 'no'):", 'if False:'),
    ('outcome codes: long values not shortened', 'dict(value=shorten(value)', 'dict(value=value'),
    ('audit: amounts summarised despite duplicate IDs', 'mean=None, median=None) if ids_unresolved',
     'mean=None, median=None) if False'),
    ('newcombe: arm endpoints paired wrongly', 'math.hypot(rate_b - low_b, high_a - rate_a)',
     'math.hypot(high_b - rate_b, rate_a - low_a)'),
    ('newcombe: interval not in percentage points', '[100*endpoint for endpoint', '[endpoint for endpoint'),
    ('z-test: unequal arms ignored', '(1/na + 1/nb)', '(2/na)'),
    ('z-test: one-sided p-value', 'two_sided_p=math.erfc(abs(z)/math.sqrt(2))',
     'two_sided_p=math.erfc(abs(z)/math.sqrt(2))/2'),
    ('test choice: condition checks the larger arm', 'min(na, nb)*rarer_outcome', 'max(na, nb)*rarer_outcome'),
    ('test choice: failures not checked', 'rarer_outcome = min(a + b, na + nb - a - b)', 'rarer_outcome = a + b'),
    ('test choice: threshold lowered to 5', 'LARGE_SAMPLE_MIN_EXPECTED = 10', 'LARGE_SAMPLE_MIN_EXPECTED = 5'),
    ('borderline evidence: negative differences missed', 'low > 0 or high < 0', 'low > 0'),
]


def tests_pass_with(engine_source):
    with tempfile.TemporaryDirectory() as workspace:
        copy = Path(workspace) / 'repository'
        shutil.copytree(REPOSITORY_ROOT, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
        (copy / ENGINE_PATH).write_text(engine_source, encoding='utf-8')
        run = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'],
                             cwd=copy, capture_output=True)
    return run.returncode == 0


def introduce(fault, engine_source):
    description, original, replacement = fault
    if engine_source.count(original) != 1:
        raise SystemExit(f'Engine source has changed; cannot apply: {description}')
    return engine_source.replace(original, replacement)


def main():
    engine_source = (REPOSITORY_ROOT / ENGINE_PATH).read_text(encoding='utf-8')
    if not tests_pass_with(engine_source):
        raise SystemExit('The unmodified engine fails its tests; fix that first.')
    unnoticed = [fault[0] for fault in FAULTS if tests_pass_with(introduce(fault, engine_source))]
    print(f'{len(FAULTS) - len(unnoticed)} of {len(FAULTS)} faults noticed. Unnoticed:')
    for description in unnoticed:
        print(f'  - {description}')
    if unnoticed:
        sys.exit(1)


if __name__ == '__main__':
    main()
