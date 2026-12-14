"""Compare two independent proportions and report effect, uncertainty, test and limitations."""
from .proportions import (
    EXACT_TEST_MAX_UNITS, LARGE_SAMPLE_MIN_EXPECTED, exact_p_value, meets_large_sample_condition,
    newcombe, pooled_z, two_sided_normal_p_value, validate_counts, wilson)

MAX_TESTED_UNITS = 100_000_000
SIGNIFICANCE_LEVEL = 0.05
FEW_BASELINE_SUCCESSES = 10
RELATIVE_MEANING = ("change_percent is the change as a share of arm A's rate. rate_ratio is B's rate divided by A's "
                    'rate, so ratio 2 means +100%. Neither is the difference in percentage points. '
                    'No interval is calculated for them.')
CONSERVATIVE_NOTE = 'It is conservative, so a non-significant result can miss a real effect.'
LIMITATIONS = ('Independence asserted, not verified.',
               'Arm intervals are not an interval for the difference.',
               'No sequential or multiplicity correction; causal interpretation requires credible design.')
BORDERLINE_NOTE = 'The 95% interval and the test disagree at the 5% level; treat the evidence as borderline.'


def compare(a, na, b, nb, independent_units=False):
    if not independent_units:
        raise ValueError('Confirm independent units before applying this method')
    validate_counts(a, na)
    validate_counts(b, nb)
    if na + nb > MAX_TESTED_UNITS:
        raise ValueError(f'Comparisons are tested up to {MAX_TESTED_UNITS:,} total units; use a reviewed library for larger samples')
    rate_a, rate_b = a/na, b/nb
    interval = [100*endpoint for endpoint in newcombe(a, na, b, nb)]
    test = significance_test(a, na, b, nb)
    return dict(a=describe_arm(a, na), b=describe_arm(b, nb),
                difference_percentage_points=100*(rate_b-rate_a),
                difference_ci_95_percentage_points=interval,
                relative_lift=(rate_b-rate_a)/rate_a if rate_a else None,
                relative_effect=describe_relative_effect(a, na, b, nb),
                fisher_two_sided_p=test['two_sided_p'] if test['method'] == 'fisher_exact' else None,
                significance_test=test, limitations=list_limitations(interval, test['two_sided_p']))


def describe_arm(successes, total):
    return dict(success=successes, total=total, rate=successes/total, wilson_95=wilson(successes, total))


def describe_relative_effect(a, na, b, nb):
    """Percent change and ratio from whole-number products, so that equal rates give exactly 0% and 1."""
    effect = dict(change_percent=None, rate_ratio=None, meaning=RELATIVE_MEANING, caution=None, undefined_reason=None)
    if not a:
        return effect | dict(undefined_reason='Arm A has no successes, so its rate is 0 and cannot be divided by. '
                                              'Report the difference in percentage points.')
    if a < FEW_BASELINE_SUCCESSES:
        effect['caution'] = (f"Only {a} success{'' if a == 1 else 'es'} in arm A: one more or one fewer would change "
                             'these figures noticeably. Give the counts and the difference in percentage points first.')
    return effect | dict(change_percent=100*(b*na - a*nb)/(a*nb), rate_ratio=b*na/(a*nb))


def significance_test(a, na, b, nb):
    """Choose the test from the sample sizes and pooled counts, never from the p-values."""
    if na + nb <= EXACT_TEST_MAX_UNITS:
        return exact_test(a, na, b, nb, f'used for {EXACT_TEST_MAX_UNITS:,} units or fewer')
    if not meets_large_sample_condition(a, na, b, nb):
        return exact_test(a, na, b, nb, f'used because an arm has fewer than {LARGE_SAMPLE_MIN_EXPECTED} '
                                        'expected successes or failures')
    z = pooled_z(a, na, b, nb)
    return dict(method='pooled_two_proportion_z', z=z, two_sided_p=two_sided_normal_p_value(z),
                reason=f'Large-sample test, used for more than {EXACT_TEST_MAX_UNITS:,} units with at least '
                       f'{LARGE_SAMPLE_MIN_EXPECTED} expected successes and failures in each arm.')


def exact_test(a, na, b, nb, why):
    return dict(method='fisher_exact', z=None, two_sided_p=exact_p_value(a, na, b, nb),
                reason=f'Exact test, {why}. {CONSERVATIVE_NOTE}')


def list_limitations(interval, p_value):
    borderline = [BORDERLINE_NOTE] if disagree_at_5_percent(interval, p_value) else []
    return [*LIMITATIONS, *borderline]


def disagree_at_5_percent(interval, p_value):
    low, high = interval
    interval_excludes_zero = low > 0 or high < 0
    return interval_excludes_zero != (p_value < SIGNIFICANCE_LEVEL)
