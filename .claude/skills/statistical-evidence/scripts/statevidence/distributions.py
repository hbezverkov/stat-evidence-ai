"""The probability distributions that the planned inference methods need: normal, t, chi-square, F and
binomial. Cumulative probabilities, upper-tail probabilities, quantiles and upper critical values.

Only the standard library is used (decision B). Every distribution rests on two functions of the NIST
Digital Library of Mathematical Functions (DLMF, https://dlmf.nist.gov/):
- the regularized incomplete beta function I_x(a, b) (8.17.2), by its continued fraction (8.17.22, 8.17.23)
  on the side where it converges rapidly, with the symmetry I_x(a, b) = 1 - I_(1-x)(b, a) (8.17.4);
- the regularized incomplete gamma functions P(a, x) and Q(a, x) (8.2.4, 8.2.5), by the series of 8.7.1
  for x < a + 1 and the continued fraction of 8.9.2 otherwise.
The factor x**a (1 - x)**b / B(a, b) is formed with Stirling's series (5.11.1) and log(1 + u) - u, so that
large degrees of freedom do not cancel digits. The normal distribution uses erfc (7.2.2). Far in the tails,
where t**2 would overflow or x / 2 and the beta arguments would leave the normal doubles, each tail is the leading
term of its series (8.17.7, 8.7.1), which is exact there to double precision (D-89).

Both tails are computed directly, so a small upper-tail probability keeps its relative accuracy. A quantile
is found by bisection over the floating-point numbers themselves: the result is the number at which the
computed probability crosses the requested one, found in at most 64 steps. A computation that does not
converge raises ConvergenceError; no approximation is put in its place.
"""
import math
import struct
from decimal import Decimal, localcontext
from fractions import Fraction

CONTRACT_VERSION = '1.0.0'
DISTRIBUTIONS = {
    'normal': ('mean', 'standard_deviation'),
    't': ('degrees_of_freedom',),
    'chi_square': ('degrees_of_freedom',),
    'f': ('numerator_degrees_of_freedom', 'denominator_degrees_of_freedom'),
    'binomial': ('trials', 'probability'),
}
DEFAULTS = {'normal': {'mean': 0, 'standard_deviation': 1}}
FUNCTIONS = ('cumulative_probability', 'upper_tail_probability', 'quantile', 'upper_quantile', 'probability')
# Checked up to these sizes (docs/validation/validate_statistics.py); larger ones are refused, not approximated.
MIN_DEGREES_OF_FREEDOM = 0.5
MAX_DEGREES_OF_FREEDOM = 1_000_000
MAX_TRIALS = 1_000_000
MAX_ITERATIONS = 100_000
EXACT_TRIALS = 10_000
TIE_TOLERANCE = 1e-11  # 20 times the largest error measured for a binomial tail
EPSILON = 2.0 ** -53
TINY = 1e-300
FRACTION_DIGITS = 40
LARGEST = 1.7976931348623157e308
STIRLING_FROM = 10.0
# Beyond these the tails are the leading terms of their series: nu / t**2, x / 2 and the beta argument are then
# below 1e-294, and so are the relative sizes of the terms that follow.
FAR_T = 1e150
NEAR_ZERO = 1e-300
FAR_RATIO = 1e300

CONVENTIONS = dict(
    cumulative_probability='P(X <= x)',
    upper_tail_probability='P(X > x), computed directly rather than as 1 - P(X <= x)',
    quantile='for a continuous distribution, the x with P(X <= x) = p; for the binomial, the smallest k with '
             'P(X <= k) >= p',
    upper_quantile='for a continuous distribution, the x with P(X > x) = p, such as a critical value for a '
                   'one-sided test at level p; for the binomial, the smallest k with P(X > k) <= p',
    floating_point='p is taken as the floating-point number given, so the quantile of 0.975 is that of the '
                   'nearest double, 0.97499999999999997780. The tail below one half is matched. If p < 0.5, '
                   'quantile is the smallest x with P(X <= x) >= p and upper_quantile the largest x with '
                   'P(X > x) >= p; otherwise quantile is the largest x with P(X > x) >= 1 - p and upper_quantile '
                   'the smallest x with P(X <= x) >= 1 - p, where 1 - p is exact. The result can differ from the '
                   'exact quantile by the error of the computed probability divided by the density. For the '
                   'normal and t distributions the quantile at p = 0.5 is the centre exactly, the mean or 0',
    probability='for the binomial only: P(X = k)',
    normal='normal with the given mean and standard deviation (by default the standard normal)',
    t='Student t with the given degrees of freedom (from 0.5, not necessarily whole), centred at 0',
    chi_square='chi-square with the given degrees of freedom',
    f='F with numerator and denominator degrees of freedom',
    binomial='number of successes in the given number of independent trials, each with the given probability')


