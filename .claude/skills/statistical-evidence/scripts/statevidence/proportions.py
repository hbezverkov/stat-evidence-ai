"""Intervals and tests for one proportion and for two independent proportions.

Arguments follow one convention: a successes out of na units in arm A, b out of nb in arm B.
"""
import math

Z_95 = 1.959963984540054
EXACT_TEST_MAX_UNITS = 10_000
LARGE_SAMPLE_MIN_EXPECTED = 10


def validate_counts(successes, total):
    if (type(successes) is not int or type(total) is not int
            or total <= 0 or not 0 <= successes <= total):
        raise ValueError('Require integer counts with 0 <= successes <= total and total > 0')


def wilson(successes, total):
    """95% Wilson score interval for one proportion."""
    validate_counts(successes, total)
    rate = successes / total
    denominator = 1 + Z_95*Z_95/total
    center = (rate + Z_95*Z_95/(2*total))/denominator
    half_width = Z_95*math.sqrt(rate*(1-rate)/total + Z_95*Z_95/(4*total*total))/denominator
    return [max(0.0, center-half_width), min(1.0, center+half_width)]


def newcombe(a, na, b, nb):
    """95% hybrid-score interval for rate B minus rate A (Newcombe 1998)."""
    rate_a, rate_b = a/na, b/nb
    (low_a, high_a), (low_b, high_b) = wilson(a, na), wilson(b, nb)
    difference = rate_b - rate_a
    return [difference - math.hypot(rate_b - low_b, high_a - rate_a),
            difference + math.hypot(high_b - rate_b, rate_a - low_a)]


def fisher(a, na, b, nb):
    """Two-sided Fisher exact test, limited to the sizes for which it is the first choice."""
    validate_counts(a, na)
    validate_counts(b, nb)
    if na + nb > EXACT_TEST_MAX_UNITS:
        raise ValueError(f'Exact implementation capped at {EXACT_TEST_MAX_UNITS:,} total units; use a reviewed library for larger samples')
    return exact_p_value(a, na, b, nb)


def exact_p_value(a, na, b, nb):
    """Two-sided Fisher p-value in exact integer arithmetic, rounded once at the end."""
    drawn, marked, observed = smallest_margin_view(a, na, b, nb)
    unmarked = na + nb - marked
    observed_weight = math.comb(marked, observed)*math.comb(unmarked, drawn - observed)
    # Every count from 0 to drawn is possible because drawn is the smallest margin.
    weight, as_extreme = math.comb(unmarked, drawn), 0
    for x in range(drawn + 1):
        if weight <= observed_weight:
            as_extreme += weight
        weight = weight*(marked - x)*(drawn - x)//((x + 1)*(unmarked - drawn + x + 1))
    return as_extreme/math.comb(na + nb, drawn)


def smallest_margin_view(a, na, b, nb):
    """Read the 2x2 table by arm or by outcome, whichever keeps the integers smallest.

    Returns (drawn, marked, observed). Fisher's test gives the same result for all four views.
    """
    successes = a + b
    failures = na + nb - successes
    return min((successes, na, a), (na, successes, a), (failures, na, na - a), (nb, successes, b))


def pooled_z(a, na, b, nb):
    pooled_rate = (a + b)/(na + nb)
    standard_error = math.sqrt(pooled_rate*(1 - pooled_rate)*(1/na + 1/nb))
    return (b/nb - a/na)/standard_error


def two_sided_normal_p_value(z):
    return math.erfc(abs(z)/math.sqrt(2))


def meets_large_sample_condition(a, na, b, nb):
    """At least 10 expected successes and failures per arm under the pooled rate (IMS 2e, 17.3.3)."""
    rarer_outcome = min(a + b, na + nb - a - b)
    return min(na, nb)*rarer_outcome >= LARGE_SAMPLE_MIN_EXPECTED*(na + nb)
