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

Works on temporary copies, so the working tree is never mutated. The run lists
every mutant once, runs them and checks that each has exactly one result before
it counts anything, with the same checks as the sharded run in CI
(mutation_shards.py, D-102).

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
TEST_COMMAND = '-B -m unittest discover -s tests -f'
CONFIG = '''[cosmic-ray]
module-path = {modules}
timeout = {timeout}
excluded-modules = []
test-command = "{python} ''' + TEST_COMMAND + '''"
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


def mutant_id(module_path, operator_name, occurrence):
    """The name of a mutant: the same for the same code in every copy and on every machine."""
    return f'{Path(module_path).as_posix()}|{operator_name}|{int(occurrence)}'


def item_id(item):
    mutation = item.mutations[0]
    return mutant_id(mutation.module_path, mutation.operator_name, mutation.occurrence)


def canonical_order(identifier):
    module, operator, occurrence = identifier.split('|')
    return module, operator, int(occurrence)


def list_mutants(workspace):
    """Every mutant of the engine, once, in canonical order: the inventory."""
    from cosmic_ray.work_db import WorkDB, use_db
    folder = Path(workspace) / 'inventory'
    copy_repository(folder)
    cosmic_ray(folder, 'init', 'mutation.toml', 'session.sqlite')
    with use_db(str(folder / 'session.sqlite'), WorkDB.Mode.open) as database:
        return sorted((item_id(item) for item in database.work_items), key=canonical_order)


def keep_only(session, identifiers):
    """Leave only the named mutants in this copy's session, so copies can run side by side."""
    from cosmic_ray.work_db import WorkDB, use_db
    wanted = set(identifiers)
    with use_db(str(session), WorkDB.Mode.open) as database:
        items = {item_id(item): item for item in database.work_items}
        absent = wanted - items.keys()
        if absent:
            raise SystemExit(f'{len(absent)} mutants of the inventory do not exist in this copy, '
                             f'such as {sorted(absent)[0]}')
        database.clear()
        database.add_work_items([items[identifier] for identifier in sorted(wanted, key=canonical_order)])


def run_share(workspace, worker, identifiers):
    folder = Path(workspace) / f'copy{worker}'
    copy_repository(folder)
    cosmic_ray(folder, 'init', 'mutation.toml', 'session.sqlite')
    keep_only(folder / 'session.sqlite', identifiers)
    if worker == 0:
        cosmic_ray(folder, 'baseline', 'mutation.toml')
    cosmic_ray(folder, 'exec', 'mutation.toml', 'session.sqlite')
    lines = cosmic_ray(folder, 'dump', 'session.sqlite').splitlines()
    log(f'share {worker} finished: {count_rows(folder / "session.sqlite", "work_results")} mutants')
    return [describe(*json.loads(line)) for line in lines if line.strip()]


def run_mutants(workspace, identifiers, workers):
    """Run the named mutants in interleaved shares, one copy of the repository each.

    Returns the results and what could be measured of the machine (memory_used)."""
    stop, measured = threading.Event(), {}
    reporter = threading.Thread(target=report_progress, args=(workspace, workers, stop, measured), daemon=True)
    reporter.start()
    try:
        with ThreadPoolExecutor(workers) as pool:
            shares = pool.map(lambda worker: run_share(workspace, worker, identifiers[worker::workers]),
                              range(workers))
            mutants = [mutant for share in shares for mutant in share]
    finally:
        stop.set()
        reporter.join()
    return mutants, memory_used(measured)


def log(message):
    print(f'[{(time.monotonic() - STARTED) / 60:.1f} min] {message}', file=sys.stderr, flush=True)


def count_rows(session, table):
    """Count rows read-only, so the progress report never blocks Cosmic Ray for long."""
    try:
        with contextlib.closing(sqlite3.connect(f'{session.as_uri()}?mode=ro', uri=True, timeout=1)) as database:
            return database.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
    except (sqlite3.Error, ValueError):
        return '?'


def meminfo():
    """The fields of /proc/meminfo in bytes, where the system has it (Linux does)."""
    with contextlib.suppress(OSError, ValueError, IndexError):
        fields = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
        return {name: int(value.split()[0]) * 1024 for name, value in fields.items()}
    return {}


def system_load():
    """Memory available, free swap and load, where the system reports them (Linux does)."""
    fields = meminfo()
    parts = [f'{name} {fields[name] / 2**30:.1f} GiB'
             for name in ('MemAvailable', 'SwapTotal', 'SwapFree') if name in fields]
    with contextlib.suppress(OSError, AttributeError):
        parts.append('load {:.1f} {:.1f} {:.1f}'.format(*os.getloadavg()))
    return '; '.join(parts)


def free_memory():
    """MemAvailable and SwapFree in bytes, where the system reports them (Linux does)."""
    fields = meminfo()
    return {name: fields[name] for name in ('MemAvailable', 'SwapFree') if name in fields}


def report_progress(workspace, workers, stop, measured):
    """Sample memory every SAMPLE_SECONDS, so that a peak of one mutant is not missed between reports.

    The lowest values of the whole run are left in measured."""
    next_report, lowest = time.monotonic() + PROGRESS_SECONDS, {}
    while not stop.wait(SAMPLE_SECONDS):
        for name, value in free_memory().items():
            lowest[name] = min(value, lowest.get(name, value))
            measured[name] = min(value, measured.get(name, value))
        if time.monotonic() < next_report:
            continue
        shares = [f'{count_rows(folder, "work_results")}/{count_rows(folder, "work_items")}'
                  for folder in (Path(workspace) / f'copy{worker}' / 'session.sqlite' for worker in range(workers))]
        low = ', '.join(f'{name} {value / 2**30:.1f} GiB' for name, value in lowest.items())
        now = system_load()
        log(f'mutants finished per share: {", ".join(shares)}' + (f'; now {now}' if now else '')
            + (f'; lowest since the last report: {low}' if low else ''))
        next_report, lowest = next_report + PROGRESS_SECONDS, {}


def memory_used(measured):
    """Peak memory where the system reports it: the largest single process of the run, and the
    lowest memory available and free swap of the machine. None where it cannot be measured."""
    largest = None
    with contextlib.suppress(ImportError):
        import resource
        # ru_maxrss of the children: kibibytes on Linux, bytes on macOS.
        scale = 1 if sys.platform == 'darwin' else 1024
        largest = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss * scale
    total = meminfo().get('MemTotal')

    def gib(value):
        return None if value is None else round(value / 2**30, 2)
    return {'largest_process_gib': gib(largest), 'memory_total_gib': gib(total),
            'lowest_memory_available_gib': gib(measured.get('MemAvailable')),
            'lowest_swap_free_gib': gib(measured.get('SwapFree'))}


def describe(item, result):
    mutation = item['mutations'][0]
    if result is None or result['worker_outcome'] != 'normal':
        raise SystemExit(f'A mutant did not run normally: {mutation} {result}')
    changed = [line for line in result['diff'].splitlines()
               if line[:1] in '+-' and line[:3] not in ('+++', '---')]
    return {'id': mutant_id(mutation['module_path'], mutation['operator_name'], mutation['occurrence']),
            'file': Path(mutation['module_path']).name, 'line': mutation['start_pos'][0],
            'operator': mutation['operator_name'].removeprefix('core/'),
            'occurrence': mutation['occurrence'], 'outcome': result['test_outcome'],
            # Cosmic Ray counts a mutant that exceeds the timeout as killed; such kills are counted apart.
            'timed_out': result['test_outcome'] == 'killed' and (result.get('output') or '').strip() == 'timeout',
            'original': ' '.join(line[1:].strip() for line in changed if line[0] == '-'),
            'mutant': ' '.join(line[1:].strip() for line in changed if line[0] == '+')}


def identity(mutant):
    return mutant['file'], mutant['original'], mutant['mutant']


def equivalence_problems(explained):
    """What is wrong with the records of equivalent_mutants.json; empty if nothing."""
    if not isinstance(explained, list) or not explained:
        return [f'{EQUIVALENT_MUTANTS.name} must be a non-empty list of records']
    problems, seen = [], set()
    for number, entry in enumerate(explained, 1):
        fields = ('file', 'original', 'mutant', 'reason')
        if not isinstance(entry, dict) or not all(isinstance(entry.get(name), str) and entry[name].strip()
                                                  for name in fields):
            problems.append(f'record {number} needs a non-empty file, original, mutant and reason: {entry!r:.200}')
        elif entry.get('category') not in CATEGORIES:
            problems.append(f'record {number} has no known category ({", ".join(CATEGORIES)}): {entry!r:.200}')
        elif identity(entry) in seen:
            problems.append(f'record {number} repeats an earlier record: {entry!r:.200}')
        else:
            seen.add(identity(entry))
    return problems


def summarize(mutants, explained):
    problems = equivalence_problems(explained)
    if problems:
        raise SystemExit(f'{len(problems)} records of {EQUIVALENT_MUTANTS.name} are invalid, such as {problems[0]}')
    survivors = [m for m in mutants if m['outcome'] == 'survived']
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
    import mutation_shards as shards
    parser = argparse.ArgumentParser(description='Mutation score of the calculation engine')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--report', type=Path, help='also write the full result to this JSON file')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as workspace:
        inventory = shards.build_inventory(list_mutants(workspace))
        record = shards.run_shard(inventory, 0, 1, options.workers, Path(workspace) / 'run')
    summary = shards.aggregate(inventory, [record], 1, shards.read_equivalence_records())
    shards.finish(summary, options.report)


if __name__ == '__main__':
    main()
