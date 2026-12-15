"""Independent validation of the statistics added in v0.3.0 M2: descriptive summaries and distributions.

References that share no code with the engine:

* exact rational arithmetic written here from the definitions: NIST/SEMATECH e-Handbook sections 1.3.5.1,
  1.3.5.6, 1.3.5.11 and 7.2.6.2 (sample quantiles R6 and R7 of Hyndman and Fan, 1996);
* NumPy and SciPy, on the same random data and over a grid of distribution arguments;
* references in decimal arithmetic of 50 or more digits, written here from closed forms:
  - normal: erf by the series of DLMF 7.6.2, whose terms are all positive;
  - chi-square with even degrees of freedom 2m: P(X > x) = exp(-x/2) sum_{j<m} (x/2)^j / j! (the
    Poisson sum; DLMF 8.4.10 in terms of Q(m, x/2)); one degree of freedom: erfc(sqrt(x/2));
  - Student t with even degrees of freedom: the finite cosine series, checked here against SciPy before it is
    used to decide anything; one degree of freedom: the Cauchy distribution, 1/2 - atan(t)/pi;
  - F with 2 numerator or 2 denominator degrees of freedom: (d2 / (d2 + 2x))^(d2/2) and
    (d1 x / (d1 x + 2))^(d1/2), from I_w(1, b) = 1 - (1 - w)^b and I_w(a, 1) = w^a (DLMF 8.17.2);
  - binomial: sums of C(n, j) p^j (1 - p)^(n - j), exact fractions for n <= 60.

Rules (docs/v0.3.0/verification-strategy.md): exact or high-precision references within 1e-12 relative;
another implementation within 1e-9 relative, or 1e-12 absolute near zero. Probabilities are compared
relatively down to 1e-300, which is stricter than the absolute rule. When the engine and SciPy differ by more
than 1e-9, a high-precision reference decides: the comparison passes only if the engine is within 1e-12 of it.
Each such case is listed, with SciPy's difference from the reference.

Exits with status 1 on any failure. Usage, from the repository root:
    python docs/validation/validate_statistics.py
Requires NumPy and SciPy (requirements/validation.txt). The engine itself has no dependencies.
"""
import functools
import json
import math
import platform
import random
import sys
import time
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import numpy
import scipy
from scipy import stats

ENGINE_PATH = '.claude/skills/statistical-evidence/scripts'
RANDOM_SEED = 20261215
RANDOM_DATASETS = 400
EXACT_TOLERANCE = 1e-12
LIBRARY_TOLERANCE = 1e-9
ABSOLUTE_TOLERANCE = 1e-12
SMALLEST_COMPARED = 1e-300
DIGITS = 60


def load_engine(root):
    sys.path.insert(0, str(root / ENGINE_PATH))
    from statevidence import descriptive, distributions, exact_numbers
    return descriptive, distributions, exact_numbers


class Results:
    def __init__(self):
        self.failures, self.adjudicated, self.worst, self.counts = [], [], {}, {}

    def compare(self, family, computed, expected, tolerance, case, absolute=False):
        self.counts[family] = self.counts.get(family, 0) + 1
        if computed == expected:
            error = 0.0
        elif absolute and abs(expected) < 1:
            error = abs(computed - expected)
        else:
            error = abs(computed - expected) / abs(expected)
        if error > self.worst.get(family, (-1,))[0]:
            self.worst[family] = (error, case)
        if error > tolerance:
            self.failures.append(dict(family=family, case=case, computed=computed, expected=expected, error=error))
        return error <= tolerance


# Exact references for the descriptive statistics, written from the definitions.

def decimal_sqrt(value):
    with localcontext() as context:
        context.prec = DIGITS
        return float((Decimal(value.numerator) / Decimal(value.denominator)).sqrt())


def exact_quantile(ordered, proportion, method):
    """Hyndman and Fan (1996) R6 and R7, as NIST 7.2.6.2 states them."""
    n = len(ordered)
    position = (n + 1) * proportion if method == 'hyndman_fan_6' else 1 + (n - 1) * proportion
    whole = math.floor(position)
    if whole < 1:
        return ordered[0]
    if whole >= n:
        return ordered[-1]
    return ordered[whole - 1] + (position - whole) * (ordered[whole] - ordered[whole - 1])


def exact_median(ordered):
    n = len(ordered)
    return ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2