class NotComputable(ArithmeticError):
    """A result that the engine cannot give reliably; it refuses rather than approximates."""


class ConvergenceError(NotComputable):
    """A series or continued fraction did not converge within its limit of iterations."""


class TooCloseToCall(NotComputable):
    """A binomial quantile depends on a comparison that the calculation cannot decide."""


# Stirling's series (DLMF 5.11.1): log Gamma(z) = (z - 1/2) log z - z + log(2 pi) / 2 + correction(z), where
# correction(z) = sum of B_2k / (2k (2k - 1) z**(2k - 1)); the Bernoulli numbers are computed exactly here.
def bernoulli_numbers(count):
    """B_0 .. B_(count - 1) by the Akiyama-Tanigawa algorithm, with B_1 = +1/2."""
    numbers, row = [], []
    for m in range(count):
        row.append(Fraction(1, m + 1))
        for j in range(m, 0, -1):
            row[j - 1] = j * (row[j - 1] - row[j])
        numbers.append(row[0])
    return numbers


STIRLING = [float(number / (2 * k * (2 * k - 1))) for k, number in
            ((k, bernoulli_numbers(16)[2 * k]) for k in range(1, 8))]


def stirling_correction(z):
    """The remainder of Stirling's series for z >= 10, with an error below 1e-17 relative to it."""
    inverse_square, power, total = 1 / (z * z), 1 / z, 0.0
    for coefficient in STIRLING:
        total += coefficient * power
        power *= inverse_square
    return total


def log1pmx(u):
    """log(1 + u) - u, without cancellation for small u."""
    if abs(u) > 0.2:
        return math.log1p(u) - u
    power, total, k = u * u, 0.0, 2
    while True:
        term = power / k
        total += -term if k % 2 == 0 else term
        if abs(term) <= EPSILON * abs(total) * 0.01:
            return total
        power *= u
        k += 1


def log_ratio_minus_difference(ratio, difference):
    """log(ratio) - (ratio - 1), with difference = ratio - 1 computed by the caller. Below one half the ratio
    itself is used: 1 + difference would then lose the digits that the ratio keeps."""
    return math.log(ratio) - difference if ratio < 0.5 else log1pmx(difference)


def log_gamma_ratio(a, b):
    """log Gamma(a) - log Gamma(a + b), for a >= 10 and b > 0."""
    return (-(a - 0.5) * math.log1p(b / a) - b * math.log(a + b) + b
            + stirling_correction(a) - stirling_correction(a + b))


def log_beta(a, b):
    """log B(a, b) for a small a; a large b is taken through Stirling's series, where lgamma(b) would lose digits."""
    if b >= STIRLING_FROM:
        return math.lgamma(a) + log_gamma_ratio(b, a)
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


def leading_beta_term(a, b, log_scale, power):
    """I_y(a, b) for y below 1e-300, as y**a / (a B(a, b)) (DLMF 8.17.7), where y**a = exp(a log_scale) power.
    power underflows to 0 unless a is about 1 or less, and the tail is then 0 as rounded."""
    return math.exp(a * log_scale - math.log(a) - log_beta(a, b)) * power if power else 0.0


