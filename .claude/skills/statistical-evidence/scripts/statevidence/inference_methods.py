"""Estimation and tests for one mean, two independent means (Welch), paired means and one proportion.

Paired means are the one-mean methods applied to the differences within each pair. Means, variances, the
squares of the test statistics and Welch's degrees of freedom are exact fractions, each rounded once at the
end; tail probabilities and quantiles come from the verified distributions module. A number given by a user,
such as a null value or a summary statistic, is read as the shortest decimal that rounds to it, so 0.1 is
one tenth. A result that cannot be supported is refused with a reason (Refusal), never approximated.
"""
import math
from fractions import Fraction

from .descriptive import ScaledValues
from .distributions import MAX_DEGREES_OF_FREEDOM, continuous_quantile, tails
from .exact_numbers import sqrt_to_float, to_float

ALTERNATIVES = ('two_sided', 'greater', 'less')
TESTS = ('exact', 'score')
LOWEST_SIGNIFICANCE_LEVEL = Fraction(1, 1000)
HIGHEST_SIGNIFICANCE_LEVEL = Fraction(1, 2)
EXACT_TEST_MAX_TRIALS = 10_000  # the cap of the released exact test (D-04), for exact integer sums
MAX_TRIALS = 100_000_000  # the largest number of units tested in v0.2.0
MIN_EXPECTED_COUNT = 10  # successes and failures expected under the null value (IMS 2e, 16.2.1)
STANDARD_NORMAL = {'mean': 0, 'standard_deviation': 1}


class Refusal(Exception):
    """No supported result: reason is a code of the inference contract."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def given_number(value, what):
    """A finite int or float as an exact fraction of the shortest decimal that rounds to it."""
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f'{what} must be a finite number, not {value!r}')
    return Fraction(repr(value)) if type(value) is float else Fraction(value)


def check_significance_level(alpha):
    """A level the user gives, as a number from 0.001 to 0.5; or an exact fraction that the inference report
    passes, such as a level divided among several analyses, which may be smaller."""
    if type(alpha) is Fraction and 0 < alpha <= HIGHEST_SIGNIFICANCE_LEVEL:
        return alpha
    level = given_number(alpha, 'The significance level')
    if not LOWEST_SIGNIFICANCE_LEVEL <= level <= HIGHEST_SIGNIFICANCE_LEVEL:
        raise ValueError(f'The significance level must be from {float(LOWEST_SIGNIFICANCE_LEVEL)} to '
                         f'{float(HIGHEST_SIGNIFICANCE_LEVEL)}, not {alpha!r}')
    return level


def check_alternative(alternative):
    if alternative not in ALTERNATIVES:
        raise ValueError(f'The alternative must be one of {", ".join(ALTERNATIVES)}, not {alternative!r}')


def as_float(fraction):
    value, reason = to_float(fraction)
    if reason:
        raise Refusal('outside_double_range')
    return value


class Sample:
    """The count, mean and sum of squared deviations of one sample, exactly."""

    def __init__(self, n, mean, squares):
        self.n, self.mean, self.squares = n, mean, squares

    @classmethod
    def from_readings(cls, readings):
        """readings: (digits, exponent) pairs of exact_numbers.read_decimal."""
        scaled = ScaledValues(readings)
        if not scaled.n:
            return cls(0, None, Fraction(0))
        # scaled.second is the sum of (n x - total)**2 in scaled units, n**2 times the sum of squared deviations
        squares = Fraction(scaled.second, scaled.n ** 2) * Fraction(10) ** (2 * scaled.exponent)
        return cls(scaled.n, scaled.value(scaled.mean), squares)

    @classmethod
    def from_summary(cls, n, mean, standard_deviation):
        if type(n) is not int or n < 0:
            raise ValueError(f'The number of values must be a whole number of 0 or more, not {n!r}')
        deviation = given_number(standard_deviation, 'The standard deviation')
        if deviation < 0:
            raise ValueError('The standard deviation must be 0 or more')
        return cls(n, given_number(mean, 'The mean'), deviation ** 2 * max(n - 1, 0))

    @property
    def variance(self):
        return self.squares / (self.n - 1)


def one_mean(sample, null_value, alternative, alpha):
    """The mean with its t interval and, if a null value is given, the one-sample t test."""
    level, null = check_significance_level(alpha), optional_null(null_value)
    check_alternative(alternative)
    if sample.n < 2:
        raise Refusal('needs_two_values')
    if not sample.squares:
        raise Refusal('no_variation')
    return t_result(sample.mean, sample.variance / sample.n, sample.n - 1, null, alternative, level)


def welch(first, second, null_value, alternative, alpha):
    """The difference of two independent means, first minus second, with Welch's t interval and test."""
    level, null = check_significance_level(alpha), optional_null(null_value)
    check_alternative(alternative)
    if first.n < 2 or second.n < 2:
        raise Refusal('needs_two_values')
    v1, v2 = first.variance / first.n, second.variance / second.n
    if not v1 + v2:
        raise Refusal('no_variation')
    degrees = as_float((v1 + v2) ** 2 / (v1 ** 2 / (first.n - 1) + v2 ** 2 / (second.n - 1)))
    return t_result(first.mean - second.mean, v1 + v2, degrees, null, alternative, level)


