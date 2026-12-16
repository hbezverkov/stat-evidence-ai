"""Independent validation of the inference methods added in v0.3.0 M3: one mean, two independent means
(Welch), paired means and one proportion, checked through the engine's report (statevidence.inference) on
random files, summaries and counts.

References that share no code with the engine:

* exact rational and 60-digit decimal arithmetic written here from the definitions: the mean, standard error
  and t statistic (NIST/SEMATECH e-Handbook 1.3.5.2 and 7.2.2), Welch's statistic and degrees of freedom
  (1.3.5.3), the score statistic with the null proportion in its standard error (7.2.4), the Wilson limits
  at the engine's critical value (7.2.4.1), and exact binomial p-values as integer sums of
  C(n, j) a^j (d - a)^(n - j) for the null proportion a / d, two-sided over every count no more likely than
  the observed one (D-119), each term computed on its own rather than from the one before;
* SciPy 1.17: ttest_1samp, ttest_ind (Welch), ttest_ind_from_stats and binomtest end to end, and the t and
  normal distributions at the exact statistic; Statsmodels 0.14: proportion_confint (Wilson) and
  proportions_ztest with the null variance;
* the 60-digit closed forms of validate_statistics.py for normal tails and for t tails with even degrees of
  freedom, which decide when the engine and SciPy differ by more than 1e-9;
* exact computation over every count of the binomial, without simulation, for the size of the exact test and
  the coverage of the Wilson interval; Monte Carlo simulation for the t intervals.

Rules (docs/v0.3.0/verification-strategy.md): exact or high-precision references within 1e-12 relative;
another implementation within 1e-9 relative, or 1e-12 absolute below 1e-300. An interval limit is compared
relative to the larger of its value and the interval's margin, so that a limit near zero is not compared
relative to almost nothing. SciPy computes from the data in floating point; where that loses digits (a large
mean with a small spread), its statistic differs from the exact one, the exact reference decides, and the
case is listed with SciPy's own difference.

Acceptance criteria of the simulations and the exact sizes. The coverage criterion is the verification
strategy's (docs/v0.3.0/verification-strategy.md, Tolerances): within 3 Monte Carlo standard errors of the
stated value. The first two runs used looser criteria written here before the first run, 4 standard errors
and 0.01 more for Welch's interval; their coverages also meet the strategy's (D-123).
* one-sample t interval and Welch's interval with normal data, Welch's with equal and unequal variances: the
  observed coverage of 95% intervals must lie within 3 Monte Carlo standard errors of 0.95;
* each t interval and its test agree in every replicate: the null value lies outside the interval exactly
  when the p-value is below the level, apart from p-values within 1e-9 of the level;
* the exact binomial test never rejects a true null value more often than the significance level, computed
  exactly over every count, for every n, null value and alternative of the grid.
The coverage of the Wilson interval and the size of the score test are reported, not judged: both oscillate
with n and p, and no criterion was set for them.

Exits with status 1 on any failure. Usage, from the repository root:
    python docs/validation/validate_inference.py [--engine-outputs FILE]
With --engine-outputs, every value the engine returns is also written to FILE, so that engine_outputs.py can
compare the platforms (D-131). Recording changes no check and draws no random numbers.
Requires NumPy, SciPy and Statsmodels (requirements/validation.txt). The engine itself has no dependencies.
"""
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
import statsmodels
from scipy import stats
from statsmodels.stats.proportion import proportion_confint, proportions_ztest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_statistics import (ABSOLUTE_TOLERANCE, DIGITS, ENGINE_PATH, EXACT_TOLERANCE,  # noqa: E402
                                 LIBRARY_TOLERANCE, SMALLEST_COMPARED, Results, normal_tails, relative,
                                 t_even_tails)
from engine_outputs import record_inference  # noqa: E402

