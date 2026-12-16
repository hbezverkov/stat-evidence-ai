# Method notes (original implementation guidance)

## Campaign schema
Required CSV headers: `customer_id`, `channel`, `offer_type`, `campaign_month`, `days_since_last_purchase`, `purchase_amount`, `responded`. Exactly one row per customer is assumed. Outcome accepts yes/no (case-insensitive); blank is unknown; other tokens are invalid and are listed in `unrecognized_outcomes` (the 10 most common, shortened to 60 characters). Empty cells are missing, not zero. Duplicate, missing or ambiguous customer IDs block customer-level rates and the amounts summary (see Customer IDs). Days must be nonnegative integers. Amounts may have a currency symbol and thousands separators (see Amounts); negative amounts are flagged for business review, not assumed to be errors. Group labels are kept as supplied after trimming; harmonize inconsistent categories only with documented rules.

### Amounts
The engine never guesses how a file writes numbers. It reads each amount twice, once with a decimal point and once with a decimal comma:

| Cell | Decimal point | Decimal comma | Without a declared format |
|---|---|---|---|
| `1234.56`, `1,234.56`, `$60.50` | 1234.56, 1234.56, 60.5 | not possible | Read |
| `1234,56`, `1.234,56`, `€1.234,56` | not possible | 1234.56 | Read |
| `1234`, `1 234`, `1'234` | 1234 | 1234 | Read |
| `1.234` | 1.234 | 1234 | Ambiguous |
| `1,234` | 1234 | 1.234 | Ambiguous |

One ambiguous amount withholds the whole amounts summary, because that amount would be wrong by a factor of 1,000. How far the mean or median moves depends on the other amounts, so it must be calculated. The user settles it with `--number-format decimal_point` or `--number-format decimal_comma`; the report records the choice. An amount that does not fit the declared format withholds the summary too. If some amounts fit only a decimal point and others only a decimal comma, the summary waits until the user confirms `--number-format mixed`; a cell such as `1.234` stays ambiguous even then.

- Thousands separators: `,` or `.`, a space, a non-breaking space or an apostrophe, with one kind per amount and groups of three digits. `1,23,456` is not read.
- Negative amounts: `-60`, `−60`, `-$60`, `$-60`, `($60.00)`. A minus sign after the number, as in `60-`, is not read.
- Currency: one symbol before or after the number, from `$ € £ ¥ ₹ ₩ ₽ ₺ ₫ ₪ ₱ ฿ ₴ ₦`. The symbol is recorded and never used to guess the number format. Two different symbols in the column withhold the summary. `$` can stand for several currencies; the engine cannot tell. The mean and median are only meaningful if all amounts are in one currency. Letters, as in `60 USD`, are not read.
- Cells with digits that cannot be read withhold the summary, because each holds an amount. Leaving out `1,200` but keeping `20` would lower the mean.
- Cells without digits, such as `n/a` or `NaN`, are left out with a warning that gives their number.

`amount_parsing` accounts for every record: total = parsed + excluded, and excluded = missing + ambiguous + invalid. `effect_on_statistics` is `none` (nothing left out), `possible` (blank or non-numeric cells left out, so the mean and median describe only the others) or `withheld`. `only_readable_as` counts the amounts that fit one format only. It can help the user answer; it does not settle ambiguous amounts. Response rates do not depend on the amounts.

### Customer IDs
IDs are compared as text after removing surrounding spaces. They are never converted to numbers and never merged. The report separates:

- Missing IDs, identical copies, and copies that are identical only after removing surrounding spaces. All three block rates and the amounts summary.
- Ambiguous IDs, which would be equal without one or more of these differences: `letter_case` (`c1`, `C1`), `leading_zeros` (`001`, `1`), `decimal_zeros` (`1001`, `1001.0`) or `hidden_characters` (invisible characters, or different codes for the same character). They also block both.

`--distinct-ids letter_case,leading_zeros` records that the user confirmed such IDs as different customers. Differences that are not listed still block. If the IDs are the same customer, the user combines the rows in a copy of the file, because only the user knows which outcome and amount to keep. The report gives record numbers, not the IDs. Other differences, such as `A-1` and `A1`, spelling mistakes or letters from another alphabet, are not detected, so different IDs can still be the same customer.

### Outcomes
Codes that look like yes/no (`Y`, `N`, `T`, `F`, `true`, `false`, `1`, `0`, `1.0`, `0.0`, in any case) also block rates, because leaving them out would bias the result: with 10 `yes`, 90 `Y` and 100 `no`, the rate would read 9% instead of 50%. The user confirms their meaning with `--outcome-map CODE=MEANING,...`, where the meaning is yes, no or unknown. The map is recorded in the report. Blank outcomes cannot be mapped; they stay unknown. Other unrecognised values, such as `pending`, do not block rates.

