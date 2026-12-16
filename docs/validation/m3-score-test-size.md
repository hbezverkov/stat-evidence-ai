# Type I error of the score test for one proportion (M3)

This record answers item 4 of the M3 push approval of 2026-12-16: the M3 validation reported that the score test rejects a true null value up to about 6.5% of the time at a nominal 5%. It is for the product owner and for the independent reviewer. The evidence is [`investigate_score_test_size.py`](investigate_score_test_size.py) and its output [`m3-score-test-size.json`](inference-results/m3-score-test-size.json), from one run on the development machine on 2026-12-16 (Windows, Python 3.14.11, NumPy 2.5.5, SciPy 1.17.0, Statsmodels 0.14.6; 87 seconds). The decision is D-129.

**Finding: the excess is the expected behaviour of an approximate test on a whole-number count, not a defect of the engine.** The engine's decisions match two independent references at every count checked. The 6.5% of the validation grid is not the largest value: over every case the engine allows from 20 to 1,000 trials, the actual level at a nominal 5% reaches 7.8%. The exact binomial test, the default, never exceeds the level. Both tests are kept; the score test's reports now say that its level is nominal.

## The method evaluated

- **Method:** `one_proportion` with `test: score` (`one_proportion_score_test`). The statistic is z = (k − n p0) / √(n p0 (1 − p0)), with the null proportion in the standard error (NIST/SEMATECH e-Handbook 7.2.4). The p-value is the standard normal's upper tail for `greater`, its lower tail for `less`, and twice the smaller tail for `two_sided`. The engine rejects when the p-value is below the significance level.
- **When it is allowed:** only with at least 10 expected successes and 10 expected failures under the null value (IMS 2e, 16.2.1); otherwise it is refused with `success_failure_condition_not_met` and the exact test is suggested. The exact binomial test is the default (D-119) and is computed up to 10,000 trials.
- **What "size" means here:** the probability that the test rejects the null value when the null value is true, summed over every count from 0 to n with its binomial probability. No simulation is involved: the sizes of the validation grid and the largest sizes below are exact fractions over the engine's own decisions.

## Where the 6.5% came from

The validation grid has n = 10, 25, 60 and 150 trials and null values 0.05, 0.2, 0.5 and 0.73. The score test is allowed in 21 of its cells (7 pairs of n and null value, 3 alternatives). Its size is above 5% in these 7:

| n | Null value | Alternative | Score test size | Score test rejects | Exact test size | Exact test rejects |
|---|---|---|---|---|---|---|
| 25 | 0.5 | `greater` | 0.0539 | k ≥ 17 | 0.0216 | k ≥ 18 |
| 25 | 0.5 | `less` | 0.0539 | k ≤ 8 | 0.0216 | k ≤ 7 |
| 60 | 0.5 | `two_sided` | 0.0519 | k ≤ 22 or k ≥ 38 | 0.0273 | k ≤ 21 or k ≥ 39 |
| 60 | 0.73 | `two_sided` | 0.0578 | k ≤ 37 or k ≥ 51 | 0.0407 | k ≤ 36 or k ≥ 51 |
| 60 | 0.73 | `less` | **0.0647** | k ≤ 38 | 0.0367 | k ≤ 37 |
| 150 | 0.2 | `two_sided` | 0.0517 | k ≤ 20 or k ≥ 40 | 0.0411 | k ≤ 20 or k ≥ 41 |
| 150 | 0.73 | `less` | 0.0511 | k ≤ 100 | 0.0351 | k ≤ 99 |

At n = 60 and null value 0.73, 43.8 successes are expected, with a standard deviation of √(60 × 0.73 × 0.27) = 3.44. The one-sided test rejects when z ≤ −1.645, which is k ≤ 38.1, so every count up to 38 is rejected, and P(K ≤ 38) = 0.0647. The exact test rejects only counts whose own probability P(K ≤ k) is below 0.05: P(K ≤ 38) is 0.0647, so it stops at 37, and P(K ≤ 37) = 0.0367.

Two things combine:

- **Discreteness.** The count is a whole number, so the rejection region can only grow one count at a time. Its probability jumps, and as n and the null value change, the size oscillates around the nominal level, above it in about half of the cases and below it in the other half.
- **Skewness.** Unless the null value is 0.5, the binomial distribution is skewed, and the normal curve places one tail wrongly. For 0.73 the lower tail is the longer one, so `less` rejects too often.

## Is the engine right?

The engine's decisions were compared with references that share no code with it, for every count of every grid cell where the score test is allowed: 1,986 counts.

| Check | Result |
|---|---|
| Statsmodels `proportions_ztest` with the null variance, decision at the 5% level | Identical at all 1,986 counts |
| The same, p-values | Largest relative difference 1.35e-13, within the tolerance of 1e-9 for another implementation |
| The null value lying outside the engine's own Wilson interval at the same level | Identical at all 1,986 counts, as the score test and the Wilson interval must be |
| p-values within 1e-9 of the level, which would need a closer look | None |
| The map's double-precision sizes (SciPy) against exact fractions over the engine's decisions, for the 45 largest | Equal to 6 decimals |