RANDOM_SEED = 20261216
RANDOM_CASES = 250  # per method and source
REPLICATES = 10_000
# The verification strategy's criterion for simulated coverage.
COVERAGE_STANDARD_ERRORS = 3
LEVEL = Fraction(1, 20)
ALTERNATIVES = ('two_sided', 'greater', 'less')
SCIPY_ALTERNATIVE = {'two_sided': 'two-sided', 'greater': 'greater', 'less': 'less'}
STATSMODELS_ALTERNATIVE = {'two_sided': 'two-sided', 'greater': 'larger', 'less': 'smaller'}
SCALES = ((Fraction(1, 1000), 6), (Fraction(1), 3), (Fraction(50), 2), (Fraction(10_000), 1), (Fraction(10 ** 6), 0))
SHIFTS = (0, 1, -20, 100_000)
CONFIRMED = dict(independence_confirmed=True, outliers_reviewed=True)
WELCH_DESIGNS = ((5, 15, 1, 3), (10, 10, 1, 1), (30, 8, 1, 4))  # n1, n2, sd1, sd2
ONE_SAMPLE_SIZES = (3, 10, 30)
SIZE_GRID = dict(trials=(10, 25, 60, 150), nulls=('0.05', '0.2', '0.5', '0.73'))
WILSON_TRIALS = (10, 30, 100, 400)


def load_engine(root):
    sys.path.insert(0, str(root / ENGINE_PATH))
    from statevidence import inference, inference_methods
    return inference, inference_methods


class Checks(Results):
    """Results with the comparisons this validation adds: interval limits, and p-values whose high-precision
    reference exists only for some degrees of freedom."""

    def __init__(self):
        super().__init__()
        self.statuses, self.simulations = {}, {}

    def limit(self, family, computed, expected, margin, tolerance, case):
        self.counts[family] = self.counts.get(family, 0) + 1
        if computed is None or expected is None:
            error = 0.0 if computed is expected else math.inf
        else:
            error = abs(computed - expected) / max(abs(expected), abs(margin), SMALLEST_COMPARED)
        if error > self.worst.get(family, (-1,))[0]:
            self.worst[family] = (error, case)
        if error > tolerance:
            self.failures.append(dict(family=family, case=case, computed=computed, expected=expected, error=error))

    def equal(self, family, computed, expected, case):
        self.counts[family] = self.counts.get(family, 0) + 1
        if computed != expected:
            self.failures.append(dict(family=family, case=case, computed=computed, expected=expected))

    def probability(self, family, computed, library, exact, case):
        """A p-value against another implementation; a high-precision reference, where there is one, decides a
        difference above the library tolerance."""
        if library < SMALLEST_COMPARED:
            self.compare(f'{family} vs SciPy', computed, library, ABSOLUTE_TOLERANCE, case, absolute=True)
            return
        self.against_library(family, computed, library, exact, case)

    def against_library(self, family, computed, library, exact, case):
        """A value against SciPy. Where they differ by more than the library tolerance and the engine agrees with
        the exact reference, the reference decides and the case is listed with SciPy's own difference."""
        error = relative(computed, library)
        if error > LIBRARY_TOLERANCE and exact is not None and relative(computed, exact) <= EXACT_TOLERANCE:
            self.adjudicated.append(dict(case=f'{family}: {case}', engine_vs_scipy=error,
                                         engine_vs_reference=relative(computed, exact),
                                         scipy_vs_reference=relative(library, exact)))
            return
        self.compare(f'{family} vs SciPy', computed, library, LIBRARY_TOLERANCE, case)


# Exact references, written from the definitions.

def decimal_root(square):
    """The square root of a non-negative fraction, to 60 digits."""
    with localcontext() as context:
        context.prec = DIGITS
        return (Decimal(square.numerator) / Decimal(square.denominator)).sqrt()


def to_float(value):
    with localcontext() as context:
        context.prec = DIGITS
        return float(Decimal(value.numerator) / Decimal(value.denominator)) if isinstance(value, Fraction) \
            else float(value)


def signed_ratio(numerator, variance):
    """numerator / sqrt(variance) to 60 digits, for an exact numerator and variance."""
    if not numerator:
        return 0.0
    return math.copysign(float(decimal_root(numerator * numerator / variance)), numerator)


def moments(values):
    n = len(values)
    mean = sum(values, Fraction(0)) / n
    return n, mean, sum(((value - mean) ** 2 for value in values), Fraction(0))


def binomial_terms(trials, null):
    """The integer numerators C(n, j) a^j b^(n - j) of the binomial probabilities, over d^n."""
    a, d = null.numerator, null.denominator
    return [math.comb(trials, j) * a ** j * (d - a) ** (trials - j) for j in range(trials + 1)], d ** trials


