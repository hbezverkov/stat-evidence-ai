# Validation record: descriptive statistics and distributions (v0.3.0 M2)

Run on 2026-12-15 on the branch `feature/v0.3.0-statistical-engine`, after the M1 baseline `aaafd48`, before the M2 commit. CI repeats the same checks on every push to the branch. Updated at the M2 closure for the correction of D-96, which [follows](#far-below-the-centre-of-the-gamma-function-d-96). This record covers the statistics added in M2: the numeric summary, percentiles, the categorical summary and five probability distributions. It is not a release record; nothing of v0.3.0 is released.

**What this record shows.** On the tested data and arguments, the engine agrees with references that share no code with it, within the tolerances set before M2 in the [verification strategy](../v0.3.0/verification-strategy.md). **What it does not show.** Accuracy outside the tested grid, the right choice of method for a question, or a correct interpretation of a result. Neither descriptive statistics nor distributions are tried by users yet.

## References

Every reference below is independent of the engine's code. The engine uses only the Python standard library; the references are written separately from the definitions, or come from another library or a published table.

| Reference | Used for | Where |
|---|---|---|
| NIST Statistical Reference Datasets, univariate | Certified mean and standard deviation of nine datasets, lower to higher difficulty | `tests/fixtures/nist_strd_univariate.json`; `tests/test_numeric_summary.py` |
| Exact rational arithmetic, written from the definitions of the NIST/SEMATECH e-Handbook | Every statistic of 400 random datasets; percentiles by both methods | `docs/validation/validate_statistics.py` |
| Closed forms in decimal arithmetic of 50 or more digits | Normal (series of DLMF 7.6.2), chi-square with even or one degree of freedom, t with even or one degree of freedom, F with 2 degrees of freedom on either side, binomial | `docs/validation/validate_statistics.py`; `tests/test_distributions.py` |
| SciPy 1.17.0 and NumPy 2.5.5 | The same statistics and distribution values over a wider grid | `docs/validation/validate_statistics.py`, in CI only |
| The incomplete gamma function as a series in 70-digit decimal arithmetic (DLMF 8.7.1, with ln Γ from DLMF 5.11.1), and the incomplete beta function for whole parameters as an exact binomial sum in fractions (DLMF 8.17.5) | 252 gamma and 891 beta points on both sides of the switches between methods, and 51 gamma points far below the centre, outside the grid (D-96) | `docs/validation/check_special_functions.py`, in CI; `assess_gamma_defect.py` measures the range of the defect on any engine |
| Tables of the NIST e-Handbook, sections 1.3.6.7.1 to 1.3.6.7.4 | Standard normal, t, F and chi-square critical values, to the digits printed | `tests/test_distributions.py` |
| Analytical results | Two-point distributions, whole numbers 1 to n, constant values, symmetric distributions | `tests/test_numeric_summary.py`, `tests/test_distributions.py` |

The NIST values in the fixture are checked against the published files: a test rebuilds the data section of each file from the fixture and compares its SHA-256 with the hash recorded when the files were read on 2026-12-15. The PiDigits file has 3 where the decimal expansion of pi has 8 (digit 957); the certified values apply to the file as published, and so does the fixture.

## Results

### NIST certified values

The log relative error (LRE) is the number of correct significant digits, −log10 of the relative error. NIST prints the certified values to 15 significant digits; the test requires all 15. "Exact" means that the engine's result is the certified value exactly.

| Dataset | Difficulty | n | Mean: LRE | Standard deviation: LRE |
|---|---|---|---|---|
| PiDigits | Lower | 5000 | exact | 15.2 |
| Lottery | Lower | 218 | 15.2 | 15.5 |
| Lew | Lower | 200 | exact | 15.4 |
| Mavro | Lower | 50 | exact | 15.3 |
| Michelso | Lower | 100 | exact | 15.4 |
| NumAcc1 | Lower | 3 | exact | exact |
| NumAcc2 | Average | 1001 | exact | exact |
| NumAcc3 | Average | 1001 | exact | exact |
| NumAcc4 | Higher | 1001 | exact | exact |

NumAcc4 is the hardest dataset: values near 10,000,000.2 that differ only in the ninth significant digit. A one-pass sum of squares in floating point loses most digits there; the engine reads each value as the decimal it shows and computes exactly, so it returns the certified 0.1.

### Descriptive statistics against exact arithmetic

400 random datasets, seed 20261215, of seven kinds (normal, lognormal, small whole numbers, two decimals, values near 1,000,000, values near 1e-6, negative) and 1 to 400 values each. Every statistic the engine reports, 19,946 values in all, is identical to the reference rounded to the nearest double. The reference is exact rational arithmetic, or 60-digit decimal arithmetic for skewness and square roots. Percentiles by both methods (Hyndman and Fan R6 and R7) are identical too.

Against NumPy and SciPy the largest relative difference is 2.50e-11 (adjusted skewness of a normal sample, n = 400) and 3.98e-14 for percentiles. These are the libraries' own rounding errors, since the engine matches the exact value. NumPy and SciPy are not compared on the values near 1,000,000, where their moments lose digits; those datasets are checked against the exact reference only.

### Distributions against high-precision references

Largest relative difference from the 50-digit references, over all tested arguments where a closed form exists. The tolerance is 1e-12.

| Distribution and function | Largest relative difference | Case |
|---|---|---|
| Binomial, cumulative | 5.02e-13 | n = 1,000,000, p = 0.3, k = 296,333 |
| Binomial, probability of k | 3.01e-13 | n = 1,000,000, p = 0.3, k = 303,666 |
| Binomial, upper tail | 2.78e-13 | n = 1,000,000, p = 0.05, k = 51,743 |
| Chi-square, cumulative | 6.80e-14 | 100 degrees of freedom, at 1 |
| Chi-square, upper tail | 2.19e-13 | 10,000 degrees of freedom, at 14,242.6 |
| F, cumulative | 2.41e-14 | F(1, 2) at 1e-299 |
| F, upper tail | 2.41e-14 | F(2, 1) at 1e299 |
| Normal, both tails | 1.17e-13 | at ±30 |
| t, both tails | 5.25e-14 | 30 degrees of freedom, at ±100,000 |

**Far in the tails (D-89).** Since M2, the engine computes a tail as the first term of its series where the usual formula would leave the range of the doubles: t beyond |t| = 1e150, chi-square below 1e-300, and F where d1 F / d2 is above 1e300 or below 1e-300. The grid has 29 points on both sides of these switches, wherever a closed form exists: t with 1 degree of freedom from 1e10 to 1e299 in both tails, t with 2 degrees of freedom up to 1e149, chi-square with 1 degree of freedom from 1e-100 to 5e-324, F(2, 0.5) and F(2, 1) from 1e299 to 1e308, and F(0.5, 2) and F(1, 2) from 1e-299 to the smallest doubles. Their 58 values agree with the 50-digit references to within 2.97e-14 (chi-square with 1 degree of freedom, at 1e-299). Before the change, t² overflowed beyond 1.34e154 and P(T > 1e200) with 1 degree of freedom came out as 0 instead of 3.18e-201. Points closer to the largest or the smallest double than these, and other degrees of freedom far in the tails, are tested in `tests/test_distributions.py` against the first term of the series and are not part of the validated grid.

### Far below the centre of the gamma function (D-96)

Found at the M2 closure while measuring the surviving mutants of the switch to Stirling's series ([mutation records](mutation-records.md#what-was-found)), outside the grid validated until then. For a shape parameter a of 10 or more, the engine formed the factor x^a e^-x / Γ(a) from 1 + (x − a) / a, which loses digits when x is far below a. The engine now uses x / a itself in that range (`log_gamma_factor`). Only the chi-square distribution uses the incomplete gamma function, with a = ν / 2 and x / a = χ² / ν; the t, F and binomial distributions use the beta function, whose factor already used the ratio itself.

**Size of the defect.** This record first said that the lower tail was wrong by up to 2e-9 where it is below about 1e-30. That was the largest difference on the points measured then. A mutant that survived the full run at the closure ([mutation records](mutation-records.md#a-survivor-new-at-the-closure)) showed that the defect was larger. `assess_gamma_defect.py` measured it on the engine of `207c4c1`, for a from 10 to 500 and x / a = 1e-1, 1e-2, ... wherever the lower tail is a normal double:

- The relative difference of the lower tail exceeds 1e-12 from x / a = 1e-4 (a = 10 to 30) or 1e-3 (a = 50 and 100). Its largest value, at the smallest x / a measured with each a, is 1.4e-9 with a = 50, 2.5e-6 with a = 30 and 2.9e3 with a = 10. With 20 degrees of freedom, x / a = 1e-4 is χ² = 0.002, where the lower tail is 2.8e-37; at x / a = 1e-3, where the difference was still within 1e-12, it is 2.7e-27.
- From x / a = 1e-17, with a from 10 to 15, 1 + (x − a) / a is −1 and the engine raised `ValueError` for both tails. The interface returns that as an `invalid_option` refusal with the meaningless message "expected argument value > -1". With a of 20 or more the tail leaves the doubles before that point.
- The search for a quantile evaluates the tails at its arguments, and it passes far below the centre whenever the quantile is below about 1.5. Every chi-square quantile of a probability of 1e-9 or less (of the probabilities 1e-1 to 1e-300) was refused that way with 20 and 21 degrees of freedom; of 1e-12 or less with 25; 1e-15 with 30; 1e-22 with 40; and 1e-72 with 100. None was refused with 19 or 1,000.

No affected value reaches the levels of a test decision: the affected lower tails are below about 1e-26, and the affected quantiles are those of probabilities of 1e-9 or less. No distribution is in any release. They are still what the engine returns, so the range is now checked.

**Checks of the corrected engine:**

- `assess_gamma_defect.py`: over the same range, the largest relative difference is 1.77e-13 and no quantile is refused. On the engine of `207c4c1` it exits with status 1.
- `validate_statistics.py` has 48 more points: chi-square with 19, 20, 21, 28, 30, 31, 40 and 100 degrees of freedom at 1e-20, 1e-12, 2e-5, 2e-3, 0.2 and ν / 1000, against the 50-digit reference where the degrees of freedom are even and against SciPy elsewhere. The first 32 were added with the correction, the 16 at 1e-20 and 1e-12 when its size was measured. On the old code the 32 fail 12 comparisons, by up to 2.3e-9, and the 16 stop the validation with `ValueError`; on the corrected code none fails.
- `check_special_functions.py` compares 252 points of the incomplete gamma function, with a from 5 to 15 and x from 1e-5 to 5a, with a 70-digit series. It also compares 51 points far below the centre, with a from 10 to 100 and x / a from 1e-4 to 1e-22, wherever the lower tail is above 1e-300. It compares 891 points of the incomplete beta function with exact fractions. On the corrected code the largest relative differences are 2.95e-14, 1.77e-13 and 1.92e-13. On the old code 9 of the 252 gamma points exceed 1e-12, the worst by 8.41e-10 (a = 14, x = 1e-5), and all 51 points far below the centre fail, many with `ValueError`.
- `tests/test_distributions.py: ClosedForms.test_chi_square_far_below_its_centre` checks 36 points, with x down to 1e-20, against a 60-digit sum; on the old code 18 fail and 6 raise `ValueError`. `ClosedForms.test_chi_square_quantiles_far_below_its_centre` checks 12 quantiles of probabilities from 1e-9 to 1e-250: the reference tail at each quantile reaches p, and at the double before it does not. On the old code 8 of them are refused.

Inside the previously validated grid, no result changed by more than its tolerance and no table above changed. The largest difference of the chi-square lower tail from the 50-digit reference, with the added points, is 8.29e-14, at 28 degrees of freedom and 1e-20.

### Distributions against SciPy

The grid: degrees of freedom 0.5, 1, 1.5, 2, 3, 5, 10, 30, 100, 1,000, 10,000, 100,000 and 1,000,000 for t and chi-square, and every pair of them for F. Arguments from far in the lower tail to far in the upper tail. Binomial with n from 1 to 1,000,000 and p from 1e-6 to 0.999. Quantiles at 15 probabilities from 1e-10 to 0.999, in both tails. The tolerance is 1e-9 relative, or 1e-12 absolute near zero; probabilities are compared relatively down to 1e-300.

| Comparison | Largest relative difference |
|---|---|
| Binomial: cumulative, probability, upper tail | 8.05e-13, 9.69e-13, 8.87e-13 |
| Binomial quantiles | 0 (all identical) |
| Chi-square: cumulative, upper tail | 1.74e-12, 4.77e-12 |
| Chi-square quantiles: lower, upper | 4.78e-12, 4.22e-15 |
| F: probabilities | 1.80e-11 |
| F quantiles: lower, upper | 2.81e-12, 8.12e-10 |
| Normal: probabilities, quantiles | 2.12e-13, 3.47e-16 |
| t: probabilities, quantiles | 7.41e-14, 2.97e-15 |

The largest difference that passed, 8.12e-10, is the upper critical value of F(1,000, 1,000) at p = 1e-10. No high-precision reference exists for that case, so it is not decided which of the two is closer.

In total, 47,303 comparisons in 52.2 seconds, with no failure. Environment: Python 3.14.11 on Windows 11 (10.0.26300), NumPy 2.5.5, SciPy 1.17.0. With the 48 points of D-96, 47,454 comparisons in 51.7 seconds at the M2 closure, with no failure. Every row above has the same largest difference, except the chi-square lower tail against the 50-digit references: 8.29e-14 at one of the added points, against 6.80e-14.

### Cases decided by a third reference

When the engine and SciPy differ by more than 1e-9, a third reference decides. There are 32 such cases, all upper critical values of F at p = 1e-10.

- **11 cases with 2 degrees of freedom on one side**: the closed form, in 60-digit arithmetic, gives back p to within 4.04e-15 relative at the engine's critical value and to within 8.27e-8 at SciPy's.
- **The other 21**: SciPy's own upper-tail function gives back p to within 1e-9 at the engine's critical value and not at SciPy's. In the case of F(1, 1), it gives 1.0000000000000003e-10 at the engine's value and 1.000000082740371e-10 at SciPy's. These 21 rest on SciPy's tail function, which this validation checks separately against the 50-digit references only where a closed form exists.

The script lists every such case with both values. A disagreement where neither the closed form nor SciPy's tail function supports the engine is a failure.

## Tolerance analysis

The tolerances were set in M1 and are not widened. The table compares each one with the largest difference observed.

| Comparison | Tolerance | Largest observed | Headroom |
|---|---|---|---|
| Descriptive statistics against exact arithmetic | 1e-12 relative | 0 | Not used |
| NIST certified values | 15 significant digits | LRE 15.2 or exact | Not used |
| Distributions against 50-digit references | 1e-12 relative | 5.02e-13 (binomial, n = 1,000,000) | About 2 times |
| Descriptive statistics against NumPy and SciPy | 1e-9 relative | 2.50e-11 | About 40 times |
| Distribution probabilities against SciPy | 1e-9 relative | 1.80e-11 | About 55 times |
| Quantiles against SciPy | 1e-9 relative | 8.12e-10 (F at p = 1e-10) | About 1.2 times |

**Where the headroom is small.**

- **Binomial with large n.** The engine computes the tail of a binomial distribution as an incomplete beta function (DLMF 8.17.5). Its error grows with n, and 5.02e-13 at n = 1,000,000 is the largest of the grid. The engine refuses more than 1,000,000 trials.
- **Quantiles in the far tail.** A quantile is found where the tail probability crosses p, so a relative error ε in the tail becomes ε · p / (x f(x)) in the quantile x, with f the density. Far in the tail of F with many degrees of freedom on both sides, that factor is large, and both the engine and SciPy show the largest differences there.

**What an absolute tolerance hides.** Near zero the comparison is absolute, at 1e-12. Before the fix in M2, the median (p = 0.5) of the normal and t distributions came out as ±6.96e-17 instead of 0, and as 1.03e-16 for t with 0.5 degrees of freedom. The absolute tolerance passed it. The cause: both computed tails are flat at one half near the centre, so the bisection could stop at either side of zero. The engine now returns the centre exactly at p = 0.5, and a test requires 0 exactly (D-79). Where an exact answer is known, the tests compare exactly and do not rely on a tolerance.

**Inputs that are doubles.** A probability given to the engine is a double. The double nearest to 0.975 is slightly below 39/40, so the engine returns 1.9599639845400538 for it, not 1.959963984540054, the double nearest to the quantile of 39/40. An 80-digit calculation of erf places the exact quantile of that double 0.13 units in the last place above 1.9599639845400538, so the engine's value is the nearest double. The engine's convention states that p is taken as the double given and how the tails are matched; the error of a quantile can be the error of the probability divided by the density.

## Robustness cases

These cases are tested in `tests/test_numeric_summary.py`, `tests/test_categorical_summary.py`, `tests/test_exploration.py` and `tests/test_distributions.py`:

- **Small and degenerate samples**: no values, one value, two values, constant values.
- **Nearly identical values** that cancel in floating point, such as 123456789012.345679 to 123456789012.345683, whose sample variance is exactly 2.5e-12.
- **The edges of floating point**: values near 1e308, whose sum cannot be represented; values near 1e-320, whose variance cannot be represented; values beyond 1e308, which are reported and not rounded.
- **Negative, skewed and lognormal values.**
- **Labels that look like numbers**, such as `01` and `1`, which stay distinct labels.
- **Text that might be a missing-value code**: statistics are withheld until the user declares it. Codes the user declares but that do not occur in the data are reported.
- **Ambiguous number formats, percentages and currencies**, which are never mixed.
- **Identifiers that contain numbers**, which are never summarised as measurements.
- **Distributions far in the tails**, where t² would overflow or x / 2 would lose its digits: the first term of the series takes over, and a test checks that the tail is continuous across each switch to within 2e-13 (D-89). A quantile at or beyond the largest double is refused as not computable; one within the last step of the doubles is returned.
- **Distributions** with extreme parameters at their limits, infinite or non-finite values (refused), continued fractions that do not converge (refused as not computable) and exact ties beyond the exact limit (refused).

## Undefined is not zero

Every statistic is either a number or absent with a reason; a reason is never shown as 0. Zero is a result: constant values have a standard deviation of 0. Their skewness, however, is not available, with the reason `no_variation`. The reasons are:

| Reason | Meaning |
|---|---|
| `no_values` | No values to summarise |
| `needs_two_values`, `needs_three_values` | Too few values for the statistic |
| `no_repeated_value` | No mode: no value occurs more than once |
| `no_variation` | All values are equal, so shape statistics are undefined |
| `negative_values`, `mean_is_zero` | The coefficient of variation needs positive values on a scale with a true zero |
| `median_absolute_deviation_is_zero` | Modified z-scores are undefined |
| `too_large_to_represent`, `too_small_to_represent` | The exact result is beyond the range of a double; it is reported, not rounded to infinity or zero |

A distribution value that the engine cannot give reliably is refused with the error `not_computable`, never returned approximately.

## Sources checked

Each source that the code or a test cites was opened on 2026-12-15 and checked to state what the code uses it for. No textbook content is reproduced.

| Source | What was checked |
|---|---|
| [DLMF 7.2.2](https://dlmf.nist.gov/7.2), [7.6.2](https://dlmf.nist.gov/7.6) | erfc as the integral from z to infinity; the series of erf with positive terms |
| [DLMF 8.2.4](https://dlmf.nist.gov/8.2), [8.4.10](https://dlmf.nist.gov/8.4), [8.7.1](https://dlmf.nist.gov/8.7), [8.9.2](https://dlmf.nist.gov/8.9) | The normalised functions P and Q; Q(n + 1, z) as a Poisson sum; the series of the scaled lower function; the continued fraction of the upper function |
| [DLMF 8.17.2, 8.17.5, 8.17.7, 8.17.22 and 8.17.23](https://dlmf.nist.gov/8.17) | The regularised incomplete beta function; its relation to the binomial tail; its hypergeometric series, whose first term gives the far tails; its continued fraction and coefficients |
| [DLMF 5.11.1](https://dlmf.nist.gov/5.11) | Stirling's series for log Gamma with Bernoulli numbers |
| NIST/SEMATECH e-Handbook [1.3.5.1](https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm), [1.3.5.6](https://www.itl.nist.gov/div898/handbook/eda/section3/eda356.htm), [1.3.5.11](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35b.htm), [1.3.5.17](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h.htm) | Location; scale; g1, the adjusted G1 and kurtosis with moments divided by N; the modified z-score with 0.6745 and the threshold 3.5 |
| e-Handbook [7.1.6](https://www.itl.nist.gov/div898/handbook/prc/section1/prc16.htm), [7.2.6.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc262.htm) | Inner and outer fences; the default percentile p(N + 1) and the alternative 1 + p(N − 1) |
| e-Handbook [1.3.6.7.1](https://www.itl.nist.gov/div898/handbook/eda/section3/eda3671.htm) to [1.3.6.7.4](https://www.itl.nist.gov/div898/handbook/eda/section3/eda3674.htm) | The tables of the normal, t, F and chi-square distributions |
| [NIST StRD, univariate](https://www.itl.nist.gov/div898/strd/) | The nine data files and their certified values |

Two works are cited through the e-Handbook and were not opened: Hyndman, R.J. and Fan, Y. (1996), "Sample Quantiles in Statistical Packages", *The American Statistician* 50 (4), 361–365; and Iglewicz, B. and Hoaglin, D. (1993), *How to Detect and Handle Outliers*, ASQC Basic References in Quality Control, volume 16. The bibliographic details are those the e-Handbook gives in its reference lists ([7.5](https://www.itl.nist.gov/div898/handbook/prc/section5/prc5.htm), [1.4.3](https://www.itl.nist.gov/div898/handbook/eda/section4/eda43.htm)).

## Reproduce

From the repository root, with the locked validation tools installed (`python -m pip install --require-hashes -r requirements/validation.txt`), run:

```
python docs/validation/validate_statistics.py
python docs/validation/check_special_functions.py
python docs/validation/assess_gamma_defect.py
python -m unittest discover -s tests -p "test_numeric_summary.py"
python -m unittest discover -s tests -p "test_distributions.py"
```

The first command prints a JSON report with every largest difference, every case decided by a third reference, and the environment; it exits with status 1 on any failure. `assess_gamma_defect.py` takes the folder of another engine as its argument, such as that of commit `207c4c1` extracted with `git archive`, to measure the defect there. The two test files need no package.
