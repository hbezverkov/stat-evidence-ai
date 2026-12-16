"""Measure what each unexplained surviving mutant of distributions.py changes, against the unchanged engine.

Usage: python docs/validation/assess_surviving_mutants.py MUTATION_REPORT_JSON OUT_JSON [--workers 16]
       [--timeout 900] [--only INDEX ...]

MUTATION_REPORT_JSON is a report of run_mutation_tests.py --report; its unexplained survivors are measured. Needs
SciPy, because the grid comes from validate_statistics.py. Used at the M2 closure (D-96); the results are in
mutation-results/ and summarised in mutation-records.md.

The calls are: every point of the validated grid of docs/validation/validate_statistics.py (cumulative and upper
tail probabilities, binomial probabilities, continuous and binomial quantiles); and the incomplete beta and gamma
functions directly, at points placed on and around each switch that the mutants move: x = a + 1 and its
neighbours for the gamma function, x = (a + 1) / (a + b + 2) and its neighbours for the beta function, and
parameters on both sides of STIRLING_FROM = 10. Each mutant runs in its own copy of the scripts, in its own process,
with a time limit. Nothing in the repository is changed.
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
SCRIPTS = REPOSITORY / '.claude/skills/statistical-evidence/scripts'
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(REPOSITORY / 'docs/validation'))
import validate_statistics as validation  # noqa: E402  (needs SciPy: it builds the grid)

ALPHAS = (0.1, 0.05, 0.01, 0.001)


def calls():
    found = []
    for name, parameters, x, _, _ in validation.grid():
        for function in ('cumulative_probability', 'upper_tail_probability'):
            found.append(['evaluate', name, function, parameters, x])
    for n, p, k in validation.binomial_grid():
        for function in ('cumulative_probability', 'upper_tail_probability', 'probability'):
            found.append(['evaluate', 'binomial', function, {'trials': n, 'probability': p}, k])
    probabilities = (1e-10, 1e-6, 0.001, 0.01, 0.025, 0.05, 0.1, 0.4, 0.5, 0.6, 0.9, 0.95, 0.975, 0.99, 0.999)
    cases = [('normal', {})] + [('t', {'degrees_of_freedom': nu}) for nu in validation.DEGREES] + \
        [('chi_square', {'degrees_of_freedom': nu}) for nu in validation.DEGREES] + \
        [('f', {'numerator_degrees_of_freedom': d1, 'denominator_degrees_of_freedom': d2})
         for d1 in (1, 2, 5, 30, 1000, 1_000_000) for d2 in (1, 2, 5, 30, 1000, 1_000_000)]
    for name, parameters in cases:
        for p in probabilities:
            for function in ('quantile', 'upper_quantile'):
                found.append(['evaluate', name, function, parameters, p])
    for n, p, _ in validation.binomial_grid():
        for probability in (0.001, 0.05, 0.5, 0.95, 0.999):
            found.append(['evaluate', 'binomial', 'quantile', {'trials': n, 'probability': p}, probability])
    # Around the switches. Degrees of freedom of 18 to 22 put a = nu / 2 on both sides of STIRLING_FROM.
    for nu in (18, 19, 19.5, 20, 20.5, 21, 22):
        for t in (-30, -3, -1, 0.5, 1, 2, 5):
            for function in ('cumulative_probability', 'upper_tail_probability'):
                found.append(['evaluate', 't', function, {'degrees_of_freedom': nu}, t])
        for x in (nu / 4, nu / 2, nu - 2, nu, nu + 2, nu + 4, 2 * nu, 4 * nu):
            for function in ('cumulative_probability', 'upper_tail_probability'):
                found.append(['evaluate', 'chi_square', function, {'degrees_of_freedom': nu}, x])
        for p in (0.001, 0.05, 0.5, 0.95):
            found.append(['evaluate', 'chi_square', 'upper_quantile', {'degrees_of_freedom': nu}, p])
            found.append(['evaluate', 't', 'upper_quantile', {'degrees_of_freedom': nu}, p])
    sizes = (0.25, 0.5, 1, 2.5, 9, 9.5, 10, 10.5, 11, 50, 5000, 500_000)
    for a in sizes:
        for x in sorted({a - 1, a - 0.5, a, a + 0.5, a + 1, a + 1.5, a + 2, a + 2.5, a / 2, 2 * a, 1e-5, 3 * a + 3}):
            if x > 0:
                found.append(['gamma', a, x])
        for b in sizes:
            switches = {(a + 1) / (a + b + 2), (a + 2) / (a + b + 2), a / (a + b + 2), (a + 1) / (a + b + 3),
                        (a + 1) / (a + b + 1)}
            points = set()
            for s in switches:
                points |= {s, s * (1 - 1e-3), s * (1 + 1e-3)}
            points |= {0.25, 0.5, 0.75, 1e-3, 1 - 1e-3}
            for x in sorted(points):
                if 0 < x < 1:
                    found.append(['beta', a, b, x])
    return found


def mutated_copy(mutant, destination):
    shutil.copytree(SCRIPTS, destination, ignore=shutil.ignore_patterns('__pycache__'))
    path = destination / 'statevidence' / mutant['file']
    lines = path.read_text(encoding='utf-8').split('\n')
    start = mutant['line'] - 1  # the line, or the only matching line within 12 of it once the file has changed
    found = [n for n in range(max(0, start - 12), min(len(lines), start + 13))
             if lines[n].strip() == mutant['original'].strip()]
    found = [start] if start in found else found
    if len(found) != 1:
        raise SystemExit(f'line {mutant["line"]}: {len(found)} matching lines')
    index = found[0]
    indent = lines[index][:len(lines[index]) - len(lines[index].lstrip())]
    lines[index] = indent + mutant['mutant'].strip()
    path.write_text('\n'.join(lines), encoding='utf-8')


def run(scripts, calls_path, out_path, timeout):
    try:
        subprocess.run([sys.executable, '-B', str(HERE / 'assess_surviving_mutants_worker.py'), str(scripts),
                        str(calls_path), str(out_path)], check=True, timeout=timeout, capture_output=True)
    except subprocess.TimeoutExpired:
        return None
    return json.load(open(out_path, encoding='utf-8'))


def difference(original, mutated):
    """Relative difference of two results, compared component by component; None when one is an error."""
    if isinstance(original, str) or isinstance(mutated, str):
        return None if original != mutated else 0.0
    a = original if isinstance(original, list) else [original]
    b = mutated if isinstance(mutated, list) else [mutated]
    worst = 0.0
    for x, y in zip(a, b):
        if x == y:
            continue
        if not (math.isfinite(x) and math.isfinite(y)):
            return math.inf
        scale = abs(x) if abs(x) >= 1e-300 else 1e-300
        worst = max(worst, abs(x - y) / scale)
    return worst


def compare(calls_list, base, mutated):
    summary = dict(changed=0, largest=0.0, largest_call=None, errors=[], decisions_changed=0,
                   by_kind={}, ulps=0)
    for call, original, result in zip(calls_list, base, mutated):
        change = difference(original, result)
        kind = call[0] if call[0] != 'evaluate' else f'{call[1]} {call[2]}'
        if change is None:
            summary['errors'].append(dict(call=call, original=original, mutant=result))
            continue
        if change:
            summary['changed'] += 1
            entry = summary['by_kind'].setdefault(kind, [0, 0.0])
            entry[0] += 1
            entry[1] = max(entry[1], change)
            if change > summary['largest']:
                summary['largest'], summary['largest_call'] = change, [call, original, result]
            if call[0] == 'evaluate' and call[2] == 'upper_tail_probability':
                summary['decisions_changed'] += sum((original <= alpha) != (result <= alpha) for alpha in ALPHAS)
    count = len(summary['errors'])
    summary['errors'] = summary['errors'][:5] + ([f'... {count} in all'] if count > 5 else [])
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('report', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--workers', type=int, default=16)
    parser.add_argument('--timeout', type=int, default=900)
    parser.add_argument('--only', type=int, nargs='*')
    arguments = parser.parse_args()
    survivors = json.load(open(arguments.report, encoding='utf-8'))['unexplained_survivors']
    work = Path(tempfile.mkdtemp(prefix='assess-'))
    calls_list = calls()
    calls_path = work / 'calls.json'
    calls_path.write_text(json.dumps(calls_list), encoding='utf-8')
    base = run(SCRIPTS, calls_path, work / 'base.json', arguments.timeout)
    print(f'{len(calls_list)} calls; unchanged engine {base["seconds"]:.1f} s', flush=True)

    def assess(index):
        mutant = survivors[index]
        folder = work / f'm{index}'
        mutated_copy(mutant, folder)
        outcome = run(folder, calls_path, work / f'm{index}.json', arguments.timeout)
        shutil.rmtree(folder, ignore_errors=True)
        row = dict(index=index, line=mutant['line'], original=mutant['original'].strip(),
                   mutant=mutant['mutant'].strip())
        if outcome is None:
            row.update(timed_out=True)
        else:
            row.update(timed_out=False, seconds=round(outcome['seconds'], 1),
                       **compare(calls_list, base['results'], outcome['results']))
        print(json.dumps({k: row[k] for k in ('index', 'line', 'timed_out') if k in row}
                         | {k: row.get(k) for k in ('changed', 'largest', 'seconds', 'decisions_changed')}
                         | {'errors': len(row.get('errors', []))}), flush=True)
        return row

    indexes = arguments.only if arguments.only else range(len(survivors))
    with ThreadPoolExecutor(arguments.workers) as pool:
        rows = list(pool.map(assess, indexes))
    arguments.out.write_text(json.dumps(dict(calls=len(calls_list), base_seconds=base['seconds'], rows=rows),
                                        indent=1, default=str), encoding='utf-8')


if __name__ == '__main__':
    main()
