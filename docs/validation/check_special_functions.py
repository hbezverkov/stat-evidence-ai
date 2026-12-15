"""Check the engine's incomplete gamma and beta functions against references that use no library, outside the
validated grid of validate_statistics.py: around the switch to Stirling's series at a = 10 (STIRLING_FROM), and
far below the centre of the gamma function, down to x / a = 1e-22.

Usage: python docs/validation/check_special_functions.py

- Gamma: P(a, x) = x^a e^-x / Gamma(a + 1) * sum_n x^n / ((a + 1)...(a + n)) (DLMF 8.7.1), summed in 90-digit
  decimal arithmetic, with ln Gamma from Stirling's series after a shift of 40 (DLMF 5.11.1).
- Beta: for whole a and b, I_x(a, b) = P(Binomial(a + b - 1, x) >= a) (DLMF 8.17.5), summed in exact fractions.

Each point is compared in relative terms; a reference that is 0 as a double is skipped for that tail. Far below
the centre, only the lower tail is compared (the upper one is 1), and only where it is above 1e-300: below that a
double has fewer digits. The reference's ln Gamma is accurate to about 1e-49, which is why no upper tail far
smaller than that is checked. The exit status is 1 when a difference exceeds 1e-12, the tolerance of
validate_statistics.py, or when the engine raises an exception. Written at the M2 closure, when the
mutants of STIRLING_FROM revealed a loss of accuracy far below the centre of the gamma function (D-96).
"""
import math
import sys
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.claude/skills/statistical-evidence/scripts'))
sys.path.insert(0, str(ROOT / 'docs/validation'))
from statevidence.distributions import incomplete_beta, incomplete_gamma  # noqa: E402
from validate_statistics import EXACT_TOLERANCE, bernoulli, decimal_pi  # noqa: E402

DIGITS = 70


def ln_gamma(z):
    """ln Gamma(z) for z > 0: shift by 40, then Stirling's series (DLMF 5.11.1) with 19 terms."""
    with localcontext() as context:
        context.prec = DIGITS + 20
        z, shift, n = Decimal(z), Decimal(0), 40
        for k in range(n):
            shift += (z + k).ln()
        w = z + n
        total = (w - Decimal('0.5')) * w.ln() - w + (2 * decimal_pi(DIGITS + 20)).ln() / 2
        numbers = bernoulli(42)
        for k in range(1, 20):
            coefficient = numbers[2 * k] / (2 * k * (2 * k - 1))
            total += Decimal(coefficient.numerator) / Decimal(coefficient.denominator) / w ** (2 * k - 1)
        return total - shift


def gamma_reference(a, x):
    with localcontext() as context:
        context.prec = DIGITS + 20 + int(x / 2.3)
        a, x = Decimal(a), Decimal(x)
        term = total = Decimal(1)
        n = 0
        while term > total * Decimal(10) ** -(DIGITS + 5):
            n += 1
            term = term * x / (a + n)
            total += term
        lower = (a * x.ln() - x - ln_gamma(a + 1)).exp() * total
        return lower, 1 - lower


def beta_reference(a, b, x):
    n, x = a + b - 1, Fraction(x)
    terms = [math.comb(n, j) * x ** j * (1 - x) ** (n - j) for j in range(n + 1)]
    return sum(terms[a:]), sum(terms[:a])


def relative(computed, expected):
    expected = float(expected)
    if expected == 0:
        return 0.0
    return abs(computed - expected) / abs(expected)


def gamma_rows():
    for a in (5, 6, 7.5, 8, 9, 9.5, 9.9, 9.99, 9.999, 10, 10.001, 10.01, 10.1, 10.5, 11, 12.5, 14, 15):
        for x in (1e-5, 0.01, 0.5, 1, a / 2, a - 1, a, a + 0.5, a + 1, a + 1.5, a + 3, 2 * a, 3 * a, 5 * a):
            computed, expected = incomplete_gamma(a, x), gamma_reference(a, x)
            yield max(map(relative, computed, expected)), f'gamma a={a} x={x}'


def far_below_rows():
    """P(a, x) for x / a from 1e-4 to 1e-22, where the lower tail is above 1e-300. Before D-96 the engine formed
    log(x / a) as log(1 + (x - a) / a): it lost accuracy from x / a of about 1e-4 and raised ValueError once the
    sum was -1, near x / a = 1e-16."""
    for a in (10, 10.5, 12, 15, 20, 30, 50, 100):
        for exponent in range(4, 23, 2):
            x = a * 10.0 ** -exponent
            expected = gamma_reference(a, x)[0]
            if expected < Decimal('1e-300'):
                continue
            try:
                computed = incomplete_gamma(a, x)[0]
            except Exception as error:
                yield math.inf, f'gamma a={a} x={x!r}: {type(error).__name__}'
                continue
            yield relative(computed, expected), f'gamma a={a} x={x!r}'


def beta_rows():
    sizes = (1, 2, 5, 9, 10, 11, 15, 30, 60)
    for a in sizes:
        for b in sizes:
            centre = (a + 1) / (a + b + 2)
            for x in (1e-30, 1e-10, 1e-5, 0.01, centre * 0.999, centre, centre * 1.001, 0.5, 0.99, 1 - 1e-5, 1 - 1e-10):
                computed, expected = incomplete_beta(a, b, x, 1 - x), beta_reference(a, b, x)
                yield max(map(relative, computed, expected)), f'beta a={a} b={b} x={x!r}'


def main():
    failed = 0
    for name, rows in (('incomplete gamma', gamma_rows()), ('far below the centre of the gamma function', far_below_rows()),
                       ('incomplete beta', beta_rows())):
        rows = sorted(rows, reverse=True)
        above = [case for difference, case in rows if difference > EXACT_TOLERANCE]
        failed += len(above)
        print(f'{name}: {len(rows)} points, largest relative difference {rows[0][0]:.2e} ({rows[0][1]}), '
              f'{len(above)} above {EXACT_TOLERANCE:g}')
        for case in above[:10]:
            print('  ', case)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
