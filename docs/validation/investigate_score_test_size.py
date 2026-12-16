"""Investigation of the Type I error of the score test for one proportion (M3, D-129).

The M3 validation computed, exactly over every count, how often the engine's score test rejects a true null
value at the 5% level. In 7 of the 21 cells of its grid where the test is allowed, the size was above 5%, at
most 0.06472 (n = 60, null value 0.73, alternative 'less'). This script asks whether that is the method or a
defect of the engine, and where the size is largest.

1. Decisions. For every count of every cell of the validation's grid where the engine allows the score test,
   the engine's decision is compared with two references that share no code with it: Statsmodels'
   proportions_ztest with the null variance (statistic and p-value), and the null value lying outside the
   engine's own Wilson interval at the same level, which the score test must agree with. Counts whose
   p-value lies within 1e-9 of the level are listed, not judged.
2. Exact sizes. The probability, under the null value, that the test rejects, summed in exact fractions over
   the engine's own decisions, for the score test and the exact binomial test of the same cells.
3. Map. The size of both tests for every n from 20 to 1,000 and every null value from 0.01 to 0.99 in steps of
   0.01 where the engine allows the score test (at least 10 expected successes and 10 expected failures), for
   the three alternatives at the levels 0.01, 0.05 and 0.10. Double precision with SciPy's binomial
   probabilities and normal tails; the exact test by the rule of D-119 (two-sided: every count no more likely
   than the observed one, with SciPy's relative tolerance of 1e-7 for ties).
4. The largest sizes of the map, recomputed exactly with the engine's own decisions; and, around the 20
   largest of each alternative and level, null values in steps of 0.0001, since the map's step can miss a
   larger size.
5. A few cases above 10,000 trials, where the exact test is not computed and only the score test runs.

Writes docs/validation/inference-results/m3-score-test-size.json. Usage, from the repository root:
    python docs/validation/investigate_score_test_size.py
Requires NumPy, SciPy and Statsmodels (requirements/validation.txt).
"""
import json
import math
import platform
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy
import scipy
import statsmodels
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_inference import ALTERNATIVES, SIZE_GRID, STATSMODELS_ALTERNATIVE, binomial_terms  # noqa: E402
from validate_statistics import ENGINE_PATH, LIBRARY_TOLERANCE, relative  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / 'docs/validation/inference-results/m3-score-test-size.json'
LEVEL = 0.05
MAP_TRIALS = range(20, 1001)
MAP_NULLS = tuple(Fraction(hundredths, 100) for hundredths in range(1, 100))
MAP_LEVELS = (0.01, 0.05, 0.10)
BOUNDARY = 1e-9  # p-values this close to the level are listed, not judged
TIE_TOLERANCE = 1 + 1e-7  # SciPy binomtest's relative tolerance for equally likely counts
LARGEST_RECOMPUTED = 5  # per alternative and level
# Bins of the null variance n p0 (1 - p0) of the count: the normal approximation improves as it grows.
VARIANCE_BINS = ((5, 10), (10, 20), (20, 50), (50, 100), (100, math.inf))  # the rule allows 5 at n = 20
# Above the exact test's 10,000 trials, where only the score test runs: n p0 near the allowance rule.
BEYOND_THE_EXACT_TEST = ((20_000, '0.0005'), (20_000, '0.00055'), (1_000_000, '0.00001'),
                         (1_000_000, '0.0000102'), (1_000_000, '0.5'))
REFINED = 20  # the largest map cells per alternative and level whose neighbourhood is searched more finely
REFINED_STEP, REFINED_REACH = Fraction(1, 10_000), Fraction(1, 100)

sys.path.insert(0, str(ROOT / ENGINE_PATH))
from statevidence import inference_methods as methods  # noqa: E402


def allows_score_test(trials, null):
    return min(trials * null, trials * (1 - null)) >= methods.MIN_EXPECTED_COUNT


def engine_rejects(p_value, level):
    """The engine's rule: a p-value below the level, or one below the smallest double (reported as None)."""
    return p_value is None or p_value < level


def outside_wilson_interval(result, null):
    lower, upper = result['interval']['lower'], result['interval']['upper']
    return (lower is not None and null < lower) or (upper is not None and null > upper)


