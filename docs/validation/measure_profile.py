"""Measure the time and peak memory of the data quality profile and of the exploratory analysis on synthetic
files, at and beyond the limits, and the time of the slowest distribution values.

Usage, from the repository root:
    python docs/validation/measure_profile.py [KIND ...]
    python docs/validation/measure_profile.py --concurrent N KIND

Without KIND, every kind is measured. The kinds starting with explore_ run the exploratory analysis with
declared roles; the others run the profile. distributions times single values, without a file.
--concurrent starts N processes at once on the same file, to see how they share the machine. Each file is written in one process and profiled in a fresh one, so
that the peak memory belongs to the profile alone. The CSV files and the workbooks built to exhaust memory
need only the standard library; the realistic workbooks are written with openpyxl, which must be installed
(requirements/excel.txt). Results are printed as a Markdown table. The numbers depend on the machine and
vary from run to run; compare only runs made one after the other on the same machine.
"""
import csv
import json
import os
import platform
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / '.claude' / 'skills' / 'statistical-evidence' / 'scripts'
TESTS = ROOT / 'tests'

CSV_KINDS = {  # columns, records, cell(random, record, column)
    'numbers': (4, 499_999, lambda r, n, i: f'{r.uniform(0, 1e4):.2f}'),
    'distinct_text': (4, 290_000, lambda r, n, i: f'id{n}-{i}-{r.random():.6f}'),
    'many_columns': (1000, 1_999, lambda r, n, i: str(r.randint(0, 99))),
    'mixed': (8, 249_999, lambda r, n, i: r.choice(['', 'NA', '12', '1,5', '05/03/2024', 'abc', '=1+2', ' x ',
                                                    'a@b.co', f'v{n}'])),
}
WORKBOOK_KINDS = {  # written with openpyxl
    'workbook_numbers': (4, 499_999, lambda r, n, i: round(r.uniform(0, 1e4), 2)),
    'workbook_distinct_text': (4, 290_000, lambda r, n, i: f'id{n}-{i}-{r.random():.6f}'),
    'workbook_many_columns': (1000, 1_999, lambda r, n, i: r.randint(0, 99)),
}
BUILT_KINDS = {  # written from hand-made XML: what the limits on the reader of workbooks allow or refuse
    'styles_default_limits': ('styles', 499_900),
    'styles_at_element_limit': ('styles', 499_900),
    'styles_beyond_element_limit': ('styles', 800_000),
    'shared_strings_at_limit': ('strings', 2_000_000),
    'shared_strings_beyond_limit': ('strings', 2_000_001),
    'all_limits_at_once': ('combined', 499_900),
}


def sales_cell(groups):
    """A table of six columns: an identifier, two categories, two measurements and an outcome. Numbers are
    Python numbers, so that a workbook stores them as numbers; a CSV file writes their text."""
    def cell(r, n, i):
        return (f'C{n:07d}', f'R{r.randrange(groups):02d}', r.choice('ABC'), round(r.lognormvariate(3, 1), 2),
                r.randint(0, 30), r.choice(('yes', 'no')))[i]
    return cell


def sparse_cell(r, n, i):
    """About 60 percent of the cells are empty or a missing-value code."""
    draw = r.random()
    return '' if draw < 0.3 else 'NA' if draw < 0.45 else '-99' if draw < 0.6 else f'{r.gauss(50, 10):.1f}'


SALES_COLUMNS = ['id', 'region', 'segment', 'spend', 'visits', 'converted']
SALES_ROLES = dict(zip(SALES_COLUMNS, ('identifier', 'category', 'category', 'measurement', 'measurement',
                                       'outcome')))