def exact_binomial_p(successes, trials, null, alternative):
    terms, total = binomial_terms(trials, null)
    if alternative == 'greater':
        chosen = terms[successes:]
    elif alternative == 'less':
        chosen = terms[:successes + 1]
    else:
        chosen = [term for term in terms if term <= terms[successes]]
    return Fraction(sum(chosen), total)


def tail_p(lower, upper, alternative):
    return min(1.0, 2 * min(lower, upper)) if alternative == 'two_sided' else \
        upper if alternative == 'greater' else lower


def t_reference(statistic, df, alternative):
    """The p-value from SciPy's t distribution at the exact statistic, and from the 60-digit closed form when
    the degrees of freedom are an even integer."""
    library = tail_p(stats.t.cdf(statistic, df), stats.t.sf(statistic, df), alternative)
    exact = tail_p(*t_even_tails(int(df), statistic), alternative) if df == int(df) and int(df) % 2 == 0 else None
    return library, exact


def z_reference(statistic, alternative):
    return (tail_p(stats.norm.cdf(statistic), stats.norm.sf(statistic), alternative),
            tail_p(*normal_tails(statistic), alternative))


# Random data, written as text the way a user's file writes it.

def random_texts(generator, n):
    scale, decimals = generator.choice(SCALES)
    shift = generator.choice(SHIFTS)
    texts = []
    for _ in range(n):
        text = f'{generator.gauss(shift, float(scale)):.{decimals}f}'
        texts.append('0' if Fraction(text) == 0 else text)
    return texts


def random_size(generator):
    return generator.choice((2, 3, 4, 5, generator.randint(6, 40), generator.randint(41, 400)))


def random_choices(generator):
    return dict(null_value=generator.choice((0, 1, -20, 100_000, 0.5, 12.25)),
                alternative=generator.choice(ALTERNATIVES))


def random_level(generator):
    return generator.choice((0.01, 0.05, 0.1))


def csv_bytes(header, rows):
    return ('\n'.join([','.join(header), *(','.join(row) for row in rows)]) + '\n').encode('ascii')


def run_report(inference, data, roles, analysis, level, authorized=()):
    options = dict(analyses=[dict(analysis, **CONFIRMED)], significance_level=level,
                   disclosure_mode='standard_analytical')
    if authorized:
        options['authorized_label_columns'] = list(authorized)
    if data is None:
        return inference.infer_without_file(**options)['results'][0]
    # the user's declaration: 1.378 is one and a bit, not 1378 (a decimal comma file writes thousands so)
    return inference.infer_bytes(data, 'data.csv', roles=roles, number_format='decimal_point',
                                 **options)['results'][0]


# Comparisons of t methods.