def check_decisions():
    """Step 1: the engine's score test against Statsmodels and against its own Wilson interval."""
    compared, disagreements, boundary, largest_difference = 0, [], [], 0.0
    for trials in SIZE_GRID['trials']:
        for null_text in SIZE_GRID['nulls']:
            null = float(null_text)
            if not allows_score_test(trials, Fraction(null_text)):
                continue
            for alternative in ALTERNATIVES:
                for count in range(trials + 1):
                    result = methods.one_proportion(count, trials, null, alternative, LEVEL, 'score')
                    statistic, p_value = proportions_ztest(count, trials, value=null, prop_var=null,
                                                           alternative=STATSMODELS_ALTERNATIVE[alternative])
                    case = dict(trials=trials, null=null_text, alternative=alternative, count=count)
                    compared += 1
                    if result['p_value'] is not None and p_value > 1e-300:
                        largest_difference = max(largest_difference, relative(result['p_value'], float(p_value)))
                    if abs(float(p_value) - LEVEL) < BOUNDARY:
                        boundary.append(case)
                        continue
                    decisions = (engine_rejects(result['p_value'], LEVEL), bool(p_value < LEVEL),
                                 outside_wilson_interval(result, null))
                    if len(set(decisions)) != 1:
                        disagreements.append(dict(case, engine=decisions[0], statsmodels=decisions[1],
                                                  wilson=decisions[2]))
    return dict(counts_compared=compared, disagreements=disagreements, within_1e_9_of_the_level=boundary,
                largest_relative_p_value_difference=largest_difference,
                p_value_tolerance=LIBRARY_TOLERANCE)


def exact_size(trials, null, alternative, level, test):
    """The rejection probability under the null value, an exact fraction over the engine's decisions."""
    terms, total = binomial_terms(trials, null)
    if test == 'exact':
        rejected = [k for k in range(trials + 1)
                    if methods.exact_binomial_p_value(k, trials, null, alternative) < level]
    else:
        rejected = [k for k in range(trials + 1) if engine_rejects(methods.one_proportion(
            k, trials, float(null), alternative, level, 'score')['p_value'], level)]
    return Fraction(sum(terms[k] for k in rejected), total), rejected


def exact_sizes_of_the_grid():
    """Step 2: both tests on the validation's grid, where the score test is allowed."""
    sizes = {}
    for trials in SIZE_GRID['trials']:
        for null_text in SIZE_GRID['nulls']:
            null = Fraction(null_text)
            if not allows_score_test(trials, null):
                continue
            for alternative in ALTERNATIVES:
                score, rejected = exact_size(trials, null, alternative, LEVEL, 'score')
                exact, exact_rejected = exact_size(trials, null, alternative, LEVEL, 'exact')
                sizes[f'n={trials}, p0={null_text}, {alternative}'] = dict(
                    score=float(score), exact=float(exact), score_rejects=describe(rejected, trials),
                    exact_rejects=describe(exact_rejected, trials))
    return sizes


def describe(rejected, trials):
    """The rejection region as runs of consecutive counts, such as 'k <= 6 or k >= 15'."""
    runs = []
    for count in rejected:
        if runs and runs[-1][1] == count - 1:
            runs[-1][1] = count
        else:
            runs.append([count, count])
    return ' or '.join(run_text(first, last, trials) for first, last in runs) or 'never'


def run_text(first, last, trials):
    if first == 0:
        return f'k <= {last}'
    return f'k >= {first}' if last == trials else f'{first} <= k <= {last}'


def map_sizes():
    """Step 3: both tests' sizes over the map, in double precision."""
    cells = {(alternative, level): [] for alternative in ALTERNATIVES for level in MAP_LEVELS}
    for trials in MAP_TRIALS:
        counts = numpy.arange(trials + 1)
        for null in MAP_NULLS:
            if not allows_score_test(trials, null):
                continue
            p = float(null)
            probabilities = stats.binom.pmf(counts, trials, p)
            score_p = score_p_values(counts, trials, p)
            exact_p = exact_p_values(probabilities, trials, p)
            for (alternative, level), found in cells.items():
                found.append((float(probabilities[score_p[alternative] < level].sum()),
                              float(probabilities[exact_p[alternative] < level].sum()), trials, null))
    return cells


def exact_p_values(probabilities, trials, p):
    counts = numpy.arange(trials + 1)
    greater, less = stats.binom.sf(counts - 1, trials, p), stats.binom.cdf(counts, trials, p)
    ordered = numpy.sort(probabilities)
    cumulative = numpy.cumsum(ordered)
    positions = numpy.searchsorted(ordered, probabilities * TIE_TOLERANCE, side='right') - 1
    return dict(greater=greater, less=less, two_sided=numpy.minimum(1.0, cumulative[positions]))


def summarize_map(cells):
    summary = {}
    for (alternative, level), found in cells.items():
        score = numpy.array([cell[0] for cell in found])
        largest = sorted(found, key=lambda cell: -cell[0])[:LARGEST_RECOMPUTED]
        summary[f'{alternative}, level {level}'] = dict(
            cells=len(found),
            score_above_level=int((score > level).sum()),
            score_above_1_2_level=int((score > 1.2 * level).sum()),
            score_median=float(numpy.median(score)),
            score_largest=[dict(trials=t, null=str(n), size=round(s, 5)) for s, _, t, n in largest],
            exact_largest=round(max(cell[1] for cell in found), 5),
            exact_above_level=sum(cell[1] > level for cell in found),
            score_largest_by_null_variance=by_null_variance(found, level),
            largest_recomputed_exactly=[recompute(t, n, alternative, level, s) for s, _, t, n in largest],
            finer_search=refine(sorted(found, key=lambda cell: -cell[0])[:REFINED], alternative, level))
    return summary