def exact_statistics(values):
    n = len(values)
    mean = sum(values) / n
    deviations = [value - mean for value in values]
    m2 = sum(d * d for d in deviations) / n
    expected = dict(sum=float(sum(values)), mean=float(mean), minimum=float(min(values)),
                    maximum=float(max(values)), range=float(max(values) - min(values)),
                    population_variance=float(m2), population_standard_deviation=decimal_sqrt(m2))
    ordered = sorted(values)
    median = exact_median(ordered)
    expected['median'] = float(median)
    expected['median_absolute_deviation'] = float(exact_median(sorted(abs(v - median) for v in values)))
    if n >= 2:
        variance = m2 * n / (n - 1)
        expected.update(sample_variance=float(variance), sample_standard_deviation=decimal_sqrt(variance),
                        standard_error_of_mean=decimal_sqrt(variance / n))
        if min(values) >= 0 and mean > 0:
            expected['coefficient_of_variation'] = decimal_sqrt(variance / (mean * mean))
    if m2:
        m3 = sum(d ** 3 for d in deviations) / n
        m4 = sum(d ** 4 for d in deviations) / n
        with localcontext() as context:
            context.prec = DIGITS
            g1 = (Decimal(m3.numerator) / Decimal(m3.denominator)) / \
                (Decimal(m2.numerator) / Decimal(m2.denominator)) ** Decimal('1.5')
            expected['skewness'] = float(g1)
            if n >= 3:
                expected['adjusted_skewness'] = float(g1 * Decimal(n * (n - 1)).sqrt() / (n - 2))
        expected['kurtosis'] = float(m4 / (m2 * m2))
        expected['excess_kurtosis'] = float(m4 / (m2 * m2) - 3)
    return expected


def random_dataset(generator):
    n = generator.choice((1, 2, 3, 4, 5, 7, 10, 25, 50, 100, 400))
    kind = generator.choice(('normal', 'lognormal', 'integers', 'two_decimals', 'large', 'small', 'negative'))
    if kind == 'normal':
        centre, spread = generator.uniform(-1000, 1000), 10 ** generator.uniform(-3, 3)
        numbers = [generator.gauss(centre, spread) for _ in range(n)]
    elif kind == 'lognormal':
        numbers = [generator.lognormvariate(0, 1.5) for _ in range(n)]
    elif kind == 'integers':
        numbers = [generator.randint(0, 20) for _ in range(n)]
    elif kind == 'two_decimals':
        numbers = [round(generator.uniform(0, 500), 2) for _ in range(n)]
    elif kind == 'large':
        numbers = [generator.uniform(1e6, 1e6 + 100) for _ in range(n)]
    elif kind == 'small':
        numbers = [generator.uniform(0, 1) * 1e-6 for _ in range(n)]
    else:
        numbers = [-generator.expovariate(0.01) for _ in range(n)]
    texts = [str(number) if isinstance(number, int) else repr(number) for number in numbers]
    return kind, texts


def library_statistics(numbers):
    """The same statistics from NumPy and SciPy, where they define them."""
    array = numpy.array(numbers, dtype=float)
    n = len(array)
    found = dict(sum=float(numpy.sum(array)), mean=float(numpy.mean(array)), minimum=float(numpy.min(array)),
                 maximum=float(numpy.max(array)), range=float(numpy.ptp(array)),
                 median=float(numpy.median(array)), population_variance=float(numpy.var(array)),
                 population_standard_deviation=float(numpy.std(array)),
                 median_absolute_deviation=float(stats.median_abs_deviation(array, scale=1.0)))
    if n >= 2:
        found.update(sample_variance=float(numpy.var(array, ddof=1)),
                     sample_standard_deviation=float(numpy.std(array, ddof=1)),
                     standard_error_of_mean=float(stats.sem(array)))
        if numpy.min(array) >= 0 and numpy.mean(array) > 0:
            found['coefficient_of_variation'] = float(stats.variation(array, ddof=1))
    if n >= 2 and numpy.ptp(array) > 0:
        found['skewness'] = float(stats.skew(array, bias=True))
        found['kurtosis'] = float(stats.kurtosis(array, fisher=False, bias=True))
        found['excess_kurtosis'] = float(stats.kurtosis(array, fisher=True, bias=True))
        if n >= 3:
            found['adjusted_skewness'] = float(stats.skew(array, bias=False))
    return found