def check_t(checks, family, result, estimate, variance, df, null, alternative, level, case, library=None):
    """estimate and variance (of the estimate) exact; df exact. library: (statistic, p, (lower, upper)) of an
    end-to-end SciPy call on the same data, compared only where SciPy's own statistic is accurate."""
    checks.statuses[result['status']] = checks.statuses.get(result['status'], 0) + 1
    if result['status'] != 'reported':
        return
    tail = level / 2 if alternative == 'two_sided' else level
    standard_error = float(decimal_root(variance))
    statistic = signed_ratio(estimate - null, variance)
    critical = stats.t.isf(float(tail), to_float(df))
    margin = critical * standard_error
    checks.compare(f'{family} estimate vs exact', result['estimate']['value'], to_float(estimate), EXACT_TOLERANCE,
                   case)
    checks.compare(f'{family} standard error vs exact', result['estimate']['standard_error'], standard_error,
                   EXACT_TOLERANCE, case)
    checks.compare(f'{family} degrees of freedom vs exact', result['test']['degrees_of_freedom'], to_float(df),
                   EXACT_TOLERANCE, case)
    checks.compare(f'{family} statistic vs exact', result['test']['statistic'], statistic, EXACT_TOLERANCE, case,
                   absolute=True)
    checks.compare(f'{family} critical value vs SciPy', result['estimate']['critical_value'], critical,
                   LIBRARY_TOLERANCE, case)
    p_library, p_exact = t_reference(statistic, to_float(df), alternative)
    if result['test']['p_value'] is None:
        checks.compare(f'{family} p-value below the smallest double', 0.0, p_library, ABSOLUTE_TOLERANCE, case,
                       absolute=True)
    else:
        checks.probability(f'{family} p-value', result['test']['p_value'], p_library, p_exact, case)
    interval = result['confidence_interval']
    expected = (to_float(estimate) - margin if alternative != 'less' else None,
                to_float(estimate) + margin if alternative != 'greater' else None)
    for name, computed, reference in zip(('lower', 'upper'), (interval['lower'], interval['upper']), expected):
        checks.limit(f'{family} interval {name} vs SciPy quantile', computed, reference, margin, LIBRARY_TOLERANCE,
                     case)
    if library is not None:
        scipy_statistic, scipy_p, scipy_limits = library
        if abs(statistic) > 1e-9 and relative(scipy_statistic, statistic) > EXACT_TOLERANCE:
            checks.adjudicated.append(dict(case=f'{family} end to end: {case}',
                                           scipy_statistic_vs_exact=relative(scipy_statistic, statistic),
                                           engine_statistic_vs_exact=relative(result['test']['statistic'], statistic)))
            return
        checks.probability(f'{family} p-value end to end', result['test']['p_value'] or 0.0, scipy_p, p_exact, case)
        if scipy_limits is None:
            return
        for name, computed, reference in zip(('lower', 'upper'), (interval['lower'], interval['upper']),
                                             scipy_limits):
            checks.limit(f'{family} interval {name} end to end vs SciPy', computed,
                         None if math.isinf(reference) else reference, margin, LIBRARY_TOLERANCE, case)


def scipy_interval(result, level, shift=0.0):
    low, high = result.confidence_interval(confidence_level=1 - float(level))
    return low + shift, high + shift


def validate_one_mean(inference, generator, checks):
    for index in range(RANDOM_CASES):
        texts = random_texts(generator, random_size(generator))
        choices = random_choices(generator)
        alternative, null = choices['alternative'], Fraction(repr(choices['null_value']))
        alpha = random_level(generator)
        level = Fraction(repr(alpha))
        n, mean, squares = moments([Fraction(text) for text in texts])
        case = f'one mean, n={n}, case {index}'
        result = run_report(inference, csv_bytes(['x'], [[text] for text in texts]), {'x': 'measurement'},
                            dict(method='one_mean', column='x', **choices), alpha)
        if not squares:
            checks.equal('one mean refusal without variation', (result['status'], result['reason']),
                         ('not_computable', 'no_variation'), case)
            continue
        floats = [float(text) for text in texts]
        library = stats.ttest_1samp(floats, choices['null_value'], alternative=SCIPY_ALTERNATIVE[alternative])
        check_t(checks, 'one mean', result, mean, squares / (n - 1) / n, n - 1, null, alternative, level, case,
                (library.statistic, library.pvalue, scipy_interval(library, level)))


def validate_paired(inference, generator, checks):
    for index in range(RANDOM_CASES):
        n = random_size(generator)
        first, second = random_texts(generator, n), random_texts(generator, n)
        choices = random_choices(generator)
        alternative, null = choices['alternative'], Fraction(repr(choices['null_value']))
        alpha = random_level(generator)
        level = Fraction(repr(alpha))
        differences = [Fraction(a) - Fraction(b) for a, b in zip(first, second)]
        _, mean, squares = moments(differences)
        case = f'paired, n={n}, case {index}'
        result = run_report(inference, csv_bytes(['x', 'y'], zip(first, second)),
                            {'x': 'measurement', 'y': 'measurement'},
                            dict(method='paired_means', columns=['x', 'y'], **choices), alpha)
        if not squares:
            checks.equal('paired refusal without variation', (result['status'], result['reason']),
                         ('not_computable', 'no_variation'), case)
            continue
        floats = [float(a) - float(b) for a, b in zip(first, second)]
        library = stats.ttest_1samp(floats, choices['null_value'], alternative=SCIPY_ALTERNATIVE[alternative])
        check_t(checks, 'paired', result, mean, squares / (n - 1) / n, n - 1, null, alternative, level, case,
                (library.statistic, library.pvalue, scipy_interval(library, level)))


