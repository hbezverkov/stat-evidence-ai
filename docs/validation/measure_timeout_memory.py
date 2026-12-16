"""Peak memory of each mutant that a mutation run killed by its 30-second limit (D-101).

Usage: python docs/validation/measure_timeout_memory.py TREE REPORT WORK OUTPUT [SLOT SLOTS]

TREE is a full copy of a commit (git archive), REPORT a report of run_mutation_tests.py
with killed_by_timeout_mutants. Each mutant is applied to a fresh copy of TREE in WORK and
the suite runs as Cosmic Ray runs it, from the copy's root, with STATEVIDENCE_REQUIRE_EXCEL=1,
for at most 30 seconds. Every 0.2 s the whole process tree is sampled (a virtual
environment's python.exe is a launcher that starts the interpreter as its child, and some
tests start the engine as a process): the largest peak private memory of one process, and
the largest total private memory of the tree at one moment. A tree above 10 GiB is stopped.
SLOT of SLOTS takes every SLOTS-th mutant, so that two copies can run side by side.

Used at the M2 closure, after CI run 27's mutation job was stopped by its time limit, on the
81 timeout mutants of mutation-results/m2-final-local.json and the files of commit 207c4c1;
the result is kept as mutation-results/timeout-mutants-memory-207c4c1.json. Windows only:
the memory is read with GetProcessMemoryInfo. A faster processor computes more in 30
seconds, so a slower one, such as a CI runner's, can reach less memory.
"""
import ctypes, ctypes.wintypes as w, json, os, shutil, subprocess, sys, time, pathlib


class Counters(ctypes.Structure):
    _fields_ = [('cb', w.DWORD), ('PageFaultCount', w.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                ('WorkingSetSize', ctypes.c_size_t), ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                ('QuotaPagedPoolUsage', ctypes.c_size_t), ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                ('QuotaNonPagedPoolUsage', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t),
                ('PeakPagefileUsage', ctypes.c_size_t), ('PrivateUsage', ctypes.c_size_t)]


class Entry(ctypes.Structure):
    _fields_ = [('dwSize', w.DWORD), ('cntUsage', w.DWORD), ('th32ProcessID', w.DWORD),
                ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', w.DWORD), ('cntThreads', w.DWORD),
                ('th32ParentProcessID', w.DWORD), ('pcPriClassBase', ctypes.c_long), ('dwFlags', w.DWORD),
                ('szExeFile', ctypes.c_wchar * 260)]


kernel32, psapi = ctypes.WinDLL('kernel32', use_last_error=True), ctypes.WinDLL('psapi', use_last_error=True)
kernel32.OpenProcess.restype = w.HANDLE
kernel32.CreateToolhelp32Snapshot.restype = w.HANDLE


def tree(root):
    snapshot = kernel32.CreateToolhelp32Snapshot(0x2, 0)
    children = {}
    try:
        entry = Entry(); entry.dwSize = ctypes.sizeof(entry)
        more = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            children.setdefault(entry.th32ParentProcessID, []).append(entry.th32ProcessID)
            more = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    found, pending = [], [root]
    while pending:
        pid = pending.pop()
        found.append(pid)
        pending += [child for child in children.get(pid, []) if child not in found]
    return found


def counters(pid):
    handle = kernel32.OpenProcess(0x1000 | 0x0010, False, pid)
    if not handle:
        return None
    try:
        c = Counters(); c.cb = ctypes.sizeof(c)
        return c if psapi.GetProcessMemoryInfo(handle, ctypes.byref(c), c.cb) else None
    finally:
        kernel32.CloseHandle(handle)


tree_path, report, work, output = map(pathlib.Path, sys.argv[1:5])
slot, slots = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, 1)
engine = '.claude/skills/statistical-evidence/scripts/statevidence'
mutants = json.loads(report.read_text(encoding='utf-8'))['killed_by_timeout_mutants'][slot::slots]
environment = dict(os.environ, STATEVIDENCE_REQUIRE_EXCEL='1', PYTHONDONTWRITEBYTECODE='1')
cap, results, copy = 10 * 2**30, [], work / f'copy{slot}'
for number, m in enumerate(mutants):
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(tree_path, copy)
    path = copy / engine / m['file']
    lines = path.read_text(encoding='utf-8').splitlines(keepends=True)
    line = lines[m['line'] - 1]
    assert line.strip() == m['original'].strip(), (m, line)
    lines[m['line'] - 1] = line[:len(line) - len(line.lstrip())] + m['mutant'].strip() + '\n'
    path.write_text(''.join(lines), encoding='utf-8')
    start = time.time()
    process = subprocess.Popen([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-f'], cwd=copy,
                               env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    peak_one = peak_tree = processes = 0
    ending = 'timeout'
    while True:
        sampled = [c for c in map(counters, tree(process.pid)) if c]
        processes = max(processes, len(sampled))
        peak_one = max([peak_one] + [c.PeakPagefileUsage for c in sampled])
        peak_tree = max(peak_tree, sum(c.PrivateUsage for c in sampled))
        if process.poll() is not None:
            ending = f'exit {process.returncode}'
            break
        if peak_tree > cap:
            ending = 'stopped above 10 GiB'
            break
        if time.time() - start > 30:
            break
        time.sleep(0.2)
    if process.poll() is None:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(process.pid)], capture_output=True)
        process.wait()
    seconds = round(time.time() - start, 1)
    results.append(dict(file=m['file'], line=m['line'], original=m['original'], mutant=m['mutant'], ending=ending,
                        seconds=seconds, peak_one_process_mib=round(peak_one / 2**20),
                        peak_tree_mib=round(peak_tree / 2**20), most_processes=processes))
    print(number, m['file'], m['line'], ending, seconds, round(peak_one / 2**20), round(peak_tree / 2**20), 'MiB',
          processes, flush=True)
    output.write_text(json.dumps(results, indent=1), encoding='utf-8')
shutil.rmtree(copy, ignore_errors=True)