def validate_descriptive(engine, results):
    descriptive, _, exact_numbers = engine
    generator = random.Random(RANDOM_SEED)
    percents = (1, 5, 10, 25, 50, 75, 90, 95, 99)
    exact_equal = total = 0
    for case in range(RANDOM_DATASETS):
        kind, texts = random_dataset(generator)
        readings = [exact_numbers.read_decimal(text, 'decimal_point') for text in texts]
        values = [Fraction(text) for text in texts]
        expected = exact_statistics(values)
        library = library_statistics([float(text) for text in texts])
        well_conditioned = kind != 'large'  # NumPy's moments of values near 1e6 lose digits; checked exactly instead
        for method, numpy_method in (('hyndman_fan_6', 'weibull'), ('hyndman_fan_7', 'linear')):
            summary = descriptive.summarize_numbers(readings, percentiles=percents, percentile_method=method)
            computed = summary['statistics']
            for name, value in expected.items():
                label = f'case {case} ({kind}, n={len(values)}) {name}'
                if computed[name] is None:
                    results.failures.append(dict(family='descriptive_exact', case=label,
                                                 computed=summary['not_available'].get(name), expected=value))
                    continue
                total += 1
                exact_equal += computed[name] == value
                results.compare('descriptive_exact', computed[name], value, EXACT_TOLERANCE, label, absolute=True)
                if name in library and well_conditioned:
                    results.compare('descriptive_numpy_scipy', computed[name], library[name], LIBRARY_TOLERANCE,
                                    label, absolute=True)
            ordered = sorted(values)
            floats = numpy.array([float(text) for text in texts])
            for item in summary['percentiles']:
                proportion = Fraction(repr(float(item['percent']))) / 100
                label = f'case {case} ({kind}, n={len(values)}) {method} percentile {item["percent"]}'
                reference = float(exact_quantile(ordered, proportion, method))
                total += 1
                exact_equal += item['value'] == reference
                results.compare('percentiles_exact', item['value'], reference, EXACT_TOLERANCE, label, absolute=True)
                if well_conditioned:
                    library_value = float(numpy.percentile(floats, item['percent'], method=numpy_method))
                    results.compare('percentiles_numpy', item['value'], library_value, LIBRARY_TOLERANCE, label,
                                    absolute=True)
    return dict(datasets=RANDOM_DATASETS, values_compared_exactly=total, identical_to_exact_reference=exact_equal)


# High-precision references for the distributions.

@functools.lru_cache(maxsize=None)
def decimal_pi(digits):
    """Machin's formula: pi = 16 atan(1/5) - 4 atan(1/239)."""
    with localcontext() as context:
        context.prec = digits + 10

        def arctan_inverse(n):
            total = term = Decimal(1) / n
            square, k, sign = n * n, 1, -1
            while term:
                term /= square
                total += sign * term / (2 * k + 1)
                k, sign = k + 1, -sign
            return total
        return +(16 * arctan_inverse(5) - 4 * arctan_inverse(239))


def erf_and_complement(w):
    """(erf w, erfc w) for w >= 0 from erf(w) = (2 / sqrt(pi)) exp(-w^2) sum 2^n w^(2n+1) / (1 3 ... (2n+1)),
    DLMF 7.6.2: every term is positive. The working precision grows with w^2 so that erfc keeps 60 digits."""
    digits = DIGITS + int(float(w) ** 2 / math.log(10)) + 10
    with localcontext() as context:
        context.prec = digits
        w = Decimal(w)
        term = total = w
        n = 0
        while term > total * Decimal(10) ** -(digits - 5):
            n += 1
            term = term * 2 * w * w / (2 * n + 1)
            total += term
        erf = 2 / decimal_pi(digits).sqrt() * (-w * w).exp() * total
        return float(erf), float(1 - erf)


def normal_tails(z):
    """(P(Z <= z), P(Z > z)) = ((1 + erf(z / sqrt 2)) / 2, erfc(z / sqrt 2) / 2)."""
    with localcontext() as context:
        context.prec = DIGITS + 20
        erf_value, erfc_value = erf_and_complement(abs(Decimal(z)) / Decimal(2).sqrt())
    near, far = (1 + erf_value) / 2, erfc_value / 2
    return (near, far) if z >= 0 else (far, near)


def chi_square_one_tails(x):
    """One degree of freedom: P(X > x) = P(|Z| > sqrt x) = erfc(sqrt(x / 2))."""
    with localcontext() as context:
        context.prec = DIGITS + 20
        erf_value, erfc_value = erf_and_complement((Decimal(x) / 2).sqrt())
    return erf_value, erfc_value