def log_beta_factor(a, b, x, y):
    """log(x**a y**b / B(a, b)), where y = 1 - x is given separately to keep its accuracy."""
    if a >= STIRLING_FROM and b >= STIRLING_FROM:
        total = a + b  # with x0 = a / total and y0 = b / total, x / x0 - 1 = u and y / y0 - 1 = v
        u, v = (b * x - a * y) / a, (a * y - b * x) / b
        return (0.5 * math.log(a * b / (2 * math.pi * total))
                + a * log_ratio_minus_difference(x * total / a, u) + b * log_ratio_minus_difference(y * total / b, v)
                - stirling_correction(a) - stirling_correction(b) + stirling_correction(a + b))
    if a >= STIRLING_FROM or b >= STIRLING_FROM:
        large, small = max(a, b), min(a, b)
        log_beta = math.lgamma(small) + log_gamma_ratio(large, small)
    else:
        log_beta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    return a * log_of(x, y) + b * log_of(y, x) - log_beta


def log_of(x, y):
    """log x, where y = 1 - x is known: near 1, x itself is rounded, but y keeps its relative accuracy."""
    return math.log1p(-y) if x > 0.5 else math.log(x)


def beta_continued_fraction(a, b, x, y):
    """The continued fraction of DLMF 8.17.22 and 8.17.23, by the modified Lentz method, in decimal
    arithmetic of FRACTION_DIGITS digits. When a is large and x is near 1, each step forms 1 + d D with
    d close to -1 and loses about -log10(1 - x) digits; in binary floating point that cost up to 1e-11 of
    relative accuracy at a million degrees of freedom. x and y = 1 - x are taken from whichever of the two
    was given with its full relative accuracy."""
    with localcontext() as context:
        context.prec = FRACTION_DIGITS
        a, b = Decimal(a), Decimal(b)
        y = Decimal(y) if x > 0.5 else 1 - Decimal(x)
        x = 1 - y
        tiny, tolerance = Decimal(TINY), Decimal(10) ** -(FRACTION_DIGITS - 15)
        c, d = Decimal(1), 1 - (a + b) * x / (a + 1)
        d = 1 / (d if abs(d) > tiny else tiny)
        result = d
        for m in range(1, MAX_ITERATIONS):
            for numerator in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
                              -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
                d = 1 + numerator * d
                d = 1 / (d if abs(d) > tiny else tiny)
                c = 1 + numerator / c
                c = c if abs(c) > tiny else tiny
                result *= c * d
            if abs(c * d - 1) <= tolerance:
                return float(result)
    raise ConvergenceError('the continued fraction of the incomplete beta function did not converge')


def incomplete_beta(a, b, x, y):
    """(I_x(a, b), 1 - I_x(a, b)), with y = 1 - x. The tail that the continued fraction gives directly is
    the one below about one half, so the smaller probability keeps its relative accuracy."""
    if x <= 0:
        return 0.0, 1.0
    if y <= 0:
        return 1.0, 0.0
    if x < (a + 1) / (a + b + 2):
        lower = math.exp(log_beta_factor(a, b, x, y)) * beta_continued_fraction(a, b, x, y) / a
        return lower, 1 - lower
    upper = math.exp(log_beta_factor(b, a, y, x)) * beta_continued_fraction(b, a, y, x) / b
    return 1 - upper, upper


def log_gamma_factor(a, x):
    """log(x**a exp(-x) / Gamma(a)). Far below a, x / a is used itself: 1 + (x - a) / a would lose its digits."""
    if a >= STIRLING_FROM:
        return (a * log_ratio_minus_difference(x / a, (x - a) / a) + 0.5 * math.log(a / (2 * math.pi))
                - stirling_correction(a))
    return a * math.log(x) - x - math.lgamma(a)


def incomplete_gamma(a, x):
    """(P(a, x), Q(a, x)) for x >= 5e-301: the series of DLMF 8.7.1 below a + 1, the continued fraction of 8.9.2
    above."""
    factor = math.exp(log_gamma_factor(a, x))
    if x < a + 1:
        term = total = 1 / a
        for k in range(1, MAX_ITERATIONS):
            term *= x / (a + k)
            total += term
            if term <= total * EPSILON:
                lower = factor * total
                return lower, 1 - lower
        raise ConvergenceError('the series of the incomplete gamma function did not converge')
    b, c = x + 1 - a, 1 / TINY
    d = 1 / b
    result = d
    for i in range(1, MAX_ITERATIONS):
        numerator = -i * (i - a)
        b += 2
        d = numerator * d + b
        d = 1 / (d if abs(d) > TINY else TINY)
        c = b + numerator / c
        c = c if abs(c) > TINY else TINY
        result *= c * d
        if abs(c * d - 1) <= EPSILON:
            upper = factor * result
            return 1 - upper, upper
    raise ConvergenceError('the continued fraction of the incomplete gamma function did not converge')


