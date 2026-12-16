# M3 inference validation

This record is for the product owner and for reviewers. It shows how the inference methods of M3 were checked against references that share no code with the engine, what the checks found, and what they do not cover. **Status:** validated on the development machine on 2026-12-16, in three runs, on the uncommitted working tree based on `0b247cb`. CI has not run [`validate_inference.py`](validate_inference.py) yet; the job that will run it is new in M3. Nothing here is released.

## What was checked

[`validate_inference.py`](validate_inference.py) calls the engine through its report (`statevidence.inference`), as a user would, on random CSV files, summary statistics and counts. It covers one mean, two independent means (Welch, from files and from summaries), paired means and one proportion (exact binomial test, score test and Wilson interval).

References, none of which shares code with the engine:

- Exact rational and 60-digit decimal arithmetic written in the script from the definitions: the mean, standard error and t statistic, Welch's statistic and degrees of freedom, the score statistic, the Wilson limits at the engine's critical value, and exact binomial p-values as integer sums.
- SciPy 1.17.0 (`ttest_1samp`, `ttest_ind` with `equal_var=False`, `ttest_ind_from_stats`, `binomtest`, the t and normal distributions) and Statsmodels 0.14.6 (`proportion_confint`, `proportions_ztest`).
- The 60-digit closed forms of [`validate_statistics.py`](validate_statistics.py) for normal tails and for t tails with even degrees of freedom. They decide when the engine and SciPy differ by more than 1e-9.

Tolerances (from the [verification strategy](../v0.3.0/verification-strategy.md)): 1e-12 relative against an exact or high-precision reference; 1e-9 relative against another implementation, or 1e-12 absolute below 1e-300.

## Acceptance criteria

1. The one-sample t interval and Welch's interval, with normal data and for Welch with equal and unequal variances, cover within 3 Monte Carlo standard errors of 0.95. This is the criterion of the [verification strategy](../v0.3.0/verification-strategy.md#tolerances) for simulated coverage, set in M0.
2. Each t interval and its test agree in every replicate, apart from p-values within 1e-9 of the level.
3. The exact binomial test never rejects a true null value more often than the significance level, computed exactly over every count, for every n, null value and alternative of the grid.

Criteria 2 and 3 were written in the script's docstring on 2026-12-16, before its first run, and were not changed.

**Correction of criterion 1.** For runs 1 and 2 the docstring set a looser coverage criterion than the strategy: 4 standard errors (0.0087) instead of 3 (0.0065), and 0.01 more for Welch's interval because it is an approximation. The difference was found while this record was written, by comparing it with the strategy. The script now applies the strategy's criterion. The coverages of runs 1 and 2 already met it: the largest distance from 0.95 was 0.0015. Run 3 applies it.

The coverage of the Wilson interval and the size of the score test are reported, not judged: both oscillate with n and p, and no criterion was set for them.

## Run 1: two failures, caused by the validator

The first full run (seed 20261216, 250 random cases per family, 10,000 replicates per simulation) compared 15,118 values and reported 2 failures. Its output is kept unchanged: [`m3-run-1-before-the-validator-fix.json`](inference-results/m3-run-1-before-the-validator-fix.json).

Both failures were Welch's degrees of freedom compared end to end with SciPy, in two cases where one group lies near 100,000 with a spread of about 0.001:

| Case | Engine | Exact fraction | SciPy | SciPy's difference from the exact value |
|---|---|---|---|---|
| 142, n = 4 and 5 | 5.884128721658163 | 5.884128721658163 | 5.884128736572251 | 2.5e-9 |
| 189, n = 4 and 5 | 6.607436140861109 | 6.607436140861109 | 6.6074361505134345 | 1.5e-9 |

The engine equals the exact value. SciPy computes the variances in floating point and loses digits on such data. The docstring, written before the run, already said that the exact reference decides such a disagreement. This one comparison did not apply that rule. It was corrected to do so: when SciPy differs by more than 1e-9 and the engine agrees with the exact value within 1e-12, the case is listed with SciPy's difference. The engine's own comparison with the exact degrees of freedom, at 1e-12, was unchanged and passed in both runs. No tolerance or criterion changed.

## Run 2: no failures

