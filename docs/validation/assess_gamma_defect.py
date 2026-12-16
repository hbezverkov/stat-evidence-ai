"""Measure the defect of D-96 in an engine: the incomplete gamma function far below its centre, and the chi-square
quantiles whose search passes there.

Usage: python docs/validation/assess_gamma_defect.py [ENGINE_SCRIPTS]

ENGINE_SCRIPTS is the folder that holds the statevidence package; by default that of this repository. To measure
the engine before the correction, extract commit 207c4c1 into an empty folder (git archive 207c4c1 | tar -x -C
FOLDER) and pass FOLDER/.claude/skills/statistical-evidence/scripts.

- P(a, x) for a from 10 to 500 and x / a = 1e-1, 1e-2, ..., wherever the lower tail is at least 2.3e-308, against
  the 70-digit series of check_special_functions.py. Prints, for each a, from which x / a the relative difference
  exceeds 1e-12, the largest finite difference, and from which x / a the engine raises ValueError.
- The chi-square quantile of p = 1e-1, 1e-2, ..., 1e-300 for 19 to 1,000 degrees of freedom. Prints the largest p
  whose quantile the engine refuses with an error of the logarithm, as the engine before D-96 did.

Written at the M2 closure. It compares with no library, but imports check_special_functions.py, which needs
the libraries of validate_statistics.py.
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '.claude/skills/statistical-evidence/scripts'
sys.path.insert(0, str(ROOT / 'docs/validation'))
from check_special_functions import gamma_reference, relative  # noqa: E402

# check_special_functions.py has imported this repository's engine; the engine to measure replaces it.
for module in [name for name in sys.modules if name == 'statevidence' or name.startswith('statevidence.')]:
    del sys.modules[module]
sys.path.insert(0, str(ENGINE))
from statevidence.distributions import evaluate, incomplete_gamma  # noqa: E402

TOLERANCE = 1e-12


def gamma_scan():
    largest = 0.0
    for a in (10, 10.5, 12, 15, 20, 30, 50, 100, 500):
        above, finite, errors, points = [], 0.0, [], 0
        for exponent in range(1, 320):
            x = a * 10.0 ** -exponent
            expected = gamma_reference(a, x)[0]
            if float(expected) < 2.3e-308:  # beyond the normal doubles
                break
            points += 1
            try:
                difference = relative(incomplete_gamma(a, x)[0], expected)
            except ValueError:
                errors.append(exponent)
                continue
            finite = max(finite, difference)
            if difference > TOLERANCE:
                above.append(exponent)
        largest = max(largest, finite if not errors else math.inf)
        print(f'a = {a}: {points} points, x / a from 1e-1 to 1e-{points}; above {TOLERANCE:g} from x / a = '
              f'{f"1e-{min(above)}" if above else "-"} ({len(above)} points); largest finite difference '
              f'{finite:.2e}; ValueError from x / a = {f"1e-{min(errors)}" if errors else "-"} ({len(errors)} points)')
    return largest


def quantile_scan():
    refused_any = False
    for nu in (19, 20, 21, 25, 30, 40, 100, 1000):
        refused = []
        for exponent in range(1, 301):
            try:
                evaluate('chi_square', 'quantile', {'degrees_of_freedom': nu}, 10.0 ** -exponent)
            except ValueError as error:
                if 'argument' in str(error) or 'domain' in str(error):
                    refused.append(exponent)
        refused_any = refused_any or bool(refused)
        print(f'{nu} degrees of freedom: {len(refused)} of 300 quantiles refused'
              + (f', from p = 1e-{min(refused)} down' if refused else ''))
    return refused_any


def main():
    import statevidence.distributions
    print(f'Engine: {Path(statevidence.distributions.__file__).parents[1]}')
    largest = gamma_scan()
    refused = quantile_scan()
    print(f'Largest relative difference: {largest:.2e}; quantiles refused: {"yes" if refused else "none"}')
    return 1 if largest > TOLERANCE or refused else 0


if __name__ == '__main__':
    sys.exit(main())