def tails(name, parameters, x):
    """(P(X <= x), P(X > x)) of a continuous distribution."""
    if name == 'normal':
        z = (x - parameters['mean']) / parameters['standard_deviation']
        return 0.5 * math.erfc(-z / math.sqrt(2)), 0.5 * math.erfc(z / math.sqrt(2))
    if name == 't':
        nu = parameters['degrees_of_freedom']
        if abs(x) > FAR_T:  # the beta argument nu / (nu + t**2) is nu / t**2
            beyond = leading_beta_term(nu / 2, 0.5, math.log(nu), abs(x) ** -nu)
        else:
            square = x * x
            beyond, _ = incomplete_beta(nu / 2, 0.5, nu / (nu + square), square / (nu + square))
        half = beyond / 2  # P(|T| > |x|) / 2, by symmetry
        return (1 - half, half) if x >= 0 else (half, 1 - half)
    if x <= 0:
        return 0.0, 1.0
    if name == 'chi_square':
        a = parameters['degrees_of_freedom'] / 2
        if x < NEAR_ZERO:  # P(a, x / 2) = (x / 2)**a / Gamma(a + 1) (DLMF 8.7.1); x / 2 itself could be rounded
            power = x ** a
            lower = power * 0.5 ** a / math.gamma(a + 1) if power else 0.0
            return lower, 1 - lower  # lower is below 1e-73 here, so 1 - lower is 1.0
        return incomplete_gamma(a, x / 2)
    d1, d2 = parameters['numerator_degrees_of_freedom'], parameters['denominator_degrees_of_freedom']
    ratio = d1 / d2 * x
    if ratio > FAR_RATIO:  # the beta argument of the upper tail, 1 / (1 + ratio), is 1 / ratio
        upper = leading_beta_term(d2 / 2, d1 / 2, math.log(d2 / d1), x ** -(d2 / 2))
        return 1 - upper, upper  # upper is below 1e-73 here, so 1 - upper is 1.0
    if ratio < 1 / FAR_RATIO:  # that of the lower tail, ratio / (1 + ratio), is the ratio
        lower = leading_beta_term(d1 / 2, d2 / 2, math.log(d1 / d2), x ** (d1 / 2))
        return lower, 1 - lower  # lower is below 1e-73 here, so 1 - lower is 1.0
    scaled = d1 * x
    return incomplete_beta(d1 / 2, d2 / 2, scaled / (scaled + d2), d2 / (scaled + d2))


def binomial_tails(n, p, k):
    """(P(X <= k), P(X > k)): P(X <= k) = I_(1-p)(n - k, k + 1) (DLMF 8.17.5)."""
    if k < 0:
        return 0.0, 1.0
    if k >= n:
        return 1.0, 0.0
    return incomplete_beta(n - k, k + 1, 1 - p, p)


def binomial_probability(n, p, k):
    """P(X = k) = C(n, k) p**k (1 - p)**(n - k), with C(n, k) = 1 / ((n + 1) B(k + 1, n - k + 1))."""
    if not 0 <= k <= n:
        return 0.0
    if p in (0, 1):
        return float(k == (0 if p == 0 else n))
    return math.exp(log_beta_factor(k + 1, n - k + 1, p, 1 - p)) / ((n + 1) * p * (1 - p))


def float_key(value):
    """An integer that orders the finite floats as their values do: adjacent floats have adjacent keys."""
    bits = struct.unpack('<q', struct.pack('<d', value))[0]
    return bits if bits >= 0 else -(bits & 0x7FFFFFFFFFFFFFFF)


def key_float(key):
    bits = key if key >= 0 else (-key) | -0x8000000000000000
    return struct.unpack('<d', struct.pack('<q', bits))[0]