[`m3-run-2.json`](inference-results/m3-run-2.json), same seed and settings, 235.6 seconds on the development machine. [Run 3](#run-3-the-strategys-coverage-criterion) repeated it with the corrected criterion 1.

- **15,116 comparisons in 74 families, no failures.** 1,550 results reported and 1 not computable (a random sample without variation, refused with `no_variation`, as checked).
- **62 disagreements with SciPy, all decided by the exact reference.** In each one, the engine's statistic differs from the exact value by 0, and SciPy's differs by 1.0e-12 to 1.7e-7. All come from samples with a large mean and a small spread.
- **Largest differences that passed:** 7.5e-10 for Welch's degrees of freedom against SciPy, 2.8e-10 for a Welch p-value against SciPy, and at most 2.5e-13 for every proportion comparison.

| Simulation (10,000 replicates) | Coverage | Distance from 0.95 | Allowed in run 2 | Allowed by the strategy (run 3) | Interval and test disagree |
|---|---|---|---|---|---|
| One-sample t, n = 3 | 0.9486 | 0.0014 | 0.0087 | 0.0065 | 0 |
| One-sample t, n = 10 | 0.9498 | 0.0002 | 0.0087 | 0.0065 | 0 |
| One-sample t, n = 30 | 0.9512 | 0.0012 | 0.0087 | 0.0065 | 0 |
| Welch, n = 5 and 15, sd = 1 and 3 | 0.9494 | 0.0006 | 0.0187 | 0.0065 | 0 |
| Welch, n = 10 and 10, sd = 1 and 1 | 0.9485 | 0.0015 | 0.0187 | 0.0065 | 0 |
| Welch, n = 30 and 8, sd = 1 and 4 | 0.9510 | 0.0010 | 0.0187 | 0.0065 | 0 |

**Coverage (criterion 1) and agreement of interval and test (criterion 2): met** under both the run 2 and the strategy's limits.

**Exact test size (criterion 3): met.** Over n = 10, 25, 60 and 150, null values 0.05, 0.2, 0.5 and 0.73, and the three alternatives (48 cells), the largest size is 0.04677 and the smallest 0. The test is conservative, often well below 5%.

**Score test size, reported only.** In the 21 cells where its condition of 10 expected successes and failures holds, the size ranges from 0.031 to 0.065. It exceeds 0.05 in 7 cells, the largest being n = 60, null value 0.73, `less` (0.0647). The score test is an approximation and can reject a true null value somewhat more often than the stated level. This is a [residual risk](../v0.3.0/risk-register.md), stated in the method notes, not a failed criterion. After the M3 push approval the size was computed over every count for 20 to 1,000 trials and every null value the test allows: the [score-test record](m3-score-test-size.md) gives the cause, the largest values (7.8% at a nominal 5%) and the safeguards (D-129).

**Wilson 95% coverage, reported only.** Averaged over p from 0.01 to 0.99, coverage is 0.955 at n = 10, 0.952 at n = 30, 0.949 at n = 100 and 0.950 at n = 400. The lowest is 0.904, at n = 10 and p = 0.01.

## Run 3: the strategy's coverage criterion

[`m3-run-3.json`](inference-results/m3-run-3.json), the same seed and settings with criterion 1 corrected, 251.2 seconds while other checks ran on the machine. It gave the same results as run 2 except for the allowed distance, now 0.0065, and the time: the same 15,116 comparisons with no failures, the same 62 disagreements with SciPy decided by the exact reference, and the same coverages and sizes. All three criteria are met.

## Other evidence

- **Property tests** ([`tests/test_inference_properties.py`](../../tests/test_inference_properties.py), seeded): shift and unit invariance of the t methods, one-sided p-values that add up to 1, intervals that hold the estimate and agree with their test, narrower intervals at larger levels, the Welch swap, symmetries of the exact test and the Wilson interval, order invariance of the analyses, Bonferroni, and paired results equal to the one-sample result of the differences.
- **Hand-picked faults** ([`check_test_strength.py`](check_test_strength.py)): 42 faults were added for M3. At first the tests noticed 34. Tests were added for the other 8: the score test's condition at 5 expected counts, the cap of 10,000 trials, a p-value below the smallest double read as no evidence, a mild outlier below 30 values, paired columns in different units, two interpretation texts, and an important decrease. All 8 are now noticed. Each new test was confirmed to fail with its fault. Branch coverage then showed seven checks that no test reached, among them the wait for a decision about the file; four tests were added and one extended to reach them, each seen failing when its check is removed, and the seven became faults too. So did the causal caution of paired means, which had no test, through a new assertion: 50 for M3, 191 in all. The full check on 2026-12-16, with openpyxl and `STATEVIDENCE_REQUIRE_EXCEL=1`, noticed 191 of 191, and again against the final tests after the mutation round of D-126.
- **Platforms** (added with the M3 push approval, D-131): CI runs this validation on Linux and Windows with Python 3.12 and 3.14. Each run also records every value the engine returned, about 66,000 calls and 1.26 million values on the development machine, and the job "Inference outputs compared across Linux, Windows and Python versions" compares the four records with [`engine_outputs.py`](engine_outputs.py). A status, reason or missing value that differs between platforms fails the job; numbers that differ are listed with their size. The results are recorded after the CI run.
- **Worked examples** in `references/methods_index.json`: the engine reproduces SciPy and Statsmodels within 1.4e-13 for six M3 examples (`test_methods_index.py`).

## What this does not show

- The checks cover the ranges the random cases and grids reach: 2 to 400 values per group and 1 to 600 trials in the random cases, up to 150 trials in the size grid and 400 in the coverage grid. Accuracy outside them is not claimed.
- The simulations use normal data. Coverage with skewed data or outliers is not measured; the engine asks the user to review flagged values instead.
- Agreement with SciPy and exact arithmetic shows that the numbers are computed as defined. It does not show that a method suits a user's question or that the user's data meet its assumptions.
- No person other than the developer has reviewed these methods. The [independent review package](independent-review-package.md) lists them for the human review required before any commercial release.
