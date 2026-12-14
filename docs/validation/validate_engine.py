"""Independent validation of the StatEvidence AI v0.1.0 calculation engine.

Source of the numerical-accuracy figures in v0.1.0-validation.md. It compares
the engine with three references that share no code with it:

* an exact rational-arithmetic Fisher test written here from the definition,
* scipy.stats.fisher_exact,
* statsmodels.stats.proportion.proportion_confint (Wilson).

Usage, from the repository root:
    python docs/validation/validate_engine.py
Requires scipy and statsmodels. The engine itself has no dependencies.
"""
import importlib.util
import json
import math
import platform
import random
import sys
import time
from fractions import Fraction
from pathlib import Path

import scipy
import statsmodels
from scipy import stats
from statsmodels.stats.proportion import proportion_confint

ENGINE_PATH = '.claude/skills/statistical-evidence/scripts/analyze.py'
RANDOM_SEED = 20261214
EXHAUSTIVE_FISHER_ARM_MAX = 12
RANDOM_FISHER_CASES = 300
ENGINE_TOTAL_UNIT_CAP = 10_000
EXHAUSTIVE_WILSON_N_MAX = 200
NOMINAL_ALPHA = 0.05


def load_engine(repository_root):
    spec = importlib.util.spec_from_file_location('engine', repository_root / ENGINE_PATH)
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    return engine


def exact_fisher_from_definition(a, na, b, nb):
    """Sum hypergeometric probabilities no larger than the observed one, as fractions."""
    total, successes = na + nb, a + b
    support = range(max(0, successes - nb), min(na, successes) + 1)
    probability = {x: Fraction(math.comb(successes, x) * math.comb(total - successes, na - x),
                               math.comb(total, na)) for x in support}
    return float(sum(p for p in probability.values() if p <= probability[a]))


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


def time_fisher_at_cap(engine):
    half = ENGINE_TOTAL_UNIT_CAP // 2
    start = time.perf_counter()
    engine.fisher(half // 2, half, half // 2 + 50, half)
    return {'table': [half // 2, half, half // 2 + 50, half],
            'seconds': round(time.perf_counter() - start, 3)}


def main():
    repository_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    engine = load_engine(repository_root)
    print(json.dumps({
        'environment': {'python': platform.python_version(), 'platform': platform.system(),
                        'scipy': scipy.__version__, 'statsmodels': statsmodels.__version__},
        'fisher_exhaustive': check_fisher_exhaustively(engine),
        'fisher_random': check_fisher_on_random_tables(engine),
        'wilson_exhaustive': check_wilson_exhaustively(engine),
        'fisher_operating_characteristics': measure_fisher_conservatism(engine),
        'fisher_runtime_at_cap': time_fisher_at_cap(engine),
    }, indent=2))


if __name__ == '__main__':
    main()
