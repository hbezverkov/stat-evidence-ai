# Method notes (original implementation guidance)

## Campaign schema
Required CSV headers: `customer_id`, `channel`, `offer_type`, `campaign_month`, `days_since_last_purchase`, `purchase_amount`, `responded`. Exactly one row per customer is assumed. Outcome accepts yes/no (case-insensitive); blank is unknown; other tokens are invalid and are listed in `unrecognized_outcomes` (the 10 most common, shortened to 60 characters). Empty cells are missing, not zero. Duplicate or missing customer IDs block customer-level rates and the amounts summary. Days must be nonnegative integers; amounts must be finite numbers (negative amounts are flagged for business review, not assumed to be errors). Write amounts with a decimal point and without currency symbols or thousands separators, such as `1234.50`. The engine cannot recognise other number styles: it reads `1.234` as 1.234 without a warning, even if the file means 1,234. Ask the user when a file may use a decimal comma. Group labels are kept as supplied after trimming; harmonize inconsistent categories only with documented rules.

Codes that look like yes/no (`Y`, `N`, `T`, `F`, `true`, `false`, `1`, `0`, `1.0`, `0.0`, in any case) also block rates, because leaving them out would bias the result: with 10 `yes`, 90 `Y` and 100 `no`, the rate would read 9% instead of 50%. The user confirms their meaning with `--outcome-map CODE=MEANING,...`, where the meaning is yes, no or unknown. The map is recorded in the report. Blank outcomes cannot be mapped; they stay unknown. Other unrecognised values, such as `pending`, do not block rates.

Observed response rate = yes / (yes + no). If no known responses exist, the rate is undefined. The conservative bounds among all listed rows are yes / total and (yes + unknown + invalid) / total; these are missing-outcome sensitivity bounds, NOT confidence intervals. The amounts summary uses numeric, observed values only; it does not estimate revenue across all customers. The grouping tables reconcile all rows, including missing category labels.

`observed_rate_wilson_95` is the Wilson 95% interval for the observed rate, based on known outcomes only. It describes sampling uncertainty if the rows are a random sample from a larger group. It does not cover the bias that missing outcomes can cause; use the bounds for that. `small_group` marks groups with fewer than 30 known outcomes, where the interval can reach more than 17 points either way. The limit of 30 is a convention of this project, not a textbook rule. Each extra group compared adds another chance of a false positive, and the engine does not correct for that.

Column names, group labels and outcome values longer than 60 characters, or with line breaks, are shortened to one line and listed in `flagged_text` with their record number (the header is record 1). Such text can be an attempt to give instructions to an AI reader, but it can also be an ordinary long label. The check does not read other cells and does not recognise short instructions.

## Binary randomized experiment
Define A as control and B as treatment. Difference in rates = p_B - p_A; relative lift = (p_B - p_A)/p_A, undefined when p_A = 0. Report difference in percentage points (100 times the difference). The calculator reports:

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