ANALYSIS_KINDS = {  # columns, records, cell, header or None for c0, c1, ...; the options of the analysis
    'explore_small': (6, 100, sales_cell(5), SALES_COLUMNS, dict(roles=SALES_ROLES)),
    'explore_medium': (6, 10_000, sales_cell(5), SALES_COLUMNS, dict(roles=SALES_ROLES)),
    'explore_large': (6, 333_332, sales_cell(5), SALES_COLUMNS, dict(roles=SALES_ROLES)),
    'explore_wide': (1000, 1_999, lambda r, n, i: r.randint(0, 99), None,
                     dict(roles={f'c{i}': 'measurement' for i in range(1000)})),
    'explore_high_cardinality': (4, 290_000, lambda r, n, i: f'id{n}-{i}-{r.random():.6f}', None,
                                 dict(roles={f'c{i}': 'category' for i in range(4)})),
    'explore_grouped': (6, 333_332, sales_cell(50), SALES_COLUMNS, dict(roles=SALES_ROLES, group_by='region')),
    'explore_missing_heavy': (8, 249_999, sparse_cell, None,
                              dict(roles={f'c{i}': 'measurement' for i in range(8)},
                                   missing_codes_all_columns=['NA', '-99'])),
    'explore_workbook': (6, 333_332, sales_cell(5), SALES_COLUMNS, dict(roles=SALES_ROLES)),
}
WORKBOOK_ANALYSIS = ('explore_workbook',)
# Statistical inference (M3) on the large sales table: three analyses of columns, with the confirmations that let
# each be reported, so that the whole computation is measured.
INFERENCE_ANALYSES = [
    dict(method='one_mean', column='spend', null_value=30, independence_confirmed=True, outliers_reviewed=True),
    dict(method='two_means', column='spend', group_column='segment', groups=['A', 'B'], null_value=0,
         independence_confirmed=True, outliers_reviewed=True),
    dict(method='paired_means', columns=['spend', 'visits'], null_value=0, independence_confirmed=True,
         outliers_reviewed=True)]
INFERENCE_KINDS = {
    'infer_large': (6, 333_332, sales_cell(5), SALES_COLUMNS,
                    dict(roles=SALES_ROLES, number_format='decimal_point', analyses=INFERENCE_ANALYSES)),
}
ANALYSIS_KINDS.update(INFERENCE_KINDS)
# The slowest values of the validation grid (docs/validation/validate_statistics.py), and common ones.
DISTRIBUTION_CALLS = (
    ('normal', 'quantile', {}, 0.975),
    ('t', 'upper_quantile', {'degrees_of_freedom': 10}, 0.025),
    ('t', 'cumulative_probability', {'degrees_of_freedom': 1_000_000}, -30),
    ('chi_square', 'upper_quantile', {'degrees_of_freedom': 1_000_000}, 1e-10),
    ('f', 'upper_quantile', {'numerator_degrees_of_freedom': 1000, 'denominator_degrees_of_freedom': 1000}, 1e-10),
    ('f', 'upper_tail_probability', {'numerator_degrees_of_freedom': 1_000_000,
                                     'denominator_degrees_of_freedom': 1_000_000}, 1.001),
    ('binomial', 'cumulative_probability', {'trials': 1_000_000, 'probability': 0.3}, 300_000),
    ('binomial', 'quantile', {'trials': 1_000_000, 'probability': 0.5}, 0.999),
)
# A styles part of identical elements compresses so well that the compression ratio limit refuses it before
# it is read (styles_default_limits). These kinds lift that limit, to measure the element limit alone.
RATIO_LIFTED = ('styles_at_element_limit', 'styles_beyond_element_limit', 'all_limits_at_once')
KINDS = [*CSV_KINDS, *WORKBOOK_KINDS, *BUILT_KINDS, *ANALYSIS_KINDS, 'distributions']


