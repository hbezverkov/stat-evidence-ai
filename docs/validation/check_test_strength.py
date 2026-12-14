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
ENGINE_FOLDER = '.claude/skills/statistical-evidence/scripts'

# (description, original fragment, faulty replacement)
FAULTS = [
    ('wilson: 90% interval instead of 95%', 'Z_95 = 1.959963984540054', 'Z_95 = 1.6448536269514722'),
    ('wilson: variance correction dropped', 'rate*(1-rate)/total + Z_95*Z_95/(4*total*total)',
     'rate*(1-rate)/total'),
    ('wilson: lower endpoint forced to 0 for low rates', 'return [max(0.0, center-half_width)',
     'return [0.0 if successes*4 <= total else max(0.0, center-half_width)'),
    ('fisher: ties excluded', 'if weight <= observed_weight:', 'if weight < observed_weight:'),
    ('fisher: one-sided', 'for x in range(drawn + 1):', 'for x in range(observed + 1):'),
    ('fisher: table read by the wrong margin', '(nb, successes, b))', '(nb, successes, a))'),
    ('fisher: cap raised to 11,000', 'EXACT_TEST_MAX_UNITS = 10_000', 'EXACT_TEST_MAX_UNITS = 11_000'),
    ('compare: totals above the tested range accepted', 'if na + nb > MAX_TESTED_UNITS:', 'if False:'),
    ('compare: p-value ignores arm A', 'test = significance_test(a, na, b, nb)',
     'test = significance_test(b, nb, b, nb)'),
    ('compare: relative lift divided by the wrong arm', '(rate_b-rate_a)/rate_a if rate_a else None',
     '(rate_b-rate_a)/rate_b if rate_a else None'),
    ('compare: difference has the wrong sign', '100*(rate_b-rate_a)', '100*(rate_a-rate_b)'),
    ('compare: arm B shows arm A', 'b=describe_arm(b, nb)', 'b=describe_arm(a, na)'),
    ('compare: independence limitation removed', "('Independence asserted, not verified.',", '('),
    ('validate_counts: successes may exceed total', 'not 0 <= successes <= total', 'not 0 <= successes'),
    ('validate_counts: non-integers accepted', 'type(successes) is not int or type(total) is not int',
     'False'),
    ('audit: duplicate rows miscounted', 'sum(count - 1 for count in copies.values())',
     'sum(count for count in copies.values() if count > 1)'),
    ('audit: duplicate headers accepted', 'len(columns) != len(set(columns)) or ', ''),
    ('audit: missing required headers accepted', ' or not set(REQUIRED).issubset(columns)', ''),
    ('audit: short rows accepted', 'None in record or None in record.values()', 'None in record'),
    ('audit: infinite amounts accepted', 'if math.isfinite(amount) else None',
     'if amount == amount else None'),
    ('audit: median reports the mean', 'statistics.median(amounts)', 'statistics.mean(amounts)'),
    ('audit: bounds leave out invalid outcomes', '(yes + unknown + invalid) / total',
     '(yes + unknown) / total'),
    ('audit: missing-amount warning dropped', "(quality['missing']['purchase_amount'], 'Missing",
     "(False, 'Missing"),
    ('audit: duplicate-ID warning dropped', "(has_unresolved_ids(quality),\n", '(False,\n'),
    ('audit: unknown-outcome warning dropped', "(overall['unknown'] or overall['invalid'],", '(False,'),
    ('audit: group rates shown despite duplicate IDs', 'groups = {} if reasons else', 'groups = {} if False else'),
    ('audit: byte-order mark not stripped', "encoding='utf-8-sig'", "encoding='utf-8'"),
    ('audit: amounts summarised despite duplicate IDs', 'None if has_unresolved_ids(quality) else rows',
     'rows'),
    ('cli: arms swapped', 'compare(options.a_success, options.a_total, options.b_success, options.b_total,',
     'compare(options.b_success, options.b_total, options.a_success, options.a_total,'),
    ('cli: errors exit with status 0', "parser.exit(2, f'Error", "parser.exit(0, f'Error"),
    ('outcome codes: Y/N and 1/0 no longer withhold rates', "    if codes:\n", "    if False:\n"),
    ('outcome codes: upper-case codes missed', 'if value.lower() in YES_NO_CODES', 'if value in YES_NO_CODES'),
    ('outcome codes: map ignored', 'if outcome_map and value in outcome_map:', 'if False:'),
    ('outcome codes: the word unknown treated as blank', "return value if value in ('yes', 'no') else",
     "return value if value in ('yes', 'no', 'unknown') else"),
    ('outcome codes: map not recorded', 'outcome_map=outcome_map or {}', 'outcome_map={}'),
    ('outcome codes: blank can be mapped to no', 'if not code:', 'if False:'),
    ('outcome codes: yes can be mapped to no', "if code in ('yes', 'no'):", 'if False:'),
    ('outcome codes: long values not shortened', 'dict(value=display(value)', 'dict(value=value'),
    ('groups: interval counts unknown outcomes', 'wilson(yes, known) if known', 'wilson(yes, total) if known'),
    ('groups: small groups not marked', '< SMALL_GROUP_KNOWN_OUTCOMES)', '< 0)'),
    ('groups: no warning about many comparisons', 'if any(len(groups) > 1', 'if any(len(groups) > 9'),
    ('untrusted text: long labels shown in full', 'group=label and display(label)', 'group=label'),
    ('untrusted text: line breaks not flagged', 'if len(text.splitlines()) > 1:', 'if False:'),
    ('untrusted text: wrong row number', 'for number, row in enumerate(rows, 2) for', 'for number, row in enumerate(rows) for'),
    ('newcombe: arm endpoints paired wrongly', 'math.hypot(rate_b - low_b, high_a - rate_a)',
     'math.hypot(high_b - rate_b, rate_a - low_a)'),
    ('newcombe: interval not in percentage points', '[100*endpoint for endpoint', '[endpoint for endpoint'),
    ('z-test: unequal arms ignored', '(1/na + 1/nb)', '(2/na)'),
    ('z-test: one-sided p-value', 'return math.erfc(abs(z)/math.sqrt(2))',
     'return math.erfc(abs(z)/math.sqrt(2))/2'),
    ('test choice: condition checks the larger arm', 'min(na, nb)*rarer_outcome', 'max(na, nb)*rarer_outcome'),
    ('test choice: failures not checked', 'rarer_outcome = min(a + b, na + nb - a - b)', 'rarer_outcome = a + b'),
    ('test choice: threshold lowered to 5', 'LARGE_SAMPLE_MIN_EXPECTED = 10', 'LARGE_SAMPLE_MIN_EXPECTED = 5'),
    ('borderline evidence: negative differences missed', 'low > 0 or high < 0', 'low > 0'),
]