def optional_null(null_value):
    return None if null_value is None else given_number(null_value, 'The null value')


def t_result(estimate, variance, degrees, null, alternative, level):
    """estimate and variance (of the estimate) are exact; degrees of freedom are a number."""
    if degrees > MAX_DEGREES_OF_FREEDOM:
        raise Refusal('degrees_of_freedom_above_limit')
    parameters = {'degrees_of_freedom': degrees}
    critical = continuous_quantile('t', parameters, float(tail_probability(level, alternative)), upper=True)
    result = dict(estimate=as_float(estimate), standard_error=sqrt_to_float(variance)[0], degrees_of_freedom=degrees,
                  critical_value=critical, interval=bounds(estimate, Fraction(critical) ** 2 * variance, alternative,
                                                           level))
    statistic = None if null is None else signed_root((estimate - null) ** 2 / variance, estimate - null)
    return result | test_outcome(statistic, lambda x: tails('t', parameters, x), alternative)


def tail_probability(level, alternative):
    return level / 2 if alternative == 'two_sided' else level


def bounds(estimate, margin_squared, alternative, level):
    """The interval that matches the alternative: two-sided, or the one bound of a one-sided test."""
    margin = Fraction(sqrt_to_float(margin_squared)[0])
    lower = as_float(estimate - margin) if alternative != 'less' else None
    upper = as_float(estimate + margin) if alternative != 'greater' else None
    return interval(lower, upper, alternative, level)


def interval(lower, upper, alternative, level):
    sides = {'two_sided': 'two_sided', 'greater': 'lower_bound', 'less': 'upper_bound'}[alternative]
    return dict(sides=sides, confidence_level=float(1 - level), lower=lower, upper=upper)


def signed_root(square, sign):
    """(the root with the sign of sign, None) or (None, the reason it cannot be represented)."""
    root, reason = sqrt_to_float(square)
    return (None, reason) if reason else (math.copysign(root, sign) if sign else 0.0, None)


def test_outcome(statistic, tail_function, alternative):
    """The statistic and its p-value; a p-value below the smallest double is unavailable, never zero."""
    if statistic is None:
        return dict(statistic=None, statistic_not_available=None, p_value=None, p_value_not_available=None)
    value, reason = statistic
    if reason:
        return dict(statistic=None, statistic_not_available=reason, p_value=None,
                    p_value_not_available='below_smallest_representable_number')
    lower, upper = tail_function(value)
    p_value = min(1.0, 2 * min(lower, upper)) if alternative == 'two_sided' else \
        upper if alternative == 'greater' else lower
    return describe_p_value(value, p_value)


