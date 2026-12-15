"""Measure the surviving mutants of the far-tail switches (D-89) and of the binomial tie tolerance exactly at their
thresholds, the only points where a change from > to >= or from < to <= can act.

Usage: python docs/validation/assess_switch_thresholds.py MUTATION_REPORT_JSON [INDEX ...]

The indexes are those of the report's unexplained survivors; by default the six of the final M2 run (D-96). Prints
one line per mutant with the number of changed results, the largest relative difference and the test decisions at
0.1, 0.05, 0.01 and 0.001 that changed. Needs SciPy, as assess_surviving_mutants.py does.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assess_surviving_mutants as assess  # noqa: E402

DEFAULT = (44, 20, 48, 27, 42, 59)


def calls():
    found = []
    for nu in (0.5, 1, 3, 30, 1e6):
        for function in ('cumulative_probability', 'upper_tail_probability'):
            for x in (1e150, -1e150):
                found.append(['evaluate', 't', function, {'degrees_of_freedom': nu}, x])
            found.append(['evaluate', 'chi_square', function, {'degrees_of_freedom': nu}, 1e-300])
    for d1, d2 in ((0.5, 0.5), (1, 1), (2, 30), (30, 2), (1e6, 1e6), (1, 1e6), (1e6, 1)):
        parameters = {'numerator_degrees_of_freedom': d1, 'denominator_degrees_of_freedom': d2}
        for ratio in (1e300, 1e-300):
            for function in ('cumulative_probability', 'upper_tail_probability'):
                found.append(['evaluate', 'f', function, parameters, ratio * d2 / d1])
    for n in (5, 10, 1001, 9999):
        for q in (0.25, 0.5, 0.75):
            for function in ('quantile', 'upper_quantile'):
                found.append(['evaluate', 'binomial', function, {'trials': n, 'probability': 0.5}, q])
    return found


def main():
    survivors = json.load(open(sys.argv[1], encoding='utf-8'))['unexplained_survivors']
    indexes = [int(i) for i in sys.argv[2:]] or DEFAULT
    work = Path(tempfile.mkdtemp(prefix='thresholds-'))
    calls_list = calls()
    path = work / 'calls.json'
    path.write_text(json.dumps(calls_list), encoding='utf-8')
    base = assess.run(assess.SCRIPTS, path, work / 'base.json', 300)
    for index in indexes:
        folder = work / f'm{index}'
        assess.mutated_copy(survivors[index], folder)
        outcome = assess.run(folder, path, work / f'm{index}.json', 300)
        summary = assess.compare(calls_list, base['results'], outcome['results'])
        print(json.dumps(dict(index=index, line=survivors[index]['line'], changed=summary['changed'],
                              largest=summary['largest'], errors=len(summary['errors']),
                              decisions_changed=summary['decisions_changed'])))
    print(f'{len(calls_list)} calls')
    shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    main()
