"""Apply each unexplained survivor of a mutation report to a fresh copy of the engine and the tests, and run
tests/test_distributions.py against it.

Usage: python docs/validation/rerun_survivors.py REPOSITORY REPORT WORK_FOLDER

Used at the M2 closure, after one test of test_distributions.py was extended and one added for D-96, to see whether
they kill any survivor of the full run at the closure (mutation-results/closure-full-run.json). Only
test_distributions.py changed, so a survivor of the full run can only be killed by it. Writes rerun.json to
WORK_FOLDER; the result is kept as mutation-results/closure-survivors-against-the-extended-tests.json.
"""
import json, shutil, subprocess, sys, time, pathlib
repo, report, work = map(pathlib.Path, sys.argv[1:4])
engine = '.claude/skills/statistical-evidence/scripts/statevidence'
survivors = json.loads(report.read_text(encoding='utf-8'))['unexplained_survivors']
results = []
for number, s in enumerate(survivors):
    copy = work / f'm{number}'
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(repo / '.claude', copy / '.claude')
    shutil.copytree(repo / 'tests', copy / 'tests')
    path = copy / engine / s['file']
    lines = path.read_text(encoding='utf-8').splitlines(keepends=True)
    line = lines[s['line'] - 1]
    assert line.strip() == s['original'].strip(), (s, line)
    lines[s['line'] - 1] = line[:len(line) - len(line.lstrip())] + s['mutant'].strip() + '\n'
    path.write_text(''.join(lines), encoding='utf-8')
    start = time.time()
    try:
        done = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'test_distributions'], cwd=copy / 'tests',
                              capture_output=True, text=True, timeout=120)
        outcome = 'survived' if done.returncode == 0 else 'killed'
        detail = '' if done.returncode == 0 else [l for l in done.stderr.splitlines() if l.startswith(('FAIL:', 'ERROR:'))][:3]
    except subprocess.TimeoutExpired:
        outcome, detail = 'timeout', ''
    results.append(dict(s, rerun=outcome, seconds=round(time.time() - start, 1), detail=detail))
    shutil.rmtree(copy, ignore_errors=True)
    print(number, s['file'], s['line'], outcome, round(time.time() - start, 1), detail, flush=True)
(work / 'rerun.json').write_text(json.dumps(results, indent=1), encoding='utf-8')
print('killed', sum(r['rerun'] == 'killed' for r in results), 'survived', sum(r['rerun'] == 'survived' for r in results),
      'timeout', sum(r['rerun'] == 'timeout' for r in results))