def describe_p_value(statistic, p_value):
    if p_value == 0:
        return dict(statistic=statistic, statistic_not_available=None, p_value=None,
                    p_value_not_available='below_smallest_representable_number')
    return dict(statistic=statistic, statistic_not_available=None, p_value=p_value, p_value_not_available=None)


def one_proportion(successes, trials, null_value, alternative, alpha, test):
    """The proportion with its Wilson interval and, if a null value is given, the exact binomial test or the
    score test."""
    check_counts(successes, trials)
    level, null = check_significance_level(alpha), optional_null(null_value)
    check_alternative(alternative)
    if test not in TESTS:
        raise ValueError(f'The test must be one of {", ".join(TESTS)}, not {test!r}')
    if null is not None and not 0 < null < 1:
        raise ValueError('The null proportion must be above 0 and below 1')
    if not trials:
        raise Refusal('no_trials')
    critical = continuous_quantile('normal', STANDARD_NORMAL, float(tail_probability(level, alternative)), upper=True)
    lower, upper = wilson_interval(successes, trials, Fraction(critical))
    result = dict(estimate=successes / trials, standard_error=None, degrees_of_freedom=None, critical_value=critical,
                  interval=interval(lower if alternative != 'less' else None,
                                    upper if alternative != 'greater' else None, alternative, level))
    if null is None:
        return result | test_outcome(None, None, alternative)
    if test == 'exact':
        if trials > EXACT_TEST_MAX_TRIALS:
            raise Refusal('too_many_trials_for_exact_test')
        return result | describe_p_value(successes, exact_binomial_p_value(successes, trials, null, alternative))
    return result | score_test(successes, trials, null, alternative)


def check_counts(successes, trials):
    if type(successes) is not int or type(trials) is not int or not 0 <= successes <= trials:
        raise ValueError('Require whole numbers with 0 <= successes <= trials')
    if trials > MAX_TRIALS:
        raise ValueError(f'One proportion is tested up to {MAX_TRIALS:,} trials')


def score_test(successes, trials, null, alternative):
    expected = trials * null
    if min(expected, trials - expected) < MIN_EXPECTED_COUNT:
        raise Refusal('success_failure_condition_not_met')
    variance = expected * (1 - null)
    statistic = signed_root((successes - expected) ** 2 / variance, successes - expected)
    result = test_outcome(statistic, lambda z: tails('normal', STANDARD_NORMAL, z), alternative)
    return result | dict(standard_error=sqrt_to_float(null * (1 - null) / trials)[0])


def exact_binomial_p_value(successes, trials, null, alternative):
    """Exact sums of C(n, j) a^j b^(n - j) / d^n for the null proportion a / d, with b = d - a. Two-sided:
    every count no more likely than the observed one, compared as integers, so ties are exact."""
    a, d = null.numerator, null.denominator
    b = d - a
    observed = math.comb(trials, successes) * a ** successes * b ** (trials - successes)
    total, weight = 0, b ** trials
    for count in range(trials + 1):
        if (count >= successes if alternative == 'greater' else count <= successes if alternative == 'less'
                else weight <= observed):
            total += weight
        weight = weight * (trials - count) * a // ((count + 1) * b)
    return total / d ** trials  # one correctly rounded division of two integers


def wilson_interval(successes, trials, z):
    """The Wilson score interval for the critical value z (an exact fraction): the centre (k + z^2/2) / (n + z^2)
    plus or minus z sqrt(k (n - k) / n + z^2 / 4) / (n + z^2). At 0 and all successes a limit is exactly 0 or 1."""
    square = z * z
    centre = (successes + square / 2) / (trials + square)
    half = Fraction(sqrt_to_float(square * (Fraction(successes * (trials - successes), trials) + square / 4)
                                  / (trials + square) ** 2)[0])
    lower = 0.0 if successes == 0 else max(0.0, float(centre - half))
    upper = 1.0 if successes == trials else min(1.0, float(centre + half))
    return lower, upper
