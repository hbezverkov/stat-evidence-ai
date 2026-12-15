"""Descriptive statistics of one column, with the conventions named in the result.

Numbers arrive as exact decimals (exact_numbers.read_decimal). They are scaled to integers with a common
power of ten, so that sums, moments, the median and every percentile are exact; each result is then
rounded once. A statistic that is not defined for the data, such as the sample variance of one value, is
None, with the reason under not_available. It is never reported as 0, and 0 is reported only when the
statistic is 0.

Sources (NIST/SEMATECH e-Handbook of Statistical Methods): 1.3.5.1 mean, median and mode; 1.3.5.6 variance
(denominator n - 1), range, median absolute deviation and interquartile range; 1.3.5.11 skewness and
kurtosis; 1.3.5.17 the modified z-score of Iglewicz and Hoaglin; 7.1.6 the fences for outliers; 7.2.6.2 the
percentile methods, named after Hyndman and Fan (1996).
"""
import math
from collections import Counter
from fractions import Fraction

from .exact_numbers import as_fraction, in_supported_range, sqrt_to_float, to_float

STATISTICS = ('sum', 'mean', 'median', 'minimum', 'maximum', 'range', 'sample_variance', 'population_variance',
              'sample_standard_deviation', 'population_standard_deviation', 'standard_error_of_mean',
              'coefficient_of_variation', 'first_quartile', 'third_quartile', 'interquartile_range',
              'median_absolute_deviation', 'skewness', 'adjusted_skewness', 'kurtosis', 'excess_kurtosis')
PERCENTILE_METHODS = ('hyndman_fan_6', 'hyndman_fan_7')
DEFAULT_PERCENTILES = (1, 5, 10, 25, 50, 75, 90, 95, 99)
MAX_PERCENTILES = 50
LISTED_MODES = 10
LISTED_RECORDS = 10
FENCE_FACTORS = {'inner': Fraction(3, 2), 'outer': Fraction(3)}
MODIFIED_Z = {'constant': Fraction('0.6745'), 'cut_off': Fraction('3.5')}

CONVENTIONS = dict(
    arithmetic='Each number is read as the decimal it shows. Sums, moments and percentiles are exact; each result '
               'is rounded once to the nearest double-precision number.',
    variance='sample: sum of squared deviations / (n - 1); population: the same sum / n',
    standard_error_of_mean='sample standard deviation / sqrt(n)',
    coefficient_of_variation='sample standard deviation / mean; only for values that are not negative, with a '
                             'mean above 0, because it assumes a scale with a true zero',
    percentiles={'hyndman_fan_6': 'NIST 7.2.6.2 default: p(n + 1) = k + d, value Y[k] + d (Y[k+1] - Y[k]); the '
                                  'smallest value if k = 0, the largest if k >= n',
                 'hyndman_fan_7': 'NIST 7.2.6.2: 1 + p(n - 1) = k + d, value Y[k] + d (Y[k+1] - Y[k]); the method '
                                  'of Excel PERCENTILE.INC and the default of R'},
    quartiles='the 25th and 75th percentiles by the chosen method; interquartile range = third - first quartile',
    median_absolute_deviation='median of |x - median|, not scaled to estimate a standard deviation',
    skewness='g1 = m3 / m2^(3/2), with moments about the mean divided by n (NIST 1.3.5.11)',
    adjusted_skewness='G1 = g1 sqrt(n (n - 1)) / (n - 2), for n >= 3 (NIST 1.3.5.11)',
    kurtosis='m4 / m2^2, with moments divided by n; 3 for a normal distribution (NIST 1.3.5.11)',
    excess_kurtosis='kurtosis - 3',
    mode='the values that occur most often, if any value occurs more than once',
    outlier_fences='Tukey fences of NIST 7.1.6: beyond Q1 - 1.5 IQR or Q3 + 1.5 IQR is a mild outlier, beyond '
                   'Q1 - 3 IQR or Q3 + 3 IQR an extreme one; the quartiles of the chosen method',
    modified_z_score='M = 0.6745 (x - median) / median absolute deviation; |M| > 3.5 is a potential outlier '
                     '(NIST 1.3.5.17, Iglewicz and Hoaglin)',
    outliers='Potential outliers are flagged, never removed; every statistic includes them.')


def check_percentile_request(percentiles, method):
    if method not in PERCENTILE_METHODS:
        raise ValueError(f'Unknown percentile method {method!r}; use {" or ".join(PERCENTILE_METHODS)}')
    if len(percentiles) > MAX_PERCENTILES:
        raise ValueError(f'A request may name at most {MAX_PERCENTILES} percentiles')
    for percent in percentiles:
        if type(percent) not in (int, float) or not 0 < percent < 100:
            raise ValueError(f'Each percentile must be a number between 0 and 100, exclusive, not {percent!r}')
    for percent, times in Counter(percentiles).items():
        if times > 1:
            raise ValueError(f'Percentile {percent} is named more than once')


