"""Mutation score of the calculation engine, measured with Cosmic Ray.

Cosmic Ray generates every mutant its operators allow (changed comparisons,
arithmetic, numbers, boolean logic, loops and so on) and runs the unit tests
against each one. This is a broad score. check_test_strength.py is different:
it applies a short list of hand-picked faults.

A surviving mutant counts against the score unless equivalent_mutants.json
explains why no input can reveal it. Both scores are printed: raw, and without
the mutants listed there. A listed mutant that no longer exists is an error.
Each listed mutant has a category (D-94): equivalent; platform_dependent, when
the argument holds only on CPython (K-42); or nonfunctional, when only memory or
time can differ (K-41). The report counts the documented survivors by category.

Works on a temporary copy, so the working tree is never mutated.

While it runs, it writes to stderr every 10 minutes how many mutants each share has
finished, with the memory available, the free swap and the load where the system
reports them, the lowest memory available and free swap sampled every 5 seconds since
the previous report, and the time each share finishes (D-101). The result goes to stdout.

Usage, from the repository root, with requirements/mutation.txt installed:
    python docs/validation/run_mutation_tests.py [--workers 4] [--report FILE]
"""
import argparse
import contextlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = '.claude/skills/statistical-evidence/scripts'
EQUIVALENT_MUTANTS = Path(__file__).with_name('equivalent_mutants.json')
MINIMUM_SCORE = 85.0
CATEGORIES = ('equivalent', 'platform_dependent', 'nonfunctional')
TIMEOUT_SECONDS = 30
PROGRESS_SECONDS = 600
SAMPLE_SECONDS = 5
STARTED = time.monotonic()
COSMIC_RAY = (sys.executable, '-m', 'cosmic_ray.cli')
# -B: a cached .pyc could hide a mutant written within the same second.
CONFIG = '''[cosmic-ray]
module-path = {modules}
timeout = {timeout}
excluded-modules = []
test-command = "{python} -B -m unittest discover -s tests -f"
[cosmic-ray.distributor]
name = "local"
'''


def copy_repository(destination):
    ignored = shutil.ignore_patterns('.git', '__pycache__', '.venv')
    shutil.copytree(REPOSITORY_ROOT, destination, ignore=ignored)
    modules = sorted(p.relative_to(destination).as_posix() for p in (destination / SCRIPTS).rglob('*.py'))
    (destination / 'mutation.toml').write_text(CONFIG.format(
        modules=json.dumps(modules), timeout=float(TIMEOUT_SECONDS),
        python=Path(sys.executable).as_posix()), encoding='utf-8')


def cosmic_ray(folder, *arguments):
    run = subprocess.run([*COSMIC_RAY, *arguments], cwd=folder, capture_output=True, text=True,
                         encoding='utf-8')
    if run.returncode:
        raise SystemExit(f'cosmic-ray {arguments[0]} failed:\n{run.stdout}{run.stderr}')
    return run.stdout


def keep_only_share(session, worker, workers):
    """Leave every n-th mutant in this copy's session, so copies can run side by side."""
    from cosmic_ray.work_db import WorkDB, use_db
    with use_db(str(session), WorkDB.Mode.open) as database:
        items = sorted(database.work_items, key=lambda item: (
            str(item.mutations[0].module_path), item.mutations[0].operator_name,
            item.mutations[0].occurrence))
        database.clear()
        database.add_work_items(items[worker::workers])


def run_share(workspace, worker, workers):
    folder = Path(workspace) / f'copy{worker}'
    copy_repository(folder)
    cosmic_ray(folder, 'init', 'mutation.toml', 'session.sqlite')
    keep_only_share(folder / 'session.sqlite', worker, workers)
    if worker == 0:
        cosmic_ray(folder, 'baseline', 'mutation.toml')
    cosmic_ray(folder, 'exec', 'mutation.toml', 'session.sqlite')
    lines = cosmic_ray(folder, 'dump', 'session.sqlite').splitlines()
    log(f'share {worker} finished: {count_rows(folder / "session.sqlite", "work_results")} mutants')
    return [describe(*json.loads(line)) for line in lines if line.strip()]


def log(message):
    print(f'[{(time.monotonic() - STARTED) / 60:.1f} min] {message}', file=sys.stderr, flush=True)


def count_rows(session, table):
    """Count rows read-only, so the progress report never blocks Cosmic Ray for long."""
    try:
        with contextlib.closing(sqlite3.connect(f'{session.as_uri()}?mode=ro', uri=True, timeout=1)) as database:
            return database.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
    except (sqlite3.Error, ValueError):
        return '?'


def system_load():
    """Memory available, free swap and load, where the system reports them (Linux does)."""
    parts = []
    with contextlib.suppress(OSError, ValueError, IndexError):
        fields = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
        parts += [f'{name} {int(fields[name].split()[0]) / 2**20:.1f} GiB'
                  for name in ('MemAvailable', 'SwapTotal', 'SwapFree') if name in fields]
    with contextlib.suppress(OSError, AttributeError):
        parts.append('load {:.1f} {:.1f} {:.1f}'.format(*os.getloadavg()))
    return '; '.join(parts)


