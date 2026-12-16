# Completion report: milestone M3 of v0.3.0

This report is for the product owner. It answers the M3 approval of 2026-12-16, which asked at completion for the implementation, numerical verification, security, privacy, performance, traceability, CI and residual-risk report. Each section gives the result and links to the record that holds the evidence. Status words are those of the [overview](README.md#status-words).

**M3 is implemented and tested on the branch, and its methods are validated on the development machine. It stops at the M3 approval gate.** The work is in a local commit on `feature/v0.3.0-statistical-engine` after `0b247cb`. It is not pushed, so CI has not run it. Nothing of v0.3.0 is merged, tagged or released, and v0.2.0 is unchanged. No customer data was processed, no paid review or AI evaluation was run, and nothing was purchased.

## 1. Implementation

Three new engine modules, in the standard library only: `inference_methods.py` computes, `inference.py` checks a request and writes the report, and `disclosure.py` applies the reporting modes (D-118). The command line gains `infer`, the interface gains the operation `statistical_inference`, and `explore` and `infer` take the reporting modes.

| Item | What is built | Decisions |
|---|---|---|
| E1 Point estimation | The mean, the difference of two means, the mean paired difference and a proportion, each with its interval. The means have a standard error; a proportion has the Wilson interval, which needs none | D-118 |
| E2 One-sample test for a mean | One-sample t test and interval, two-sided or one-sided as the user states, from a column or from n, mean and standard deviation | D-118 |
| E3 Two independent means | Welch's t test and interval for the difference, from a measurement column and two labels of a category or outcome column, or from two summaries. Degrees of freedom by Welch–Satterthwaite | D-119 |
| E4 Paired means | Paired t test and interval on two measurement columns of each record, or on the summary of the differences. Columns written in different units wait for a decision | D-118, D-120 |
| E5 One proportion | Exact binomial test (the default, up to 10,000 trials) and the score test (at least 10 expected successes and failures), each with the Wilson interval at the same level | D-119, D-120 |
| E6 Effect sizes | The estimate minus the null value, in the units of the data, with its interval. With the user's smallest important difference, a practical reading: important, negligible or inconclusive. No standardized effect size (S2, not approved) | D-118 |
| E7 Assumptions | Every result lists its assumptions, each with a status: `checked_met`, `checked_not_met`, `confirmed_by_user` or `user_to_confirm`. Independence is the user's to confirm; outliers are flagged by the quartile fences and wait for the user's review; values are never removed | D-120 |
| E8 Insufficient data | A reason code and no number, such as `needs_two_values`, `no_variation`, `empty_group`, `no_trials`, `too_many_trials_for_exact_test`, `degrees_of_freedom_above_limit`, `success_failure_condition_not_met`, `table_needs_decision` | D-120 |
| E9 Contracts | Inference report 1.0.0, disclosure object 1.0.0, exploration report 1.1.0, interface 1.2.0; the schemas of earlier versions stay unchanged | D-122 |
| E10 Multiple comparisons | Every report counts its analyses and says how the chance of a false positive grows. Bonferroni is the user's option: level α / m, intervals at 1 − α / m, adjusted p-values min(1, m p) | D-119 |
| E11 Reporting modes | Privacy-preserving (the default), standard analytical and detailed local, as in [ADR-17](architecture.md#adr-17-labels-and-statistics-in-exploration-reports) with the differences stated there | D-121 |

The skill tells Claude how to run `infer`, which inputs only the user may give, how to act on each status, which fields to report and how to pass on the interpretation; [`references/methods.md`](../../.claude/skills/statistical-evidence/references/methods.md#statistical-inference) documents the methods, fields, reason codes and modes; `methods_index.json` has an entry for each method (D-125). The installed skill is not changed.

### Reporting fields

Every reported result carries the fields that the M3 approval lists:

| Asked for | Field of each result |
|---|---|
| The question | `question` |
| Null and alternative hypotheses | `hypotheses.null`, `hypotheses.alternative` |
| Sample sizes | `data.samples[].n` |
| Exclusions and their reasons | `excluded`, with counts by reason, and the data quality findings in `data_quality` |
| Assumptions | `assumptions[]`, each with its status |
| Method and rationale | `method`, `method_name`, `method_rationale` |
| Significance level | `significance_level`, and `confidence_level` of the interval |
| Test statistic and degrees of freedom | `test.statistic_name`, `test.statistic`, `test.degrees_of_freedom` |
| p-value | `test.p_value`, or `test.p_value_not_available` with its reason; `test.adjusted_p_value` under Bonferroni |
| Confidence interval | `confidence_interval` |
| Effect size | `effect_size`, with its interval |
| Practical interpretation | `interpretation.statistical`, `interpretation.practical`, `interpretation.causal` |
| Limitations | `limitations` |
| Academic reference | `references`, each section exactly as in the method's index entry (a test keeps them equal) |

`test_inference.py: ReportingFields.test_every_method_reports_every_field` checks that each of the five tests fills them; the test was seen failing when one method's references were removed. The schema requires every field in every result, and `test_inference_contract.py` checks reports of fixed and random requests of every method against it. For counts, `excluded` is empty: there is no file and nothing is excluded.

### Interpretation rules

| Rule of the approval | How the report keeps it | Test |
|---|---|---|
| Failure to reject is not proof of equality | The statistical interpretation says that the result does not show the null hypothesis to be true and points to the interval | `test_inference.py: ReportingFields.test_the_four_interpretation_rules` |
| Significance is not practical importance | A significant result says that it is evidence of an effect, not of its size or importance. The practical reading needs the user's smallest important difference; without it, the reading is `not_assessed` | The same test; `ReportingFields.test_practical_importance_needs_the_users_smallest_important_difference` |
| No causation without an appropriate design | Two means: an association, not a cause; only random assignment of the units supports a causal reading. Paired: a change, not its cause, which anything else that differs between the measurements can explain | The same test |
| No unsupported result | A result whose inputs or assumptions are inadequate is withheld with a reason code and a resolution, never computed | `test_inference.py: Refusals` |

Whether Claude keeps to these readings in a chat is not tested; no AI evaluation of M3 was run.

## 2. Numerical verification

Record: [M3 inference validation](../validation/m3-inference-validation.md) (D-123). `validate_inference.py` calls the engine through its report on random files, summaries and counts, and compares it with references that share no code with it: exact fractions and 60-digit decimals written from the definitions, SciPy 1.17.0 and Statsmodels 0.14.6.

| Run | Comparisons | Failures | Note |
|---|---|---|---|
| 1 | 15,118 | 2 | Welch's degrees of freedom against SciPy, in two cases where one group lies near 100,000 with a spread of about 0.001. The engine equals the exact fraction; SciPy differs from it by 2.5e-9 and 1.5e-9. The comparison did not apply the script's own rule that the exact reference decides; it now does. Output kept |
| 2 | 15,116 | 0 | 62 disagreements with SciPy, all decided by the exact reference: the engine's difference 0, SciPy's 1e-12 to 1.7e-7 |
| 3 | 15,116 | 0 | The same as run 2, with the coverage criterion corrected to the verification strategy's |

- **Coverage:** the six t coverage simulations lie within 0.0015 of 0.95, against the strategy's limit of 3 Monte Carlo standard errors (0.0065). The script had first set a looser limit, 4 standard errors and 0.01 more for Welch. The difference from the strategy was found while the record was written and corrected; the results met both.
- **Interval and test** agreed in every one of the 60,000 replicates.
- **Exact test size:** at most 0.0468 over 48 cells of n, null value and alternative. Never above 5%.
- **Reported, not judged:** the score test's size, 0.031 to 0.065, above 5% in 7 of 21 cells; the Wilson interval's coverage, 0.949 to 0.955 on average and as low as 0.904 at n = 10 and p = 0.01.
- **Worked examples:** the engine reproduces SciPy and Statsmodels within 1.4e-13 for six new examples in `methods_index.json` (`test_methods_index.py`).

The references were run on one machine (Windows, Python 3.14). A new CI job will run the same script on Linux and Windows with Python 3.12 and 3.14 (section 8).

## 3. Software verification

- **Tests:** 935 pass in plain Python (51 workbook tests skipped without openpyxl) and 935 with openpyxl and `STATEVIDENCE_REQUIRE_EXCEL=1`, on 2026-12-16. At `0b247cb` there were 778. The new tests cover the methods (`test_inference_methods.py`, 42), the reports (`test_inference.py`, 64), the contract (`test_inference_contract.py`, 5), seeded properties (`test_inference_properties.py`, 13) and the reporting modes (`test_disclosure.py`, 20), with changes to the existing test files.
- **Branch coverage** of the engine, measured as CI measures it: 99% in all, above the floor of 95%. `inference_methods.py` 98%, `disclosure.py`, `inference.py`, `exploration.py` and `analyze.py` 99%, `interface.py` 100%. The first measurement showed seven checks that no test reached, among them the wait for a decision about the file. Four tests were added and one extended to reach them, each seen failing when its check is removed. The lines still not reached are defensive: a double out of range, a statistic too large for a double, a reading outside the supported range, a result that cannot be computed, and the script's entry point, which tests start as a separate process.
- **Hand-picked faults:** 191 of 191 noticed, 50 of them added for M3; the full check ran twice on 2026-12-16, the second time against the final tests.
- **Mutation, M3 modules** ([records](../validation/mutation-records.md#m3-risk-based-round), D-126). The five modules M3 added or changed have 3,335 mutants. A first local run left 353 unexplained survivors. They were sorted by what each could change, and tests were added in four rounds for those that could change a reported number, a privacy control, a refusal or an assumption. 69 new equivalence entries, with their arguments, document survivors that cannot change a result; 3 stale entries are removed. Against the final tests 4 survivors in these modules stay unexplained, each with a stated risk. No engine code changed: the tests found behaviour that had not been checked, not defects.
- **Mutation, whole engine, on the development machine.** It ran in four shards at once, as CI runs it. The first run was refused by the score job for a stale entry of `analyze.py`, and it showed 5 unexplained survivors in the new command-line options and a mutant that passed 10 GiB. All three were corrected (section 10). The final run: 12,408 mutants, 12,057 killed (88 by timeout), 281 documented survivors and 70 unexplained, raw score 97.17%, adjusted 99.42%, no stale entry. The 70 are M2's 66 in `distributions.py` and M3's 4. These scores are measured, not required: verification is risk-based and needs no score of 100%.
- **Interpretation of mutation scores:** the authoritative mutation run is the sharded CI run over the whole engine (D-112), which has not run on M3.

## 4. Security

Record: [security verification](security-verification.md#disclosure-through-reports-added-in-m3).

- The engine still imports only the standard library and no networking module; the test scans every module, the new ones included.
- An analysis on the command line is strict JSON: a repeated name, `NaN`, `Infinity` or malformed text ends with a message. A request holds at most 20 analyses, all checked before the file is read; unknown fields and methods are refused.
- Files are read by the M1 and M2 code, with their limits and refusals unchanged. M3 adds no parser.
- The exact test is limited to 10,000 trials; the slowest request measured takes 43 seconds. No overall time limit exists (K-51).
- No independent security review or penetration test has been done.

## 5. Privacy

- **Default.** Reports of `explore` and `infer` are privacy-preserving unless the caller chooses otherwise, at the command line, in the Python functions and in the interface. Labels are withheld unless the caller authorizes their column; categories, groups, summaries and inference results of fewer than 10 records are withheld, with the next smallest so that subtraction does not recover them; values of single records are withheld; identifier values are never shown. Every withheld item is listed with its reason.
- **Limitations of small-group suppression**, stated in every report (`disclosure.limitations`) and in [ADR-17](architecture.md#reporting-modes-proposed): it is not anonymization and gives no formal guarantee. Reports of the same data can be combined or subtracted, outside knowledge can single out a record, a group whose records share one value discloses that value, a dominant record shows in a sum or mean, percentiles lie on or between records' values, the engine cannot tell whether a label is sensitive, and `local_only` is a label, not a control (K-50).
- **The threshold k = 10** is a policy choice, not a statistical or regulatory rule; it can be raised, not lowered. The three optional additions of the [assessment of k = 10](architecture.md#assessment-of-the-threshold-k--10), a flag for a group whose records share one outcome, a dominance rule for sums and means, and suppression in two-way tables, were not chosen for M3 and are not built.
- **Data.** The engine sends nothing anywhere and keeps no history. Only synthetic data were used in M3. In claude.ai the user shares a file with Claude by attaching it; the modes govern what the engine's report shows, not what Claude can read.

## 6. Performance

Record: [performance](performance.md#inference-and-the-reporting-modes-m3).

- **Criterion 1, memory regression: met** against the accepted M2 engine for the 21 kinds both can run: no peak more than 1 MiB above, within the spread of 2 MiB. v0.2.0 has none of these commands, so it cannot be the comparison. The new kind `infer_large` has no earlier value.
- **Criterion 3:** no slowdown beyond the spread of the runs. Two runs per engine are few.
- **Criterion 2:** still not met, by the two refusals M3 did not change.
- **Inference:** three analyses of a table of 2,000,000 cells take 12.5 s at a peak of 315 MiB, mostly reading and profiling the file. The exact test takes 2.16 s at 10,000 trials with a null value of 17 digits, and 43 s for a request of 20 such analyses.

## 7. Traceability

- **Requirements:** V3-R-16 (every estimate has an interval and a method name) tested; V3-R-17 (one-sample, Welch, paired and one-proportion tests) tested and validated locally; V3-R-19 (assumptions listed) tested for inference; V3-R-20 (reference entries) has entries for the M3 methods, whose sections Claude read, not a person, so it stays open; V3-R-23 and V3-R-24 extended to the new contracts ([product requirements](product-requirements.md#requirements), [traceability](backlog.md#traceability)).
- **Backlog:** SE-37, SE-44 and SE-20 implemented, tested and validated; SE-16 (ratio interval) is stretch item S5, not approved, and stays in the backlog.
- **Methods:** seven rows in the [method registry](method-registry.md#implemented-tested-and-validated-in-m3-not-released), Bonferroni among them, and six entries in `methods_index.json`; each result's method id but `one_mean_t_interval` has its own entry (the interval is described in the entry of the one-sample t test), and a test keeps every cited section equal to the entry's.
- **Decisions:** D-118 to D-126 in the [decision log](../decision-log.md).
- **Capabilities:** C-10 to C-15 and C-26 to C-28 updated in the [capability matrix](capability-matrix.md).

## 8. CI

A new job, "Inference methods against exact and SciPy references", runs `validate_inference.py` on Linux and Windows with Python 3.12 and 3.14, with a limit of 30 minutes; the Release Quality Gate requires it (D-124). Locally the script takes about 4 minutes. `test_workflow.py` now names the three jobs with a Python matrix. The workflow and gate tests pass locally.

**The mutation job's time limit.** Locally the four shards took 66.5 to 68.0 minutes, against 38.9 to 39.1 at M2. The engine has 29% more mutants, and each takes about 1.34 times as long. In CI run 30 the shards took 36.0 to 67.3 minutes. At that pace the slowest shard would now take about 116 minutes of its limit of 120, so the gate could fail as runs 27 and 29 did (K-46). Two changes would keep the same measurement within the limit: six shards (about 77 minutes at the slowest pace) or a limit of 180 minutes for each shard. Both change the design the product owner approved in D-112, so neither is made (open decision 6). The memory of the mutants killed by timeout is that of M2 plus at most 996 MiB for the 7 new ones.

**CI has not run M3.** The single push approved on 2026-12-16 was used for M2. Running CI needs the product owner's approval of a push of this branch to the draft pull request. The new job adds four runs of a few minutes each to every CI run.

**Availability and billing, checked on 2026-12-16 before asking for the push.** GitHub's status page showed Actions operational. The billing page showed $0 billable for Actions in December 2026: $15.07 of usage and $15.07 of discounts. The included compute used was $2.90 of $12.00, the same as after run 30. They are to be checked again just before a push.

## 9. Dependencies, licensing and compatibility

- **No new runtime dependency.** The engine uses the standard library; SciPy and Statsmodels are used only for verification, already pinned in `requirements/validation.txt`.
- **Licensing unchanged.** NIST and IMS sections are cited and paraphrased, not copied; no OpenStax material was opened or used. The Community release stays under the MIT licence.
- **v0.2.0 unchanged.** The release is untouched, and the code and tests of `audit` and `ab` are unchanged.
- **Contracts.** Requests of interface 1.0.0 and 1.1.0 are still accepted. An exploration now runs in the privacy-preserving mode unless the request chooses another, so it can withhold labels and values that a report of contract 1.0.0 showed (D-122). Neither contract has been released.

## 10. Corrections made while verifying M3

| Found | How | Change |
|---|---|---|
| The validator's comparison of Welch's degrees of freedom with SciPy did not apply its own adjudication rule | Run 1 failed on two cases where SciPy loses digits | The comparison applies the rule; the engine is still checked against the exact value at 1e-12 |
| The validator's coverage criterion was looser than the verification strategy's | Comparison with the strategy while the record was written | The script applies the strategy's 3 standard errors; run 3 |
| Report citations differed from the index: one title for two IMS sections, IMS chapter 16 instead of 16.2 for the exact test, NIST numbers without their period | Review of the references | Citations equal the index's; a new test keeps them equal |
| 8 of 42 new hand-picked faults went unnoticed | The fault check | Eight tests added, each seen failing with its fault |
| No test reached seven checks: the wait for a decision about the file, a blank column name, the role of a group column, the limit on degrees of freedom, an unknown proportion test, the limit on trials, the type of the authorized columns | Branch coverage | Four tests added and one extended, each seen failing when its check is removed; seven faults added |
| The reporting-field test covered the one-sample t test only, and no test checked the causal caution of paired means | Checking this report's claims against the tests | The field test covers all five tests; an assertion and a fault for the paired caution |
| `test_workflow.py` expected two jobs with a Python matrix | The full suite after the CI job was added | The test names the three jobs |
| After a test was shortened, no test gave a summary with a standard deviation of exactly 0 | The final mutation run of the M3 modules | An assertion added |
| The `infer` command made an equivalence entry of `analyze.py` stale, which would have failed CI's score job; no test read the analysis number or the repeated name in two error messages | The whole-engine run on the development machine | Entry removed, two arguments corrected, two entries added, one command-line test added |
| Drawing a reporting mode from the random tables' generator replaced M2's 300 tables; with the new ones a mutant passed 10 GiB, more than a CI runner can give four mutants | The memory of the new kills by timeout | The modes come from a generator of their own; the tables are M2's again |
| No test checked several behaviours of the report: the blanking of the numbers of a withheld result, the count of records outside two groups, independence that is not stated, the withholding of outlier records and of group labels in the echoed request, and the limits of a request | The mutation round on the M3 modules (D-126) | Tests added in four rounds; no engine code changed |
| Two entries of `equivalent_mutants.json` for `interface.py` no longer matched a survivor after the inference operation was added | The first mutation run of the M3 modules | Removed |

## 11. Residual risks

From the [risk register](risk-register.md), K-47 to K-51 are new:

- **K-47, high likelihood:** a reader takes a non-significant result as proof of no difference, a significant one as important, or a group difference as caused. The report says otherwise; whether Claude passes it on faithfully is not evaluated.
- **K-48:** a result rests on an assumption the user confirmed wrongly. The coverage simulations use normal data only.
- **K-49:** the score test can reject a true null value somewhat more often than the level (up to 6.5% at 5% in the grid).
- **K-50:** withheld values can be recovered from several reports or outside knowledge; the modes are not anonymization.
- **K-51:** no overall time limit; 20 exact tests of 10,000 trials take 43 s.

Also open:

- No independent human review of the methods, the tolerances, the disclosure controls or the 67 new equivalence arguments (D-94, D-115; [review package](../validation/independent-review-package.md) items 11 to 17).
- Four mutation survivors in the M3 modules are unexplained: the two loops of a column check that the role checks appear to make redundant, and two changes whose effect depends on the range of the computed tails ([mutation records](../validation/mutation-records.md#m3-risk-based-round)).
- The cited sections were read by Claude through a web-fetch agent, not by a person (V3-R-20).
- Validation ran on one machine; CI has not run M3, and the whole-engine mutation run has run on M3 only locally.
- **K-46, raised to medium:** with four shards, the slowest CI shard is estimated at about 116 of its 120 minutes. Mutants that build huge integers can still need gigabytes with other test data.
- The Wilson interval's coverage falls to about 0.90 at n = 10 and an extreme p; this is a property of the released method, reported, not judged.
- The earlier limits remain: criterion 2 of performance not met; K-40 workbook limits; no public file upload.

## 12. Not in M3

Not built, as instructed: the stretch items S1 to S7, among them the pooled-variance test, Cohen's d and other standardized effect sizes, Holm's adjustment, the Clopper–Pearson interval and the ratio interval; JSON and XML reading; multiple comparisons beyond Bonferroni; process capability, instrument precision, stratified analysis, regression diagnostics, extrapolation, manufacturing analytics and reliability. M4 has not begun.

## 13. Decisions for the product owner

1. **Accept M3**, or name what must change first. Acceptance would cover the local evidence; CI evidence follows the push.
2. **Approve one push** of `feature/v0.3.0-statistical-engine` to the draft pull request, so that CI runs M3, after a check of GitHub Actions availability and billing.
3. **The threshold k = 10** is built as the default, raised by the caller and never lowered; the product owner may confirm it, change the default, or ask for any of the three optional additions of its assessment.
4. **The mutation job's limit** (open decision 6): six shards, recommended; or a limit of 180 minutes for each shard; or no change, with the risk that the gate fails on a slow runner. The measurement is the same in all three.
5. **Independent review** of items 11 to 17 of the review package before any commercial release, as already required; no paid reviewer is commissioned without approval.

## 14. After the M3 push approval (added 2026-12-16)

The product owner reviewed this report and approved one push of M3 for verification in CI with six mutation shards, under conditions. The sections above are kept as they were written; what changed since is listed here, and the results of CI will be recorded in a separate verification report.

**The measured baseline.** These are measured local results of commit `577d1a1` on the development machine, not guaranteed future CI outcomes: 935 tests passing; 99% branch coverage of the engine; 191 of 191 hand-picked faults noticed; 15,116 inference comparisons without a failure; 12,408 mutants of the whole engine with a raw score of 97.17% and an adjusted score of 99.42%, and 70 unexplained survivors.

**Changes since that commit:**

- **Six mutation shards** instead of four, with the same inventory, partition rule, mutation semantics, equivalence records, separate counts of kills by timeout, thresholds, aggregation checks, limit of 120 minutes and gate dependency (D-127; the open decision on the number of shards is closed).
- **The score test's actual level** was investigated over every count ([record](../validation/m3-score-test-size.md), D-129). The 6.5% of section 2 was the largest of 21 grid cells; over 20 to 1,000 trials the largest is 7.8% at a nominal 5%. No numerical defect was found and nothing in the computation changed. Every score-test result now says that its level is nominal, the skill keeps the exact test unless it is refused or the user asks, and `methods.md` gives the figures.
- **Privacy reporting:** k = 10 is the provisional default and privacy-preserving the default mode (D-128). The disclosure object gains `small_groups_shown`, which says whether a report shows anything of fewer records than the threshold; repeated-query disclosure and differencing attacks are future requirements V3-R-27 and V3-R-28.
- **Two designs, not built:** [resource controls for hosted execution](hosted-resource-controls.md) and the [M3X proposal for JSON and JSON Lines](m3x-json-ingestion-proposal.md) (D-130). K-51 stays open and performance criterion 2 stays not met.
- **Platforms:** each CI run of the inference validation records every value the engine returns, and a new job compares Linux and Windows on Python 3.12 and 3.14 (D-131).
- **The review package** gains items 18 to 21: the score test's level and its two unread sources, method-selection safeguards, effect sizes and assumptions, and the 70 unexplained survivors ranked by whether they could change a statistical conclusion.

**Checks before the push,** on the development machine, of the tree that is pushed: 963 tests pass, also with openpyxl required and none skipped; branch coverage of the engine 99%; 191 of 191 hand-picked faults noticed; the inference validation makes 15,116 comparisons without a failure; 87 documents agree. Two recordings of every value the engine returns during that validation, made by separate runs, are equal in all 1,263,021 values. The whole engine in six shards: 12,419 mutants, the 11 new ones all killed; raw score 97.17%, adjusted 99.42%; the same 70 unexplained survivors and 88 kills by timeout as at `577d1a1`; no stale entry ([records](../validation/mutation-records.md#m3-risk-based-round)). These are local results; CI's are recorded in the verification report. The counts of the baseline above are not updated, because they describe the commit that was reviewed.