def as_proportion(percent):
    """A percentile as written, such as 7.7, as an exact fraction of 1."""
    return Fraction(repr(percent) if isinstance(percent, float) else percent) / 100


def summarize_numbers(readings, records=None, percentiles=DEFAULT_PERCENTILES, percentile_method='hyndman_fan_6'):
    """readings: (digits, exponent) pairs of read_decimal, each within the supported range. records: the
    record number of each reading, to locate potential outliers."""
    percentiles = tuple(percentiles)
    check_percentile_request(percentiles, percentile_method)
    if not all(map(in_supported_range, readings)):
        raise ValueError('A number outside the supported range was given to the summary')
    scaled = ScaledValues(readings)
    result = dict(n=scaled.n, statistics=dict.fromkeys(STATISTICS), not_available={}, percentiles=[], modes=None,
                  outliers=None, conventions=dict(percentile_method=percentile_method))
    if not scaled.n:
        result['not_available'] = dict.fromkeys((*STATISTICS, 'percentiles', 'mode', 'modified_z_score'), 'no_values')
        return result
    record = Recorder(result)
    location_and_spread(scaled, record)
    shape(scaled, record)
    ordered = OrderedValues(scaled, percentile_method)
    order_statistics(scaled, ordered, record)
    result['percentiles'] = [ordered.describe_percentile(percent, scaled) for percent in percentiles]
    result['modes'] = modes(scaled, record)
    result['outliers'] = outliers(scaled, ordered, list(records) if records is not None else None, record)
    return result


class ScaledValues:
    """The values as integers times 10**exponent. The deviations n x - sum(x) are integers too, so the sums
    of their second, third and fourth powers (n**2, n**3 and n**4 times the moments about the mean) are exact."""

    def __init__(self, readings):
        self.n = len(readings)
        self.exponent = min((exponent for _, exponent in readings), default=0)
        self.integers = [digits * 10 ** (exponent - self.exponent) for digits, exponent in readings]
        self.total = sum(self.integers)
        self.second = self.third = self.fourth = 0
        for value in self.integers:
            deviation = self.n * value - self.total
            square = deviation * deviation
            self.second += square
            self.third += square * deviation
            self.fourth += square * square
        if self.n:
            self.mean = Fraction(self.total, self.n)

    def value(self, scaled):
        """An exact value in the units of the data."""
        return scaled * Fraction(10) ** self.exponent


class Recorder:
    """Stores each statistic as a float, or its reason if it is not available."""

    def __init__(self, result):
        self.statistics, self.missing = result['statistics'], result['not_available']

    def __call__(self, name, value=None, reason=None):
        if reason is None:
            value, reason = value if isinstance(value, tuple) else (value, None)
        if reason is None:
            self.statistics[name] = value
        else:
            self.missing[name] = reason


def location_and_spread(scaled, record):
    n, scale = scaled.n, Fraction(10) ** scaled.exponent
    record('sum', to_float(scaled.value(scaled.total)))
    record('mean', to_float(scaled.value(scaled.mean)))
    squares = Fraction(scaled.second, n * n)  # the sum of squared deviations from the mean, in scaled units
    record('population_variance', to_float(squares / n * scale * scale))
    record('population_standard_deviation', sqrt_to_float(squares / n * scale * scale))
    if n < 2:
        for name in ('sample_variance', 'sample_standard_deviation', 'standard_error_of_mean',
                     'coefficient_of_variation'):
            record(name, reason='needs_two_values')
        return
    variance = squares / (n - 1) * scale * scale
    record('sample_variance', to_float(variance))
    record('sample_standard_deviation', sqrt_to_float(variance))
    record('standard_error_of_mean', sqrt_to_float(variance / n))
    if min(scaled.integers) < 0:
        record('coefficient_of_variation', reason='negative_values')
    elif scaled.mean == 0:
        record('coefficient_of_variation', reason='mean_is_zero')
    else:
        record('coefficient_of_variation', sqrt_to_float(variance / (scaled.value(scaled.mean) ** 2)))


def shape(scaled, record):
    """Skewness and kurtosis do not depend on the units or on the factors of n, so they are formed from the
    sums of powers of the integer deviations: g1**2 = n S3**2 / S2**3 and kurtosis = n S4 / S2**2."""
    n, second, third, fourth = scaled.n, scaled.second, scaled.third, scaled.fourth
    if second == 0:
        for name in ('skewness', 'adjusted_skewness', 'kurtosis', 'excess_kurtosis'):
            record(name, reason='no_variation')
        if n < 3:
            record('adjusted_skewness', reason='needs_three_values')
        return
    squared_skewness = Fraction(n * third * third, second ** 3)
    record('skewness', signed_root(squared_skewness, third))
    if n < 3:
        record('adjusted_skewness', reason='needs_three_values')
    else:
        record('adjusted_skewness', signed_root(squared_skewness * n * (n - 1) / (n - 2) ** 2, third))
    kurtosis = Fraction(n * fourth, second ** 2)
    record('kurtosis', to_float(kurtosis))
    record('excess_kurtosis', to_float(kurtosis - 3))