def continuous_quantile(name, parameters, probability, upper):
    """The x at which the computed tail probability crosses the requested one. The tail that is below one
    half is matched, so a small probability keeps its relative accuracy."""
    use_upper = upper if probability < 0.5 else not upper
    target = probability if probability < 0.5 else 1 - probability  # exact for probability >= 0.5

    def past(x):  # False below the quantile and True from it on: both tests only change once as x rises
        lower_tail, upper_tail = tails(name, parameters, x)
        return upper_tail < target if use_upper else lower_tail >= target

    low_key = float_key(-LARGEST if name in ('normal', 't') else 0.0)
    high_key = float_key(LARGEST)
    if past(key_float(low_key)) or not past(key_float(high_key)):
        raise NotComputable(f'the quantile lies at or beyond the largest number that a double can hold, '
                            f'{LARGEST:.4g}')
    while high_key - low_key > 1:
        middle = (low_key + high_key) // 2
        if past(key_float(middle)):
            high_key = middle
        else:
            low_key = middle
    # The smallest x with P(X <= x) >= target, or the largest x with P(X > x) >= target. With these two
    # rules the upper quantile of a symmetric distribution is exactly the lower quantile with its sign changed.
    return key_float(low_key if use_upper else high_key)


def binomial_quantile(n, p, probability, upper):
    """The smallest k with P(X <= k) >= probability, or with P(X > k) <= probability. A tail probability can
    equal the requested one exactly, as P(X <= 2) = 1/2 does for 5 trials with probability 1/2; one rounding
    error would then move the answer by one. Within TIE_TOLERANCE the comparison is made exactly."""
    target = Fraction(probability)

    def reaches(k):
        lower_tail, upper_tail = binomial_tails(n, p, k)
        tail = upper_tail if upper else lower_tail
        if abs(tail - probability) > TIE_TOLERANCE * probability:
            return tail <= probability if upper else tail >= probability
        if n > EXACT_TRIALS:
            raise TooCloseToCall(
                f'The binomial quantile is too close to call: the probability at {k} successes equals '
                f'{probability} to within the accuracy of the calculation, and exact arithmetic is used only up '
                f'to {EXACT_TRIALS:,} trials')
        exact_lower = exact_binomial_lower(n, p, k)
        return 1 - exact_lower <= target if upper else exact_lower >= target

    low, high = -1, n  # the answer lies in (low, high]
    while high - low > 1:
        middle = (low + high) // 2
        if reaches(middle):
            high = middle
        else:
            low = middle
    return high


def exact_binomial_lower(n, p, k):
    """P(X <= k) as an exact fraction, for the floating-point p = a / d: the sum of C(n, j) a^j b^(n - j) / d^n
    with b = d - a. Each term follows from the one before by an exact integer division."""
    a, d = p.as_integer_ratio()
    b = d - a
    if b == 0:
        return Fraction(int(k >= n))
    term = total = b ** n
    for j in range(k):
        term = term * (n - j) * a // ((j + 1) * b)
        total += term
    return Fraction(total, d ** n)


def check_parameters(name, given):
    if name not in DISTRIBUTIONS:
        raise ValueError(f'Unknown distribution {name!r}; use {", ".join(DISTRIBUTIONS)}')
    parameters = dict(DEFAULTS.get(name, {}), **(given or {}))
    unknown = sorted(set(parameters) - set(DISTRIBUTIONS[name]))
    if unknown:
        raise ValueError(f'The {name} distribution has no parameter {unknown[0]!r}; it takes '
                         f'{", ".join(DISTRIBUTIONS[name])}')
    for parameter in DISTRIBUTIONS[name]:
        if parameter not in parameters:
            raise ValueError(f'The {name} distribution needs the parameter {parameter}')
        value = parameters[parameter]
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f'{parameter} must be a finite number, not {value!r}')
    if name == 'normal' and not parameters['standard_deviation'] > 0:
        raise ValueError('standard_deviation must be above 0')
    if name in ('t', 'chi_square', 'f'):
        for parameter in DISTRIBUTIONS[name]:
            if not MIN_DEGREES_OF_FREEDOM <= parameters[parameter] <= MAX_DEGREES_OF_FREEDOM:
                raise ValueError(f'{parameter} must be from {MIN_DEGREES_OF_FREEDOM} to {MAX_DEGREES_OF_FREEDOM:,}')
    if name == 'binomial':
        if type(parameters['trials']) is not int or not 0 <= parameters['trials'] <= MAX_TRIALS:
            raise ValueError(f'trials must be a whole number from 0 to {MAX_TRIALS:,}')
        if not 0 <= parameters['probability'] <= 1:
            raise ValueError('probability must be from 0 to 1')
    return parameters


