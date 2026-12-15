"""Measure the time and peak memory of the data quality profile on synthetic files at and beyond its limits.

Usage, from the repository root:
    python docs/validation/measure_profile.py [KIND ...]

Without KIND, every kind is measured. Each file is written in one process and profiled in a fresh one, so
that the peak memory belongs to the profile alone. The CSV files and the workbooks built to exhaust memory
need only the standard library; the realistic workbooks are written with openpyxl, which must be installed
(requirements/excel.txt). Results are printed as a Markdown table. The numbers depend on the machine and
vary from run to run; compare only runs made one after the other on the same machine.
"""
import csv
import json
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
# A styles part of identical elements compresses so well that the compression ratio limit refuses it before
# it is read (styles_default_limits). These kinds lift that limit, to measure the element limit alone.
RATIO_LIFTED = ('styles_at_element_limit', 'styles_beyond_element_limit', 'all_limits_at_once')
KINDS = [*CSV_KINDS, *WORKBOOK_KINDS, *BUILT_KINDS]


def write(kind, path):
    rng = random.Random(1)
    if kind in CSV_KINDS:
        columns, records, cell = CSV_KINDS[kind]
        with open(path, 'w', newline='', encoding='utf-8') as handle:
            out = csv.writer(handle)
            out.writerow([f'c{i}' for i in range(columns)])
            for n in range(records):
                out.writerow([cell(rng, n, i) for i in range(columns)])
    elif kind in WORKBOOK_KINDS:
        from openpyxl import Workbook
        columns, records, cell = WORKBOOK_KINDS[kind]
        book = Workbook(write_only=True)
        sheet = book.create_sheet('data')
        sheet.append([f'c{i}' for i in range(columns)])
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
    lifted = Path(path).stem in RATIO_LIFTED
    limits = LIMITS._replace(max_compression_ratio=10 ** 9) if lifted else LIMITS
    before = peak_mib()
    start = time.perf_counter()
    report = profile_file(Path(path), limits=limits)
    seconds = time.perf_counter() - start
    table, rejection = report['table'] or {}, report['rejection']
    print(json.dumps(dict(seconds=round(seconds, 1), peak_mib=round(peak_mib()), before_mib=round(before),
                          records=table.get('records'), columns=table.get('columns'), status=report['status'],
                          rejection=rejection and rejection['code'])))


def run(kind, folder):
    path = folder / (kind + ('.csv' if kind in CSV_KINDS else '.xlsx'))
    subprocess.run([sys.executable, '-B', __file__, '--write', kind, str(path)], check=True)
    result = subprocess.run([sys.executable, '-B', __file__, '--measure', str(path)], check=True,
                            capture_output=True, text=True)
    measured = json.loads(result.stdout)
    measured['mib'] = round(path.stat().st_size / 2 ** 20, 2)
    path.unlink()
    return measured


def main(arguments):
    sys.stdout.reconfigure(encoding='utf-8')
    if arguments[:1] == ['--write']:
        return write(arguments[1], arguments[2])
    if arguments[:1] == ['--measure']:
        return measure(arguments[1])
    unknown = set(arguments) - set(KINDS)
    if unknown:
        raise SystemExit(f'Unknown kinds: {", ".join(sorted(unknown))}; use {", ".join(KINDS)}')
    print('| File | Size (MiB) | Records × columns | Status or rejection | Time (s) | Peak memory (MiB) |')
    print('|---|---|---|---|---|---|')
    with tempfile.TemporaryDirectory() as folder:
        for kind in arguments or KINDS:
            m = run(kind, Path(folder))
            shape = f'{m["records"]:,} × {m["columns"]:,}' if m['records'] is not None else '–'
            name = f'{kind} (compression ratio limit lifted)' if kind in RATIO_LIFTED else kind
            print(f'| {name} | {m["mib"]} | {shape} | {m["rejection"] or m["status"]} | {m["seconds"]} | '
                  f'{m["peak_mib"]} |', flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