def welch_reference(first, second):
    (n1, m1, s1), (n2, m2, s2) = first, second
    v1, v2 = s1 / (n1 - 1) / n1, s2 / (n2 - 1) / n2
    return m1 - m2, v1 + v2, (v1 + v2) ** 2 / (v1 ** 2 / (n1 - 1) + v2 ** 2 / (n2 - 1))


def validate_welch(inference, generator, checks):
    for index in range(RANDOM_CASES):
        sizes = random_size(generator), random_size(generator)
        texts = [random_texts(generator, size) for size in sizes]
        rows = [[text, 'a'] for text in texts[0]] + [[text, 'b'] for text in texts[1]]
        generator.shuffle(rows)
        choices = random_choices(generator)
        alternative, null = choices['alternative'], Fraction(repr(choices['null_value']))
        alpha = random_level(generator)
        level = Fraction(repr(alpha))
        samples = [moments([Fraction(text) for text in group]) for group in texts]
        case = f'Welch, n={sizes}, case {index}'
        result = run_report(inference, csv_bytes(['x', 'g'], rows), {'x': 'measurement', 'g': 'category'},
                            dict(method='two_means', column='x', group_column='g', groups=['a', 'b'], **choices),
                            alpha, authorized=['g'])
        if not samples[0][2] and not samples[1][2]:
            checks.equal('Welch refusal without variation', (result['status'], result['reason']),
                         ('not_computable', 'no_variation'), case)
            continue
        estimate, variance, df = welch_reference(*samples)
        floats = [[float(text) - (float(null) if group == 0 else 0.0) for text in texts[group]] for group in (0, 1)]
        library = stats.ttest_ind(*floats, equal_var=False, alternative=SCIPY_ALTERNATIVE[alternative])
        if result['status'] == 'reported':
            checks.against_library('Welch degrees of freedom end to end', result['test']['degrees_of_freedom'],
                                   float(library.df), to_float(df), case)
        check_t(checks, 'Welch', result, estimate, variance, df, null, alternative, level, case,
                (library.statistic, library.pvalue, scipy_interval(library, level, float(null))))


def validate_summaries(inference, generator, checks):
    """Summary statistics as a user gives them; SciPy's ttest_ind_from_stats takes the same numbers."""
    for index in range(RANDOM_CASES):
        given = [dict(n=random_size(generator), mean=round(generator.gauss(0, 30), generator.randint(0, 4)),
                      standard_deviation=round(generator.uniform(0.01, 20), generator.randint(1, 4)))
                 for _ in range(2)]
        choices = random_choices(generator)
        alternative, null = choices['alternative'], Fraction(repr(choices['null_value']))
        alpha = random_level(generator)
        level = Fraction(repr(alpha))
        samples = [(item['n'], Fraction(repr(item['mean'])),
                    Fraction(repr(item['standard_deviation'])) ** 2 * (item['n'] - 1)) for item in given]
        result = run_report(inference, None, None, dict(method='two_means', summaries=given, **choices),
                            alpha)
        estimate, variance, df = welch_reference(*samples)
        library = stats.ttest_ind_from_stats(given[0]['mean'] - choices['null_value'], given[0]['standard_deviation'],
                                             given[0]['n'], given[1]['mean'], given[1]['standard_deviation'],
                                             given[1]['n'], equal_var=False,
                                             alternative=SCIPY_ALTERNATIVE[alternative])
        check_t(checks, 'Welch from summaries', result, estimate, variance, df, null, alternative, level,
                f'Welch summaries {given}, case {index}', (library.statistic, library.pvalue, None))
        one = given[0]
        result = run_report(inference, None, None, dict(method='one_mean', summary=one, **choices),
                            alpha)
        n, mean, squares = samples[0]
        check_t(checks, 'one mean from a summary', result, mean, squares / (n - 1) / n, n - 1, null, alternative,
                level, f'one mean summary {one}, case {index}')


def wilson_reference(successes, trials, z):
    """The Wilson limits to 60 digits at the critical value z, from NIST 7.2.4.1 as written there."""
    with localcontext() as context:
        context.prec = DIGITS
        k, n, z = Decimal(successes), Decimal(trials), Decimal(z)
        centre = (k + z * z / 2) / (n + z * z)
        half = z * (k * (n - k) / n + z * z / 4).sqrt() / (n + z * z)
        return float(max(Decimal(0), centre - half)), float(min(Decimal(1), centre + half)), float(half)


