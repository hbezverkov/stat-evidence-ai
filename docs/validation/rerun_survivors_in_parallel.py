"""Run the unexplained survivors of a mutation report again, against the current tests.

Each worker copies the repository once, as run_mutation_tests.py does (without .git, __pycache__ and .venv), and
checks that the copy passes unmutated. Then, for each of its survivors, it writes the mutated line, runs the
mutation run's own test command (unittest discover -s tests -f, 30-second limit) and restores the line. Used in the
M3 risk-based round (D-126); the results are kept in mutation-results/m3-survivors-against-the-new-tests.json.

Usage: python docs/validation/rerun_survivors_in_parallel.py REPOSITORY REPORT OUTPUT WORKERS
REPORT is a JSON file with summary.unexplained_survivors, as mutate_m3_modules.py writes it.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

repository, report, output, workers = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
COMMAND = [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-f']
TIMEOUT = 30
survivors = json.loads(report.read_text(encoding='utf-8'))['summary']['unexplained_survivors']


def run_tests(folder):
    try:
        done = subprocess.run(COMMAND, cwd=folder, capture_output=True, text=True, timeout=TIMEOUT)
        return 'survived' if done.returncode == 0 else 'killed'
    except subprocess.TimeoutExpired:
        return 'killed_by_timeout'


def share(worker, workspace):
    folder = Path(workspace) / f'copy{worker}'
    shutil.copytree(repository, folder, ignore=shutil.ignore_patterns('.git', '__pycache__', '.venv'))
    if run_tests(folder) != 'survived':
        raise SystemExit(f'worker {worker}: the unmutated copy does not pass')
    results = []
    for survivor in survivors[worker::workers]:
        path = folder / survivor['id'].split('|')[0]  # the id begins with the file's path in the repository
        original = path.read_text(encoding='utf-8')
        lines = original.splitlines(keepends=True)
        line = lines[survivor['line'] - 1]
        assert line.strip() == survivor['original'].strip(), (survivor['id'], line)
        lines[survivor['line'] - 1] = line[:len(line) - len(line.lstrip())] + survivor['mutant'].strip() + '\n'
        path.write_text(''.join(lines), encoding='utf-8')
        try:
            outcome = run_tests(folder)
        finally:
            path.write_text(original, encoding='utf-8')
        results.append(dict(survivor, rerun=outcome))
    return results


if __name__ == '__main__':
    start = time.time()
    with tempfile.TemporaryDirectory() as workspace, ThreadPoolExecutor(workers) as pool:
        shares = list(pool.map(lambda worker: share(worker, workspace), range(workers)))
    results = sorted((r for s in shares for r in s), key=lambda r: (r['file'], r['line'], r['id']))
    counts = {}
    for r in results:
        counts[r['rerun']] = counts.get(r['rerun'], 0) + 1
    output.write_text(json.dumps(dict(report=report.name, survivors=len(results), outcomes=counts,
                                      seconds=round(time.time() - start, 1), results=results), indent=1),
                      encoding='utf-8')
    print(json.dumps(dict(survivors=len(results), outcomes=counts, seconds=round(time.time() - start, 1))))