def signed_root(square, sign):
    value, reason = sqrt_to_float(square)
    return (value if sign >= 0 or value is None else -value), reason


class OrderedValues:
    """The sorted values, their median and their median absolute deviation, kept doubled so that both are
    integers: twice a median is the sum of the one or two middle values."""

    def __init__(self, scaled, method):
        self.values, self.method = sorted(scaled.integers), method
        self.doubled_median = doubled_median(self.values)
        self.doubled_deviations = [abs(2 * value - self.doubled_median) for value in scaled.integers]
        self.doubled_median_deviation = doubled_median(sorted(self.doubled_deviations))  # four times the MAD

    def percentile(self, proportion):
        """(exact value in scaled units, whether the method gave the smallest or largest value)."""
        values, n = self.values, len(self.values)
        position = proportion * (n + 1) if self.method == 'hyndman_fan_6' else 1 + proportion * (n - 1)
        k = math.floor(position)
        if k < 1:
            return Fraction(values[0]), True
        if k >= n:
            return Fraction(values[-1]), self.method == 'hyndman_fan_6' and position > n
        return values[k - 1] + (position - k) * (values[k] - values[k - 1]), False

    def describe_percentile(self, percent, scaled):
        value, at_extreme_value = self.percentile(as_proportion(percent))
        number, reason = to_float(scaled.value(value))
        return dict(percent=percent, value=number, at_extreme_value=at_extreme_value,
                    **({'not_available': reason} if reason else {}))


def order_statistics(scaled, ordered, record):
    values = ordered.values
    record('minimum', to_float(scaled.value(values[0])))
    record('maximum', to_float(scaled.value(values[-1])))
    record('range', to_float(scaled.value(values[-1] - values[0])))
    record('median', to_float(scaled.value(Fraction(ordered.doubled_median, 2))))
    first, third = ordered.percentile(Fraction(1, 4))[0], ordered.percentile(Fraction(3, 4))[0]
    record('first_quartile', to_float(scaled.value(first)))
    record('third_quartile', to_float(scaled.value(third)))
    record('interquartile_range', to_float(scaled.value(third - first)))
    record('median_absolute_deviation', to_float(scaled.value(Fraction(ordered.doubled_median_deviation, 4))))


def doubled_median(ordered):
    middle, odd = divmod(len(ordered), 2)
    return 2 * ordered[middle] if odd else ordered[middle - 1] + ordered[middle]


def modes(scaled, record):
    counts = Counter(scaled.integers)
    frequency = max(counts.values())
    if frequency < 2:
        record('mode', reason='no_repeated_value')
        return None
    modal = sorted(value for value, count in counts.items() if count == frequency)
    return dict(values=[to_float(scaled.value(value))[0] for value in modal[:LISTED_MODES]], count=len(modal),
                frequency=frequency)


def outliers(scaled, ordered, records, record):
    """Potential outliers, located by record. Nothing is removed."""
    def locate(flags):
        positions = [position for position, flagged in enumerate(flags) if flagged]
        listed = positions[:LISTED_RECORDS]
        return dict(count=len(positions), records=[records[position] for position in listed] if records else [])

    first, third = ordered.percentile(Fraction(1, 4))[0], ordered.percentile(Fraction(3, 4))[0]
    spread = third - first
    fences = {f'{side}_{name}': edge for name, factor in FENCE_FACTORS.items()
              for side, edge in (('lower', first - factor * spread), ('upper', third + factor * spread))}
    extreme = [value < fences['lower_outer'] or value > fences['upper_outer'] for value in scaled.integers]
    mild = [not beyond and (value < fences['lower_inner'] or value > fences['upper_inner'])
            for value, beyond in zip(scaled.integers, extreme)]
    result = dict(fences={name: to_float(scaled.value(edge))[0] for name, edge in fences.items()},
                  mild=locate(mild), extreme=locate(extreme), modified_z_score=None)
    if ordered.doubled_median_deviation == 0:
        record('modified_z_score', reason='median_absolute_deviation_is_zero')
    else:
        # |M| > 3.5 means 0.6745 |x - median| > 3.5 MAD, here written for twice the deviation and four times the MAD
        threshold = MODIFIED_Z['cut_off'] * ordered.doubled_median_deviation / (2 * MODIFIED_Z['constant'])
        result['modified_z_score'] = locate(deviation > threshold for deviation in ordered.doubled_deviations)
    return result