def validate_proportions(inference, generator, checks):
    for index in range(RANDOM_CASES * 2):
        trials = generator.choice((1, 2, 5, 12, generator.randint(13, 120), generator.randint(121, 600)))
        successes = generator.choice((0, trials, generator.randint(0, trials)))
        null_text = generator.choice(('0.5', '0.1', '0.03', '0.97', '0.123456789', '0.62'))
        alternative = generator.choice(ALTERNATIVES)
        alpha = generator.choice((0.01, 0.05, 0.1))
        test = generator.choice(('exact', 'score'))
        level, null = Fraction(repr(alpha)), Fraction(null_text)
        case = f'{test}, k={successes}, n={trials}, p0={null_text}, {alternative}, alpha={alpha}, case {index}'
        result = run_report(inference, None, None, dict(method='one_proportion', successes=successes, trials=trials,
                                                        null_value=float(null_text), alternative=alternative,
                                                        test=test, independence_confirmed=True), alpha)
        expected_counts = trials * null, trials * (1 - null)
        if test == 'score' and min(expected_counts) < 10:
            checks.equal('score test refusal below 10 expected', (result['status'], result['reason']),
                         ('not_computable', 'success_failure_condition_not_met'), case)
            continue
        checks.statuses[result['status']] = checks.statuses.get(result['status'], 0) + 1
        checks.equal('proportion estimate vs exact', result['estimate']['value'], successes / trials, case)
        interval, critical = result['confidence_interval'], result['estimate']['critical_value']
        lower, upper, half = wilson_reference(successes, trials, critical)
        expected = (lower if alternative != 'less' else None, upper if alternative != 'greater' else None)
        library = proportion_confint(successes, trials, alpha=alpha * (1 if alternative == 'two_sided' else 2),
                                     method='wilson')
        tail = alpha / 2 if alternative == 'two_sided' else alpha
        checks.compare('Wilson critical value vs SciPy', critical, stats.norm.isf(tail), LIBRARY_TOLERANCE, case)
        for position, name in enumerate(('lower', 'upper')):
            if expected[position] is None:
                checks.equal(f'Wilson {name} limit left out of a one-sided interval', interval[name], None, case)
                continue
            checks.limit(f'Wilson {name} limit vs 60-digit reference', interval[name], expected[position], half,
                         EXACT_TOLERANCE, case)
            checks.limit(f'Wilson {name} limit vs Statsmodels', interval[name], float(library[position]), half,
                         LIBRARY_TOLERANCE, case)
        if test == 'exact':
            exact = exact_binomial_p(successes, trials, null, alternative)
            scipy_p = stats.binomtest(successes, trials, float(null_text),
                                      alternative=SCIPY_ALTERNATIVE[alternative]).pvalue
            computed = result['test']['p_value']
            if computed is None:
                checks.compare('exact test p-value below the smallest double', 0.0, to_float(exact),
                               ABSOLUTE_TOLERANCE, case, absolute=True)
                continue
            checks.compare('exact test p-value vs exact sums', computed, to_float(exact), EXACT_TOLERANCE, case)
            checks.probability('exact test p-value', computed, float(scipy_p), to_float(exact), case)
            continue
        variance = trials * null * (1 - null)
        statistic = signed_ratio(successes - trials * null, variance)
        z_library, p_library = proportions_ztest(successes, trials, value=float(null_text),
                                                 alternative=STATSMODELS_ALTERNATIVE[alternative],
                                                 prop_var=float(null_text))
        checks.compare('score statistic vs exact', result['test']['statistic'], statistic, EXACT_TOLERANCE, case,
                       absolute=True)
        checks.compare('score statistic vs Statsmodels', result['test']['statistic'], float(z_library),
                       LIBRARY_TOLERANCE, case, absolute=True)
        p_scipy, p_exact = z_reference(statistic, alternative)
        computed = result['test']['p_value']
        if computed is None:
            checks.compare('score p-value below the smallest double', 0.0, p_exact, ABSOLUTE_TOLERANCE, case,
                           absolute=True)
            continue
        checks.probability('score p-value', computed, p_scipy, p_exact, case)
        checks.compare('score p-value vs Statsmodels', computed, float(p_library), LIBRARY_TOLERANCE, case,
                       absolute=float(p_library) < SMALLEST_COMPARED)