def evaluate(name, function, parameters=None, value=None):
    """One value of one function of one distribution, as a JSON-ready result."""
    parameters = check_parameters(name, parameters)
    if function not in FUNCTIONS:
        raise ValueError(f'Unknown function {function!r}; use {", ".join(FUNCTIONS)}')
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f'The value must be a finite number, not {value!r}')
    convention = CONVENTIONS[function]
    if function in ('quantile', 'upper_quantile') and name != 'binomial':
        convention += '; ' + CONVENTIONS['floating_point']
    result = dict(distribution=name, definition=CONVENTIONS[name], parameters=parameters, function=function,
                  value=value, result=None, convention=convention, method=METHODS[name])
    if function in ('quantile', 'upper_quantile'):
        if not 0 < value < 1:
            raise ValueError('A quantile needs a probability above 0 and below 1')
        upper = function == 'upper_quantile'
        if name == 'binomial':
            result['result'] = binomial_quantile(parameters['trials'], parameters['probability'], value, upper)
        elif value == 0.5 and name in ('normal', 't'):  # the computed tails are flat at one half near the centre
            result['result'] = float(parameters['mean']) if name == 'normal' else 0.0
        else:
            result['result'] = continuous_quantile(name, parameters, value, upper)
        return result
    if name == 'binomial':
        n, p = parameters['trials'], parameters['probability']
        if value != math.floor(value):
            raise ValueError('The binomial distribution takes a whole number of successes')
        k = int(value)
        if function == 'probability':
            result['result'] = binomial_probability(n, p, k)
        else:
            lower_tail, upper_tail = binomial_tails(n, p, k)
            result['result'] = lower_tail if function == 'cumulative_probability' else upper_tail
        return result
    if function == 'probability':
        raise ValueError('probability, P(X = k), is defined here for the binomial distribution only')
    lower_tail, upper_tail = tails(name, parameters, float(value))
    result['result'] = lower_tail if function == 'cumulative_probability' else upper_tail
    return result


METHODS = {
    'normal': 'erfc (DLMF 7.2.2); quantiles by bisection over the floating-point numbers',
    't': 'P(|T| > |t|) = I_x(nu/2, 1/2) with x = nu / (nu + t^2) (DLMF 8.17.2, 8.17.22); beyond |t| = 1e150 the '
         'first term of 8.17.7',
    'chi_square': 'P(a, x) and Q(a, x) with a = nu/2 and x = chi^2/2 (DLMF 8.2.4, 8.7.1, 8.9.2); below chi^2 = 1e-300 '
                  'the first term of 8.7.1',
    'f': 'I_x(d1/2, d2/2) with x = d1 F / (d1 F + d2) (DLMF 8.17.2, 8.17.22); where d1 F / d2 is beyond 1e300 or '
         'below 1e-300 the first term of 8.17.7',
    'binomial': 'P(X <= k) = I_(1-p)(n - k, k + 1) (DLMF 8.17.5); P(X = k) from the beta factor',
}

VERIFICATION = ('Compared in CI (docs/validation/validate_statistics.py) with 50-digit references, within 1e-12 '
                'relative, and with SciPy, within 1e-9, on a grid of arguments within the parameter limits. '
                'Accuracy is not claimed outside the tested grid.')


def distribution_report(name, function, parameters=None, value=None):
    """evaluate() as a versioned report: the contract of schemas/distribution-1.0.0.schema.json."""
    from . import __version__
    return dict(report='probability_distribution', contract_version=CONTRACT_VERSION, engine_version=__version__,
                **evaluate(name, function, parameters, value), verification=VERIFICATION)

