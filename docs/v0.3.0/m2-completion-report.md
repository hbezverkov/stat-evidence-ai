# Completion report: milestone M2 of v0.3.0

This report is for the product owner. It answers the 23 points that the M2 approval of 2026-12-15 asked for, in the same order. Each point gives the result and links to the record that holds the evidence. Status words are those of the [overview](README.md#status-words). **M2 is implemented and tested on the branch and stops at the M2 approval gate. Nothing of v0.3.0 is merged, tagged or released, and M3 is not started.**

**Closure note.** This report is kept as it was written, except for the CI result of point 11. The M2 closure, authorized on 2026-12-15, changed four of its results: the test counts of point 9, the mutation results of point 10, the performance finding of point 12 and the K-40 status of point 14. The [M2 closure report](m2-closure-report.md#3-completion-report-status) says what changed and why.

## 1. M1 baseline confirmation

| Condition | Evidence on 2026-12-15 |
|---|---|
| CI passes on `aaafd48` | Run 26 of "Python tests" ([49563865343](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49563865343)), 14:31 to 15:09 UTC: success |
| M1 evidence preserved | [M1 completion report](m1-completion-report.md), its mutation records and the M1 rows of the decision log are unchanged in M2 |
| Exact M1 baseline commit | [`aaafd48`](https://github.com/hbezverkov/stat-evidence-ai/commit/aaafd489b6c16f4fc9f55fed0a64cb722c595cbd), recorded in D-68 without a tag |
| v0.2.0, its tag and `main` unchanged | On GitHub: tag `v0.2.0` is still the annotated object `00ac97a` on commit `a66fd90`; `main` is still `7fdebb3`, the commit the branch started from (D-43) |
| Draft pull request | [Pull request 5](https://github.com/hbezverkov/stat-evidence-ai/pull/5): open, draft, not merged |

## 2. Capabilities

| Capability | Status | Where |
|---|---|---|
| Numeric descriptive statistics (C-07) | Implemented and tested | `descriptive.py`, `exact_numbers.py` |
| Categorical statistics (C-07) | Implemented and tested | `categorical.py` |
| Exploratory analysis (C-06): every column by its declared role, missing values by kind, duplicates, constant columns, potential outliers flagged and never removed | Implemented and tested | `exploration.py`; command `explore` |
| Missing-value governance (SE-43): codes declared by the user, per column or for all, reported when they match nothing; possible codes withhold the statistics until declared | Implemented and tested | `exploration.py` |
| Grouped statistics (point E): summaries within the groups of a declared category, outcome or identifier column, up to 50 groups; small groups marked | Implemented and tested | `exploration.py` |
| Probability distributions (C-08): normal, t, chi-square, F and binomial; cumulative and upper tail probabilities, quantiles, upper quantiles (critical values), binomial probabilities | Implemented and tested. Poisson is planned (D-83) | `distributions.py`; command `distribution` |
| Interface 1.1.0 with the operations `exploratory_analysis` and `probability_distribution` | Implemented and tested; 1.0.0 still accepted | `interface.py` |
| K-40: data connections and embedded objects found by their declarations | Implemented and tested | `workbook_archive.py` |

None of these is evaluated with users or released. The skill text in `SKILL.md` describes the two new commands; it is not evaluated either.

## 3. Method definitions and conventions

Every report states its conventions, and the engine never substitutes one for another. When a definition must be chosen, the user chooses it and the report records it (D-73).

| Quantity | Definition |
|---|---|
| Arithmetic | Each number is read as the decimal it shows. Sums, moments and percentiles are exact; each result is rounded once to the nearest double |
| Variance | Sample: sum of squared deviations / (n − 1); population: the same sum / n. Both are reported, with their names |
| Percentiles and quartiles | Hyndman and Fan definition 6, the NIST default, unless the user asks for definition 7 (Excel `PERCENTILE.INC`, the R default). The definition is in every result |
| Median absolute deviation | Median of the absolute deviations from the median, not scaled |
| Skewness and kurtosis | g1 = m3 / m2^(3/2) and m4 / m2², moments divided by n; adjusted skewness G1 for n ≥ 3; excess kurtosis = kurtosis − 3 (NIST 1.3.5.11) |
| Coefficient of variation | Only for values that are not negative with a positive mean |
| Potential outliers | Tukey fences at 1.5 and 3 interquartile ranges (NIST 7.1.6), and the modified z-score above 3.5 (NIST 1.3.5.17). Flagged by record, never removed; every statistic includes them |
| Categories | Labels counted exactly as written, never converted to numbers, trimmed or merged. Shares exclude missing values. "Rare" (fewer than 5 records by default) and "small group" (fewer than 30 values) are conventions of this project, not statistical rules, and say so |
| Distributions | Parameters checked; degrees of freedom from 0.5 to 1,000,000 and binomial trials up to 1,000,000, larger values refused rather than approximated. Upper quantiles take the upper tail probability directly. At p = 0.5 the normal and t quantiles are the centre exactly |
| Not computable | A value that cannot be computed carries a reason (ten reasons, listed in the [validation record](../validation/m2-statistics-validation.md#undefined-is-not-zero)); it is never reported as 0 |

The full texts are in the `conventions` field of each report and in `descriptive.CONVENTIONS`, `categorical.CONVENTIONS` and `distributions.CONVENTIONS`.

## 4. Verified academic reference inventory

"Checked" means that the page was opened on 2026-12-15 and contains the section number, the title and the terms cited. No section was read in full by a person, which V3-R-20 still requires.

| Source | Sections | Used for | Check |
|---|---|---|---|
| NIST/SEMATECH e-Handbook of Statistical Methods | 1.3.5.1, 1.3.5.6, 1.3.5.11, 1.3.5.17, 7.1.6, 7.2.6.2 | Definitions of the summaries, percentiles and outlier rules | Checked; the four M2 entries of `methods_index.json` pass `check_sources.py` |
| The same | 1.3.6.6.1, 1.3.6.6.4 to 1.3.6.6.6, 1.3.6.6.18, 1.3.6.7.1 to 1.3.6.7.4 | Distributions and their printed tables | Checked; the tables are test references |
| NIST Statistical Reference Datasets, univariate | Nine datasets, certified mean and standard deviation | Accuracy of the summaries | The data in the test fixture match the published files by SHA-256 |
| NIST Digital Library of Mathematical Functions | 5.11.1, 7.2.2, 7.6.2, 8.2.4, 8.4.10, 8.7.1, 8.9.2, 8.17.2, 8.17.4, 8.17.5, 8.17.7, 8.17.22, 8.17.23 | Formulas of the engine and of the high-precision references | Checked: each formula agrees with the one used |
| Introduction to Modern Statistics, 2nd edition, chapter 4 (CC BY-SA 3.0 US) | Exploring categorical data | Counts and shares | Checked; no text copied |
| Hyndman and Fan (1996); Iglewicz and Hoaglin (1993) | – | Percentile definitions; modified z-score | Cited as the NIST e-Handbook cites them (reference lists of 7.5 and 1.4.3); **not opened** |

No OpenStax book was opened, and no restricted textbook content is in the repository.

## 5. Independent numerical verification results

From the [M2 validation record](../validation/m2-statistics-validation.md). The engine uses only the standard library; each reference was written or obtained separately.

| Reference | Result |
|---|---|
| NIST StRD certified values | The mean and standard deviation of all nine datasets agree to at least 15.2 significant digits (log relative error). Eight of the nine means and four of the nine standard deviations agree exactly |
| Exact rational arithmetic on 400 random datasets of seven kinds, 19,946 values | Every statistic identical to the reference rounded to the nearest double, for both percentile definitions |
| Closed forms in 50-digit or more decimal arithmetic | Every distribution value within the stated tolerance, including 29 points far in the tails added after the fix of D-89 (largest difference 2.97e-14) |
| SciPy 1.17.0 and NumPy 2.5.5 | Within the stated tolerance; the largest passing difference is 8.12e-10 for an F upper quantile at p = 1e-10 |
| Cases where the engine and SciPy disagree beyond the tolerance | 32 F cases, decided by a third reference: in the 11 that a closed form covers, the engine is within 4.04e-15 and SciPy is off by up to 8.27e-8. The other 21 rest on SciPy's own upper tail |
| Printed NIST tables | Agree to the digits printed |
| Analytical results | Two-point distributions, the whole numbers 1 to n, constant values and symmetric samples give their known values |

Run again on 2026-12-15 on the code of this report: `validate_statistics.py` made 47,303 comparisons with no failure, the same 19,946 summary values identical to the exact reference, and the same 32 F cases decided by a third reference. `validate_engine.py`, the cross-check of the v0.2.0 methods, passed as well.

**A defect found and fixed during M2 (D-89).** While reviewing the surviving mutants, the distributions turned out to be wrong far in their tails, outside the grid validated until then:

| Case | Before the fix | Reference |
|---|---|---|
| P(T > 1e200), 1 degree of freedom | 0 | 3.18e-201 |
| P(χ² ≤ 5e-324), 1 degree of freedom | 0 | 1.77e-162 |
| P(F > 1e308), F(2, 2) | 0 | 1e-308 |
| Upper 1e-300 quantile of t, 1 degree of freedom | 1.34e154 | 3.18e299 |
| Lower 0.01 quantile of a normal distribution with standard deviation 1e308 | The largest negative double | Beyond the range of the doubles |

t² overflowed beyond 1.34e154, and the arguments of the beta and gamma functions lost their digits near the smallest doubles. Each tail is now the first term of its series where that happens, and a quantile at or beyond the largest double is refused as not computable. Tests compare these cases with closed forms and check that each tail is continuous across its switch.

## 6. Tolerance analysis

| Comparison | Tolerance | Headroom |
|---|---|---|
| Exact arithmetic | 1e-12 relative | Results are identical, so the headroom is the whole tolerance |
| NIST StRD | 15 significant digits | At least 15.2 digits |
| Another library | 1e-9 relative, or 1e-12 absolute near zero | About 1.2 times for quantiles (8.12e-10) and about 2 times for the binomial at n = 1,000,000 (5.02e-13) |

The tolerances were set before the comparisons and were not widened. **Accuracy is claimed only within the tested conditions:** the parameter ranges of the [validation record](../validation/m2-statistics-validation.md#tolerance-analysis), values up to the limits of `exact_numbers` (100 characters, exponents up to 400), and the platforms of the CI matrix. Far in the tails, the 29 validated points of D-89 are the tested conditions; other values there are tested against the first term of the series only.

## 7. Exploratory analysis examples

The synthetic campaign file of the repository (12 records), explored with declared roles and grouped by channel:

```
python .claude/skills/statistical-evidence/scripts/analyze.py explore examples/synthetic_campaign.csv \
  --role customer_id=identifier --role channel=category --role offer_type=category \
  --role days_since_last_purchase=measurement --role purchase_amount=measurement \
  --role responded=outcome --group-by channel
```

Excerpt of the result (`exploration` 1.0.0, status `summaries_available`; the data quality profile is `review_recommended`):

| Column | Role | Result |
|---|---|---|
| `customer_id` | identifier | Not summarised as a measurement; checked for duplicates and missing values |
| `channel` | category | email 4, social 4, direct mail 3 (36.4%, 36.4%, 27.3% of 11); 1 empty cell reported |
| `days_since_last_purchase` | measurement | n = 12, mean 53.08, median 36.0, sample standard deviation 42.10; quartiles 20.25 and 86.25 (Hyndman and Fan 6); no potential outlier |
| `purchase_amount` | measurement | n = 5, 7 empty cells excluded and reported, not treated as zero; mean 53.0, median 55.0 |
| `responded` | outcome | no 5, yes 5, pending 1; 1 empty cell |
| `campaign_month` | none | No statistics: `no_role_declared` |

Missing data: 5 complete records; 3 patterns, the most common being `purchase_amount` alone (5 records). Grouped by channel: 3 groups, all marked small, and 1 record without a group. The tests hold further examples: an identifier column of numbers that is never summarised, a code such as `-99` that withholds the statistics until it is declared, and an outlier that is flagged and kept.

## 8. Result schemas

| Schema | Version | Change |
|---|---|---|
| `exploration-1.0.0.schema.json` | 1.0.0 | New |
| `distribution-1.0.0.schema.json` | 1.0.0 | New |
| `interface-request-1.1.0.schema.json`, `interface-response-1.1.0.schema.json` | 1.1.0 | New minor version: two operations and the error `not_computable` added, nothing removed |
| `data-quality-report-1.0.0.schema.json`, interface 1.0.0 | 1.0.0 | Unchanged. The K-40 refusal reason `declarations_not_well_formed` lives in `rejection.details`, which the schema leaves open |

`test_analysis_contracts.py` checks reports of many generated inputs against these schemas with the standard-library validator of the tests.

## 9. Test results

Run on 2026-12-15 on the code of this report:

| Environment | Tests | Result |
|---|---|---|
| Python 3.14.11 with openpyxl 3.1.5 and defusedxml 0.7.1, `STATEVIDENCE_REQUIRE_EXCEL=1` | 732 | All passed, in 7 s |
| Python 3.14.11 alone | 732 | All passed; the 52 that need openpyxl skipped |
| Python 3.12.10 alone | 732 | All passed; the same 52 skipped |

M1 ended with 557 tests. M2 adds 175, among them seven new files:

| File | Tests | What they cover |
|---|---|---|
| `test_numeric_summary.py` | 36 | Conventions, NIST StRD values, exact arithmetic, undefined results |
| `test_categorical_summary.py` | 10 | Labels kept as written, rare categories, identifiers |
| `test_exploration.py` | 35 | Roles, missing values, outliers flagged and kept, groups |
| `test_distributions.py` | 42 | NIST table values, analytical identities, closed forms far in the tails, limits of the parameters |
| `test_exact_numbers.py` | 15 | Reading decimals exactly |
| `test_analysis_contracts.py` | 13 | Every output against its JSON Schema, on generated inputs |
| `test_command_line_analysis.py` | 7 | The `explore` and `distribution` commands |

The other 17 are in existing files: the K-40 tests, the methods index entries, the interface 1.1.0 and a request decoded from JSON. 58 of the 175 were added after the first draft of this report, most of them to kill mutants that the earlier tests missed or for the defect that the mutants revealed (D-89, point 10).

**Branch coverage** of the engine with the full suite: 99%, against 2,588 statements and 834 branches. The CI threshold is 95%. Not covered: 6 statements and 6 branches:

- the two errors raised when the series or the continued fraction of the incomplete gamma function does not converge, which no tested argument causes;
- the refusal of numbers outside the supported range in `descriptive.py`, which the exploration sets aside before it calls the summary;
- a part of a workbook that cannot be decompressed, at one point each in `workbook_archive.py` and `workbook_check.py`;
- a part opened for writing in `workbook_archive.py`, which neither zipfile nor openpyxl does when reading;
- in `exploration.py`, a branch for a column role that the loop has already skipped;
- the last line of `analyze.py`, which runs only when the script is started, not when the tests import it.

**Hand-picked faults** (`check_test_strength.py`): 137 of 137 noticed, with openpyxl installed. M2 added 10 faults for the new modules and 6 for K-40, and moved 2 whose code fragment M2 had changed or repeated.

## 10. Raw and adjusted mutation results

**M1, accepted as recorded:** 3,894 mutants, 3,786 killed, 108 documented as equivalent; raw score 97.23%, adjusted score 100%. The equivalence classifications have not been reviewed independently. Of the documented survivors, 18 concern memory only (K-41, a non-functional concern) and 14 depend on CPython's handling of `is` and `==` (K-42, a portability limit). The adjusted score is not evidence of perfect software quality: it says only that every mutant the tests miss has a written argument that no input can reveal it, and those arguments are unreviewed.

**M2**, run on 2026-12-15 on the code of this report with `run_mutation_tests.py`, 16 workers, in 39 minutes:

| Modules | Mutants | Killed | Of them by timeout | Survived | Documented as equivalent | Unexplained |
|---|---|---|---|---|---|---|
| Those of M1, changed in M2 for K-40, the interface and the command line | 4,051 | 3,938 | 8 | 113 | 113 | 0 |
| New in M2 | 5,573 | 5,402 | 73 | 171 | 98 | 73 |
| The whole engine | 9,624 | 9,340 | 81 | 284 | 211 | 73 |

- **Raw score: 97.05%**, the killed mutants among all of them.
- **Adjusted score: 99.22%**, the killed mutants among those not documented as equivalent. CI fails below 85%.
- **Killed by timeout (D-86): 81.** Cosmic Ray counts a mutant that runs longer than 30 seconds as killed. Without them the raw score would be 96.21%. Run again one by one with 120 seconds, 79 still ran out of time: they break the bisection of a quantile search or the stopping rule of a series, so the search does not end or the series runs to its limit of 100,000 steps. One was then killed by the tests. One, `shift += shift ** 2` in `exact_numbers.py`, gave the right result slowly (K-41).
- **Documented as equivalent:** 103 more than in M1, written in M2 and **not reviewed independently**, like those of M1. Each has a written argument in `equivalent_mutants.json` that no input can reveal it. One more concerns time only (K-41), and one depends on CPython (K-42).
- **Unexplained: 73**, all in `distributions.py`. They are not documented as equivalent, because no argument shows that no input can reveal them. Several change a result within its rounding error. By category:

| Category | Mutants | What the mutants change |
|---|---|---|
| Switch points between two formulas | 30 | Where the engine passes from one formula to another, such as from the series to the continued fraction of the incomplete gamma function; both are accurate near the switch |
| Stopping rules and working precision | 19 | A series or continued fraction stops a step earlier or later, or works with one digit more or less; the result moves by at most about one unit in the last place |
| Guards of Lentz's method | 15 | The replacement of a value near 1e-300 by 1e-300; such values do not occur where the continued fractions converge |
| Precision and iteration constants | 7 | The iteration limit, the convergence threshold, the decimal precision and the Stirling switch, by one unit |
| Tie tolerance of the binomial quantile | 1 | Whether a tail exactly 1e-11 from the probability is compared in floating point or exactly; both agree there |
| Speed only | 1 | The bisection of the binomial quantile becomes a scan with the same answer |

**The mutation review found a defect.** Reviewing the survivors of the first M2 run showed that the distributions were wrong far in their tails, outside the grid validated until then. It was fixed and tested (D-89, point 5). At least 44 tests were added during the review, for the fix and for mutants that the earlier tests missed. The adjusted score is not evidence of perfect software quality. It says only that every mutant the tests miss either has an unreviewed written argument or is listed above.

**Independent review.** Proposed in D-69 and still open: a reviewer who did not write the classifications checks each one before v0.3.0 is released, starting with the 32 of K-41 and K-42. Who does it is the product owner's decision.

## 11. Cross-platform CI

M2 is in three commits on `feature/v0.3.0-statistical-engine`: `b7628b2` (engine, skill and tests), `4892324` (validation and CI) and the commit that adds this report, which changes only documents. `b7628b2` passes all 732 tests on its own, checked on an export of its files. The measurements of this report were made on the files of `4892324`.

CI result: [run 27](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49632361914) on `207c4c1`, the commit that added this report. 18 of its 20 jobs succeeded: the unit tests on Python 3.10 to 3.14 on Linux and Windows, coverage and cross-checks, documents and evaluation results, and the release packages and their comparison. **The job "Mutation score" was cancelled when it reached its limit of 240 minutes, without a result, and the Release Quality Gate failed because of it.** No criterion was changed. The cause is investigated in the [M2 closure report](m2-closure-report.md#1-ci-run-27) (D-101).

## 12. Performance benchmarks

The [performance record](performance.md#exploratory-analysis-and-distributions-m2) has the full tables. It also records the machine (Intel Core Ultra 7 270K Plus, 24 logical processors, 31.5 GiB, Windows 11 Pro), Python 3.14.11, openpyxl 3.1.5 and defusedxml 0.7.1. Each kind was run three times; peaks include the interpreter.

| Baseline | Records × columns | Time | Peak |
|---|---|---|---|
| Small | 100 × 6 | 0.01 s | 50 MiB |
| Medium | 10,000 × 6 | 0.44 to 0.68 s | 50 MiB |
| Large | 333,332 × 6 | 18 to 23 s | 304 MiB |
| Wide | 1,999 × 1,000 | 21 to 33 s | 291 MiB |
| High cardinality | 290,000 × 4 | 16 to 23 s | 268–270 MiB |
| Grouped, 50 groups | 333,332 × 6 | 17 to 24 s | 304 MiB |
| Missing-heavy | 249,999 × 8 | 14 to 19 s | 345–347 MiB |
| Excel, then analysis | 333,332 × 6 | 34 to 49 s | 379–381 MiB |
| One distribution value, slowest case | – | at most 9.3 ms | – |

- **Limits:** the M1 limits apply unchanged: 2,000,000 cells, 1,000 columns, 500,000 records and 25 MiB. A file over a limit is refused with its reason.
- **Concurrency:** eight analyses of the large file in separate processes took 23 to 24 s each, against 15 s for one alone, at the same peak of 304 MiB each. Threads and streaming were evaluated and are not recommended. Exact percentiles need every value, and quantile sketches would break the promise of exact, named definitions. Memory-efficient options, such as a digest-based duplicate check, are listed for later. None was made in M2.
- **Variance:** times varied by up to 55% for the same file, more than in M1, because other work ran on the machine during some runs. Memory varied by at most 2 MiB.

**The four proposed acceptance criteria, in full as proposed after M1.** None is approved; none is treated as a requirement.

1. **Memory regression.** For every kind in the measuring script, the peak memory of a change must not exceed that of the last release by more than the run-to-run spread measured on the same machine (here at most 2 MiB), unless the change explains the increase. Memory is stable enough for this; time is not.
2. **Refusals stay cheap.** Each file beyond a limit is refused in under a second with a peak near the interpreter's own memory. All refusals measured here met this.
3. **Time is compared, not targeted.** Times are compared with the last release as the median of several runs made one after the other, and a slowdown is reported only when it exceeds the spread of those runs. A fixed time target needs the file sizes and waiting times of real users, and no such data exists yet.
4. **The script is the reference.** Measurements for a release are made with `docs/validation/measure_profile.py` and recorded with the machine they ran on.

**New evidence against criterion 2.** Files just over the cell limit, measured in M2, are refused, but not as cheaply as criterion 2 proposes. A CSV file is refused in 0.3 s but peaks at 190 MiB, since the records parsed before the limit is passed stay in memory. A workbook is refused at 79 MiB but after about 11 s, the time of the engine's scan of the worksheet XML, which counts the cells before openpyxl reads them. The last sentence of criterion 2 described the refusals measured in M1 and does not hold for these two. The criterion is left as proposed; whether to keep it, reword it or change the engine is the product owner's decision (point 22).

## 13. Security verification

The [security verification](security-verification.md) is updated for K-40. Existing protections are unchanged, and each new control has independently constructed adversarial fixtures: workbooks written byte by byte by the test helpers, not by Excel or openpyxl. They cover data connections and embedded objects declared under any part name, in Transitional, Strict and Microsoft forms; lists of declarations in other folders, in capitals or named by content type; malformed lists; and lists at the size and element limits. Hand-picked faults in `check_test_strength.py` show that the tests notice the plausible mistakes (point 9).

**Limitations.** The engine has not been audited for security independently, and it is not ready for unrestricted uploads of customer files. Kinds of part that are not on the list, undeclared parts, and workbooks saved by Excel itself were not tested.

## 14. K-40 status

**Mitigated, not closed.** Data connections (connections, query tables) and embedded objects (OLE objects, packages, ActiveX controls) are now found by the relationship types and content types that declare them, whatever their part names (D-82). The types were checked against Microsoft's Open XML SDK, LibreOffice's import code, the ECMA-376 schemas and IANA. Lists of declarations are read before openpyxl starts. A malformed list is refused (`declarations_not_well_formed`), each list is limited by `max_part_bytes`, and its elements count towards `max_workbook_elements`. Macros and external links declared in lists that openpyxl does not read are now refused too. Reporting rather than refusing is unchanged for connections and objects, as decided in M1. Conservative rejection of every workbook with a declared connection or object stays available as an option (D-82) if the product owner prefers it. Remaining: kinds not on the list, and no test file saved by Excel.

## 15. XML and JSON assessment

[Assessment](xml-json-ingestion-assessment.md), extended to every point of the approval, with a [checklist](xml-json-ingestion-assessment.md#coverage-of-the-points-of-the-m2-approval) that shows where each one is answered. **Not implemented.** Recommendation: JSON reading in v0.4.0, the first milestone after the release of v0.3.0, with a mapping designed for both formats; generic XML after it; ODM and instrument formats only after discovery with potential users. Estimated 3 to 5 days for JSON and 6 to 10 for XML, plus 1 to 2 shared.

## 16. Dependency and licensing changes

None. The engine still runs on the standard library alone; openpyxl 3.1.5 and defusedxml 0.7.1 stay optional for workbooks (decision A). SciPy, NumPy and statsmodels are used only for verification, from the hash-locked `requirements/validation.txt` of v0.2.0, unchanged. The [SciPy assessment](architecture.md#scipy-for-distributions) recommends keeping SciPy out of the run time (D-78). The MIT licence is unchanged. The new references are cited and paraphrased within their terms, and no text is copied.

## 17. Updated traceability matrix

The [traceability matrix](backlog.md#traceability) now has rows for:

- V3-R-14 (numeric and categorical summaries): tested.
- V3-R-15 (six distributions): five tested; it stays open until Poisson is built, since the criterion names six.
- V3-R-19 (assumptions): tested for exploration.
- V3-R-20 (reference entries): entries exist for the M2 methods, but the criterion needs a person to read each section.

V3-R-23 and V3-R-24 now include the new schemas and interface 1.1.0. The [requirements](product-requirements.md#requirements) carry the same status. No acceptance criterion was changed.

## 18. Updated risk register

[Risk register](risk-register.md), reviewed during M2:

- **New:**
  - K-41: mutants that concern memory or time only: 18 from M1, and one more in M2 (`exact_numbers.py`).
  - K-42: mutants that depend on CPython's `is` and `==`: 14 from M1, and one more in M2 (`exploration.py`). Five kills of M2 mutants also rely on CPython.
  - K-43: labels in an exploration report can carry personal data or planted instructions (ADR-17).
  - K-44: a wrong role or missing-value code declared by the user gives correct arithmetic on the wrong data.
- **Updated:**
  - K-40: found by declarations since D-82.
  - K-41 and K-42: the M2 additions, with K-41 widened from memory to memory or time.
  - K-36: the time of analyses at the limits.

## 19. Backward compatibility

- `audit` and `ab` keep every option and field of v0.2.0, and the v0.2.0 tests pass unchanged.
- The data quality report 1.0.0 and the interface 1.0.0 are unchanged, and requests for interface 1.0.0 are still answered in 1.0.0.
- The engine version stays `0.2.0` until the release (ADR-10).
- The four released entries of `methods_index.json` are unchanged, and the new entries are added after them (D-84).
- The changelog changes at the release, as its test requires.

## 20. Commercial readiness

**Not ready for commercial use, and no readiness is claimed.**

- **What exists:** a free, MIT-licensed engine that profiles and describes tables reproducibly, with verified arithmetic.
- **No customer evidence:** there are no customer interviews, adoption data or willingness-to-pay data. Every statement about value is a hypothesis.
- **Not ready for customer files:** the engine has no independent security audit, no hosted service and no compliance with any regulation.
- **Before a commercial step:** discovery with potential users, the analysis methods of M3 and M4, the release of v0.3.0 and a security review.

## 21. Remaining effort

Engineering days, Claude-assisted, with about ±50% uncertainty, from the [milestone estimates](product-requirements.md#estimated-development-costs): M3 5 to 8, M4 3 to 5, M5 3 to 5 and M6 3 to 5, so 14 to 23 days for the full scope. Without the stretch capabilities of M4 it is 11 to 18. Poisson adds about half a day. The product owner's time is about 9 to 15 hours of review, development cases and the acceptance test in claude.ai. M2 was not timed against its estimate of 3 to 5 days. No expense is needed.

## 22. Decisions requiring approval

1. **M2 gate.** Accept M2 as reported, and approve M3 or not.
2. **ADR-17** (D-77): whether an exploration report may show labels and statistics that are values of the data.
3. **Performance criteria:** adopt, change or reject the four proposals; in particular criterion 2, in the light of the workbook refusal of about 11 seconds.
4. **XML and JSON assessment:** approve, change or reject it, and choose the milestone.
5. **Independent review of the equivalent mutants** (D-69): who reviews them, and when.
6. **SciPy at run time** (D-78): confirm that it stays out.
7. **K-40:** keep reporting connections and embedded objects, or refuse every workbook that declares one.
8. **Poisson** (D-83): build it in M3, or later.
9. **claude.ai check:** run [parts 1 and 2](claude-ai-check.md) when convenient, with your existing plan only.
10. **Unexplained mutants of the distributions:** accept the survivors reported by category in point 10, or ask for a test or a written argument for each before v0.3.0 is released.
11. **Far tails** (D-89): confirm the fix of a defect found in M2, and that accuracy is claimed only at the tested points far in the tails.

## 23. Recommended M3 scope

Estimation and one- and two-sample inference, as planned (V3-R-16, V3-R-17), on top of the M2 summaries:

1. **Intervals for a mean and a proportion** (SE-37, C-10, C-11): t interval for one mean, using the verified t quantiles, and score and exact intervals for one proportion.
2. **One-sample tests** (SE-44, C-12, C-15): t test for a mean; exact binomial and score tests for a proportion.
3. **Two-sample comparisons** (SE-20, C-13, C-14): Welch t test and interval; paired t test and interval.
4. **Poisson** (D-83), if approved.

Each method would have the M2 standard: a versioned result contract, listed assumptions with checks where the data allow, an entry in `methods_index.json` with a section that a person has read, and verification against a reference that shares no code with it. Estimated 5 to 8 engineering days. M3 starts only with the product owner's approval.