def write(kind, path):
    rng = random.Random(1)
    header = None
    if kind in ANALYSIS_KINDS:
        columns, records, cell, header, _ = ANALYSIS_KINDS[kind]
    if kind in CSV_KINDS or (kind in ANALYSIS_KINDS and kind not in WORKBOOK_ANALYSIS):
        columns, records, cell = CSV_KINDS.get(kind) or (columns, records, cell)
        with open(path, 'w', newline='', encoding='utf-8') as handle:
            out = csv.writer(handle)
            out.writerow(header or [f'c{i}' for i in range(columns)])
            for n in range(records):
                out.writerow([cell(rng, n, i) for i in range(columns)])
    elif kind in WORKBOOK_KINDS or kind in WORKBOOK_ANALYSIS:
        from openpyxl import Workbook
        columns, records, cell = WORKBOOK_KINDS.get(kind) or (columns, records, cell)
        book = Workbook(write_only=True)
        sheet = book.create_sheet('data')
        sheet.append(header or [f'c{i}' for i in range(columns)])
        for n in range(records):
            sheet.append([cell(rng, n, i) for i in range(columns)])
        book.save(path)
    else:
        sys.path.insert(0, str(TESTS))
        import workbook_files as files
        part, count = BUILT_KINDS[kind]
        grid = files.sheet(files.row(1, files.text('A1', 'x')), files.row(2, files.number('A2', '1')))
        if part in ('styles', 'combined'):
            styles = f'<styleSheet xmlns="{files.MAIN}"><cellXfs>' + '<xf/>' * count + '</cellXfs></styleSheet>'
            data = files.workbook(('Data', grid), extra={'xl/styles.xml': styles})
        if part == 'combined':  # 2,000,000 distinct shared strings in 500,000 rows of 4 cells, and the styles
            columns, rows = 4, 500_000
            items = ''.join(f'<si><t>{n:010d}</t></si>' for n in range(columns * rows))
            strings = f'<sst xmlns="{files.MAIN}">{items}</sst>'
            cells = (''.join(f'<c r="{letter}{r}" t="s"><v>{(r - 1) * columns + c}</v></c>'
                             for c, letter in enumerate('ABCD')) for r in range(1, rows + 1))
            grid = f'<worksheet xmlns="{files.MAIN}"><sheetData>' + ''.join(
                f'<row r="{r}">{row}</row>' for r, row in enumerate(cells, 1)) + '</sheetData></worksheet>'
            data = files.workbook(('Data', grid), strings=strings, extra={'xl/styles.xml': styles})
        elif part == 'strings':
            items = '<si><t>aaaaaaaaaa</t></si>' * count
            strings = f'<sst xmlns="{files.MAIN}" count="{count}" uniqueCount="{count}">{items}</sst>'
            grid = files.sheet(files.row(1, files.shared('A1', 0)), files.row(2, files.shared('A2', count - 1)))
            data = files.workbook(('Data', grid), strings=strings)
        Path(path).write_bytes(data)


def peak_mib():
    """The peak memory of this process: the peak working set on Windows, the maximum resident set elsewhere."""
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                        ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                        *((name, ctypes.c_size_t) for name in ('a', 'b', 'c', 'd', 'e', 'f'))]
        process = ctypes.windll.kernel32.GetCurrentProcess
        process.restype = wintypes.HANDLE
        counters = Counters(cb=ctypes.sizeof(Counters))
        ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        if not ctypes.windll.psapi.GetProcessMemoryInfo(process(), ctypes.byref(counters), counters.cb):
            raise OSError('GetProcessMemoryInfo failed')
        return counters.PeakWorkingSetSize / 2 ** 20
    import resource
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / 2 ** 20 if sys.platform == 'darwin' else peak / 2 ** 10


def measure(path):
    sys.path.insert(0, str(ENGINE))
    from statevidence.data_quality import LIMITS, profile_file
    kind = Path(path).stem
    if kind in INFERENCE_KINDS:
        from statevidence.inference import infer_file
    elif kind in ANALYSIS_KINDS:  # imported only here, so that a profile is measured as in M1
        from statevidence.exploration import explore_file
    lifted = kind in RATIO_LIFTED
    limits = LIMITS._replace(max_compression_ratio=10 ** 9) if lifted else LIMITS
    before = peak_mib()
    start = time.perf_counter()
    if kind in INFERENCE_KINDS:
        result = infer_file(Path(path), limits=limits, **ANALYSIS_KINDS[kind][4])
        report = result['data_quality']
        status = f"{result['status']}: {', '.join(item['status'] for item in result['results'])}"
    elif kind in ANALYSIS_KINDS:
        result = explore_file(Path(path), limits=limits, **ANALYSIS_KINDS[kind][4])
        report = result['data_quality']
        status = f"{result['status']} (profile: {report['status']})"
    else:
        report = profile_file(Path(path), limits=limits)
        status = report['status']
    seconds = time.perf_counter() - start
    table, rejection = report['table'] or {}, report['rejection']
    print(json.dumps(dict(seconds=round(seconds, 2), peak_mib=round(peak_mib()), before_mib=round(before),
                          records=table.get('records'), columns=table.get('columns'), status=status,
                          rejection=rejection and rejection['code'])))