Because the decisions agree with the Wilson interval, the score test's size at a null value p0 is one minus the coverage of the Wilson interval at a true proportion p0. The same oscillation therefore appears in the Wilson coverage that the M3 validation reported (0.949 to 0.955 on average, as low as 0.904 at n = 10 and p = 0.01). The literature on intervals for a binomial proportion describes this oscillation, for example Brown, Cai and DasGupta (2001), *Statistical Science* 16(2), and Agresti and Coull (1998), *The American Statistician* 52(2). Neither paper was opened for this record. The conclusion rests on the computations above, and the independent review should confirm that the papers say this (item 18 of the [review package](independent-review-package.md)).

## Where the actual level is largest

The map covers every n from 20 to 1,000 and every null value from 0.01 to 0.99 in steps of 0.01 that the engine allows: 90,081 cells for each alternative and level. Around the 20 largest cells of each alternative and level, null values in steps of 0.0001 were also searched, since the map's step can miss a larger value.

| Nominal level | Alternative | Cells above the level | Cells above 1.2 × the level | Median size | Largest size found |
|---|---|---|---|---|---|
| 1% | two-sided | 47.5% | 2.0% | 0.0100 | 0.0149 (n = 250, null value 0.96) |
| 1% | one-sided | 48.1% | 12.6% | 0.0099 | 0.0211 (n = 526, null value 0.02 `greater`, or 0.98 `less`) |
| 5% | two-sided | 48.0% | 0.7% | 0.0499 | **0.0784** (n = 21, null value 0.4996; at 0.5 exactly, 0.0784) |
| 5% | one-sided | 49.0% | 3.0% | 0.0499 | 0.0762 (n = 22, null value 0.4615 `greater`, or 0.5385 `less`) |
| 10% | two-sided | 48.9% | 0.5% | 0.0999 | 0.1426 (n = 23, null value 0.5192) |
| 10% | one-sided | 49.7% | 1.1% | 0.0999 | 0.1416 (n = 23, null value 0.5631 `greater`, or 0.4369 `less`) |

**Conditions of the largest values.** The excess is largest where few counts carry the tail's probability, so that one count more or less in the rejection region moves the size a lot. That happens when the variance of the count under the null value, n p0 (1 − p0), is small: just above the allowance rule, with about 20 to 30 trials near a null value of 0.5, or with 10 to 20 expected successes or failures at a null value near 0 or 1. At a 1% level, one-sided tests in the direction of the longer tail exceed the level by the largest factor, about 2.1. The excess shrinks as n p0 (1 − p0) grows, but it does not vanish:

| n p0 (1 − p0) | Largest at 5%, two-sided | Largest at 5%, one-sided | Largest at 1%, one-sided |
|---|---|---|---|
| 5 to 10 | 0.0784 | 0.0748 | 0.0206 |
| 10 to 20 | 0.0674 | 0.0743 | 0.0211 |
| 20 to 50 | 0.0630 | 0.0676 | 0.0175 |
| 50 to 100 | 0.0584 | 0.0607 | 0.0145 |
| 100 or more | 0.0557 | 0.0573 | 0.0128 |

**Above 10,000 trials**, where the exact test is not computed and only the score test runs, the size depends on n p0 (1 − p0) rather than on n. With 20,000 trials and a null value of 0.00055 (variance 11), the one-sided size at 5% is 0.0559; with 1,000,000 trials and 0.0000102, 0.0560; with 1,000,000 trials and 0.5, 0.0500. These are a few cases, not a map.

## The exact test as the alternative

The exact binomial test rejected a true null value at most as often as the level in every cell: exactly, over the 48 cells of the validation grid, and in double precision over the 90,081 cells of the map for each alternative and level. It pays for this by being conservative. At n = 21 and a null value of 0.5, two-sided at 5%, it rejects with probability 0.0266 where the score test rejects with 0.0784. The exact test is therefore the right default where it can run, up to 10,000 trials, and the score test the method for larger counts, where its approximation is usually good but not guaranteed.

## Conclusion and safeguards (D-129)

- **No numerical defect was found.** The engine computes the score test as defined. Nothing in the method's computation is corrected.
- **Both methods are kept.** The exact test is the default and keeps the actual level at or below the nominal level. The score test is needed above 10,000 trials, agrees with the Wilson interval, and has a median size at the nominal level.
- **Method selection, unchanged:** the exact test unless the user chooses the score test or the exact test is refused above 10,000 trials; the score test only with at least 10 expected successes and failures. This rule limits the excess but does not prevent it: the largest values lie just above the rule.
- **Communication, added:** every score-test result now states in `limitations` that its significance level is nominal, that the actual chance of rejecting a true null value can be above it (up to 7.8% at a nominal 5% for 20 to 1,000 trials), and that the exact test never exceeds the level. The exact test's limitation states that it never rejects a true null value more often than the level. [`methods.md`](../../.claude/skills/statistical-evidence/references/methods.md#statistical-inference) gives the figures, and `SKILL.md` tells Claude to keep the exact test unless it is refused or the user asks for the score test, and to report the score test's level as nominal. Test: `test_inference.py: ReportingFields.test_the_score_test_says_that_its_significance_level_is_nominal`, seen failing before the text was added.
- **Not built, for the product owner to decide:** a stricter rule for the score test when the exact test can run, for example n p0 (1 − p0) of at least 100, where the largest size at 5% is 5.6% two-sided and 5.7% one-sided; or reporting the actual size of the score test for the user's n, null value and level, which can be computed exactly up to 10,000 trials.
- **No claim of exact control:** the engine and its documents do not claim that the score test, or any approximate test, keeps its actual Type I error at or below its nominal level.