def tests_pass_with(changed_file=None, changed_source=None):
    with tempfile.TemporaryDirectory() as workspace:
        copy = Path(workspace) / 'repository'
        shutil.copytree(REPOSITORY_ROOT, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
        if changed_file:
            (copy / changed_file).write_text(changed_source, encoding='utf-8')
        run = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-f'],
                             cwd=copy, capture_output=True)
    return run.returncode == 0


def read_engine():
    return {path.relative_to(REPOSITORY_ROOT): path.read_text(encoding='utf-8')
            for path in (REPOSITORY_ROOT / ENGINE_FOLDER).rglob('*.py')}


def introduce(fault, sources):
    """Return (file, faulty source). The original fragment must occur exactly once in the engine."""
    description, original, replacement = fault
    matches = [path for path, source in sources.items() if original in source]
    if len(matches) != 1 or sources[matches[0]].count(original) != 1:
        raise SystemExit(f'Engine source has changed; cannot apply: {description}')
    return matches[0], sources[matches[0]].replace(original, replacement)


def main():
    sources = read_engine()
    if not tests_pass_with():
        raise SystemExit('The unmodified engine fails its tests; fix that first.')
    unnoticed = [fault[0] for fault in FAULTS if tests_pass_with(*introduce(fault, sources))]
    print(f'{len(FAULTS) - len(unnoticed)} of {len(FAULTS)} faults noticed. Unnoticed:')
    for description in unnoticed:
        print(f'  - {description}')
    if unnoticed:
        sys.exit(1)


if __name__ == '__main__':
    main()
