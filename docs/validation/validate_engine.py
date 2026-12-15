"""Independent validation of the StatEvidence AI calculation engine.

Written for v0.1.0 (see v0.1.0-validation.md) and extended for the methods added
afterwards. It compares the engine with references that share no code with it:

* an exact rational-arithmetic Fisher test written here from the definition,
* scipy.stats.fisher_exact,
* statsmodels.stats.proportion: proportion_confint (Wilson),
  confint_proportions_2indep (Newcombe) and proportions_ztest (pooled z),
* scipy.stats.contingency.relative_risk and exact fractions (relative effect),
* a second reader for amounts that writes each number again with Python's own
  formatting, and a second rule for similar customer IDs.

Exits with status 1 if any difference exceeds TOLERANCE or any reading differs.

Usage, from the repository root:
    python docs/validation/validate_engine.py
Requires scipy and statsmodels. The engine itself has no dependencies.
"""
import itertools
import json
import math
import platform
import random
import statistics
import sys
import tempfile
import time
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import scipy
import statsmodels
from scipy import stats
from statsmodels.stats.proportion import (
    confint_proportions_2indep, proportion_confint, proportions_ztest)

ENGINE_PATH = '.claude/skills/statistical-evidence/scripts'
RANDOM_SEED = 20261214
EXHAUSTIVE_FISHER_ARM_MAX = 12
RANDOM_FISHER_CASES = 300
ENGINE_TOTAL_UNIT_CAP = 10_000
EXHAUSTIVE_WILSON_N_MAX = 200
NOMINAL_ALPHA = 0.05
RANDOM_LARGE_CASES = 5_000
LARGE_ARM_MAX = 50_000_000
LOPSIDED_SMALL_ARM_MAX = 40
AMOUNT_ALPHABET = '01.,'
AMOUNT_LENGTH_MAX = 9
WRITTEN_AMOUNT_CASES = 20_000
WRITTEN_COLUMN_CASES = 200
ID_ALPHABET = '01aA'
ID_LENGTH_MAX = 4
TOLERANCE = 1e-12


def load_engine(repository_root):
    sys.path.insert(0, str(repository_root / ENGINE_PATH))
    from statevidence import amounts, campaign_audit, comparison, customer_ids, proportions
    return SimpleNamespace(
        wilson=proportions.wilson, newcombe=proportions.newcombe, fisher=proportions.fisher,
        significance_test=comparison.significance_test, compare=comparison.compare,
        read_amount=amounts.read_amount, audit=campaign_audit.audit,
        group_similar_ids=customer_ids.group_similar_ids, find_differences=customer_ids.find_differences)


def exact_fisher_from_definition(a, na, b, nb):
    """Sum hypergeometric probabilities no larger than the observed one, as fractions."""
    total, successes = na + nb, a + b
    support = range(max(0, successes - nb), min(na, successes) + 1)
    probability = {x: Fraction(math.comb(successes, x) * math.comb(total - successes, na - x),
                               math.comb(total, na)) for x in support}
    return float(sum(p for p in probability.values() if p <= probability[a]))


def exact_fisher_by_sequential_draws(a, na, b, nb):
    """Exact p-value that stays fast for few successes in very large samples.

    Assigns the successes to arms one at a time, so it never forms the huge
    binomial coefficients that the other exact calculations need.
    """
    total, distribution = na + nb, {0: Fraction(1)}
    for drawn in range(a + b):
        following = {}
        for in_a, probability in distribution.items():
            to_a = Fraction(na - in_a, total - drawn)
            following[in_a + 1] = following.get(in_a + 1, 0) + probability * to_a
            following[in_a] = following.get(in_a, 0) + probability * (1 - to_a)
        distribution = {count: p for count, p in following.items() if p}
    return float(sum(p for p in distribution.values() if p <= distribution[a]))


def scipy_fisher(a, na, b, nb):
    return float(stats.fisher_exact([[a, na - a], [b, nb - b]]).pvalue)