def measure_distributions():
    """The time of each value in milliseconds: the first call, and the best of five calls."""
    sys.path.insert(0, str(ENGINE))
    from statevidence.distributions import evaluate
    rows = []
    for name, function, parameters, value in DISTRIBUTION_CALLS:
        times = []
        for _ in range(5):
            start = time.perf_counter()
            result = evaluate(name, function, parameters, value)['result']
            times.append(time.perf_counter() - start)
        rows.append(dict(call=f'{name} {function} {parameters or ""} at {value}', result=result,
                         first=round(times[0] * 1000, 2), best=round(min(times) * 1000, 2)))
    print(json.dumps(rows))


def environment():
    versions = {}
    for package in ('openpyxl', 'defusedxml'):
        try:
            versions[package] = __import__(package).__version__
        except ImportError:
            versions[package] = 'not installed'
    return (f'Python {platform.python_version()} on {platform.platform()}, {platform.processor() or platform.machine()}, '
            f'{os.cpu_count()} logical processors; ' + ', '.join(f'{k} {v}' for k, v in versions.items()))


def file_for(kind, folder):
    return folder / (kind + ('.csv' if kind in CSV_KINDS or (kind in ANALYSIS_KINDS and kind not in WORKBOOK_ANALYSIS)
                             else '.xlsx'))


def run(kind, folder):
    path = file_for(kind, folder)
    subprocess.run([sys.executable, '-B', __file__, '--write', kind, str(path)], check=True)
    result = subprocess.run([sys.executable, '-B', __file__, '--measure', str(path)], check=True,
                            capture_output=True, text=True)
    measured = json.loads(result.stdout)
    measured['mib'] = round(path.stat().st_size / 2 ** 20, 2)
    path.unlink()
    return measured


def concurrent(count, kind):
    """count processes analyse the same file at once; each reports its own time and peak."""
    with tempfile.TemporaryDirectory() as folder:
        path = file_for(kind, Path(folder))
        subprocess.run([sys.executable, '-B', __file__, '--write', kind, str(path)], check=True)
        start = time.perf_counter()
        processes = [subprocess.Popen([sys.executable, '-B', __file__, '--measure', str(path)],
                                      stdout=subprocess.PIPE, text=True) for _ in range(count)]
        results = [json.loads(process.communicate()[0]) for process in processes]
        wall = time.perf_counter() - start
    print(f'| {kind} | {count} | {wall:.1f} | {", ".join(str(r["seconds"]) for r in results)} | '
          f'{", ".join(str(r["peak_mib"]) for r in results)} |')


def main(arguments):
    sys.stdout.reconfigure(encoding='utf-8')
    if arguments[:1] == ['--write']:
        return write(arguments[1], arguments[2])
    if arguments[:1] == ['--measure']:
        return measure(arguments[1])
    if arguments[:1] == ['--measure-distributions']:
        return measure_distributions()
    print(environment())
    if arguments[:1] == ['--concurrent']:
        print('| File | Processes | Wall time (s) | Time of each (s) | Peak of each (MiB) |\n|---|---|---|---|---|')
        return concurrent(int(arguments[1]), arguments[2])
    unknown = set(arguments) - set(KINDS)
    if unknown:
        raise SystemExit(f'Unknown kinds: {", ".join(sorted(unknown))}; use {", ".join(KINDS)}')
    print('| File | Size (MiB) | Records × columns | Status or rejection | Time (s) | Peak memory (MiB) |')
    print('|---|---|---|---|---|---|')
    with tempfile.TemporaryDirectory() as folder:
        for kind in arguments or KINDS:
            if kind == 'distributions':
                result = subprocess.run([sys.executable, '-B', __file__, '--measure-distributions'], check=True,
                                        capture_output=True, text=True)
                for row in json.loads(result.stdout):
                    print(f'| {row["call"]} | – | – | {row["result"]!r} | first {row["first"]} ms, '
                          f'best {row["best"]} ms | – |')
                continue
            m = run(kind, Path(folder))
            shape = f'{m["records"]:,} × {m["columns"]:,}' if m['records'] is not None else '–'
            name = f'{kind} (compression ratio limit lifted)' if kind in RATIO_LIFTED else kind
            print(f'| {name} | {m["mib"]} | {shape} | {m["rejection"] or m["status"]} | {m["seconds"]} | '
                  f'{m["peak_mib"]} |', flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