# Coverage and size.

def coverage_record(checks, name, covered, replicates, disagreements):
    observed = covered / replicates
    error = math.sqrt(0.95 * 0.05 / replicates)
    allowed = COVERAGE_STANDARD_ERRORS * error
    passed = abs(observed - 0.95) <= allowed and not disagreements
    checks.simulations[name] = dict(replicates=replicates, coverage=round(observed, 5),
                                    monte_carlo_standard_error=round(error, 5), allowed_distance=round(allowed, 5),
                                    interval_and_test_disagree=disagreements, passed=passed)
    if not passed:
        checks.failures.append(dict(family='coverage', case=name, coverage=observed, allowed=allowed,
                                    disagreements=disagreements))


def agrees(outcome, null, level):
    """Whether the interval excludes the null value exactly when p < level; a p-value within 1e-9 of the level
    is a tie the two roundings may break differently."""
    p = outcome['p_value']
    if p is None or abs(p - level) <= 1e-9:
        return True
    interval = outcome['interval']
    outside = (interval['lower'] is not None and null < interval['lower']) or \
              (interval['upper'] is not None and null > interval['upper'])
    return outside == (p < level)


def sample_of(methods, generator, n, mean, deviation):
    """n normal values written with 6 decimals, as a file writes them."""
    values = [Fraction(round(generator.gauss(mean, deviation) * 10 ** 6), 10 ** 6) for _ in range(n)]
    return methods.Sample(*moments(values))


def remembered_quantiles(methods):
    """Every replicate of one sample size asks the engine for the same t quantile, which it computes again each
    time and always identically; the simulation keeps the first answer, which changes only the time it takes.
    Returns the engine's own function, to put back."""
    original, known = methods.continuous_quantile, {}

    def quantile(name, parameters, probability, upper=False):
        key = (name, tuple(sorted(parameters.items())), probability, upper)
        if key not in known:
            known[key] = original(name, parameters, probability, upper=upper)
        return known[key]
    methods.continuous_quantile = quantile
    return original


def simulate(methods, generator, checks):
    original = remembered_quantiles(methods)
    try:
        simulate_t(methods, generator, checks)
    finally:
        methods.continuous_quantile = original


def simulate_t(methods, generator, checks):
    for n in ONE_SAMPLE_SIZES:
        covered = disagreements = 0
        for _ in range(REPLICATES):
            outcome = methods.one_mean(sample_of(methods, generator, n, 10, 2), 10, 'two_sided', 0.05)
            covered += outcome['interval']['lower'] <= 10 <= outcome['interval']['upper']
            disagreements += not agrees(outcome, 10, 0.05)
        coverage_record(checks, f'one-sample t, n={n}', covered, REPLICATES, disagreements)
    for n1, n2, sd1, sd2 in WELCH_DESIGNS:
        covered = disagreements = 0
        for _ in range(REPLICATES):
            outcome = methods.welch(sample_of(methods, generator, n1, 5, sd1),
                                    sample_of(methods, generator, n2, 5, sd2), 0, 'two_sided', 0.05)
            covered += outcome['interval']['lower'] <= 0 <= outcome['interval']['upper']
            disagreements += not agrees(outcome, 0, 0.05)
        coverage_record(checks, f'Welch, n={n1} and {n2}, sd={sd1} and {sd2}', covered, REPLICATES, disagreements)