def check_fisher_exhaustively(engine):
    arm_sizes = range(1, EXHAUSTIVE_FISHER_ARM_MAX + 1)
    cases, worst_exact, worst_scipy = 0, 0.0, 0.0
    for na in arm_sizes:
        for nb in arm_sizes:
            for a in range(na + 1):
                for b in range(nb + 1):
                    p = engine.fisher(a, na, b, nb)
                    worst_exact = max(worst_exact, abs(p - exact_fisher_from_definition(a, na, b, nb)))
                    worst_scipy = max(worst_scipy, abs(p - scipy_fisher(a, na, b, nb)))
                    cases += 1
    return {'cases': cases, 'max_abs_diff_vs_exact_fractions': worst_exact,
            'max_abs_diff_vs_scipy': worst_scipy}


def check_fisher_on_random_tables(engine):
    rng = random.Random(RANDOM_SEED)
    worst = 0.0
    for _ in range(RANDOM_FISHER_CASES):
        na = rng.randint(1, ENGINE_TOTAL_UNIT_CAP // 2)
        nb = rng.randint(1, ENGINE_TOTAL_UNIT_CAP // 2)
        base_rate = rng.random()
        a = sum(rng.random() < base_rate for _ in range(na))
        b = sum(rng.random() < base_rate for _ in range(nb))
        worst = max(worst, abs(engine.fisher(a, na, b, nb) - scipy_fisher(a, na, b, nb)))
    return {'cases': RANDOM_FISHER_CASES, 'seed': RANDOM_SEED, 'max_abs_diff_vs_scipy': worst}


def check_wilson_exhaustively(engine):
    cases, worst = 0, 0.0
    boundary_noise = []
    for n in range(1, EXHAUSTIVE_WILSON_N_MAX + 1):
        for k in range(n + 1):
            low, high = engine.wilson(k, n)
            expected_low, expected_high = proportion_confint(k, n, alpha=0.05, method='wilson')
            worst = max(worst, abs(low - expected_low), abs(high - expected_high))
            if (k == 0 and low != 0.0) or (k == n and high != 1.0):
                boundary_noise.append([k, n])
            cases += 1
    return {'cases': cases, 'max_abs_diff_vs_statsmodels': worst,
            'boundary_endpoints_not_exact': len(boundary_noise), 'examples': boundary_noise[:3]}


def random_table(rng, arm_max):
    na, nb = rng.randint(1, arm_max), rng.randint(1, arm_max)
    return rng.randint(0, na), na, rng.randint(0, nb), nb


def check_newcombe_on_random_tables(engine):
    rng = random.Random(RANDOM_SEED)
    worst = 0.0
    for _ in range(RANDOM_LARGE_CASES):
        a, na, b, nb = random_table(rng, LARGE_ARM_MAX)
        expected = confint_proportions_2indep(b, nb, a, na, method='newcomb', compare='diff')
        worst = max(worst, *(abs(x - y) for x, y in zip(engine.newcombe(a, na, b, nb), expected)))
    return {'cases': RANDOM_LARGE_CASES, 'seed': RANDOM_SEED, 'max_abs_diff_vs_statsmodels': worst}


def check_large_sample_test(engine):
    """Close rates, so that p-values spread over the whole range instead of collapsing to 0."""
    rng = random.Random(RANDOM_SEED)
    worst, cases = 0.0, 0
    while cases < RANDOM_LARGE_CASES:
        na, nb = rng.randint(6_000, LARGE_ARM_MAX), rng.randint(6_000, LARGE_ARM_MAX)
        rate = rng.uniform(0.01, 0.99)
        spread = math.sqrt(rate * (1 - rate))
        a = min(na, max(0, round(na * rate + rng.gauss(0, 2) * spread * math.sqrt(na))))
        b = min(nb, max(0, round(nb * rate + rng.gauss(0, 2) * spread * math.sqrt(nb))))
        chosen = engine.significance_test(a, na, b, nb)
        if chosen['method'] != 'pooled_two_proportion_z':
            continue
        worst = max(worst, abs(chosen['two_sided_p'] - proportions_ztest([b, a], [nb, na])[1]))
        cases += 1
    return {'cases': cases, 'seed': RANDOM_SEED, 'max_abs_diff_vs_statsmodels': worst}


def check_rare_events_in_large_samples(engine):
    """SciPy is reported but not used as the reference: at this size its own rounding dominates."""
    rng = random.Random(RANDOM_SEED)
    worst, scipy_rounding, cases = 0.0, 0.0, 0
    while cases < RANDOM_FISHER_CASES:
        na, nb = rng.randint(6_000, LARGE_ARM_MAX), rng.randint(6_000, LARGE_ARM_MAX)
        a, b = rng.randint(0, 12), rng.randint(0, 12)
        chosen = engine.significance_test(a, na, b, nb)
        if chosen['method'] != 'fisher_exact':
            continue
        exact = exact_fisher_by_sequential_draws(a, na, b, nb)
        worst = max(worst, abs(chosen['two_sided_p'] - exact))
        scipy_rounding = max(scipy_rounding, abs(scipy_fisher(a, na, b, nb) - exact))
        cases += 1
    return {'cases': cases, 'seed': RANDOM_SEED, 'max_abs_diff_vs_exact_fractions': worst,
            'scipy_rounding_error': scipy_rounding}


def check_lopsided_samples(engine):
    """A tiny arm against a huge one. The reference draws the tiny arm unit by unit."""
    rng = random.Random(RANDOM_SEED)
    worst, cases = 0.0, 0
    while cases < RANDOM_FISHER_CASES:
        na, nb = rng.randint(1, LOPSIDED_SMALL_ARM_MAX), rng.randint(10_000, LARGE_ARM_MAX)
        rate = rng.random()
        a, b = sum(rng.random() < rate for _ in range(na)), round(nb * rate)
        chosen = engine.significance_test(a, na, b, nb)
        if chosen['method'] != 'fisher_exact':
            continue
        exact = exact_fisher_by_sequential_draws(a, a + b, na - a, na + nb - a - b)
        worst = max(worst, abs(chosen['two_sided_p'] - exact))
        cases += 1
    return {'cases': cases, 'seed': RANDOM_SEED, 'max_abs_diff_vs_exact_fractions': worst}


def check_relative_effect(engine):
    """Percent change and ratio, including rates far below 1 in a million."""
    rng = random.Random(RANDOM_SEED)
    mismatches, worst, cases = 0, 0.0, 0
    while cases < RANDOM_LARGE_CASES:
        arm_max = rng.choice((10, 1_000, LARGE_ARM_MAX))
        na, nb = rng.randint(1, arm_max), rng.randint(1, arm_max)
        a, b = rng.randint(1, rng.choice((1, na))), rng.randint(0, nb)
        effect = engine.compare(a, na, b, nb, independent_units=True)['relative_effect']
        ratio = Fraction(b, nb) / Fraction(a, na)
        mismatches += (effect['rate_ratio'], effect['change_percent']) != (float(ratio), float(100 * (ratio - 1)))
        expected = stats.contingency.relative_risk(b, nb, a, na).relative_risk
        worst = max(worst, abs(effect['rate_ratio'] - expected) / (expected or 1))
        cases += 1
    return {'cases': cases, 'seed': RANDOM_SEED, 'mismatches_vs_exact_fractions': mismatches,
            'max_relative_diff_vs_scipy': worst}


def read_by_writing_again(text, decimal_mark, thousands_mark):
    """Accept a text only if Python, formatting the number itself, writes the same digits and marks."""
    whole, mark, fraction = text.partition(decimal_mark)
    digits = whole.replace(thousands_mark, '')
    if not (digits + fraction).isdigit():
        return None
    if thousands_mark in whole:
        if (mark and not fraction) or whole != f'{int(digits or 0):,}'.replace(',', thousands_mark):
            return None
    return float(Fraction(int(digits + fraction), 10 ** len(fraction)))


def check_amounts_exhaustively(engine):
    """Every text of digits and marks up to AMOUNT_LENGTH_MAX characters."""
    cases, ambiguous, mismatches = 0, 0, 0
    for length in range(1, AMOUNT_LENGTH_MAX + 1):
        for characters in itertools.product(AMOUNT_ALPHABET, repeat=length):
            text = ''.join(characters)
            expected = {'decimal_point': read_by_writing_again(text, '.', ','),
                        'decimal_comma': read_by_writing_again(text, ',', '.')}
            possible = {value for value in expected.values() if value is not None}
            unique = possible.pop() if len(possible) == 1 else None
            mismatches += engine.read_amount(text).value != unique
            mismatches += any(engine.read_amount(text, name).value != value for name, value in expected.items())
            ambiguous += len(possible) > 1
            cases += 1
    return {'cases': cases, 'ambiguous': ambiguous, 'mismatches_vs_second_reader': mismatches}


def write_amount(rng, cents, number_format):
    """Write whole cents as an amount, with or without separators, a symbol and an accounting negative."""
    text = f'{abs(cents) // 100:{rng.choice((",", ""))}}.{abs(cents) % 100:02d}'
    if number_format == 'decimal_comma':
        text = text.translate(str.maketrans('.,', ',.'))
    text = rng.choice(('{}', '€{}', '{} €')).format(text)
    return rng.choice(('-{}', '({})')).format(text) if cents < 0 else text


def check_written_amounts(engine):
    """With two decimals no amount is ambiguous, so every one must be read back exactly."""
    rng = random.Random(RANDOM_SEED)
    mismatches = 0
    for _ in range(WRITTEN_AMOUNT_CASES):
        cents, number_format = rng.randint(-10**11, 10**11), rng.choice(('decimal_point', 'decimal_comma'))
        text, expected = write_amount(rng, cents, number_format), float(Fraction(cents, 100))
        mismatches += any(engine.read_amount(text, declared).value != expected
                          for declared in (None, number_format, 'mixed'))
    return {'cases': WRITTEN_AMOUNT_CASES, 'seed': RANDOM_SEED, 'mismatches_vs_original_numbers': mismatches}


def check_amount_statistics(engine):
    """Mean and median of whole files with whole-number amounts such as 1.234, read with a declared format."""
    rng = random.Random(RANDOM_SEED)
    worst, header = 0.0, ('customer_id,channel,offer_type,campaign_month,days_since_last_purchase,'
                          'purchase_amount,responded\n')
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'campaign.csv'
        for _ in range(WRITTEN_COLUMN_CASES):
            number_format, mark = rng.choice((('decimal_point', ','), ('decimal_comma', '.')))
            numbers = [rng.randint(1_000, 9_999_999) for _ in range(rng.randint(1, 60))]
            cells = [f'{number:,}'.replace(',', mark) for number in numbers]
            path.write_text(header + ''.join(f'K{row},email,x,May,1,"{cell}",yes\n' for row, cell in enumerate(cells)),
                            encoding='utf-8')
            summary = engine.audit(path, number_format=number_format)['observed_amounts']
            assert summary['n'] == len(numbers)
            worst = max(worst, abs(summary['mean'] / float(Fraction(sum(numbers), len(numbers))) - 1),
                        abs(summary['median'] / statistics.median(numbers) - 1))
    return {'files': WRITTEN_COLUMN_CASES, 'seed': RANDOM_SEED, 'max_relative_diff_vs_exact_fractions': worst}


def split_id(customer_id):
    """Cut an ID into runs of digits and runs of letters."""
    return [''.join(run) for _, run in itertools.groupby(customer_id, str.isdigit)]


def check_ids_exhaustively(engine):
    """Every ID up to ID_LENGTH_MAX characters, compared run by run: digits as numbers, letters without case."""
    ids = [''.join(characters) for length in range(1, ID_LENGTH_MAX + 1)
           for characters in itertools.product(ID_ALPHABET, repeat=length)]
    expected = {}
    for customer_id in ids:
        key = tuple(int(run) if run.isdigit() else run.upper() for run in split_id(customer_id))
        expected.setdefault(key, []).append(customer_id)
    similar = [group for group in expected.values() if len(group) > 1]
    pairs = [pair for group in similar for pair in itertools.combinations(group, 2)]
    wrong_names = sum(engine.find_differences(pair, []) != name_differences(*pair) for pair in pairs)
    return {'ids': len(ids), 'groups': len(similar), 'pairs': len(pairs),
            'mismatches_vs_second_rule': (engine.group_similar_ids(ids, []) != similar) + wrong_names}


def name_differences(first, second):
    runs = list(zip(split_id(first), split_id(second)))
    letters_differ = any(one != other for one, other in runs if not one.isdigit())
    digits_differ = any(one != other for one, other in runs if one.isdigit())
    return ['letter_case'] * letters_differ + ['leading_zeros'] * digits_differ


def worst_difference(results):
    return max(value for result in results.values() for name, value in result.items()
               if name.startswith('max_'))


def count_mismatches(results):
    return sum(value for result in results.values() for name, value in result.items()
               if name.startswith('mismatches'))


def pooled_z_p_value(a, na, b, nb):
    pooled = (a + b) / (na + nb)
    if pooled in (0.0, 1.0):
        return 1.0
    standard_error = math.sqrt(pooled * (1 - pooled) * (1 / na + 1 / nb))
    return 2 * float(stats.norm.sf(abs(b / nb - a / na) / standard_error))


def exact_rejection_rate(p_values, n_per_arm, rate_a, rate_b):
    """Probability of p <= alpha, enumerated over every possible pair of counts."""
    counts = range(n_per_arm + 1)
    mass_a = stats.binom.pmf(counts, n_per_arm, rate_a)
    mass_b = stats.binom.pmf(counts, n_per_arm, rate_b)
    return float(sum(mass_a[a] * mass_b[b] for a in counts for b in counts
                     if p_values[a, b] <= NOMINAL_ALPHA))


def measure_fisher_conservatism(engine, n_per_arm=100):
    grid = [(a, b) for a in range(n_per_arm + 1) for b in range(n_per_arm + 1)]
    fisher = {(a, b): engine.fisher(a, n_per_arm, b, n_per_arm) for a, b in grid}
    pooled_z = {(a, b): pooled_z_p_value(a, n_per_arm, b, n_per_arm) for a, b in grid}
    scenarios = {'type_I_error_at_5pct_base_rate': (0.05, 0.05),
                 'type_I_error_at_20pct_base_rate': (0.20, 0.20),
                 'type_I_error_at_50pct_base_rate': (0.50, 0.50),
                 'power_20pct_vs_30pct': (0.20, 0.30)}
    return {'n_per_arm': n_per_arm, 'nominal_alpha': NOMINAL_ALPHA,
            **{name: {'fisher': exact_rejection_rate(fisher, n_per_arm, *rates),
                      'pooled_z': exact_rejection_rate(pooled_z, n_per_arm, *rates)}
               for name, rates in scenarios.items()}}


def measure_run_times(engine):
    """Seconds per comparison, including the slowest shapes found for the exact test."""
    tables = {
        'exact, 10,000 units, equal arms': (2_500, 5_000, 2_550, 5_000),
        'exact, 1,000,000 units, slowest shape': (9, 3_162, 3_150, 996_838),
        'exact, 10,000,000 units, slowest shape': (9, 10_000, 9_980, 9_990_000),
        'exact, 100,000,000 units, slowest shape': (9, 31_622, 31_600, 99_968_378),
        'z-test, 100,000,000 units, equal arms': (2_500_000, 50_000_000, 2_503_000, 50_000_000),
    }
    seconds = {}
    for name, table in tables.items():
        start = time.perf_counter()
        engine.compare(*table, independent_units=True)
        seconds[name] = round(time.perf_counter() - start, 4)
    return seconds


def main():
    repository_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    engine = load_engine(repository_root)
    accuracy = {
        'fisher_exhaustive': check_fisher_exhaustively(engine),
        'fisher_random': check_fisher_on_random_tables(engine),
        'wilson_exhaustive': check_wilson_exhaustively(engine),
        'newcombe_random': check_newcombe_on_random_tables(engine),
        'large_sample_z_random': check_large_sample_test(engine),
        'rare_events_fisher_random': check_rare_events_in_large_samples(engine),
        'lopsided_fisher_random': check_lopsided_samples(engine),
        'relative_effect_random': check_relative_effect(engine),
        'amounts_exhaustive': check_amounts_exhaustively(engine),
        'amounts_written_random': check_written_amounts(engine),
        'amount_statistics_random': check_amount_statistics(engine),
        'customer_ids_exhaustive': check_ids_exhaustively(engine),
    }
    print(json.dumps({
        'environment': {'python': platform.python_version(), 'platform': platform.system(),
                        'scipy': scipy.__version__, 'statsmodels': statsmodels.__version__},
        **accuracy,
        'fisher_operating_characteristics': measure_fisher_conservatism(engine),
        'seconds_per_comparison': measure_run_times(engine),
    }, indent=2))
    if worst_difference(accuracy) > TOLERANCE or count_mismatches(accuracy):
        sys.exit(1)


if __name__ == '__main__':
    main()
