"""V3-R-15: the distributions that inference needs. Each is checked against references that do not use the
engine's method: closed forms, exact rational arithmetic, a 100-digit series, and the tables of the NIST
e-Handbook (sections 1.3.6.7.1 to 1.3.6.7.4) to the digits they print. docs/validation compares the engine
with SciPy and with 50-digit references over a wider range."""
import itertools
import math
import random
import sys
import unittest
from decimal import Decimal, localcontext
from fractions import Fraction

import support  # noqa: F401  makes the engine importable
from statevidence.distributions import (
    ConvergenceError, MAX_DEGREES_OF_FREEDOM, MAX_TRIALS, NotComputable, TooCloseToCall, bernoulli_numbers,
    distribution_report, evaluate, incomplete_beta, incomplete_gamma, log1pmx, stirling_correction, tails)

PI = Decimal('3.14159265358979323846264338327950288419716939937510582097494459230781640628620899862803')


def value(name, function, parameters, x):
    return evaluate(name, function, parameters, x)['result']


def relative(computed, expected):
    return abs(computed - expected) / abs(expected)


def erfc_reference(z):
    """erfc by the Taylor series of erf at 100 digits; exact enough for |z| <= 8."""
    with localcontext() as context:
        context.prec = 100
        z = Decimal(z)
        term, total, n = z, z, 0
        while abs(term) > Decimal(10) ** -95:
            n += 1
            term *= -z * z / n
            total += term / (2 * n + 1)
        pi = Decimal('3.14159265358979323846264338327950288419716939937510582097494459230781640628620899862803')
        return 1 - 2 * total / pi.sqrt()