def chi_square_even_tails(df, x):
    """(P(X <= x), P(X > x)) for df = 2m: the upper tail is sum_{j<m} e^-y y^j / j!, y = x/2, and the lower
    tail sum_{j>=m}; both summed directly in 60-digit arithmetic."""
    m = df // 2
    with localcontext() as context:
        context.prec = DIGITS
        y = Decimal(x) / 2
        first = (-y + m * y.ln() - log_factorial(m)).exp()  # e^-y y^m / m!
        lower, term, j = Decimal(0), first, m
        while True:
            lower += term
            j += 1
            term = term * y / j
            if term < lower * Decimal(10) ** -(DIGITS - 5):
                break
        upper, term, j = Decimal(0), first * m / y, m - 1  # e^-y y^(m-1) / (m-1)!
        while j >= 0:
            upper += term
            if term < upper * Decimal(10) ** -(DIGITS - 5):
                break
            term = term * j / y
            j -= 1
        return float(lower), float(upper)


def log_factorial(m):
    """log m!, exactly for m < 1000, otherwise by Stirling's series (DLMF 5.11.1) to 60 digits."""
    if m < 1000:
        return Decimal(math.factorial(m)).ln()
    with localcontext() as context:
        context.prec = DIGITS + 10
        numbers = bernoulli(24)
        z = Decimal(m + 1)
        total = (z - Decimal('0.5')) * z.ln() - z + (2 * decimal_pi(DIGITS + 10)).ln() / 2
        for k in range(1, 12):
            coefficient = numbers[2 * k] / (2 * k * (2 * k - 1))
            total += Decimal(coefficient.numerator) / Decimal(coefficient.denominator) / z ** (2 * k - 1)
        return +total


def bernoulli(count):
    numbers, row = [], []
    for m in range(count):
        row.append(Fraction(1, m + 1))
        for j in range(m, 0, -1):
            row[j - 1] = j * (row[j - 1] - row[j])
        numbers.append(row[0])
    return numbers