def free_memory():
    """MemAvailable and SwapFree in bytes, where the system reports them (Linux does)."""
    with contextlib.suppress(OSError, ValueError, IndexError):
        fields = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
        return {name: int(fields[name].split()[0]) * 1024 for name in ('MemAvailable', 'SwapFree') if name in fields}
    return {}


def report_progress(workspace, workers, stop):
    """Sample memory every SAMPLE_SECONDS, so that a peak of one mutant is not missed between reports."""
    next_report, lowest = time.monotonic() + PROGRESS_SECONDS, {}
    while not stop.wait(SAMPLE_SECONDS):
        for name, value in free_memory().items():
            lowest[name] = min(value, lowest.get(name, value))
        if time.monotonic() < next_report:
            continue
        shares = [f'{count_rows(folder, "work_results")}/{count_rows(folder, "work_items")}'
                  for folder in (Path(workspace) / f'copy{worker}' / 'session.sqlite' for worker in range(workers))]
        low = ', '.join(f'{name} {value / 2**30:.1f} GiB' for name, value in lowest.items())
        now = system_load()
        log(f'mutants finished per share: {", ".join(shares)}' + (f'; now {now}' if now else '')
            + (f'; lowest since the last report: {low}' if low else ''))
        next_report, lowest = next_report + PROGRESS_SECONDS, {}


def describe(item, result):
    mutation = item['mutations'][0]
    if result is None or result['worker_outcome'] != 'normal':
        raise SystemExit(f'A mutant did not run normally: {mutation} {result}')
    changed = [line for line in result['diff'].splitlines()
               if line[:1] in '+-' and line[:3] not in ('+++', '---')]
    return {'file': Path(mutation['module_path']).name, 'line': mutation['start_pos'][0],
            'operator': mutation['operator_name'].removeprefix('core/'),
            'occurrence': mutation['occurrence'], 'outcome': result['test_outcome'],
            # Cosmic Ray counts a mutant that exceeds the timeout as killed; such kills are counted apart.
            'timed_out': result['test_outcome'] == 'killed' and (result.get('output') or '').strip() == 'timeout',
            'original': ' '.join(line[1:].strip() for line in changed if line[0] == '-'),
            'mutant': ' '.join(line[1:].strip() for line in changed if line[0] == '+')}


def identity(mutant):
    return mutant['file'], mutant['original'], mutant['mutant']


def summarize(mutants, explained):
    survivors = [m for m in mutants if m['outcome'] == 'survived']
    unknown = [entry for entry in explained if entry.get('category') not in CATEGORIES]
    if unknown:
        raise SystemExit(f'{len(unknown)} entries of {EQUIVALENT_MUTANTS.name} have no known category, '
                         f'such as {unknown[0]}')
    reasons = {identity(entry): entry['reason'] for entry in explained}
    categories = {identity(entry): entry['category'] for entry in explained}
    stale = set(reasons) - {identity(m) for m in survivors}
    unexplained = [m for m in survivors if identity(m) not in reasons]
    killed = len(mutants) - len(survivors)
    return {'mutants': len(mutants), 'killed': killed, 'survived': len(survivors),
            'documented_equivalent': len(survivors) - len(unexplained),
            'documented_by_category': dict(Counter(categories[identity(m)] for m in survivors
                                                   if identity(m) in reasons)),
            'killed_by_timeout': sum(m.get('timed_out', False) for m in mutants),
            'raw_score_percent': round(100 * killed / len(mutants), 2),
            'score_without_equivalents_percent': round(100 * killed / (killed + len(unexplained)), 2),
            'by_file': {name: dict(Counter(m['outcome'] for m in mutants if m['file'] == name))
                        for name in sorted({m['file'] for m in mutants})},
            'unexplained_survivors': unexplained, 'stale_explanations': sorted(map(list, stale)),
            'killed_by_timeout_mutants': [m for m in mutants if m.get('timed_out')]}


def main():
    parser = argparse.ArgumentParser(description='Mutation score of the calculation engine')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--report', type=Path, help='also write the full result to this JSON file')
    options = parser.parse_args()
    stop = threading.Event()
    with tempfile.TemporaryDirectory() as workspace, ThreadPoolExecutor(options.workers) as pool:
        threading.Thread(target=report_progress, args=(workspace, options.workers, stop), daemon=True).start()
        try:
            shares = pool.map(lambda worker: run_share(workspace, worker, options.workers),
                              range(options.workers))
            mutants = [mutant for share in shares for mutant in share]
        finally:
            stop.set()
    explained = json.loads(EQUIVALENT_MUTANTS.read_text(encoding='utf-8'))
    summary = summarize(mutants, explained)
    if options.report:
        options.report.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))
    if summary['stale_explanations'] or summary['score_without_equivalents_percent'] < MINIMUM_SCORE:
        sys.exit(1)


if __name__ == '__main__':
    main()