Observed response rate = yes / (yes + no). If no known responses exist, the rate is undefined. The conservative bounds among all listed rows are yes / total and (yes + unknown + invalid) / total; these are missing-outcome sensitivity bounds, NOT confidence intervals. The amounts summary uses numeric, observed values only; it does not estimate revenue across all customers. The grouping tables reconcile all rows, including missing category labels.

`observed_rate_wilson_95` is the Wilson 95% interval for the observed rate, based on known outcomes only. It describes sampling uncertainty if the rows are a random sample from a larger group. It does not cover the bias that missing outcomes can cause; use the bounds for that. `small_group` marks groups with fewer than 30 known outcomes, where the interval can reach more than 17 points either way. The limit of 30 is a convention of this project, not a textbook rule. Each extra group compared adds another chance of a false positive, and the engine does not correct for that.

Column names, group labels and outcome values longer than 60 characters, or with line breaks, are shortened to one line and listed in `flagged_text` with their record number (the header is record 1). Such text can be an attempt to give instructions to an AI reader, but it can also be an ordinary long label. The check does not read other cells and does not recognise short instructions.

## Binary randomized experiment
Define A as control and B as treatment. Three figures describe the effect, and they are easy to mix up. For 10% against 39%:

| Figure | Field | Formula | Value |
|---|---|---|---|
| Difference in percentage points | `difference_percentage_points` | 100 (p_B - p_A) | +29 points |
| Relative change in percent | `relative_effect.change_percent` | 100 (p_B - p_A)/p_A | +290% |
| Ratio of the rates | `relative_effect.rate_ratio` | p_B/p_A | 3.9 times |

The ratio is always 1 more than the relative change as a fraction, so +290% means 3.9 times the original rate, not 2.9 times. `relative_lift` is that fraction (2.9) and is kept for earlier users of the report. If arm A has no successes, the last two figures are undefined; `relative_effect.undefined_reason` says so. With fewer than 10 successes in arm A, `relative_effect.caution` points out that the two figures are unstable. The limit of 10 is a convention of this project. No interval is calculated for the relative change or the ratio. The interval for the difference does not replace one.

The calculator also reports:

- A Wilson 95% interval for each arm. These are not an interval for the difference, and two overlapping arm intervals do not show that there is no difference.
- A Newcombe 95% interval for the difference, in percentage points. It combines the two Wilson intervals.
- One significance test, with the reason for choosing it. The choice depends on the sample sizes and the pooled counts, never on the p-values:

| Total units | Expected successes and failures in each arm | Test |
|---|---|---|
| 10,000 or fewer | Any | Fisher exact, two-sided |
| More than 10,000 | At least 10 | Pooled two-proportion z-test |
| More than 10,000 | Fewer than 10 | Fisher exact, two-sided |

Comparisons are limited to 100,000,000 units in total, the largest size checked against independent references; larger totals are refused. On the development computer the exact test took 0.01 s at 10,000 units with equal arms. Its slowest shape, a small arm with a similar number of successes overall, took 0.02 s at 1,000,000 units and 3 s at 100,000,000.

Expected counts use the pooled rate. The two-sided Fisher p-value sums the fixed-margin table probabilities no greater than that of the observed table. `fisher_two_sided_p` is null when the z-test was used.

Fisher's test is conservative. With 100 units per arm and a 5% level, its real false-positive rate is 2.1% at a 5% base rate, 3.3% at 20% and 4.0% at 50%. Its power to detect 20% against 30% is 31%, compared with 37% for the pooled z-test. These figures come from `docs/validation/validate_engine.py` in the project repository. A non-significant result is therefore not evidence of no effect; look at the interval.

The interval and the test are different methods and can disagree near the 5% level. For 21/100 against 34/100 the interval is +0.6 to +24.9 points while p = 0.057. The report then calls the evidence borderline.

The methods require independent units and a defensible sampling or randomization design. They do not adjust for repeated peeking, clustered assignments, or multiple comparisons. A p-value is not the probability that the null hypothesis is true. A small p-value does not establish useful business impact. Do not automatically declare a winner; consider costs, guardrails and prespecified criteria.

## Statistical inference
`python scripts/analyze.py infer` runs up to 20 analyses in one request, each given with `--analysis` as a JSON object. A file is needed only for an analysis of its columns, which takes the roles and reading options of `explore`.

| `method` | From a file | Without a file | Result |
|---|---|---|---|
| `one_mean` | `column`: a measurement | `summary`: `n`, `mean`, `standard_deviation` | One-sample t interval, and the t test if `null_value` is given |
| `two_means` | `column`, `group_column` (a category or outcome) and `groups`: two labels, the first minus the second | `summaries`: two, in that order | Welch's t interval and test for the difference |
| `paired_means` | `columns`: two measurements, the first minus the second within each record | `summary` of the differences | Paired t interval and test for the mean difference |
| `one_proportion` | – | `successes` and `trials` | Wilson interval, and the exact binomial test (`test`: `exact`, the default) or the score test (`score`) if `null_value` is given |