def t_even_tails(df, t):
    """(P(T <= t), P(T > t)) for even df: P(|T| <= |t|) = sin(theta) sum_{i < df/2} c_i cos^(2i)(theta),
    with cos^2(theta) = df / (df + t^2), c_0 = 1 and c_i = c_(i-1) (2i - 1) / (2i). The smaller tail is
    1 - (that sum), so the precision grows with the digits it cancels; a tail far below 1e-300 is given as 0."""
    lost = df / 2 * math.log10(1 + t * t / df)  # about -log10 of the smaller tail
    if lost > 360:
        return (1.0, 0.0) if t > 0 else (0.0, 1.0)
    with localcontext() as context:
        context.prec = DIGITS + int(lost) + 20
        t_decimal, nu = Decimal(abs(t)), Decimal(df)
        square = nu + t_decimal * t_decimal
        cos2, sine = nu / square, t_decimal / square.sqrt()
        total = coefficient = power = Decimal(1)
        for i in range(1, df // 2):
            coefficient = coefficient * (2 * i - 1) / (2 * i)
            power *= cos2
            total += coefficient * power
        beyond = (1 - sine * total) / 2
        return (float(1 - beyond), float(beyond)) if t >= 0 else (float(beyond), float(1 - beyond))


def cauchy_tails(t):
    """(P(T <= t), P(T > t)) for one degree of freedom: P(T > |t|) = atan(1/|t|) / pi, with atan by its
    series after halving the argument."""
    if t == 0:
        return 0.5, 0.5
    with localcontext() as context:
        context.prec = DIGITS
        x = 1 / abs(Decimal(t))
        halvings = 0
        while x > Decimal('0.1'):
            x = x / (1 + (1 + x * x).sqrt())
            halvings += 1
        total, term, k = x, x, 1
        while abs(term) > abs(total) * Decimal(10) ** -(DIGITS - 2):
            term = -term * x * x
            total += term / (2 * k + 1)
            k += 1
        beyond = total * 2 ** halvings / decimal_pi(DIGITS)
        return (float(1 - beyond), float(beyond)) if t > 0 else (float(beyond), float(1 - beyond))


def f_closed_form(d1, d2, x):
    """(P(F <= x), P(F > x)) when d1 = 2 or d2 = 2."""
    with localcontext() as context:
        context.prec = DIGITS
        x, d1, d2 = Decimal(x), Decimal(d1), Decimal(d2)
        if d1 == 2:
            upper = (d2 / (d2 + 2 * x)) ** (d2 / 2)
            return float(1 - upper), float(upper)
        lower = (d1 * x / (d1 * x + 2)) ** (d1 / 2)
        return float(lower), float(1 - lower)


def binomial_reference(n, p, k):
    """(P(X <= k), P(X > k), P(X = k)): exact fractions for n <= 60, otherwise 60-digit sums outward from k."""
    if n <= 60:
        p = Fraction(p)
        terms = [math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(n + 1)]
        return float(sum(terms[:k + 1])), float(sum(terms[k + 1:])), float(terms[k])
    with localcontext() as context:
        context.prec = DIGITS
        p_decimal = Decimal(p)
        q = 1 - p_decimal
        log_term = (log_factorial(n) - log_factorial(k) - log_factorial(n - k) + k * p_decimal.ln()
                    + (n - k) * q.ln())
        at_k = log_term.exp()
        lower, term, j = Decimal(0), at_k, k
        while j >= 0:
            lower += term
            if term < lower * Decimal(10) ** -(DIGITS - 5):
                break
            term = term * j / (n - j + 1) * q / p_decimal
            j -= 1
        upper, term, j = Decimal(0), at_k * (n - k) / (k + 1) * p_decimal / q, k + 1
        while j <= n:
            upper += term
            if term < upper * Decimal(10) ** -(DIGITS - 5) or term == 0:
                break
            term = term * (n - j) / (j + 1) * p_decimal / q
            j += 1
        return float(lower), float(upper), float(at_k)


DEGREES = (0.5, 1, 1.5, 2, 3, 5, 10, 30, 100, 1000, 10_000, 100_000, 1_000_000)


def grid():
    """(distribution, parameters, function, argument, scipy value, high-precision reference or None)."""
    for z in (-37, -30, -20, -12, -8, -5, -3, -1.96, -1, -0.5, 0, 0.5, 1, 1.96, 3, 5, 8, 12, 20, 30, 37):
        yield ('normal', {}, z, (stats.norm.cdf(z), stats.norm.sf(z)), lambda z=z: normal_tails(z))
    yield ('normal', {'mean': 100, 'standard_deviation': 15}, 70,
           (stats.norm.cdf(70, 100, 15), stats.norm.sf(70, 100, 15)), lambda: normal_tails(-2))
    for nu in DEGREES:
        for t in (-1e5, -30, -5, -3, -1.5, -0.1, 0, 0.1, 1.5, 3, 5, 30, 1e5):
            reference = None
            if nu == 1:
                reference = lambda t=t: cauchy_tails(t)
            elif nu == int(nu) and int(nu) % 2 == 0:
                reference = lambda t=t, nu=nu: t_even_tails(int(nu), t)
            yield ('t', {'degrees_of_freedom': nu}, t, (stats.t.cdf(t, nu), stats.t.sf(t, nu)), reference)
        for z in (-8, -3, -1, 0, 1, 3, 8, 30):
            x = nu + z * math.sqrt(2 * nu)
            for value in sorted({x, nu / 100, nu * 3}):
                if value <= 0:
                    continue
                reference = None
                if nu == int(nu) and int(nu) % 2 == 0:
                    reference = lambda value=value, nu=nu: chi_square_even_tails(int(nu), value)
                elif nu == 1:
                    reference = lambda value=value: chi_square_one_tails(value)
                yield ('chi_square', {'degrees_of_freedom': nu}, value,
                       (stats.chi2.cdf(value, nu), stats.chi2.sf(value, nu)), reference)
    for d1 in DEGREES:
        for d2 in DEGREES:
            for x in (0.01, 0.5, 1, 1.5, 3, 10, 100):
                reference = None
                if d1 == 2 or d2 == 2:
                    reference = lambda d1=d1, d2=d2, x=x: f_closed_form(d1, d2, x)
                parameters = {'numerator_degrees_of_freedom': d1, 'denominator_degrees_of_freedom': d2}
                yield ('f', parameters, x, (stats.f.cdf(x, d1, d2), stats.f.sf(x, d1, d2)), reference)
    yield from far_grid()


def far_grid():
    """Far in the tails, on both sides of where the engine takes the first term of the series (D-89), wherever a
    50-digit reference exists and the smaller tail is above SMALLEST_COMPARED; and far below the centre of the
    chi-square distribution with many degrees of freedom (D-96)."""
    for t in (1e10, 1e100, 1e149, 1e151, 1e200, 1e299, -1e10, -1e151, -1e299):
        yield ('t', {'degrees_of_freedom': 1}, t, (stats.t.cdf(t, 1), stats.t.sf(t, 1)), lambda t=t: cauchy_tails(t))
    for t in (1e10, 1e100, 1e149):
        yield ('t', {'degrees_of_freedom': 2}, t, (stats.t.cdf(t, 2), stats.t.sf(t, 2)),
               lambda t=t: t_even_tails(2, t))
    for x in (1e-100, 1e-299, 1e-301, 1e-310, 5e-324):
        yield ('chi_square', {'degrees_of_freedom': 1}, x, (stats.chi2.cdf(x, 1), stats.chi2.sf(x, 1)),
               lambda x=x: chi_square_one_tails(x))
    # Far below the centre with a = nu / 2 of 10 or more, where the gamma factor lost accuracy from x / nu of
    # about 1e-4 before the correction made at the M2 closure, and raised ValueError from about 1e-16; the grid
    # above goes down to nu / 100 only.
    for nu in (19, 20, 21, 28, 30, 31, 40, 100):
        for x in (1e-20, 1e-12, 2e-5, 2e-3, 0.2, nu / 1000):
            reference = None
            if nu % 2 == 0:
                reference = lambda x=x, nu=nu: chi_square_even_tails(nu, x)
            yield ('chi_square', {'degrees_of_freedom': nu}, x, (stats.chi2.cdf(x, nu), stats.chi2.sf(x, nu)),
                   reference)
    for d1, d2, values in ((2, 0.5, (1e299, 1e301, 1e308)), (2, 1, (1e299, 1e301, 1e308)),
                           (0.5, 2, (1e-299, 1e-301, 1e-310)), (1, 2, (1e-299, 1e-301, 5e-324))):
        parameters = {'numerator_degrees_of_freedom': d1, 'denominator_degrees_of_freedom': d2}
        for x in values:
            yield ('f', parameters, x, (stats.f.cdf(x, d1, d2), stats.f.sf(x, d1, d2)),
                   lambda d1=d1, d2=d2, x=x: f_closed_form(d1, d2, x))


def binomial_grid():
    for n in (1, 2, 5, 20, 60, 1000, 100_000, 1_000_000):
        for p in (1e-6, 0.001, 0.05, 0.3, 0.5, 0.9, 0.999):
            mean, spread = n * p, math.sqrt(n * p * (1 - p))
            ks = {0, 1, int(mean), int(mean) + 1, n - 1, n}
            ks |= {int(mean + c * spread) for c in (-8, -3, -1, 1, 3, 8)}
            for k in sorted(k for k in ks if 0 <= k <= n):
                if n > 60 and abs(k - mean) > 40 * spread + 50 and k not in (0, n):
                    continue
                yield n, p, k


def relative(a, b):
    return 0.0 if a == b else abs(a - b) / abs(b)


def validate_distributions(engine, results):
    _, distributions, _ = engine
    evaluate = distributions.evaluate
    for name, parameters, x, scipy_tails, reference in grid():
        computed = (evaluate(name, 'cumulative_probability', parameters, x)['result'],
                    evaluate(name, 'upper_tail_probability', parameters, x)['result'])
        exact = reference() if reference else None
        label = f'{name} {parameters} at {x}'
        for index, function in enumerate(('cumulative_probability', 'upper_tail_probability')):
            check(results, name, function, label, computed[index], float(scipy_tails[index]),
                  exact[index] if exact else None)
    for n, p, k in binomial_grid():
        parameters = {'trials': n, 'probability': p}
        exact = binomial_reference(n, p, k)
        library = (stats.binom.cdf(k, n, p), stats.binom.sf(k, n, p), stats.binom.pmf(k, n, p))
        label = f'binomial n={n} p={p} at {k}'
        for index, function in enumerate(('cumulative_probability', 'upper_tail_probability', 'probability')):
            computed = evaluate('binomial', function, parameters, k)['result']
            check(results, 'binomial', function, label, computed, float(library[index]), exact[index])
    validate_quantiles(evaluate, results)


def check(results, name, function, label, computed, library, exact):
    family = f'{name} {function}'
    if exact is not None and exact >= SMALLEST_COMPARED:
        results.compare(f'{family} vs 50-digit reference', computed, exact, EXACT_TOLERANCE, label)
    if library < SMALLEST_COMPARED:
        results.compare(f'{family} vs SciPy', computed, library, ABSOLUTE_TOLERANCE, label, absolute=True)
        return
    error = relative(computed, library)
    if error <= LIBRARY_TOLERANCE:
        results.compare(f'{family} vs SciPy', computed, library, LIBRARY_TOLERANCE, label)
        return
    if exact is not None and relative(computed, exact) <= EXACT_TOLERANCE:
        results.adjudicated.append(dict(case=f'{family}: {label}', engine_vs_scipy=error,
                                        engine_vs_reference=relative(computed, exact),
                                        scipy_vs_reference=relative(library, exact)))
        return
    results.compare(f'{family} vs SciPy', computed, library, LIBRARY_TOLERANCE, label)


def validate_quantiles(evaluate, results):
    probabilities = (1e-10, 1e-6, 0.001, 0.01, 0.025, 0.05, 0.1, 0.4, 0.5, 0.6, 0.9, 0.95, 0.975, 0.99, 0.999)
    cases = [('normal', {}, stats.norm, ())] + \
        [('t', {'degrees_of_freedom': nu}, stats.t, (nu,)) for nu in DEGREES] + \
        [('chi_square', {'degrees_of_freedom': nu}, stats.chi2, (nu,)) for nu in DEGREES] + \
        [('f', {'numerator_degrees_of_freedom': d1, 'denominator_degrees_of_freedom': d2}, stats.f, (d1, d2))
         for d1 in (1, 2, 5, 30, 1000, 1_000_000) for d2 in (1, 2, 5, 30, 1000, 1_000_000)]
    for name, parameters, distribution, arguments in cases:
        for p in probabilities:
            label = f'{name} {parameters} at p={p}'
            for function, library, tail in (('quantile', distribution.ppf, distribution.cdf),
                                            ('upper_quantile', distribution.isf, distribution.sf)):
                computed = evaluate(name, function, parameters, p)['result']
                expected = float(library(p, *arguments))
                family = f'{name} {function} vs SciPy'
                if abs(computed - expected) <= max(LIBRARY_TOLERANCE * abs(expected), ABSOLUTE_TOLERANCE):
                    results.compare(family, computed, expected, LIBRARY_TOLERANCE, label, absolute=True)
                    continue
                # Disagreement: SciPy's own tail function decides which quantile gives back p.
                at_engine, at_scipy = float(tail(computed, *arguments)), float(tail(expected, *arguments))
                if relative(at_engine, p) <= LIBRARY_TOLERANCE:
                    results.adjudicated.append(dict(
                        case=f'{family}: {label}', engine=computed, scipy=expected,
                        scipy_tail_at_engine_quantile=at_engine, scipy_tail_at_scipy_quantile=at_scipy))
                else:
                    results.compare(family, computed, expected, LIBRARY_TOLERANCE, label, absolute=True)
    for n, p, _ in binomial_grid():
        for probability in (0.001, 0.05, 0.5, 0.95, 0.999):
            computed = evaluate('binomial', 'quantile', {'trials': n, 'probability': p}, probability)['result']
            results.compare('binomial quantile vs SciPy', computed, float(stats.binom.ppf(probability, n, p)),
                            0.0, f'binomial n={n} p={p} at {probability}', absolute=True)


def main():
    root = Path(__file__).resolve().parents[2]
    engine = load_engine(root)
    results = Results()
    started = time.perf_counter()
    descriptive_counts = validate_descriptive(engine, results)
    validate_distributions(engine, results)
    report = dict(
        environment=dict(python=platform.python_version(), system=platform.platform(), numpy=numpy.__version__,
                         scipy=scipy.__version__),
        seconds=round(time.perf_counter() - started, 1), descriptive=descriptive_counts,
        comparisons=sum(results.counts.values()),
        largest_difference={family: dict(difference=f'{error:.2e}', case=case)
                            for family, (error, case) in sorted(results.worst.items())},
        scipy_disagreements_decided_by_reference=results.adjudicated,
        failures=results.failures[:50], failure_count=len(results.failures))
    print(json.dumps(report, indent=2, default=str))
    return 1 if results.failures else 0


if __name__ == '__main__':
    sys.exit(main())