def exact_sizes(methods, checks):
    """The probability, under the null value, that the exact test rejects it at the 5% level: summed exactly
    over every count. It must not exceed 0.05. The score test's size is reported."""
    sizes = {}
    for trials in SIZE_GRID['trials']:
        for null_text in SIZE_GRID['nulls']:
            null = Fraction(null_text)
            terms, total = binomial_terms(trials, null)
            for alternative in ALTERNATIVES:
                exact = sum(term for k, term in enumerate(terms) if methods.exact_binomial_p_value(
                    k, trials, null, alternative) < 0.05)
                size = Fraction(exact, total)
                score = None
                if min(trials * null, trials * (1 - null)) >= 10:
                    rejected = [k for k in range(trials + 1) if rejects(methods.one_proportion(
                        k, trials, float(null_text), alternative, 0.05, 'score')['p_value'])]
                    score = round(float(Fraction(sum(terms[k] for k in rejected), total)), 5)
                key = f'n={trials}, p0={null_text}, {alternative}'
                sizes[key] = dict(exact=round(float(size), 5), score=score)
                checks.counts['exact test size at most 0.05'] = checks.counts.get('exact test size at most 0.05', 0) + 1
                if size > LEVEL:
                    checks.failures.append(dict(family='exact test size', case=key, size=float(size)))
    checks.simulations['test sizes at the 5% level, exact over every count'] = sizes


def rejects(p_value):
    """The engine's rule: a p-value below the level, or one below the smallest double (reported as None)."""
    return p_value is None or p_value < 0.05


def wilson_coverage(methods, checks):
    """The coverage of the 95% Wilson interval, exact over every count, for p from 0.01 to 0.99: reported."""
    found = {}
    grid = [k / 100 for k in range(1, 100)]
    for trials in WILSON_TRIALS:
        limits = [methods.one_proportion(k, trials, None, 'two_sided', 0.05, 'exact')['interval']
                  for k in range(trials + 1)]
        coverages = []
        for p in grid:
            masses = stats.binom.pmf(range(trials + 1), trials, p)
            coverages.append(sum(mass for mass, limit in zip(masses, limits) if limit['lower'] <= p <= limit['upper']))
        lowest = min(range(len(grid)), key=coverages.__getitem__)
        found[f'n={trials}'] = dict(mean=round(sum(coverages) / len(coverages), 4),
                                    lowest=round(coverages[lowest], 4), at_p=grid[lowest])
    checks.simulations['Wilson 95% coverage, p from 0.01 to 0.99, reported only'] = found


def main(arguments=()):
    arguments = list(arguments)
    if arguments and (len(arguments) != 2 or arguments[0] != '--engine-outputs'):
        print('Usage: python docs/validation/validate_inference.py [--engine-outputs FILE]', file=sys.stderr)
        return 2
    outputs_file = arguments[1] if arguments else None
    root = Path(__file__).resolve().parents[2]
    inference, methods = load_engine(root)
    recording = record_inference(inference, methods) if outputs_file else None
    checks, generator = Checks(), random.Random(RANDOM_SEED)
    started = time.perf_counter()
    timings = {}
    for name, step in (('one mean', lambda: validate_one_mean(inference, generator, checks)),
                       ('paired', lambda: validate_paired(inference, generator, checks)),
                       ('Welch', lambda: validate_welch(inference, generator, checks)),
                       ('summaries', lambda: validate_summaries(inference, generator, checks)),
                       ('one proportion', lambda: validate_proportions(inference, generator, checks)),
                       ('t coverage', lambda: simulate(methods, generator, checks)),
                       ('exact and score sizes', lambda: exact_sizes(methods, checks)),
                       ('Wilson coverage', lambda: wilson_coverage(methods, checks))):
        begun = time.perf_counter()
        step()
        timings[name] = round(time.perf_counter() - begun, 1)
    if recording:
        recording.restore()
        recording.write(outputs_file)
    report = dict(
        environment=dict(python=platform.python_version(), system=platform.platform(), numpy=numpy.__version__,
                         scipy=scipy.__version__, statsmodels=statsmodels.__version__),
        seed=RANDOM_SEED, seconds=round(time.perf_counter() - started, 1), seconds_by_step=timings,
        result_statuses=checks.statuses, comparisons=sum(checks.counts.values()), comparisons_by_family=checks.counts,
        largest_difference={family: dict(difference=f'{error:.2e}', case=case)
                            for family, (error, case) in sorted(checks.worst.items())},
        scipy_disagreements_decided_by_reference=checks.adjudicated, simulations=checks.simulations,
        failures=checks.failures[:50], failure_count=len(checks.failures),
        engine_outputs=dict(file=outputs_file, calls=len(recording.calls)) if recording else None)
    print(json.dumps(report, indent=2, default=str))
    return 1 if checks.failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
