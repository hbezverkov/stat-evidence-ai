"""Run the same inputs with v0.2.0-rc.1 and with the current engine, and print what changed.

The old engine is taken from Git, so the defects of F-13, F-19, F-20 and K-12 can be
reproduced at any time. Nothing is written to the repository.

Usage, from the repository root (standard library and Git):
    python docs/validation/reproduce_findings.py [OLD_COMMIT]
"""
import io
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SKILL = '.claude/skills/statistical-evidence'
RC1_COMMIT = 'f137144f564401f33c59925ff2c766c8fb8332c7'
HEADER = 'customer_id,channel,offer_type,campaign_month,days_since_last_purchase,purchase_amount,responded'
DOTS = ('950', '1.234', '2.100', '1.875', '640', '3.250', '780', '1.120')
COMMAS = tuple(amount.replace('.', ',') for amount in DOTS)
DISTINCT_CASE, DISTINCT_ZEROS = ('--distinct-ids', 'letter_case'), ('--distinct-ids', 'leading_zeros')


def amounts(*cells):
    return [f'K{number},email,x,May,1,"{cell}",yes' for number, cell in enumerate(cells)]


def ids(*customers):
    return [f'"{customer_id}",email,x,May,1,20,{responded}' for customer_id, responded in customers]


# (finding, input, correct answer, rows, options that record the user's answer)
FILES = (
    ('F-19', 'Eight amounts with a dot between thousands', 'mean 1493.625', amounts(*DOTS),
     ('--number-format', 'decimal_comma')),
    ('K-12', 'The same amounts with a comma', 'mean 1493.625', amounts(*COMMAS), ('--number-format', 'decimal_point')),
    ('K-12', '`$60`, `$1,200.00`, `($60.00)`, `20`', 'mean 305', amounts('$60', '$1,200.00', '($60.00)', '20'), None),
    ('K-12', '`1,234.56`, `1.234,56`, `€1.234,56`, `-60.00`', 'mean 910.92 if the mix is intended',
     amounts('1,234.56', '1.234,56', '€1.234,56', '-60.00'), ('--number-format', 'mixed')),
    ('F-13', '`c1` yes, `C1` no, `C2` yes', 'rate only if `c1` and `C1` are different customers',
     ids(('c1', 'yes'), ('C1', 'no'), ('C2', 'yes')), DISTINCT_CASE),
    ('F-13', '`001` yes, `1` no', 'rate only if they are different customers', ids(('001', 'yes'), ('1', 'no')), DISTINCT_ZEROS),
    ('F-13', '`C001` twice', 'no rate', ids(('C001', 'yes'), ('C001', 'no')), None),
    ('F-13', '`C001` and `C001` with a space', 'no rate', ids(('C001', 'yes'), ('C001 ', 'no')), None),
)
EXPERIMENTS = (('10 of 100 against 39 of 100', 10, 100, 39, 100), ('0 of 100 against 5 of 100', 0, 100, 5, 100),
               ('40 of 100 against 10 of 100', 40, 100, 10, 100), ('20 of 100 against 20 of 100', 20, 100, 20, 100),
               ('1 of 50,000,000 against 3 of 50,000,000', 1, 50_000_000, 3, 50_000_000))


def export_skill(commit, folder):
    archive = subprocess.run(['git', 'archive', commit, SKILL], cwd=REPOSITORY_ROOT, capture_output=True, check=True)
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as files:
        files.extractall(folder, filter='data')
    return Path(folder) / SKILL


def run(skill, *arguments):
    result = subprocess.run([sys.executable, '-B', skill / 'scripts/analyze.py', *map(str, arguments)],
                            capture_output=True, text=True, encoding='utf-8', check=True)
    return json.loads(result.stdout)


def describe_file(finding, report):
    if finding == 'F-13':
        overall = report['overall']
        return (f"{overall['yes']}/{overall['known_denominator']} = {overall['observed_rate']:.1%}" if overall
                else f"withheld: {', '.join(report['rates_blocked_reasons'])}")
    summary, reasons = report['observed_amounts'], report.get('amount_parsing', {}).get('withheld_reasons')
    return f"withheld: {', '.join(reasons)}" if reasons else f"mean {summary['mean']:.10g} from n = {summary['n']}"


def describe_experiment(report):
    effect = report.get('relative_effect')
    if not effect:
        return f"`relative_lift` {report['relative_lift']}"
    if effect['undefined_reason']:
        return 'undefined, with the reason'
    return f"{effect['change_percent']:+.10g}%, ratio {effect['rate_ratio']:.10g}"


def main():
    commit = sys.argv[1] if len(sys.argv) > 1 else RC1_COMMIT
    with tempfile.TemporaryDirectory() as folder:
        old, new, path = export_skill(commit, folder), REPOSITORY_ROOT / SKILL, Path(folder) / 'campaign.csv'
        print('| Finding | Input | Correct | Before | Now | Now, after the user confirms |\n|---|---|---|---|---|---|')
        for finding, text, correct, rows, confirmation in FILES:
            path.write_text('\n'.join((HEADER, *rows)) + '\n', encoding='utf-8')
            confirmed = describe_file(finding, run(new, 'audit', path, *confirmation)) if confirmation else '-'
            print(f"| {finding} | {text} | {correct} | {describe_file(finding, run(old, 'audit', path))} "
                  f"| {describe_file(finding, run(new, 'audit', path))} | {confirmed} |")
        print('\n| Finding | Input | Points | Before | Now |\n|---|---|---:|---|---|')
        for text, *counts in EXPERIMENTS:
            names = ('--a-success', '--a-total', '--b-success', '--b-total')
            options = [item for pair in zip(names, counts) for item in pair] + ['--independent-units']
            before, now = run(old, 'ab', *options), run(new, 'ab', *options)
            print(f"| F-20 | {text} | {now['difference_percentage_points']:+.6g} | {describe_experiment(before)} "
                  f"| {describe_experiment(now)} |")


if __name__ == '__main__':
    main()