def by_null_variance(found, level):
    """The largest score-test size and the number of cells above 1.2 times the level, by n p0 (1 - p0)."""
    bins = {}
    for low, high in VARIANCE_BINS:
        inside = [cell for cell in found if low <= cell[2] * cell[3] * (1 - cell[3]) < high]
        name = f'{low} or more' if high == math.inf else f'{low} to {high}'
        bins[name] = dict(cells=len(inside), largest=round(max(c[0] for c in inside), 5),
                          above_1_2_level=sum(c[0] > 1.2 * level for c in inside))
    return bins


def refine(largest, alternative, level):
    """Null values in steps of 0.0001 within 0.01 of each of the largest cells, at the same n: the map's step
    of 0.01 can miss a larger size between its null values."""
    best = (0.0, None, None)
    for _, _, trials, centre in largest:
        steps = int(REFINED_REACH / REFINED_STEP)
        for offset in range(-steps, steps + 1):
            null = centre + offset * REFINED_STEP
            if 0 < null < 1 and allows_score_test(trials, null):
                size = score_size(trials, float(null), alternative, level)
                best = max(best, (size, trials, null), key=lambda found: found[0])
    size, trials, null = best
    exact, rejected = exact_size(trials, null, alternative, level, 'score')
    return dict(trials=trials, null=str(float(null)), size=round(size, 6), exact_fraction=round(float(exact), 6),
                score_rejects=describe(rejected, trials))


def score_size(trials, p, alternative, level):
    counts = numpy.arange(trials + 1)
    rejected = score_p_values(counts, trials, p)[alternative] < level
    return float(stats.binom.pmf(counts, trials, p)[rejected].sum())


def score_p_values(counts, trials, p):
    z = (counts - trials * p) / math.sqrt(trials * p * (1 - p))
    p_values = dict(greater=stats.norm.sf(z), less=stats.norm.cdf(z))
    p_values['two_sided'] = numpy.minimum(1.0, 2 * numpy.minimum(p_values['greater'], p_values['less']))
    return p_values


def recompute(trials, null, alternative, level, double_size):
    """Step 4: an exact size over the engine's own decisions, beside the map's double."""
    score, rejected = exact_size(trials, null, alternative, level, 'score')
    exact, exact_rejected = exact_size(trials, null, alternative, level, 'exact')
    return dict(trials=trials, null=str(null), score=round(float(score), 6), map=round(double_size, 6),
                score_rejects=describe(rejected, trials), exact=round(float(exact), 6),
                exact_rejects=describe(exact_rejected, trials))


def beyond_the_exact_test():
    """Step 5: the score test's size at the 5% level where the exact test is not computed, in doubles."""
    return [dict(trials=trials, null=null, null_variance=round(trials * float(null) * (1 - float(null)), 2),
                 **{alternative: round(score_size(trials, float(null), alternative, LEVEL), 5)
                    for alternative in ALTERNATIVES})
            for trials, null in BEYOND_THE_EXACT_TEST]


def main():
    started = time.perf_counter()
    report = dict(environment=dict(python=platform.python_version(), system=platform.system(),
                                   numpy=numpy.__version__, scipy=scipy.__version__,
                                   statsmodels=statsmodels.__version__),
                  decisions=check_decisions(), exact_sizes=exact_sizes_of_the_grid(),
                  map=dict(trials=f'{MAP_TRIALS.start} to {MAP_TRIALS.stop - 1}',
                           nulls='0.01 to 0.99 in steps of 0.01', levels=MAP_LEVELS,
                           rule='at least 10 expected successes and 10 expected failures',
                           results=summarize_map(map_sizes())),
                  beyond_the_exact_test=beyond_the_exact_test())
    report['seconds'] = round(time.perf_counter() - started, 1)
    OUTPUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='')
    decisions = report['decisions']
    print(f"{decisions['counts_compared']} decisions compared, {len(decisions['disagreements'])} disagreements, "
          f"{len(decisions['within_1e_9_of_the_level'])} within 1e-9 of the level; largest p-value difference "
          f"{decisions['largest_relative_p_value_difference']:.2e}")
    for name, result in report['map']['results'].items():
        print(f"{name}: {result['cells']} cells, score size above the level in {result['score_above_level']}, "
              f"largest {result['score_largest'][0]}; exact largest {result['exact_largest']}, "
              f"above the level in {result['exact_above_level']}")
    print(f'{report["seconds"]} s; written to {OUTPUT.relative_to(ROOT).as_posix()}')
    return 1 if decisions['disagreements'] else 0


if __name__ == '__main__':
    sys.exit(main())