Every analysis also takes `null_value` (leave it out for an interval only), `alternative` (`two_sided`, the default, `greater` or `less`), `independence_confirmed`, `outliers_reviewed` and `smallest_important_difference`. The request takes `--significance-level` (0.001 to 0.5, 0.05 if left out) and `--adjustment bonferroni`. Each result has a `status`: `reported`; `decision_required`, when the user must confirm or decide something first; `withheld`, by the reporting mode; or `not_computable`, with a reason code such as `needs_two_values`, `no_variation`, `empty_group` or `too_many_trials_for_exact_test`.

How the numbers are computed:

- Means, variances, the squares of t and z, and Welch's degrees of freedom are exact fractions of the decimals as written, rounded once. Welch's degrees of freedom are the Welch–Satterthwaite value, not the smaller sample size minus 1.
- One-sided tests have one-sided intervals: `greater` gives a lower limit only, `less` an upper limit only. Interval and test use the same significance level, so they agree except within about 1e-9 of it.
- The exact binomial test adds exact integer probabilities. Two-sided, it adds every count no more likely than the one observed, the rule of the Fisher test of the A/B comparison. It is limited to 10,000 trials. The score test needs at least 10 expected successes and 10 expected failures under the null value; otherwise it is refused and the exact test is suggested.
- The significance level of the score test is nominal. Because the count is a whole number, and its distribution is skewed unless the null value is 0.5, the actual chance that the score test rejects a true null value oscillates around the level and can exceed it. Computed over every count, without simulation, for 20 to 1,000 trials and every null value the test allows, it reached 7.8% at a nominal 5% (two-sided, n = 21, null value 0.5) and 2.1% at a nominal 1% (one-sided). The excess shrinks as n p0 (1 - p0) grows: at a nominal 5%, at most 5.6% two-sided and 5.7% one-sided from 100 upward. The exact test never rejects a true null value more often than the level, which is why it is the default.
- A p-value below the smallest positive double (about 1e-308) is reported as unavailable with its reason, never as 0, and counts as below the level.
- The effect size is the estimate minus the null value, in the units of the data (a proportion for `one_proportion`), with its interval. No standardized effect size, such as Cohen's d, is calculated.

The engine withholds a result rather than guess:

- Independence is the user's to confirm for every method. Without `independence_confirmed`, the result waits as a decision.
- From a file, the mean is checked for approximate normality as IMS 19.2.2 describes it, made precise here: below 30 values, no value beyond the quartile fences at 1.5 interquartile ranges; from 30 values, none beyond the fences at 3. A flagged value is never removed: the result waits until the user has looked at it (`outliers_reviewed`). Summary statistics cannot be checked, so the condition is listed for the user to confirm.
- Two paired columns written in different units, percentages or currencies wait for a decision (`units_differ`).
- The practical reading needs the user's `smallest_important_difference`. Without it, whether the effect matters is left to the user. With it, the result is `important` when the whole interval lies at or beyond that difference, `negligible` when it lies within it, and otherwise `inconclusive`.

The interpretation never says that the null hypothesis is true, that a significant result is important, or that a difference between groups has a cause: only random assignment supports a causal reading. With several analyses in one request, `multiple_comparisons` counts them. Bonferroni, when the user chooses it, divides the significance level by the number of analyses, raises each interval's confidence level to match, and reports `adjusted_p_value` (the p-value times that number, at most 1). It is conservative, and it covers only the analyses of one request.

## Reporting modes
`explore` and `infer` take `--disclosure-mode`:

| Mode | What the report shows |
|---|---|
| `privacy_preserving` (the default) | No labels. Counts, summaries and results that describe fewer than the threshold of records (10, which can be raised, not lowered) are withheld, together with one more category or group so that the hidden one cannot be found by subtraction. The minimum, maximum, range and modes are withheld, and so is any percentile equal to the minimum or maximum |
| `standard_analytical` | No threshold. Labels only of the columns named with `--authorize-labels`. No record numbers of potential outliers |
| `detailed_local` | As standard, with the record numbers of potential outliers, and `local_only: true` |

Values of an identifier column are never shown in any mode. Every withheld item is listed in `disclosure.withheld` with its reason; withheld labels appear there as `labels` or `group_labels` with `label_not_authorized`. `disclosure.small_groups_shown` is true when the report shows a group, category, summary or result of fewer records than the threshold, which only `standard_analytical` and `detailed_local` do. The modes lower the risk of identifying someone; they do not make data anonymous. `disclosure.limitations` lists what they do not prevent, such as combining reports of the same data or a group in which every record has the same value.

## Methods not implemented
Regression, analysis of variance, nonparametric tests, standardized effect sizes such as Cohen's d, exact (Clopper–Pearson) intervals, and multiple-comparison methods other than Bonferroni, such as Holm or false discovery rate control, are not implemented. For them, check independence, distributions, confounders and measurement quality, and for predictive models distinguish holdout performance from training performance. See the sources for further study, and do not claim that this project has tested these methods.
