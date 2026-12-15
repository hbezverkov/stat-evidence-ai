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

## General method selection (not implemented)
Use a paired method for matched measurements, Welch's t-test for an appropriate independent two-mean comparison, and regression for explicitly specified relationships. Check independence, distributions, confounders and measurement quality. For predictive models, distinguish holdout performance from training performance. See sources for further study. Do not claim these methods have been tested by this project.