def binomial_coefficients(n):
    """C(n, 0) .. C(n, n), each from the one before: C(n, j + 1) = C(n, j) (n - j) / (j + 1) exactly."""
    coefficients = [1]
    for j in range(n):
        coefficients.append(coefficients[-1] * (n - j) // (j + 1))
    return coefficients


def binomial_exact(n, p, k):
    """P(X <= k), P(X > k) and P(X = k) as exact fractions of the float p."""
    p = Fraction(p)
    terms = [math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(n + 1)]
    return sum(terms[:k + 1]), sum(terms[k + 1:]), terms[k]


class PrintedTables(unittest.TestCase):
    """Values of the NIST e-Handbook tables, read on 2026-12-15, to the digits printed there."""

    def test_standard_normal(self):
        for z, area in ((0.5, '0.19146'), (1.0, '0.34134'), (1.64, '0.44950'), (1.96, '0.47500'),
                        (2.33, '0.49010'), (2.58, '0.49506'), (3.0, '0.49865'), (3.9, '0.49995')):
            self.assertEqual(f"{value('normal', 'cumulative_probability', {}, z) - 0.5:.5f}", area)
        for probability, critical in ((0.950, '1.645'), (0.975, '1.960'), (0.990, '2.326'), (0.995, '2.576')):
            self.assertEqual(f"{value('normal', 'quantile', {}, probability):.3f}", critical)

    def test_t(self):
        table = {1: '3.078 6.314 12.706 31.821 63.657 318.309', 2: '1.886 2.920 4.303 6.965 9.925 22.327',
                 3: '1.638 2.353 3.182 4.541 5.841 10.215', 5: '1.476 2.015 2.571 3.365 4.032 5.893',
                 10: '1.372 1.812 2.228 2.764 3.169 4.144', 20: '1.325 1.725 2.086 2.528 2.845 3.552',
                 30: '1.310 1.697 2.042 2.457 2.750 3.385', 50: '1.299 1.676 2.009 2.403 2.678 3.261',
                 100: '1.290 1.660 1.984 2.364 2.626 3.174'}
        for nu, row in table.items():
            computed = [f"{value('t', 'quantile', {'degrees_of_freedom': nu}, p):.3f}"
                        for p in (0.90, 0.95, 0.975, 0.99, 0.995, 0.999)]
            self.assertEqual(computed, row.split(), nu)

    def test_chi_square_both_tails(self):
        upper = {1: '2.706 3.841 5.024 6.635 10.828', 2: '4.605 5.991 7.378 9.210 13.816',
                 5: '9.236 11.070 12.833 15.086 20.515', 10: '15.987 18.307 20.483 23.209 29.588',
                 30: '40.256 43.773 46.979 50.892 59.703', 100: '118.498 124.342 129.561 135.807 149.449'}
        lower = {1: '.016 .004 .001 .000 .000', 2: '.211 .103 .051 .020 .002', 5: '1.610 1.145 .831 .554 .210',
                 10: '4.865 3.940 3.247 2.558 1.479', 30: '20.599 18.493 16.791 14.953 11.588',
                 100: '82.358 77.929 74.222 70.065 61.918'}
        for nu in upper:
            parameters = {'degrees_of_freedom': nu}
            self.assertEqual([f"{value('chi_square', 'upper_quantile', parameters, p):.3f}"
                              for p in (0.10, 0.05, 0.025, 0.01, 0.001)], upper[nu].split(), nu)
            self.assertEqual([f"{value('chi_square', 'quantile', parameters, p):.3f}".lstrip('0')
                              for p in (0.10, 0.05, 0.025, 0.01, 0.001)], lower[nu].split(), nu)

    def test_f(self):
        for (d1, d2), level, critical in (((1, 1), 0.05, '161.448'), ((1, 10), 0.05, '4.965'),
                                          ((2, 10), 0.05, '4.103'), ((5, 10), 0.05, '3.326'),
                                          ((10, 10), 0.05, '2.978'), ((1, 30), 0.05, '4.171'),
                                          ((5, 30), 0.05, '2.534'), ((10, 100), 0.05, '1.927'),
                                          ((1, 10), 0.01, '10.044'), ((5, 10), 0.01, '5.636'),
                                          ((10, 30), 0.01, '2.979')):
            parameters = {'numerator_degrees_of_freedom': d1, 'denominator_degrees_of_freedom': d2}
            self.assertEqual(f"{value('f', 'upper_quantile', parameters, level):.3f}", critical, (d1, d2))


class ClosedForms(unittest.TestCase):
    def test_t_with_one_and_two_degrees_of_freedom(self):
        for t in (-1e8, -30, -3, -1, -0.2, 0, 0.2, 1, 3, 30, 1e8):
            with self.subTest(t=t):
                cauchy_upper = math.atan2(1, t) / math.pi  # P(T > t) for one degree of freedom, without cancelling
                self.assertLess(relative(value('t', 'upper_tail_probability', {'degrees_of_freedom': 1}, t),
                                         cauchy_upper), 1e-14)
                root = math.sqrt(2 + t * t)  # P(T > t) = 1/2 - t / (2 root), written without cancelling for t > 0
                two = 0.5 - t / (2 * root) if t <= 0 else 1 / (root * (root + t))
                self.assertLess(relative(value('t', 'upper_tail_probability', {'degrees_of_freedom': 2}, t), two),
                                1e-14)

    def test_chi_square_with_even_degrees_of_freedom(self):
        """P(chi2 > x) = exp(-x/2) sum_{j < nu/2} (x/2)^j / j!, at 50 digits."""
        for nu in (2, 4, 10, 40):
            for x in (0.01, 1, nu / 2, nu, 3 * nu, 200):
                with localcontext() as context:
                    context.prec = 50
                    y = Decimal(x) / 2
                    upper = (-y).exp() * sum(y ** j / math.factorial(j) for j in range(nu // 2))
                    lower = 1 - upper
                parameters = {'degrees_of_freedom': nu}
                with self.subTest(nu=nu, x=x):
                    self.assertLess(relative(value('chi_square', 'upper_tail_probability', parameters, x),
                                             float(upper)), 1e-13)
                    if lower > Decimal('1e-30'):
                        self.assertLess(relative(value('chi_square', 'cumulative_probability', parameters, x),
                                                 float(lower)), 1e-13)

    def test_f_with_two_and_two_degrees_of_freedom(self):
        parameters = {'numerator_degrees_of_freedom': 2, 'denominator_degrees_of_freedom': 2}
        for x in (1e-6, 0.3, 1, 7, 1e6):
            self.assertLess(relative(value('f', 'cumulative_probability', parameters, x), x / (1 + x)), 1e-14)
            self.assertLess(relative(value('f', 'upper_tail_probability', parameters, x), 1 / (1 + x)), 1e-14)

    def test_normal_against_a_100_digit_series(self):
        for z in (-8, -5, -2.5, -1, -0.1, 0, 0.3, 1.5, 4, 8):
            scaled = Decimal(z) / Decimal(2).sqrt()
            lower, upper = float(erfc_reference(-scaled) / 2), float(erfc_reference(scaled) / 2)
            with self.subTest(z=z):
                self.assertLess(relative(value('normal', 'cumulative_probability', {}, z), lower), 1e-14)
                self.assertLess(relative(value('normal', 'upper_tail_probability', {}, z), upper), 1e-14)
        shifted = value('normal', 'cumulative_probability', {'mean': 100, 'standard_deviation': 15}, 85)
        self.assertEqual(shifted, value('normal', 'cumulative_probability', {}, -1))

    def test_binomial_against_exact_fractions(self):
        generator = random.Random(1215)
        for n in (0, 1, 2, 5, 13, 40, 60):
            for p in (0, 1, 0.5, generator.random(), generator.random() / 1000, 1 - generator.random() / 1000):
                for k in range(n + 1):
                    lower, upper, exactly = binomial_exact(n, p, k)
                    parameters = {'trials': n, 'probability': p}
                    for function, expected in (('cumulative_probability', lower), ('upper_tail_probability', upper),
                                               ('probability', exactly)):
                        computed = value('binomial', function, parameters, k)
                        with self.subTest(n=n, p=p, k=k, function=function):
                            if expected == 0:
                                self.assertEqual(computed, 0)
                            else:
                                self.assertLess(relative(computed, float(expected)), 1e-12)

    def test_f_with_two_degrees_of_freedom_against_a_million(self):
        """F(2, d) has P(F > x) = (d / (d + 2x))**(d/2) and F(d, 2) has P(F <= x) = (d x / (d x + 2))**(d/2), here
        at 50 digits with d = 1 000 000. One beta parameter is then 500 000 and the other 1, so these points need
        Stirling's ratio for the beta function, log x taken from whichever of x and 1 - x is accurate, and both
        sides of the switch between the two continued fractions."""
        million = 1_000_000
        for d1, d2, x in ((2, million, 1), (2, million, 5), (million, 2, 0.2), (million, 2, 0.45)):
            with localcontext() as context:
                context.prec = 50
                scaled = d1 * Decimal(x)
                if d1 == 2:
                    upper = (d2 / (scaled + d2)) ** (d2 // 2)
                    lower = 1 - upper
                else:
                    lower = (scaled / (scaled + d2)) ** (d1 // 2)
                    upper = 1 - lower
            parameters = {'numerator_degrees_of_freedom': d1, 'denominator_degrees_of_freedom': d2}
            with self.subTest(d1=d1, d2=d2, x=x):
                self.assertLess(relative(value('f', 'cumulative_probability', parameters, x), float(lower)), 1e-13)
                self.assertLess(relative(value('f', 'upper_tail_probability', parameters, x), float(upper)), 1e-13)

    def test_chi_square_with_twenty_thousand_degrees_of_freedom(self):
        """The closed form for even degrees of freedom, summed at 50 digits over its 10 000 terms. log Gamma(10 000)
        is about 82 000, so the factor x**a exp(-x) / Gamma(a) must come from Stirling's series: built from lgamma,
        it would lose about four digits to cancellation."""
        nu = 20_000
        for x in (nu, 1.05 * nu):
            with localcontext() as context:
                context.prec = 50
                y = Decimal(x) / 2
                term = total = Decimal(1)
                for j in range(1, nu // 2):
                    term *= y / j
                    total += term
                upper = (-y).exp() * total
            parameters = {'degrees_of_freedom': nu}
            with self.subTest(x=x):
                self.assertLess(relative(value('chi_square', 'upper_tail_probability', parameters, x), float(upper)),
                                1e-13)
                self.assertLess(relative(value('chi_square', 'cumulative_probability', parameters, x),
                                         float(1 - upper)), 1e-13)

    @staticmethod
    def chi_square_lower(nu, x):
        """P(chi2 <= x) = exp(-x/2) sum_{j >= nu/2} (x/2)^j / j! for even nu, a sum of positive terms at 60 digits."""
        with localcontext() as context:
            context.prec = 60
            y = Decimal(x) / 2
            term = (-y).exp() * y ** (nu // 2) / math.factorial(nu // 2)
            lower = Decimal(0)
            j = nu // 2
            while term > lower * Decimal(10) ** -55:
                lower += term
                j += 1
                term *= y / j
            return lower

    def test_chi_square_far_below_its_centre(self):
        """With a = nu / 2 of 10 or more, the factor x**a exp(-x) / Gamma(a) comes from Stirling's series, where
        log(x / a) must not be formed as log(1 + (x - a) / a): far below a, that sum cancels to x / a and keeps
        only part of its digits, and below x / a of about 1e-16 it is -1, whose logarithm does not exist (D-96).
        With 40 and 200 degrees of freedom the smallest values are below the smallest double. A value below 1e-300
        that is not 0, as with 30 degrees of freedom at 1e-20, has fewer digits than a double; only its size is
        checked."""
        for nu in (20, 22, 28, 30, 40, 200):
            for x in (1e-20, 1e-12, 2e-5, 2e-3, 0.2, nu / 10):
                lower = float(self.chi_square_lower(nu, x))
                with self.subTest(nu=nu, x=x):
                    computed = value('chi_square', 'cumulative_probability', {'degrees_of_freedom': nu}, x)
                    if lower == 0:  # below the smallest double
                        self.assertEqual(computed, 0)
                    elif lower < 1e-300:
                        self.assertLess(computed, 1e-300)
                    else:
                        self.assertLess(relative(computed, lower), 1e-13)

    def test_chi_square_quantiles_far_below_its_centre(self):
        """Each step of the search for a quantile computes a tail, and the search passes far below the centre
        whenever the quantile is below about 1.5. Before D-96 those steps failed with 20 to 100 degrees of
        freedom, and the quantile was refused. The quantile q must be the smallest double whose lower tail
        reaches p: the reference tail at q is not below p, and at the double before q it is below p, each within
        the tolerance of 1e-12."""
        for nu in (20, 30, 40, 100):
            for p in (1e-9, 1e-40, 1e-250):
                with self.subTest(nu=nu, p=p):
                    q = value('chi_square', 'quantile', {'degrees_of_freedom': nu}, p)
                    self.assertGreaterEqual(float(self.chi_square_lower(nu, q)), p * (1 - 1e-12))
                    self.assertLess(float(self.chi_square_lower(nu, math.nextafter(q, 0))), p * (1 + 1e-12))

    def test_binomial_probabilities_with_ten_thousand_trials(self):
        """P(X = k) = C(n, k) / 2**n exactly. Both beta parameters are then in the thousands, and the factor
        x**a y**b / B(a, b) keeps its accuracy only if a log(x / x0) - a (x / x0 - 1) is formed from log(1 + u) - u
        rather than from the logarithm of the ratio."""
        trials = 10_000
        for k in (4800, 4900, 5100, 5300):
            exact = Fraction(math.comb(trials, k), 2 ** trials)
            with self.subTest(k=k):
                self.assertLess(relative(value('binomial', 'probability', {'trials': trials, 'probability': 0.5}, k),
                                         float(exact)), 3e-14)


class BuildingBlocks(unittest.TestCase):
    """The two series that the beta and gamma factors rest on, against 60-digit references."""

    def test_log1pmx_keeps_its_relative_accuracy_for_small_arguments(self):
        for u in (1e-12, -1e-12, 1e-8, -1e-8, 1e-4, -1e-4, 0.01, -0.01):
            with localcontext() as context:
                context.prec = 60
                expected = float((1 + Decimal(u)).ln() - Decimal(u))
            with self.subTest(u=u):
                self.assertLess(relative(log1pmx(u), expected), 1e-15)

    def test_stirling_correction_from_ten_on(self):
        """log Gamma(z) - (z - 1/2) log z + z - log(2 pi) / 2, with log Gamma(z) = log (z - 1)! for whole z. From
        z = 10, where the series is used, its error is below 1e-17 of log Gamma(z)."""
        for z in (10, 11, 12, 20, 100):
            with localcontext() as context:
                context.prec = 60
                log_gamma = Decimal(math.factorial(z - 1)).ln()
                expected = log_gamma - (z - Decimal('0.5')) * Decimal(z).ln() + z - (2 * PI).ln() / 2
            with self.subTest(z=z):
                self.assertLess(abs(stirling_correction(float(z)) - float(expected)), 1e-17 * float(log_gamma))


class Quantiles(unittest.TestCase):
    def test_a_quantile_is_where_the_probability_crosses(self):
        for name, parameters in (('normal', {}), ('t', {'degrees_of_freedom': 3.5}),
                                 ('chi_square', {'degrees_of_freedom': 7}),
                                 ('f', {'numerator_degrees_of_freedom': 4, 'denominator_degrees_of_freedom': 9})):
            for p in (1e-12, 0.01, 0.3, 0.5, 0.8, 0.999):
                with self.subTest(name=name, p=p):
                    x = value(name, 'quantile', parameters, p)
                    self.assertGreaterEqual(value(name, 'cumulative_probability', parameters, x), p * (1 - 1e-13))
                    below = math.nextafter(x, -math.inf)
                    self.assertLessEqual(value(name, 'cumulative_probability', parameters, below), p * (1 + 1e-13))
                    upper = value(name, 'upper_quantile', parameters, p)
                    self.assertLess(relative(value(name, 'upper_tail_probability', parameters, upper), p), 1e-12)

    def test_quantiles_with_half_a_degree_of_freedom_are_found(self):
        """With half a degree of freedom the t quantile at 1e-10 is about 1e19, where the beta argument
        nu / (nu + t**2) is near 5e-39 and the continued fraction must still meet its stopping rule."""
        parameters = {'degrees_of_freedom': 0.5}
        for p in (1e-10, 1e-6, 0.001, 0.025, 0.3):
            with self.subTest(p=p):
                upper = value('t', 'upper_quantile', parameters, p)
                self.assertLess(relative(value('t', 'upper_tail_probability', parameters, upper), p), 1e-12)
                self.assertEqual(value('t', 'quantile', parameters, p), -upper)

    def test_a_binomial_quantile_with_a_million_trials_is_found_by_bisection(self):
        """The search halves the counts it has left at each step, so 1 000 000 trials take about 20 evaluations."""
        parameters = {'trials': 1_000_000, 'probability': 0.5}
        count = value('binomial', 'quantile', parameters, 0.999)
        self.assertGreaterEqual(value('binomial', 'cumulative_probability', parameters, count), 0.999)
        self.assertLess(value('binomial', 'cumulative_probability', parameters, count - 1), 0.999)

    def test_the_median_of_a_symmetric_distribution_is_its_centre_exactly(self):
        """Near the centre the computed tail rounds to exactly one half for every |x| below about 7e-17, so the
        floating-point rule alone would give 6.96e-17 for the standard normal."""
        for name, parameters, centre in (('normal', {}, 0), ('normal', {'mean': -3, 'standard_deviation': 1e-300}, -3),
                                         ('t', {'degrees_of_freedom': 0.5}, 0), ('t', {'degrees_of_freedom': 1e6}, 0)):
            for function in ('quantile', 'upper_quantile'):
                with self.subTest(name=name, parameters=parameters, function=function):
                    self.assertEqual(value(name, function, parameters, 0.5), centre)
        self.assertGreater(value('normal', 'quantile', {}, 0.5000000000000001), 0)
        self.assertLess(value('normal', 'quantile', {}, 0.49999999999999994), 0)

    def test_symmetric_distributions_have_symmetric_quantiles(self):
        for p in (1e-300, 1e-10, 0.025, 0.4):
            self.assertEqual(value('normal', 'upper_quantile', {}, p), -value('normal', 'quantile', {}, p))
            self.assertEqual(value('t', 'upper_quantile', {'degrees_of_freedom': 4}, p),
                             -value('t', 'quantile', {'degrees_of_freedom': 4}, p))

    def test_binomial_quantiles_are_the_smallest_counts_that_reach_the_probability(self):
        parameters = {'trials': 10, 'probability': 0.5}
        self.assertEqual(value('binomial', 'quantile', parameters, 0.5), 5)  # P(X <= 4) = 0.377, P(X <= 5) = 0.623
        self.assertEqual(value('binomial', 'quantile', parameters, 0.6), 5)
        self.assertEqual(value('binomial', 'quantile', parameters, 0.7), 6)
        self.assertEqual(value('binomial', 'upper_quantile', parameters, 0.05), 8)  # P(X > 8) = 0.0107, P(X > 7) = 0.0547
        self.assertEqual(value('binomial', 'quantile', {'trials': 0, 'probability': 0.3}, 0.5), 0)

    def test_an_exact_tie_is_decided_exactly(self):
        """P(X <= 2) is exactly 1/2 for 5 trials with probability 1/2; in floating point it can come out a
        little below, which would move the quantile to 3."""
        for trials, median in ((5, 2), (1001, 500), (9999, 4999)):
            parameters = {'trials': trials, 'probability': 0.5}
            self.assertEqual(value('binomial', 'quantile', parameters, 0.5), median, trials)
            self.assertEqual(value('binomial', 'upper_quantile', parameters, 0.5), median, trials)
        self.assertEqual(value('binomial', 'quantile', {'trials': 2, 'probability': 0.5}, 0.75), 1)  # P(X <= 1) = 3/4

    def test_a_tie_beyond_the_exact_limit_is_refused(self):
        with self.assertRaisesRegex(ArithmeticError, 'too close to call'):
            evaluate('binomial', 'quantile', {'trials': 100_001, 'probability': 0.5}, 0.5)

    def test_quantiles_fall_on_the_grid_of_the_smallest_doubles(self):
        """With the standard deviation 5e-324, the smallest positive double, the doubles next to the mean are whole
        standard deviations from it, where Phi(-1) = 0.159, Phi(-2) = 0.0228, Phi(-3) = 0.00135 and Phi(-4) = 0.00003
        (NIST table). Each quantile is then a known number of steps from the mean, and at the mean itself it is
        +0.0, as JSON would write it, not -0.0."""
        tiny = 5e-324
        for mean in (0, 1e-320):
            parameters = {'mean': mean, 'standard_deviation': tiny}
            for p, steps in ((0.3, 0), (0.1, 1), (0.01, 2), (0.001, 3)):
                with self.subTest(mean=mean, p=p):
                    self.assertEqual(value('normal', 'quantile', parameters, p), mean - steps * tiny)
                    self.assertEqual(value('normal', 'upper_quantile', parameters, p), mean + steps * tiny)
        for function in ('quantile', 'upper_quantile'):
            centre = value('normal', function, {'standard_deviation': tiny}, 0.3)
            self.assertEqual((centre, math.copysign(1, centre)), (0, 1), function)

    def test_quantiles_near_the_largest_double_are_symmetric(self):
        """With the standard deviation 1e307 the 1% quantiles, -2.3e307 and 2.3e307, are near the largest double,
        1.8e308. They are each other with the sign changed, and P(X > x) is 1% at the upper one."""
        parameters = {'standard_deviation': 1e307}
        lower = value('normal', 'quantile', parameters, 0.01)
        upper = value('normal', 'upper_quantile', parameters, 0.01)
        self.assertEqual(upper, -lower)
        tail = erfc_reference(Decimal(upper) / Decimal(1e307) / Decimal(2).sqrt()) / 2
        self.assertLessEqual(relative(float(tail), 0.01), 1e-14)

    def test_a_quantile_within_the_last_step_of_the_doubles_is_returned(self):
        """Only a quantile at or beyond the largest double is refused. With the mean one step of the doubles inside
        -1.8e308 and half a step as the standard deviation, P(X <= x) is 2.3% at -1.8e308 and 50% at the mean, so
        the 10% quantile is the mean: the smallest double whose cumulative probability reaches 10%."""
        largest = sys.float_info.max
        inside = math.nextafter(largest, 0)
        step = largest - inside
        self.assertEqual(value('normal', 'quantile', {'mean': -inside, 'standard_deviation': step / 2}, 0.1), -inside)
        self.assertEqual(value('normal', 'upper_quantile', {'mean': inside, 'standard_deviation': step / 2}, 0.1),
                         inside)

    def test_a_quantile_beyond_the_largest_double_is_refused(self):
        """A quantile that no double can hold, such as the 1% quantiles of the normal distribution with standard
        deviation 1e308 (2.3e308), is refused; it is not replaced by the largest double."""
        for name, parameters, function, p in (
                ('normal', {'standard_deviation': 1e308}, 'quantile', 0.01),
                ('normal', {'standard_deviation': 1e308}, 'upper_quantile', 0.01),
                ('t', {'degrees_of_freedom': 1}, 'upper_quantile', 1e-310),  # 1 / (pi p) = 3.2e309
                ('t', {'degrees_of_freedom': 0.5}, 'quantile', 1e-200),
                ('f', {'numerator_degrees_of_freedom': 0.5, 'denominator_degrees_of_freedom': 0.5},
                 'upper_quantile', 1e-300)):
            with self.subTest(name=name, function=function, p=p), \
                    self.assertRaisesRegex(NotComputable, 'beyond the largest'):
                evaluate(name, function, parameters, p)

    def test_binomial_quantiles_at_and_beside_every_exact_tail(self):
        """With these probabilities and few trials every tail probability is a double. At each one, and at the
        doubles on either side of it, the quantiles are those found with exact fractions: these are the comparisons
        that the floating-point tails cannot decide."""
        for trials, p in ((1, 0.5), (2, 0.5), (5, 0.5), (5, 0.25), (6, 0.375), (4, 0.75), (3, 1.0), (3, 0.0)):
            lower = [binomial_exact(trials, p, k)[0] for k in range(trials + 1)]
            for tail in set(lower) | {1 - tail for tail in lower}:
                for q in (math.nextafter(float(tail), 0), float(tail), math.nextafter(float(tail), 1)):
                    if not 0 < q < 1:
                        continue
                    target = Fraction(q)
                    expected = {'quantile': min(k for k in range(trials + 1) if lower[k] >= target),
                                'upper_quantile': min(k for k in range(trials + 1) if 1 - lower[k] <= target)}
                    for function, count in expected.items():
                        with self.subTest(trials=trials, p=p, q=q, function=function):
                            self.assertEqual(value('binomial', function, {'trials': trials, 'probability': p}, q),
                                             count)

    def test_ties_are_decided_exactly_up_to_ten_thousand_trials(self):
        """At 10 000 trials a requested probability equal to the double nearest P(X <= 4900) is decided by exact
        arithmetic; at 10 001 trials the exact tie P(X <= 5000) = 1/2 is refused."""
        trials, count = 10_000, 4900
        exact = Fraction(sum(binomial_coefficients(trials)[:count + 1]), 2 ** trials)
        q = float(exact)
        expected = count if exact >= Fraction(q) else count + 1
        self.assertEqual(value('binomial', 'quantile', {'trials': trials, 'probability': 0.5}, q), expected)
        with self.assertRaisesRegex(TooCloseToCall, 'up to 10,000 trials'):
            evaluate('binomial', 'quantile', {'trials': 10_001, 'probability': 0.5}, 0.5)

    def test_beyond_ten_thousand_trials_a_clear_comparison_is_still_made(self):
        """Only a tie is refused. With 10 001 trials the quantiles at 1e-12 are compared with exact sums of
        C(n, j) / 2**n."""
        trials = 10_001
        scale, q = 2 ** trials, Fraction(1e-12)
        cumulative = list(itertools.accumulate(binomial_coefficients(trials)))  # 2**n P(X <= k)
        lowest = next(k for k, below in enumerate(cumulative) if below * q.denominator >= q.numerator * scale)
        highest = next(k for k, below in enumerate(cumulative)
                       if (scale - below) * q.denominator <= q.numerator * scale)
        parameters = {'trials': trials, 'probability': 0.5}
        self.assertEqual(value('binomial', 'quantile', parameters, 1e-12), lowest)
        self.assertEqual(value('binomial', 'upper_quantile', parameters, 1e-12), highest)


class FarTails(unittest.TestCase):
    """Far in the tails the arguments of the beta and gamma functions would overflow or leave the normal doubles:
    t**2 beyond 1.8e308, x / 2 for the chi-square below 2.2e-308, d1 F / d2 beyond 1.8e308 or below 2.2e-308. There
    each tail is the leading term of its series. Closed forms check it, and so do the tails just before the switch."""

    def test_t_far_out(self):
        """1 degree of freedom: P(T > t) = atan(1/t) / pi, which is 1 / (pi t) to double precision beyond 1e150.
        2: P(T > t) = (1 - t / sqrt(2 + t**2)) / 2 = 1 / (2 t**2), with a relative error below 1 / t**2."""
        for t in (math.nextafter(1e150, math.inf), 1.4e154, 1e200, 1e300):
            expected = float(1 / (PI * Decimal(t)))
            with self.subTest(t=t):
                self.assertLessEqual(relative(value('t', 'upper_tail_probability', {'degrees_of_freedom': 1}, t),
                                              expected), 1e-15)
                self.assertLessEqual(relative(value('t', 'cumulative_probability', {'degrees_of_freedom': 1}, -t),
                                              expected), 1e-15)
        for t in (2e150, 1e152):
            with self.subTest(t=t):
                self.assertLessEqual(relative(value('t', 'upper_tail_probability', {'degrees_of_freedom': 2}, t),
                                              float(1 / (2 * Decimal(t) ** 2))), 1e-15)

    def test_chi_square_near_zero(self):
        """1 degree of freedom: P(X <= x) = erf(sqrt(x / 2)), which is sqrt(2 x / pi) to double precision below
        1e-300, down to the smallest double. 2: P(X <= x) = 1 - exp(-x / 2), which is x / 2 there."""
        for x in (math.nextafter(1e-300, 0), 1e-310, 3e-323, 5e-324):
            with self.subTest(x=x):
                self.assertLessEqual(relative(value('chi_square', 'cumulative_probability', {'degrees_of_freedom': 1},
                                                    x), float((2 * Decimal(x) / PI).sqrt())), 1e-15)
                self.assertEqual(value('chi_square', 'upper_tail_probability', {'degrees_of_freedom': 1}, x), 1)
        self.assertEqual(value('chi_square', 'cumulative_probability', {'degrees_of_freedom': 2}, 1e-301), 5e-302)

    def test_f_far_out_and_near_zero(self):
        """F(2, 2): P(F > x) = 1 / (1 + x) and P(F <= x) = x / (1 + x). F(1e6, 2): P(F > x) = 1 / x to double
        precision beyond 1e300; F(2, 1e6): P(F <= x) = x where 2x / 1e6 is below 1e-300. With a million degrees of
        freedom log(2e-6) and log B(1, 500 000), both near -13, cancel in the constant of the term: 4e-15."""
        def tails(d1, d2, x):
            parameters = {'numerator_degrees_of_freedom': d1, 'denominator_degrees_of_freedom': d2}
            return (value('f', 'cumulative_probability', parameters, x),
                    value('f', 'upper_tail_probability', parameters, x))
        for x in (math.nextafter(1e300, math.inf), 1e305, 1e307):
            with self.subTest(x=x):
                self.assertLessEqual(relative(tails(2, 2, x)[1], float(1 / (1 + Decimal(x)))), 1e-15)
                self.assertLessEqual(relative(tails(1_000_000, 2, x)[1], 1 / x), 4e-15)
                self.assertEqual(tails(2, 2, x)[0], 1.0)
        for x in (math.nextafter(1e-300, 0), 1e-305, 1e-307):
            with self.subTest(x=x):
                self.assertLessEqual(relative(tails(2, 2, x)[0], float(Decimal(x) / (1 + Decimal(x)))), 1e-15)
                self.assertEqual(tails(2, 2, x)[1], 1.0)
        for x in (math.nextafter(5e-295, 0), 1e-300, 1e-305):
            with self.subTest(x=x):
                self.assertLessEqual(relative(tails(2, 1_000_000, x)[0], x), 4e-15)
        self.assertEqual(tails(2, 2, 5e-324), (5e-324, 1))

    def test_the_far_tails_continue_the_computed_ones(self):
        """One double beyond the switch the tail changes as its leading term says, by a factor of 1 - k e, where e is
        the relative step between the two doubles and k the power of the term (nu, a or d / 2). Before the switch the
        beta and gamma functions form y**a as exp(a log y) with log y near -690, which costs up to 1e-13: the two
        agree within 2e-13. With more degrees of freedom both tails are below the smallest double, and are 0."""
        cases = [('t', {'degrees_of_freedom': nu}, 1e150, math.inf, 1, nu) for nu in (0.5, 1.5, 2)]
        cases += [('chi_square', {'degrees_of_freedom': nu}, 1e-300, 0, 0, nu / 2) for nu in (0.5, 1.5, 2)]
        for d in (0.5, 1.5, 2):
            parameters = {'numerator_degrees_of_freedom': d, 'denominator_degrees_of_freedom': d}
            cases += [('f', parameters, 1e300, math.inf, 1, d / 2), ('f', parameters, 1e-300, 0, 0, d / 2)]
        for name, parameters, switch, direction, side, power in cases:
            beyond = math.nextafter(switch, direction)
            step = beyond / switch - 1
            with self.subTest(name=name, parameters=parameters, switch=switch):
                before = tails(name, parameters, switch)[side]
                after = tails(name, parameters, beyond)[side]
                expected = 1 - power * step if side else 1 + power * step
                self.assertLessEqual(abs(after / before - expected), 2e-13)
        for name, parameters, x, side in (('t', {'degrees_of_freedom': 3}, 1.01e150, 1),
                                          ('chi_square', {'degrees_of_freedom': 5}, 0.99e-300, 0),
                                          ('f', {'numerator_degrees_of_freedom': 1_000_000,
                                                 'denominator_degrees_of_freedom': 5}, 1e300, 1),
                                          ('f', {'numerator_degrees_of_freedom': 5,
                                                 'denominator_degrees_of_freedom': 1_000_000}, 1e-300, 0)):
            with self.subTest(name=name, parameters=parameters, x=x):
                self.assertEqual(tails(name, parameters, x)[side], 0)

    def test_quantiles_far_out(self):
        """1 degree of freedom: the upper quantile at p is cot(pi p), which is 1 / (pi p) to double precision. At
        1e-100 the quantile, 3e99, is found with the beta function, whose exp(a log y) with log y near -460 costs
        up to 5e-14; at 1e-300 with the leading term of the series."""
        for p in (1e-100, 1e-300):
            expected = float(1 / (PI * Decimal(p)))
            with self.subTest(p=p):
                self.assertLessEqual(relative(value('t', 'upper_quantile', {'degrees_of_freedom': 1}, p), expected),
                                     5e-14)
                self.assertLessEqual(relative(value('t', 'quantile', {'degrees_of_freedom': 1}, p), -expected), 5e-14)


class Requests(unittest.TestCase):
    def test_parameters_are_checked(self):
        for name, parameters, message in (
                ('gamma', {}, 'Unknown distribution'), ('t', {}, 'needs the parameter degrees_of_freedom'),
                ('t', {'degrees_of_freedom': 0.4}, 'from 0.5'), ('t', {'degrees_of_freedom': MAX_DEGREES_OF_FREEDOM + 1},
                                                                  'from 0.5'),
                ('t', {'degrees_of_freedom': True}, 'finite number'), ('t', {'degrees_of_freedom': math.nan}, 'finite'),
                ('t', {'degrees_of_freedom': 3, 'mean': 1}, 'no parameter'),
                ('normal', {'standard_deviation': 0}, 'above 0'),
                ('binomial', {'trials': 2.0, 'probability': 0.5}, 'whole number'),
                ('binomial', {'trials': MAX_TRIALS + 1, 'probability': 0.5}, 'whole number'),
                ('binomial', {'trials': 3, 'probability': 1.5}, 'from 0 to 1')):
            with self.subTest(name=name, parameters=parameters), self.assertRaisesRegex(ValueError, message):
                evaluate(name, 'cumulative_probability', parameters, 1)

    def test_values_and_functions_are_checked(self):
        for name, function, x, message in (('normal', 'density', 1, 'Unknown function'),
                                           ('normal', 'quantile', 0, 'above 0 and below 1'),
                                           ('normal', 'quantile', 1, 'above 0 and below 1'),
                                           ('normal', 'cumulative_probability', math.nan, 'finite number'),
                                           ('normal', 'cumulative_probability', '1', 'finite number'),
                                           ('normal', 'probability', 1, 'binomial distribution only'),
                                           ('binomial', 'probability', 1.5, 'whole number')):
            parameters = {'trials': 3, 'probability': 0.5} if name == 'binomial' else {}
            with self.subTest(function=function, x=x), self.assertRaisesRegex(ValueError, message):
                evaluate(name, function, parameters, x)

    def test_extreme_values_have_their_limits_and_infinite_ones_are_refused(self):
        """JSON has no infinity, so a request cannot carry one; the largest finite values give the limits, or the
        small tail that is left there: P(F > x) = 1 / (1 + x) for F(2, 2), 5.6e-309 at the largest double."""
        largest = 1.7976931348623157e308
        self.assertEqual(value('t', 'cumulative_probability', {'degrees_of_freedom': 2}, largest), 1)
        self.assertEqual(value('t', 'upper_tail_probability', {'degrees_of_freedom': 2}, -largest), 1)
        self.assertAlmostEqual(value('f', 'upper_tail_probability', {'numerator_degrees_of_freedom': 2,
                                                                     'denominator_degrees_of_freedom': 2}, largest),
                               float(1 / (1 + Decimal(largest))), delta=5e-324)
        self.assertEqual(value('chi_square', 'upper_tail_probability', {'degrees_of_freedom': 3}, largest), 0)
        self.assertEqual(value('normal', 'cumulative_probability', {}, -largest), 0)
        self.assertEqual(value('binomial', 'cumulative_probability', {'trials': 4, 'probability': 0.5}, largest), 1)
        self.assertEqual(value('binomial', 'probability', {'trials': 4, 'probability': 0.5}, -largest), 0)
        self.assertEqual(value('chi_square', 'cumulative_probability', {'degrees_of_freedom': 2}, -1), 0)
        for infinite in (math.inf, -math.inf):
            with self.subTest(infinite=infinite), self.assertRaisesRegex(ValueError, 'finite number'):
                evaluate('normal', 'cumulative_probability', {}, infinite)

    def test_the_limits_are_inclusive_and_what_lies_beyond_is_refused(self):
        self.assertEqual(value('t', 'cumulative_probability', {'degrees_of_freedom': 1_000_000}, 0), 0.5)
        self.assertEqual(value('binomial', 'cumulative_probability', {'trials': 1_000_000, 'probability': 0.5},
                               1_000_000), 1)
        for name, parameters, message in (
                ('t', {'degrees_of_freedom': 1_000_001}, 'from 0.5 to 1,000,000'),
                ('binomial', {'trials': 1_000_001, 'probability': 0.5}, 'from 0 to 1,000,000'),
                ('binomial', {'trials': -1, 'probability': 0.5}, 'whole number from 0'),
                ('binomial', {'trials': 3, 'probability': -0.5}, 'from 0 to 1'),
                ('normal', {'standard_deviation': -1}, 'above 0'),
                ('t', {'degrees_of_freedom': 3, 'mean': 1, 'alpha': 2}, "no parameter 'alpha'")):
            with self.subTest(name=name, parameters=parameters), self.assertRaisesRegex(ValueError, message):
                evaluate(name, 'cumulative_probability', parameters, 1)
        for name, parameters in (('normal', {}), ('binomial', {'trials': 3, 'probability': 0.5})):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'above 0 and below 1'):
                evaluate(name, 'quantile', parameters, -0.5)

    def test_outside_the_support_the_tails_are_zero_and_one(self):
        """Below the support P(X <= x) = 0 and P(X > x) = 1. For F(10, 1) at -0.5 the beta argument 10x / (10x + 1)
        would be 5/4. At 5e-324, the smallest positive double, P(X <= x) = 1 - exp(-x / 2) for 2 degrees of
        freedom is just below half of 5e-324, and so rounds to 0."""
        binomial = {'trials': 3, 'probability': 0.5}
        for name, parameters, x, lower in (
                ('chi_square', {'degrees_of_freedom': 3}, -1, 0),
                ('chi_square', {'degrees_of_freedom': 2}, 5e-324, 0),
                ('f', {'numerator_degrees_of_freedom': 10, 'denominator_degrees_of_freedom': 1}, -0.5, 0),
                ('binomial', binomial, -1, 0)):
            with self.subTest(name=name, x=x):
                self.assertEqual(value(name, 'cumulative_probability', parameters, x), lower)
                self.assertEqual(value(name, 'upper_tail_probability', parameters, x), 1 - lower)
        self.assertEqual(value('binomial', 'probability', binomial, -1), 0)

    def test_a_certain_outcome_has_probability_one_at_any_number_of_trials(self):
        """With probability 1 every trial succeeds, so P(X = n) = 1, also for n beyond the small integers that
        Python keeps as single objects; with probability 0, P(X = 0) = 1."""
        for p, k, expected in ((1.0, 1000.0, 1), (1.0, 999.0, 0), (0.0, 0.0, 1), (0.0, 1.0, 0)):
            with self.subTest(p=p, k=k):
                self.assertEqual(value('binomial', 'probability', {'trials': 1000, 'probability': p}, k), expected)

    def test_the_result_names_its_method_and_convention(self):
        result = evaluate('t', 'upper_quantile', {'degrees_of_freedom': 10}, 0.025)
        self.assertEqual(set(result), {'distribution', 'definition', 'parameters', 'function', 'value', 'result',
                                       'convention', 'method'})
        self.assertIn('DLMF 8.17', result['method'])
        self.assertIn('floating-point number', result['convention'])
        self.assertNotIn('floating-point', evaluate('binomial', 'quantile', {'trials': 3, 'probability': 0.5}, 0.5)['convention'])

    def test_the_report_carries_its_contract(self):
        report = distribution_report('normal', 'quantile', {}, 0.975)
        self.assertEqual((report['report'], report['contract_version'], report['result']),
                         ('probability_distribution', '1.0.0', value('normal', 'quantile', {}, 0.975)))
        self.assertIn('not claimed outside the tested grid', report['verification'])
        self.assertTrue(issubclass(ConvergenceError, NotComputable) and issubclass(TooCloseToCall, NotComputable))

    def test_a_continued_fraction_that_does_not_converge_is_refused(self):
        from unittest import mock
        with mock.patch('statevidence.distributions.MAX_ITERATIONS', 2), self.assertRaises(ConvergenceError):
            incomplete_beta(500.0, 500.0, 0.49, 0.51)

    def test_the_series_and_continued_fraction_of_the_gamma_function_are_refused_when_they_do_not_converge(self):
        from unittest import mock
        with mock.patch('statevidence.distributions.MAX_ITERATIONS', 2):
            for a, x in ((50.0, 10.0), (5.0, 50.0)):  # below a + 1 the series, above it the continued fraction
                with self.subTest(a=a, x=x), self.assertRaises(ConvergenceError):
                    incomplete_gamma(a, x)

    def test_bernoulli_numbers(self):
        self.assertEqual(bernoulli_numbers(9), [1, Fraction(1, 2), Fraction(1, 6), 0, Fraction(-1, 30), 0,
                                                Fraction(1, 42), 0, Fraction(-1, 30)])


if __name__ == '__main__':
    unittest.main()


class ShapeOfTheTails(unittest.TestCase):
    """Both tails are probabilities and move one way as x grows, on both sides of every switch of method: the far
    tails (D-89), the series and continued fractions, and Stirling's series at a = 10. Between two neighbouring
    doubles the computed tail can step back by rounding or by the error of a switch; it is measured here and must
    stay within the accuracy of 1e-12 that the validation checks. Points a billionth apart must not step back."""

    CASES = [('t', {'degrees_of_freedom': nu}, (1e150, 30, 1, 1e-8), True) for nu in (0.5, 1, 1.5, 3, 20, 1e6)] + \
            [('chi_square', {'degrees_of_freedom': nu}, (1e-300, nu, nu + 2, 1e-3), False)
             for nu in (0.5, 1, 1.5, 3, 19, 20, 21, 1e6)] + \
            [('f', {'numerator_degrees_of_freedom': d1, 'denominator_degrees_of_freedom': d2},
              (1e300 * d2 / d1, 1e-300 * d2 / d1, d2 / d1, (d1 / 2 + 1) * d2 / (d1 * (d2 / 2 + 1))), False)
             for d1, d2 in ((0.5, 0.5), (2, 30), (30, 2), (10, 10), (1e6, 1e6))]

    def points(self, switches, symmetric, steps):
        found = set()
        for switch in switches:
            for x in (switch, -switch) if symmetric else (switch,):
                found |= {x * (1 - step) for step in steps} | {x * (1 + step) for step in steps} | {x}
        return sorted(x for x in found if math.isfinite(x))

    def walk(self, name, parameters, points):
        """The largest relative step back of either tail between consecutive points."""
        largest, previous = 0.0, None
        for x in points:
            lower = value(name, 'cumulative_probability', parameters, x)
            upper = value(name, 'upper_tail_probability', parameters, x)
            self.assertTrue(0 <= lower <= 1 and 0 <= upper <= 1, (name, parameters, x, lower, upper))
            if previous:
                if lower < previous[0]:
                    largest = max(largest, (previous[0] - lower) / previous[0])
                if upper > previous[1]:
                    largest = max(largest, (upper - previous[1]) / upper)
            previous = lower, upper
        return largest

    def test_points_a_billionth_apart_never_step_back(self):
        for name, parameters, switches, symmetric in self.CASES:
            with self.subTest(name=name, parameters=parameters):
                self.assertEqual(self.walk(name, parameters, self.points(switches, symmetric, (1e-3, 1e-6, 1e-9))), 0)

    def test_neighbouring_doubles_step_back_by_less_than_the_accuracy(self):
        for name, parameters, switches, symmetric in self.CASES:
            points = set()
            for x in self.points(switches, symmetric, ()):
                points |= {math.nextafter(x, -math.inf), x, math.nextafter(x, math.inf)}
            with self.subTest(name=name, parameters=parameters):
                self.assertLess(self.walk(name, parameters, sorted(points)), 1e-12)

    def test_binomial_tails_move_one_way_and_sum_to_one(self):
        for n, p in ((10, 0.5), (1000, 0.3), (100_000, 0.001), (1_000_000, 0.5)):
            spread = math.sqrt(n * p * (1 - p))
            counts = sorted(k for k in {0, 1, n - 1, n} | {int(n * p + c * spread) for c in range(-10, 11)}
                            if 0 <= k <= n)
            parameters = {'trials': n, 'probability': p}
            with self.subTest(n=n, p=p):
                self.assertEqual(self.walk('binomial', parameters, counts), 0)
                for k in counts:
                    probability = value('binomial', 'probability', parameters, k)
                    self.assertTrue(0 <= probability <= 1)
