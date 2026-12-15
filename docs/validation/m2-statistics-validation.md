# Validation record: descriptive statistics and distributions (v0.3.0 M2)

Run on 2026-12-15 on the branch `feature/v0.3.0-statistical-engine`, after the M1 baseline `aaafd48`, before the M2 commit. CI repeats the same checks on every push to the branch. This record covers the statistics added in M2: the numeric summary, percentiles, the categorical summary and five probability distributions. It is not a release record; nothing of v0.3.0 is released.

**What this record shows.** On the tested data and arguments, the engine agrees with references that share no code with it, within the tolerances set before M2 in the [verification strategy](../v0.3.0/verification-strategy.md). **What it does not show.** Accuracy outside the tested grid, the right choice of method for a question, or a correct interpretation of a result. Neither descriptive statistics nor distributions are tried by users yet.

## References

Every reference below is independent of the engine's code. The engine uses only the Python standard library; the references are written separately from the definitions, or come from another library or a published table.

| Reference | Used for | Where |
|---|---|---|
| NIST Statistical Reference Datasets, univariate | Certified mean and standard deviation of nine datasets, lower to higher difficulty | `tests/fixtures/nist_strd_univariate.json`; `tests/test_numeric_summary.py` |
| Exact rational arithmetic, written from the definitions of the NIST/SEMATECH e-Handbook | Every statistic of 400 random datasets; percentiles by both methods | `docs/validation/validate_statistics.py` |
| Closed forms in decimal arithmetic of 50 or more digits | Normal (series of DLMF 7.6.2), chi-square with even or one degree of freedom, t with even or one degree of freedom, F with 2 degrees of freedom on either side, binomial | `docs/validation/validate_statistics.py`; `tests/test_distributions.py` |
| SciPy 1.17.0 and NumPy 2.5.5 | The same statistics and distribution values over a wider grid | `docs/validation/validate_statistics.py`, in CI only |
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

In total, 47,303 comparisons in 52.2 seconds, with no failure. Environment: Python 3.14.11 on Windows 11 (10.0.26300), NumPy 2.5.5, SciPy 1.17.0.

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
python -m unittest discover -s tests -p "test_numeric_summary.py"
python -m unittest discover -s tests -p "test_distributions.py"
```

The first command prints a JSON report with every largest difference, every case decided by a third reference, and the environment; it exits with status 1 on any failure. The two test files need no package.
