# Closure report: milestone M2 of v0.3.0

This report is for the product owner. It answers the 14 points of the M2 closure authorization of 2026-12-15 in the same order, and links to the records that hold the evidence. Status words are those of the [overview](README.md#status-words). The [M2 completion report](m2-completion-report.md) is kept as it was written, except for the CI result of its point 11; where the closure changed a result, this report says so. **The closure changed the engine twice, as authorized: workbooks with data connections or embedded objects are now refused (D-90), and an accuracy defect of the gamma function far below its centre is corrected (D-96). Nothing of v0.3.0 is merged, tagged or released, the draft pull request stays a draft, and M3 is not started. CI run 27 did not pass: its mutation job was stopped by its limit of 240 minutes, so the Release Quality Gate failed, and the cause is not yet established ([point 1](#1-ci-run-27)).**

## 1. CI run 27

Run 27 of "Python tests" ([49632361914](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49632361914)) ran on commit `207c4c1`, the commit that added the M2 completion report, from 19:51 UTC on 2026-12-15. Its jobs were read on GitHub, including the full logs of both "Coverage and cross-checks (Python 3.14)" jobs, of "Mutation score" and of "Release Quality Gate".

| Job | Result |
|---|---|
| Unit tests, Python 3.10 to 3.14, on Linux and Windows (10 jobs) | All succeeded |
| Coverage and cross-checks, Python 3.12 and 3.14, on Linux and Windows (4 jobs) | All succeeded |
| Documents and evaluation results | Succeeded |
| Release packages, Linux and Windows (2 jobs) | Both succeeded |
| Same packages on Linux and Windows | Succeeded |
| Mutation score | **Cancelled** when it reached its limit of 240 minutes, at 23:51 UTC; no result |
| Release Quality Gate | **Failed**, because the mutation job was cancelled |

**Local and CI results are consistent.** The table compares the development machine's run on the code of `207c4c1` with the two Python 3.14 jobs of run 27:

| Check | Development machine (Windows 11, Python 3.14.11) | CI, Windows Server 2025, Python 3.14.10 | CI, Linux, Python 3.14.10 |
|---|---|---|---|
| Unit tests | 732, all pass | 732, all pass | 732, all pass |
| Branch coverage of the engine | 99%: 2,588 statements and 834 branches, 6 and 6 not covered | The same | The same |
| Hand-picked faults | 137 of 137 noticed | 137 of 137 | 137 of 137 |
| Statistics validation: comparisons, failures | 47,303, none | 47,303, none | 47,303, none |
| Cases decided by a third reference | 32 | 32 | 32 |
| Largest difference in each of the 35 rows | As given in the [validation record](../validation/m2-statistics-validation.md#results) | The same as on the development machine in all 35 rows | 16 of the 35 differ from Windows, all within their tolerances |

The development machine's full list of 35 rows for `207c4c1` was not kept. The rows were compared with its run of the closure code ([point 2](#2-m2-baseline-commit)), whose 32 added points changed no row, and with the rows printed in the validation record.

On Linux the engine's own values differ slightly from those on Windows. The 50-digit references are the same on every system, yet the largest difference of the chi-square upper tail from them is 2.19e-13 on Windows (10,000 degrees of freedom) and 1.07e-13 on Linux (100,000 degrees of freedom), for example. The engine computes with Python's `math` module, which uses each system's C library for elementary functions such as `exp` and `log`, and these can round differently in the last bit. Every difference is within the tolerance of 1e-12 against exact references and 1e-9 against SciPy, and the cases decided by a third reference are the same 32 on all three. This is why accuracy is stated as a tolerance, not as identical digits on every system.

**Mutation results: none.** The job "Mutation score" was cancelled by GitHub when it reached its limit of 240 minutes (D-88), so run 27 gave no mutation result. The Release Quality Gate requires every mandatory job to succeed (D-26) and failed for that reason alone: it listed the other five jobs it checks as successful. **So not every required job passed, and the gate did not pass.** No acceptance criterion was changed. The mutation scores of M2 and of the closure in [point 4](#4-mutation-results) rest on the development machine's runs; CI has not measured them.

**Root cause: not established.** The evidence gathered:

| Evidence | What it shows |
|---|---|
| The job's log | The step `run_mutation_tests.py --workers 4` started at 19:51:55 UTC and printed nothing until GitHub cancelled it at 23:51:55. The runner wrote its result only at the end, so the log cannot show how many mutants were done |
| The end of the log | GitHub ended three Python processes that were still running. If they were all that remained, three of the four shares had finished and one was still running. The log does not say which processes they were, so this is not established |
| Earlier runs | M1's 3,894 mutants took 38.3 minutes in CI run 26 and 27 minutes on the development machine, both on 4 workers: CI took 1.42 times as long. M2's 9,626 mutants took 39 minutes on 16 workers of the development machine, three times |
| Time of the suite | Each mutant runs the whole suite until its first failure. With the workbook packages, the suite took 2.89 s in run 26 (557 tests) and 6.12 s in run 27 (732 tests), on Python 3.14 on Linux |
| Estimates | D-88 expected 110 to 160 minutes by scaling the development machine's 39 minutes on 16 workers to 4 workers; that was not a measurement. Scaling M1's 38.3 minutes in CI by the number of mutants (2.47 times) and by the time of the suite (2.1 times) gives about 200 minutes. Run 27 took longer than either estimate, or stopped making progress |
| The runner | 4 processors and 16 GB of memory for the standard Linux runner of a public repository, by GitHub's documentation; the development machine has 24 cores and 31.5 GiB |
| Memory of the 81 mutants killed by timeout | Measured on the development machine on the files of `207c4c1` with [`measure_timeout_memory.py`](../validation/measure_timeout_memory.py) ([result](../validation/mutation-results/timeout-mutants-memory-207c4c1.json)). Within 30 s, 6 reached 4.6 to 6.7 GiB in one process: `**` mutants of `descriptive.py` and `exact_numbers.py` that compute ever larger integers. The other 75 stayed at most at 864 MiB in one process, against 807 MiB for the unmutated suite. Four such mutants at once would need more than the runner's 16 GB, but a slower processor computes less in 30 s. Whether the runner ran short of memory is not known |

Three explanations remain, and run 27's log cannot tell them apart: the run needs more than 240 minutes on the runner; one share stopped making progress, for example on one mutant; or mutants that build huge integers slowed every worker by memory pressure. **What was done:** `run_mutation_tests.py` now reports, every 10 minutes, how many mutants each share has finished, the memory available, the free swap and the load, with the lowest memory sampled every 5 seconds, and when each share finishes (D-101, commit `748bdb8`). The CI run on the commits that add these records shows which explanation holds. Workers, the limit per mutant, the job's limit, the score and its threshold are unchanged: raising a limit or changing what is measured, so that the gate passes before its failure is understood, would change a criterion after a failure. The remedy is the product owner's decision ([decision 8](#14-decisions-requiring-approval)).

The run's result is also recorded in point 11 of the [completion report](m2-completion-report.md#11-cross-platform-ci), in a commit that changes only that point. Draft pull request 5 remains a draft. `main` is still `7fdebb3` and the tag `v0.2.0` is still the annotated object `00ac97a` on commit `a66fd90`, checked on GitHub at 00:03 UTC on 2026-12-16; the pull request's head was still `207c4c1`, and `v0.2.0` is still the only release.

## 2. M2 baseline commit

**Proposed M2 baseline: commit [`50bcf70`](https://github.com/hbezverkov/stat-evidence-ai/commit/50bcf705ab7d200e3ea2107a51c929a11e4f9809)**, the code of M2 after the closure. It contains the engine, tests and validation scripts of M2 and the two changes of the closure: the K-40 refusal (D-90) and the gamma correction (D-96). The commits after it on the branch change only documents and the progress report of the mutation runner (D-101), which changes no result. The commit before it, `20ef543`, holds the same code, engine and tests, but is not proposed: two of its tests compare the [data quality report](data-quality-report.md) with the engine's codes, and they fail there because the report's update was committed after it. The package build, which runs the tests on the committed files, found this; `50bcf70` adds only that report. It is recorded without a tag, as D-68 recorded the M1 baseline `aaafd48`; the product owner confirms it with the M2 gate (decision 7 in [point 14](#14-decisions-requiring-approval)).

`207c4c1`, the commit of the completion report and of CI run 27, is not proposed as the baseline, because its engine still reported data connections and embedded objects instead of refusing them, and had the gamma defect of [point 5](#5-disposition-of-the-distribution-mutants).

What the baseline was checked with, on the development machine (Windows 11, Python 3.14.11) on 2026-12-15:

| Check | Result |
|---|---|
| Unit tests with openpyxl 3.1.5 and defusedxml 0.7.1, Python 3.14 | 744, all pass |
| Unit tests without them, Python 3.14 and Python 3.12 | 744 each, all pass, 51 workbook tests skipped |
| Branch coverage of the engine | 99%, against 2,596 statements and 832 branches; not covered: 4 statements and 4 branches, against 6 and 6 at `207c4c1`. The CI threshold is 95% |
| Hand-picked faults (`check_test_strength.py`) | 141 of 141 noticed, with openpyxl installed. The closure added 4 faults for the refusal (connections reported instead of refused, an embedded object under another name read, an OLE compound file not recognised, usual names in capitals read), rewrote 4 whose code the refusal changed, and replaced 1 whose behaviour no longer exists: a part found twice was reported twice, and is now refused |
| Statistics validation (`validate_statistics.py`) | 47,454 comparisons, no failure, 51.7 s; 32 cases decided by a third reference. The largest difference of each row is that of `207c4c1`, except the chi-square lower tail against the 50-digit references: 8.29e-14 at one of the 48 points of D-96, against 6.80e-14 |
| Special functions (`check_special_functions.py`, new) | Gamma: 252 points, largest relative difference 2.95e-14; 51 more far below the centre, 1.77e-13. Beta: 891 points, 1.92e-13. Threshold 1e-12 |
| Range of the gamma defect (`assess_gamma_defect.py`, new) | Largest relative difference 1.77e-13 for a from 10 to 500 down to the smallest doubles; no chi-square quantile refused. On the engine of `207c4c1`, see [point 5](#5-disposition-of-the-distribution-mutants) |
| Cross-checks of v0.2.0 (`validate_engine.py`) | Exit 0 |
| Mutation analysis of the whole engine | See [point 4](#4-mutation-results) |
| Release packages (`tools/build_packages.py`) | Built from the commit and verified, with its tests run on the committed files: `stat-evidence-ai-v0.2.0.zip`, SHA-256 `ae2af30b0d79680ad57058310344e2c7c0b7c6536f88af9b76d25d5615756be8`, and `statistical-evidence-skill-v0.2.0.zip`, SHA-256 `831f0dc53805324d78256c1543ddf3c04457a8e2b6e7b0db6ab650415d9c4f4c`. They keep the name v0.2.0 because the engine's version is raised only for a release. Built from `20ef543`, the build stopped on the two failing tests |

CI repeats these checks on the push of the closure commits. Its result was not known when this report was written, and is given in the completion message of the closure.

## 3. Completion report status

The completion report had one unresolved point: point 11 said "CI result: to be added after the push". It is filled with the result of run 27, which did not pass ([point 1](#1-ci-run-27)), in a commit that changes only that point, as the report promised. No other placeholder exists in it (checked by searching for "to be added", "TODO", "TBD", "placeholder" and "pending"; the one match of "pending" is a value of the synthetic data).

The completion report is otherwise unchanged. A note at its top points here, because the closure changed four of its results:

| Point of the completion report | What it says | What is true after the closure |
|---|---|---|
| 9. Test results | 732 tests; 137 hand-picked faults | 744 tests; 141 hand-picked faults, all noticed |
| 10. Mutation results | 73 unexplained survivors, raw 97.05%, adjusted 99.22% | Disposed of by risk in [point 5](#5-disposition-of-the-distribution-mutants); new counts in [point 4](#4-mutation-results) |
| 12. Performance | The workbook refusal of about 11 s is the time of the engine's scan of the worksheet | The scan is about 4.7 s of it; openpyxl's search for the worksheet's size takes the rest ([point 7](#7-performance-criteria-and-results)) |
| 14. K-40 status | Data connections and embedded objects reported with a finding | Refused ([point 6](#6-k-40-status)) |

## 4. Mutation results

Raw scores count every surviving mutant against the engine. Adjusted scores leave out the survivors that `equivalent_mutants.json` documents, each with an argument that the developer wrote and nobody else has reviewed ([D-94](#14-decisions-requiring-approval)). The adjusted score is not evidence of perfect software quality. Every report is kept unchanged in [`docs/validation/mutation-results/`](../validation/mutation-results/), and the [mutation records](../validation/mutation-records.md) keep the six kinds of result apart.

| Run | Code | Mutants | Killed (by timeout) | Survived | Documented | Unexplained | Raw | Adjusted |
|---|---|---|---|---|---|---|---|---|
| Final M2 run, development machine, 16 workers | `207c4c1` | 9,624 | 9,340 (81) | 284 | 211 | 73 | 97.05% | 99.22% |
| The three modules changed for K-40 | Closure, before the gamma fix | 702 | 672 | 30 | 29 | 1 | 95.73% | 99.85% |
| CI run 27, 4 workers | `207c4c1` | No result: stopped by the job's limit of 240 minutes ([point 1](#1-ci-run-27)) | – | – | – | – | – | – |
| Full run at the closure, development machine, 16 workers | `50bcf70` | 9,626 | 9,348 (81) | 278 | 211 | 67 | 97.11% | 99.29% |

The closure run has 2 more mutants than the final M2 run, from the code changed for K-40 and D-96: 11 more in `distributions.py` and 7 more in `workbook_check.py`, 15 fewer in `workbook_archive.py` and 1 fewer in `data_quality.py`. Its adjusted score is above the threshold of 85%, and no entry of `equivalent_mutants.json` is stale. Its engine is that of the proposed baseline. Its tests are those of the baseline except two tests of `test_distributions.py` for D-96, extended and added after the run started. The 67 survivors were applied again and run against those tests, and none is killed ([raw results](../validation/mutation-records.md#raw-results)), so the counts are those of the baseline. The run is kept as [`closure-full-run.json`](../validation/mutation-results/closure-full-run.json).

The documented survivors of the closure run, by category: 186 equivalent, 7 platform-dependent and 18 nonfunctional, 211 survivors matched by the 203 entries. The categories are new at the closure: each entry of `equivalent_mutants.json` now says whether it is `equivalent`, `platform_dependent` or `nonfunctional`, and `run_mutation_tests.py` refuses an entry without one.

**The six records** that the product owner asked for:

| Record | At the closure |
|---|---|
| Equivalent mutants | 178 entries, unchanged in number; nothing added for the distributions |
| Tolerance-level numerical differences | 32 of the 73 survivors of the distributions: 27 by at most 4.5e-13 on 11,410 calls, 5 by at most 3.2e-14 exactly at their thresholds. All 32 survive the closure run |
| Timeout-based kills | 81 in the final M2 run; 81 in the closure run, two of them different (see nonfunctional differences). Of the 81 of the final run, 6 use 4.6 to 6.7 GiB of memory within 30 s ([point 1](#1-ci-run-27)) |
| Unexplained survivors | 73 in the final M2 run; 67 in the closure run: 66 in `distributions.py` and `shift += shift ** 2` in `exact_numbers.py` |
| Nonfunctional differences | 18 documented (read sizes), and 2 that change only the time, near the limit of 30 s: mutant 46 of `distributions.py` (14 to 17 s instead of 0.01 s) and `shift += shift ** 2` of `exact_numbers.py` (the test suite in 26.9 s instead of 6.4 s, the same square roots). Each survived one full run and was killed by timeout in the other |
| Platform-dependent equivalence arguments | 7 entries, which rely on CPython; 9 more `is` arguments hold in any Python |

## 5. Disposition of the distribution mutants

The final M2 run left 73 survivors without an explanation, all in `distributions.py`. None was accepted or dismissed automatically, and no equivalence argument was added. Each was run in its own copy of the engine on 11,410 calls: every point of the validated grid, and points on both sides of every switch of method that a mutant moves. The [mutation records](../validation/mutation-records.md#unexplained-survivors-of-distributionspy) list all 73 with what each changed (D-96).

**What was found:**

- **No mutant changed a test decision** at 0.1, 0.05, 0.01 or 0.001.
- **A defect in the engine itself, larger than first measured.** Three mutants of the switch to Stirling's series changed results by up to 8.2e-10. The cause was in the unchanged engine: for a shape parameter a of 10 or more, the gamma function's factor was formed from 1 + (x − a) / a, which loses digits far below a. Only the chi-square distribution uses that function, outside the validated grid. I first measured the defect as up to 2e-9 where the lower tail is below about 1e-30. That was only the largest difference on the points I had measured. A mutant that survived the full run at the closure ([point 4](#4-mutation-results)) showed more, and a new scan, `assess_gamma_defect.py`, measured the engine of `207c4c1`:
  - The lower tail's relative difference exceeded 1e-12 from χ² / ν = 1e-4 and reached 2.9e3.
  - From χ² / ν = 1e-17, for 20 to 30 degrees of freedom, the engine raised `ValueError`, which the interface returned as an `invalid_option` refusal with a meaningless message.
  - The search for a quantile passes through such arguments, so every chi-square quantile of a probability of 1e-9 or less was refused with 20 degrees of freedom, and of 1e-72 or less with 100.
  - No affected tail is above about 1e-26, so no test decision was affected. No distribution is in any release.

  **Corrected and now checked over that range:** the scan finds no difference above 1.77e-13 and no refused quantile; 48 grid points fail or stop the validation on the old code and pass on the new; the reference check in CI adds 51 gamma points far below the centre to its 252 gamma and 891 beta points; two tests check 36 tails and 12 quantiles there ([validation record](../validation/m2-statistics-validation.md#far-below-the-centre-of-the-gamma-function-d-96), K-45).
- **Seven mutants make the engine refuse, not err.** They break the stopping test of the beta continued fraction, which then raises `ConvergenceError` for t quantiles with half a degree of freedom. A new test kills all seven.

**By the eight classes the product owner named:**

| Class | Mutants | High risk | Disposition |
|---|---|---|---|
| Potentially incorrect probability, p-value or confidence interval | None beyond 1e-12 after the correction | 3, which exposed the defect | The engine is corrected; the 3 mutants still survive because both sides of the switch now agree within 1.7e-13 |
| Incorrect hypothesis-test decision | None observed | None | – |
| Numerical instability | 15: the guards of the continued fractions against a denominator near zero | None | No call reached a value below 1e-300, where the guards act. Rationale, residual risk and review requirement recorded |
| Extreme-tail behaviour | 8: the 3 above and 5 far-tail switches of D-89 | 3, corrected | The 5 differ by at most 3.2e-14, exactly at their thresholds |
| Convergence failure | 18: iteration limits, digits and stopping tests | 14 | 7 killed by the new test; 7 made no difference on any call; on reaching a limit the engine refuses with `ConvergenceError` and never returns an unconverged value, now tested for both functions |
| Incorrect boundary behaviour | 25: which method runs on each side of a switch, and the tie rule of the binomial quantile | None | Both methods are valid near a switch and agree within 1.9e-13; accuracy is claimed only on the tested grid (D-89), and both sides of the switches are now checked in CI |
| Performance-only impact | 1: mutant 46 | None | Same quantiles, 14 to 17 s instead of 0.01 to 0.02 s; killed by timeout in the closure run. A host needs a time limit (K-36) |
| Negligible difference within a justified tolerance | 6: when a series stops | None | 2 within 4.5e-13, 4 no difference |

**One survivor is new at the closure.** The full run at the closure has 66 unexplained survivors in `distributions.py`: 65 of the 73, and a mutant that starts the search for a chi-square or F quantile at −1 instead of 0. It gives the same quantiles, because every argument up to 0 has the same tails, but its search passes through arguments near 1e-154. The final M2 run had killed it only because the old engine raised `ValueError` there: that is how the larger size of the defect came to light. It is classed as incorrect boundary behaviour, lower risk, and is not documented as equivalent.

The lower-risk mutants each have a rationale, a residual risk and a review requirement in the records. All of them, and the correction, are part of the independent review of D-94. The effort was bounded: a mutant that made no observed difference was not chased further.

### D-89 tests

D-89 is confirmed within its verification conditions (D-97). Its claim stays limited to the 29 points far in the tails and the tested grid. The tests below cover the nine points the product owner listed, all in `tests/test_distributions.py`:

| Point | Tests |
|---|---|
| Nonzero probabilities at extreme inputs | `FarTails.test_t_far_out`, `test_chi_square_near_zero`, `test_f_far_out_and_near_zero`: closed forms beyond the switches, down to the smallest doubles |
| Intermediate overflow and underflow | `FarTails.test_the_far_tails_continue_the_computed_ones`: just before each switch the usual formula still works, and beyond it the series term takes over where t² or x / 2 would leave the doubles |
| Extreme degrees of freedom | `ClosedForms.test_f_with_two_degrees_of_freedom_against_a_million`, `test_chi_square_with_twenty_thousand_degrees_of_freedom`, `test_chi_square_far_below_its_centre`; `ShapeOfTheTails` with 0.5 to 1,000,000 degrees of freedom |
| Quantiles near floating-point limits | `Quantiles.test_quantiles_fall_on_the_grid_of_the_smallest_doubles`, `test_quantiles_near_the_largest_double_are_symmetric`, `test_a_quantile_within_the_last_step_of_the_doubles_is_returned`; `FarTails.test_quantiles_far_out`; `ClosedForms.test_chi_square_quantiles_far_below_its_centre` (probabilities down to 1e-250) |
| Unrepresentable results | `Quantiles.test_a_quantile_beyond_the_largest_double_is_refused`; `Requests.test_extreme_values_have_their_limits_and_infinite_ones_are_refused` |
| Zero, underflow and undefined kept apart | `Requests.test_outside_the_support_the_tails_are_zero_and_one`; `FarTails.test_the_far_tails_continue_the_computed_ones` and `ClosedForms.test_chi_square_far_below_its_centre`, where a value below the smallest double is 0; `Requests.test_parameters_are_checked`, where an undefined request is refused rather than given a number |
| Monotonicity | `ShapeOfTheTails.test_points_a_billionth_apart_never_step_back` (no step back at all), `test_neighbouring_doubles_step_back_by_less_than_the_accuracy` (largest measured 9.6e-14, limit 1e-12), `test_binomial_tails_move_one_way_and_sum_to_one` |
| Probability bounds | Every point of `ShapeOfTheTails` is checked to lie in [0, 1]; the binomial probabilities too |
| Convergence behaviour | `Requests.test_a_continued_fraction_that_does_not_converge_is_refused`, `test_the_series_and_continued_fraction_of_the_gamma_function_are_refused_when_they_do_not_converge`; `Quantiles.test_quantiles_with_half_a_degree_of_freedom_are_found` |

Strict monotonicity between neighbouring doubles does not hold at the switches: a scan of 1,634 points found 30 steps back, all between adjacent doubles and at most 9.58e-14 in relative terms. The tests state what does hold.

## 6. K-40 status

**Refused, as authorized (D-90).** A workbook that declares a data connection (connections, query tables) or an embedded object (OLE objects, embedded packages, ActiveX controls) is refused before its worksheet is read, with `workbook_with_data_connections` or `workbook_with_embedded_objects`, as macros and external links already were. Nothing is opened.

Detection does not rely on file names. Four checks run, and any one refuses:

1. **Declarations:** the content types and every list of relationships, whatever its name, compared without regard to letter case, in the Transitional, Strict and Microsoft forms of the types. A list that is not well formed is refused, since it could hide a declaration.
2. **Usual part names** in any letter case, such as `xl/embeddings/` or `XL/CONNECTIONS.XML`.
3. **Archive structure:** the first bytes of every part. An OLE compound file or a ZIP package is an embedded object under any name, declared or not.
4. **Unreadable parts:** a part that cannot be read to check its first bytes is refused.

**Adversarial fixtures**, built by hand in `tests/test_workbook_reading.py: ConnectionsAndObjects` and `tests/test_data_quality.py: RefusedFiles`: connections, OLE objects, packages and ActiveX controls declared for parts with names Excel would not use; declarations in Strict form, in capitals, by file extension, and in lists of relationships in any folder or under any name; usual part names in capitals; OLE and ZIP content under neutral names and declared nowhere; a part that cannot be read; and the check that the worksheet is never read. The [security record](security-verification.md#not-verified) names each test.

**Limitations that remain:**

- A kind of declaration that the engine's list does not name, such as one Microsoft adds later, is found only by a usual name or by its first bytes.
- An embedded object in a binary form that is neither OLE nor ZIP is not found. It is never opened.
- Hyperlinks, linked pictures and paths recorded in parts are not refused or reported; nothing follows them.
- A part that nothing declares and that does not start as a container is not found; Excel reaches parts only through their relationships.
- No fixture was saved by Excel with a real connection or object; the checks rest on the published types.

**The engine is not ready for unrestricted public file uploads.** These checks make it refuse more workbooks. They are not a review of every attack on a file parser: no penetration test or fuzzing campaign has been done, and a hosted service needs the controls in [point 7](#7-performance-criteria-and-results).

## 7. Performance criteria and results

The four criteria below are proposals in [performance](performance.md#recommended-acceptance-criteria), not criteria in force. Their wording is quoted exactly, unchanged, and no new criterion is proposed (D-99).

**Environment of every measurement:** Intel Core Ultra 7 270K Plus (24 cores), 31.5 GiB of memory, Windows 11 Pro, Python 3.14.11, openpyxl 3.1.5 and defusedxml 0.7.1; synthetic files with a fixed seed, written by `docs/validation/measure_profile.py`; each file profiled in a fresh process. Peak memory includes the interpreter's 22 MiB. Other work ran on the machine during some runs, so times are an upper range, not a benchmark.

**Supported input dimensions:** files up to `max_bytes` 25 MiB, with at most 1,000 columns, 500,000 records and 2,000,000 cells. Workbooks also within 10,000 archive entries, 500 MiB decompressed, a compression ratio of 200, 64 MiB for a part read whole and 500,000 elements in such parts. The measured kinds reach these limits: tables of about 2,000,000 cells as 499,999 × 4, 290,000 × 4, 1,999 × 1,000 and 249,999 × 8, and the eight kinds of the M2 analysis.

### Criterion 1

> **Memory regression.** For every kind in the measuring script, the peak memory of a change must not exceed that of the last release by more than the run-to-run spread measured on the same machine (here at most 2 MiB), unless the change explains the increase. Memory is stable enough for this; time is not.

| | |
|---|---|
| Rationale | A host sizes its processes by the peak memory. A change that raises it silently could make a host refuse or end analyses it handled before |
| Measurement | Run the measuring script for every kind with the release's engine and with the change's, in one session on one machine; compare peaks |
| Existing results | No release has the profile or the analysis: v0.2.0 is the last release. M1 and M2 engines, same session: every peak within the run-to-run spread. For one file, a styles part of 499,900 elements, the spread was 3 MiB (344 to 348 MiB), wider than the 2 MiB that the criterion gives as the example |
| Status | **Not yet applicable**: no release baseline exists. No regression found between M1 and M2 |
| Limitations | One machine. The spread is per file and per machine; the 2 MiB in the wording is an observation, not a constant |
| For a hosted service | A host would size memory from these peaks plus its own overhead, up to 514 MiB measured here, and enforce a limit outside the engine |

### Criterion 2

> **Refusals stay cheap.** Each file beyond a limit is refused in under a second with a peak near the interpreter's own memory. All refusals measured here met this.

The last sentence was true of the refusals measured in M1, where it was written, and is false since M2. The record keeps the wording and adds a correction beneath it.

| | |
|---|---|
| Rationale | A refusal protects the host. If refusing a file costs as much as reading it, a file built to be refused can still exhaust the host |
| Measurement | Profile files just beyond each limit with the measuring script; record time and peak |
| Existing results | M1's refusals: under a second, about 50 MiB, for example 0.3 s and 48 MiB for a styles part over the element limit, 0.9 s and 49 MiB for one string too many. M2: a CSV file just over the cell limit, 0.27 to 0.32 s but 190 to 192 MiB; a workbook just over it, 8.9 to 11.5 s at 79 MiB |
| Status | **Not met** by these two refusals |
| Root cause of the slow workbook refusal | The cell limit is applied after openpyxl has loaded the workbook. Loading reads the 100 MB worksheet twice: the engine's scan counts the cells (4.7 s), and openpyxl searches for the worksheet's size (4.1 to 6.5 s). An experiment that applied the limit as soon as the scan ends refused the file in 4.44 to 4.47 s, still not under a second; it was not kept, because it would refuse a workbook whose other worksheet is large ([investigation](performance.md#why-the-workbook-refusal-takes-about-11-seconds)) |
| Root cause of the CSV refusal's memory | The records parsed before the limit is passed stay in memory until the refusal |
| Limitations | One file of each kind, at its limit; a file far over the limit is refused sooner |
| For a hosted service | Refuse uploads above `max_bytes` before they reach the engine, run each analysis in its own process with a memory and a time limit, and expect a refused workbook to take seconds |

### Criterion 3

> **Time is compared, not targeted.** Times are compared with the last release as the median of several runs made one after the other, and a slowdown is reported only when it exceeds the spread of those runs. A fixed time target needs the file sizes and waiting times of real users, and no such data exists yet.

| | |
|---|---|
| Rationale | Users wait for results, but without real users' file sizes and tolerance for waiting, any fixed target would be invented |
| Measurement | Several runs of the measuring script one after the other, release and change on the same machine; compare medians |
| Existing results | Profiles at the cell limit: CSV 7 to 10 s, workbooks 15 to 28 s, the slowest 45 s. Analyses: 0.01 s for 100 records, under 0.7 s for 10,000, 13.6 to 48.8 s at the cell limit. One distribution value: at most 9.3 ms. Times of the same file varied by up to 55% |
| Status | **Not yet applicable**: no release baseline exists |
| Limitations | The spread is large, so only large slowdowns can be detected; times on other hardware are not known |
| For a hosted service | Time limits must be set from measurements on the host's own hardware; one analysis uses one processor core |

### Criterion 4

> **The script is the reference.** Measurements for a release are made with `docs/validation/measure_profile.py` and recorded with the machine they ran on.

| | |
|---|---|
| Rationale | Results that cannot be repeated cannot be compared |
| Measurement | The script itself; each record names the machine, Python and packages |
| Existing results | Every recorded measurement of M1 and M2 was made this way. The experiment of the closure ran on a temporary change of the engine that was not kept, and is labelled as an experiment |
| Status | **Met** |
| Limitations | The script measures one process on one machine; it does not measure concurrency or a host's overhead |
| For a hosted service | The host should run the same script on its hardware before setting limits |

## 8. XML and JSON feasibility

Approved as planned product extensions with the product owner's minimum scope (D-92). [The assessment](xml-json-ingestion-assessment.md#approved-scope-and-proposed-milestone) maps every point of that scope to a design. **Every point is feasible with Python's standard library; no new package is needed.** Not implemented.

- **XML:** expat with every document type declaration refused; a record element named by namespace and local name; fields from child elements or attributes; identifiers, units and timestamps kept as written; mixed content and ambiguous structures refused with a reason.
- **JSON:** arrays of records at a declared key path; nested values only through explicit key paths; JSON Lines; an absent key, `null` and an empty string kept apart; duplicate keys detected; numbers kept as written, and `NaN`, `Infinity` and numbers beyond a double refused or reported.
- **Both:** the mapped table passes through the existing data quality profile and the same internal representation; limits on size, depth, elements, keys and text, checked while parsing; nothing flattened silently; no external resource followed; data quality contract 1.1.0.

**Proposed milestone M3X**, after M3 and before the v0.3.0 release, subject to the effort review: 10 to 17 engineering days for both formats, or 4 to 7 for JSON and JSON Lines first with XML later. The main risks are a wider attack surface just before a release and a mapping that is wrong without any sign in the data.

## 9. ADR-17 proposal

ADR-17 is approved in principle (D-95). [Three reporting modes](architecture.md#reporting-modes-proposed) are proposed; none is implemented.

| | Privacy-preserving (proposed default) | Standard analytical | Detailed local analysis |
|---|---|---|---|
| Category labels | Withheld; categories shown by rank and count | Shown only for the columns the caller authorizes | As standard |
| Groups smaller than k = 10 | Withheld, with a second group withheld when one alone could be found by subtraction | Shown, flagged `small_group` | Shown, flagged |
| Values of single records (minimum, maximum, modes, outliers, percentiles from fewer than k values) | Withheld | Shown | Shown, with record numbers |
| Identifier values | Never | Never | Only for a named, authorized column |
| `local_only` | false | false | true |

**Contract:** a `disclosure` object in the exploration report with the mode, the authorized columns, k, `local_only`, and every withheld item with its reason (`label_not_authorized`, `small_group`, `complementary`, `individual_value`, `identifier`). A withheld value is `null`. Shown values keep their exact values in every mode: nothing is rounded, perturbed or recomputed.

**Defaults:** privacy-preserving at every entry point; declaring a column's role does not authorize its labels; in the skill, Claude asks before authorizing. k = 10 is a policy choice, not a statistical or regulatory threshold.

**Limitations:** withholding small groups is not anonymization; the engine cannot tell whether a label is personal data; `local_only` is a label, not a control, and the engine itself sends nothing anywhere; short planted instructions in labels are not caught. Every dataset is treated as untrusted in every mode. **Effort:** 1.5 to 3 days, proposed as E11 of M3.

## 10. claude.ai test

Approved with the existing subscription, no paid API (D-100). The two prompts are in [claude-ai-check.md](claude-ai-check.md#what-only-claudeai-can-show) and are repeated in the completion message of the closure, so that they can be used without opening this repository.

| | |
|---|---|
| Archive commit | [`50bcf70`](https://github.com/hbezverkov/stat-evidence-ai/commit/50bcf705ab7d200e3ea2107a51c929a11e4f9809), the proposed M2 baseline |
| Archive location | `https://github.com/hbezverkov/stat-evidence-ai/archive/50bcf705ab7d200e3ea2107a51c929a11e4f9809.zip`, downloaded from GitHub. The script prints the commit recorded in the ZIP, which must be this one |
| Expected results | The [expected values](claude-ai-check.md#expected-values), reproduced on a `git archive` of this commit with the top folder that GitHub's ZIP has: the script printed the commit `50bcf705ab7d200e3ea2107a51c929a11e4f9809` and every expected value, once with Python 3.14.11 alone and once with openpyxl 3.1.5 and defusedxml 0.7.1 |
| Acceptance checklist | The six checks of the answer to step 4, in [claude-ai-check.md](claude-ai-check.md#expected-values) |
| Unexpected results | Record them as they are, with the date and the model that claude.ai shows; do not send a message again to get a better answer (D-85). Send the output to the developer, who records it under Result and investigates the cause before anything is changed |

## 11. Remaining risks

The full list is the [risk register](risk-register.md). These matter most at the M2 gate:

| Risk | What remains |
|---|---|
| The mutation job in CI (K-46, D-101) | Run 27's job was stopped by its limit of 240 minutes, and the cause is not established. Until a run finishes, the Release Quality Gate cannot pass and CI has not measured the mutation score of M2 |
| Unreviewed arguments and dispositions (D-94) | 203 equivalence arguments, the disposition of the 73 survivors and of the 2 survivors new at the closure, and the correction of D-96 were made by the developer; no independent review has been made |
| Accuracy outside the tested points (K-45, D-89) | The validation is a finite sample. The closure found a defect outside the earlier grid, first understated its size, and found the full size only through a mutant; more defects may exist elsewhere outside the grid |
| Labels in exploration reports (K-43) | Until the ADR-17 modes are built, a declared category or outcome column shows its labels |
| Hosting (K-20, K-36) | No time limit inside the engine; refusals that take seconds or 190 MiB; not ready for unrestricted public uploads |
| Active content in workbooks (K-40) | The limits listed in point 6 |
| Prompt injection and personal data in the AI layer (K-22, K-23) | Short planted instructions are not flagged; in claude.ai the user has already shared the file with Claude |
| The claude.ai sandbox (K-25) | Whether it has openpyxl and defusedxml is unknown until part 1 of the check is run |
| A successful profile read as correct data (K-28) | The AI layer must pass the limits on; not yet tested with users |
| Platform differences (K-42) | Seven test arguments rely on CPython; results differ between systems in the last bits, within tolerance (point 1) |
| Sources (K-33) | Each method's cited section must be read by a person before the method ships |

## 12. Proposed M3 scope

Not implemented. The [M3 scope proposal](m3-scope-proposal.md) gives the methods, references, dependencies, verification, effort and risks. In summary:

**Essential:** a t interval for one mean (E1); the one-sample t test (E2); Welch's test and interval for two independent means (E3); the paired t test and interval (E4); the exact binomial and score tests for one proportion, with the existing Wilson interval (E5); effect sizes on the scale of the data with intervals (E6); a list of assumptions with what the engine checked and what only the user can confirm (E7); reason codes for insufficient data (E8); an `inference` contract 1.0.0 with traceability to the method, the data quality findings and the user's decisions (E9); a count of the tests in a request with an optional Bonferroni adjustment (E10); and the ADR-17 modes, if approved (E11).

**Stretch:** the pooled t test, standardized effect sizes, Holm's adjustment, the exact Clopper–Pearson interval, intervals for ratios of proportions, bootstrap and randomization methods, and Poisson (S1 to S7).

The references are NIST/SEMATECH e-Handbook sections 1.3.5.2, 1.3.5.3, 7.2.2, 7.2.4, 7.2.4.1, 7.3.1, 7.4.7 and 7.4.7.3, and chapters 16, 19, 20 and 21 of Introduction to Modern Statistics, checked by opening them on 2026-12-15. No source has been checked yet for S2, S3 and S5. The engine stays on the standard library: Welch's test needs t quantiles at fractional degrees of freedom, which the validation grid must gain first (D-91).

## 13. Remaining effort

Engineering days, Claude-assisted, with about ±50% uncertainty; judgements, not measurements. M2 was not timed against its estimate.

| Work | Days |
|---|---|
| M3, essential scope with E11 | 7.5 to 12.5 (6 to 9.5 without E11) |
| M3 stretch, if chosen | 3 to 5 more |
| M3X, both formats | 10 to 17 (4 to 7 for JSON and JSON Lines first) |
| M4, M5 and M6, from the [milestone estimates](product-requirements.md#estimated-development-costs) | 3 to 5 each, 9 to 15 together |
| A remedy for the mutation job in CI (decision 8), once its cause is known | 0.5 to 2 |
| **Total to the v0.3.0 release, without stretch** | **27 to 46.5** with both formats and E11; 19.5 to 33.5 with JSON first and without E11 |

The independent review of D-94 is not included: its effort and cost depend on who carries it out. The product owner's time: 3 to 5 hours for M3, about 30 minutes for the claude.ai check, and the later reviews and the acceptance test of the milestone estimates. No expense is needed for any of this; a paid review or a paid benchmark would need approval first.

## 14. Decisions requiring approval

The product owner decides; each recommendation is engineering's. They are also the [open decisions](../decision-log.md#open-decisions) of the decision log.

1. **M3X:** after the effort review, build JSON and XML, or JSON first. *Recommended:* JSON and JSON Lines first, XML in a later milestone, to keep the release closer.
2. **ADR-17 modes:** approve the three modes, the privacy-preserving default and k = 10, or change them. *Recommended:* approve, as E11 of M3.
3. **Independent review (D-94):** who reviews the equivalence arguments, the survivors and the high-risk implementations, and whether it may cost anything. *Recommended:* a person with expertise in statistical computing before the release; an AI review only as additional, labelled evidence.
4. **Performance criteria:** adopt, change or reject the four proposals, and choose a remedy, or none, for the two refusals that do not meet criterion 2. *Recommended:* adopt them as worded; decide the remedy before any hosted service.
5. **Smaller benchmark:** whether to run the [lower-cost design](../benchmark-proposal.md#lower-cost-design), and who writes its cases. Not needed for M3.
6. **OpenStax permission:** whether to ask (D-02). Not needed for M3.
7. **M2 gate:** accept M2 with the closure, confirm the baseline of point 2, and approve M3 with the essential scope, with or without E10 and E11. *Recommended:* accept M2 once a CI run on the baseline's engine and tests has completed the mutation job and passed the Release Quality Gate (decision 8), and approve the essential scope with both. Run 27 did not pass the gate.
8. **Mutation job in CI:** once the progress report of the next run shows why run 27 did not finish (D-101), choose a remedy: raise the job's limit to 360 minutes, GitHub's maximum for a job on a hosted runner, which helps only if the run is slow but steady; split the job into four jobs, one per share, each with its own limit, which changes the gate's list of jobs but no branch rule, since only the gate is required (D-26); stop a test run above a memory limit, which counts such a mutant as killed, as a timeout does, and so changes the measurement; or run only the tests of the mutated module, which would no longer run the whole suite against each mutant. *Recommended:* decide after reading that report. If the run is slow but steady, split the job, which keeps the measurement unchanged; if one share stalls, find the mutant first; if memory runs short, a memory limit per test run, approved as a change to the measurement.

## 15. Closure verification

After reading this report, the product owner authorized closure and verification infrastructure activities on 2026-12-15, in eleven points; M3 development stays unauthorized. This section answers them. Sections 1 to 14 are kept as written; where a later result changes one of them, it is said here.

### 15.1 CI run 28

Run 28 of "Python tests" ([49690522276](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49690522276)) ran on commit `e5674ed` from 01:11:54 UTC on 2026-12-16. Outside `docs/`, that commit is identical to the baseline `50bcf70`: the engine, the skill, the tests, the requirements and the workflow are the baseline's (15.2). Its jobs and the full log of "Mutation score" were read on GitHub.

| Job | Result | Minutes |
|---|---|---|
| Unit tests, Python 3.10 to 3.14, on Linux and Windows (10 jobs) | All succeeded | 0.3 to 1.3 each |
| Coverage and cross-checks, Python 3.12 and 3.14, on Linux and Windows (4 jobs) | All succeeded | 8.3 to 12.1 each |
| Documents and evaluation results | Succeeded | 0.1 |
| Release packages, Linux and Windows (2 jobs) | Both succeeded | 0.2 and 0.6 |
| Same packages on Linux and Windows | Succeeded | 0.1 |
| Mutation score | **Succeeded**, from 01:11:57 to 03:32:14 UTC | 140.3 |
| Release Quality Gate | **Succeeded** | 0.1 |

The 20 jobs took 187.0 runner minutes, 161.7 on Linux and 25.3 on Windows, or 199 with each job rounded up to a whole minute; run 27 took 290.2. Standard runners are free for a public repository: the billing page showed $0 billable for Actions in December 2026, checked before the push of this section.

**Mutation results.** Run 28 is the first CI run to measure the mutation score of M2:

| | CI run 28, 4 workers | Closure run, development machine, 16 workers ([point 4](#4-mutation-results)) |
|---|---|---|
| Mutants | 9,626 | 9,626 |
| Killed | 9,349 | 9,348 |
| Of them, by timeout | 82 | 81 |
| Surviving | 277 | 278 |
| Documented in the equivalence records | 211: 186 equivalent, 18 nonfunctional, 7 platform-dependent | 211 |
| Unexplained survivors | 66, all in `distributions.py` | 67 |
| Stale equivalence records | 0 | 0 |
| Raw score | 97.12% | 97.11% |
| Adjusted score; threshold 85% | 99.30% | 99.29% |

One mutant differs: `shift += shift ** 2` in `exact_numbers.py`, killed by timeout here and a survivor in the closure run. It is one of the two mutants recorded as changing only the time the tests take, close to the limit ([mutation records](../validation/mutation-records.md)). Every other unexplained survivor and kill by timeout is the same mutant in both. The kills by timeout: `distributions.py` 58, `descriptive.py` 14, `proportions.py` 3, `comparison.py` 2, `exact_numbers.py` 2, `workbook_reader.py` 2, `workbook_sheet.py` 1.

**Progress.** The report that D-101 added, copied from the log. Memory and swap in GiB; "lowest" is the lowest of the samples taken every 5 seconds since the previous report:

| Minutes | Mutants finished, shares 0 to 3 | All | In these 10 minutes | Memory available; lowest | Swap free, of 3.0 | Load over 1, 5 and 15 minutes |
|---|---|---|---|---|---|---|
| 10 | 179, 161, 138, 144 | 622 | 622 | 14.2; 12.1 | 3.0 | 5.3, 4.8, 2.6 |
| 20 | 337, 345, 311, 297 | 1,290 | 668 | 14.2; 14.1 | 3.0 | 5.9, 5.4, 4.0 |
| 30 | 484, 527, 463, 465 | 1,939 | 649 | 14.2; 12.1 | 3.0 | 5.2, 5.4, 4.7 |
| 40 | 653, 703, 629, 627 | 2,612 | 673 | 14.2; 14.1 | 3.0 | 5.7, 5.3, 4.9 |
| 50 | 842, 881, 819, 803 | 3,345 | 733 | 14.2; 14.1 | 3.0 | 5.3, 5.3, 5.1 |
| 60 | 1,027, 1,048, 1,012, 964 | 4,051 | 706 | 14.2; 12.5 | 3.0 | 5.0, 5.2, 5.2 |
| 70 | 1,189, 1,224, 1,180, 1,161 | 4,754 | 703 | 14.2; 14.1 | 3.0 | 5.5, 5.3, 5.2 |
| 80 | 1,367, 1,394, 1,360, 1,343 | 5,464 | 710 | 14.1; 14.1 | 3.0 | 5.3, 5.4, 5.3 |
| 90 | 1,542, 1,555, 1,541, 1,522 | 6,160 | 696 | 14.1; 14.1 | 3.0 | 5.8, 5.7, 5.5 |
| 100 | 1,732, 1,732, 1,710, 1,700 | 6,874 | 714 | 14.1; 14.1 | 3.0 | 5.6, 5.3, 5.4 |
| 110 | 1,914, 1,921, 1,911, 1,890 | 7,636 | 762 | 14.1; 14.1 | 3.0 | 5.1, 5.4, 5.4 |
| 120 | 2,095, 2,090, 2,096, 2,061 | 8,342 | 706 | 14.1; 14.1 | 3.0 | 5.4, 5.4, 5.4 |
| 130 | 2,273, 2,254, 2,256, 2,241 | 9,024 | 682 | 14.1; 11.7 | 3.0 | 5.4, 5.3, 5.3 |
| 137.5 to 140.0 | Shares 0, 2, 1 and 3 finished at 137.5, 138.0, 138.8 and 140.0 minutes, with 2,407, 2,406, 2,407 and 2,406 | 9,626 | | | | |

**The eight questions.** *Measured* is read from the log; *inferred* is reasoned from those measurements; *not established* has no measurement behind it.

| Question | Measured in run 28 | Conclusion |
|---|---|---|
| Overall execution time | 140.0 minutes for the step and 140.3 for the job, of a limit of 240; 622 to 762 mutants in every 10 minutes; 3.49 worker-seconds per mutant on average | The job fits with 100 minutes to spare, inside D-88's estimate of 110 to 160 minutes. It takes 140 of the run's 187 runner minutes. The margin is one measurement |
| Stalled workers | Every share finished 138 to 201 mutants in every 10-minute interval | None |
| Uneven workload | Shares of 2,407, 2,407, 2,406 and 2,406 mutants; the widest gap between shares was 84 mutants, at 60 minutes; the shares finished within 2.5 minutes of one another | None that matters |
| Memory pressure | 14.1 to 14.2 GiB available at every report; the lowest sample 11.7 GiB, between 120 and 130 minutes | None: at least 11.7 GiB of the runner's 16 GB stayed available in every sample |
| Swap exhaustion | 3.0 GiB of swap, all of it free in every report and every lowest sample | Swap was not used |
| CPU contention | Load over 1 minute 5.0 to 5.9; over 15 minutes rising from 2.6 to 5.5; 4 processors | The processors were fully used, as 4 workers intend. Inferred: the load above 4 comes from the tests' own subprocesses and from Cosmic Ray; the throughput stayed steady, so the contention did not grow. Not measured process by process |
| Mutants with excessive resource use | 82 killed by timeout, among them the 6 that reached 4.6 to 6.7 GiB within 30 s on the development machine | Their cost is bounded by the 30-second limit: at most 41 worker-minutes, about 10 minutes of the job. No memory effect was seen in the samples. The peak memory of a single process was not recorded |
| Other infrastructure failures | No error, warning, retry or orphan process in the log; GitHub's status page reported Actions operational when checked during the run | None |

**Run 27 against run 28.** Measured: both ran `run_mutation_tests.py --workers 4` on the same runner image, Ubuntu 26.04.1 with image version 20261129.15.1, on Python 3.14.10 with the same locked tools, and both split the mutants into four interleaved shares. Their code differs: between `207c4c1` and the baseline, five engine modules and the data quality report's schema changed (`distributions.py` in 5 lines, `workbook_archive.py`, `workbook_check.py`, `data_quality.py` and `quality_findings.py`), and 12 tests were added. `descriptive.py` and `exact_numbers.py`, which hold the six mutants that use the most memory, did not change.

Inferred: memory pressure from those six mutants is unlikely to have stopped run 27, because the same mutants ran in run 28 while at least 11.7 GiB stayed available and no swap was used.

Not established: why run 27 took more than 240 minutes. Its log has no progress, and run 28 measured other code. Three explanations remain open: a slower machine behind the same runner label, since neither log records the processor; mutants of the older engine that ran longer before failing; or a share held up on one mutant. GitHub's cleanup at the end of run 27 stopped three Python processes, which does not show how many shares were still running.

**Root cause, in short.** Run 28 passed because its job made steady progress on even shares, with ample memory and no swap; it needed 140 minutes. The cause of run 27's failure remains not established. Run 28 makes memory pressure from the known mutants an unlikely cause, and cannot separate the other three.

### 15.2 Baseline and later commits

The proposed M2 functional baseline stays [`50bcf70`](https://github.com/hbezverkov/stat-evidence-ai/commit/50bcf705ab7d200e3ea2107a51c929a11e4f9809) (D-103), with its measured results: 744 automated tests, 99% branch coverage of the engine, 141 of 141 hand-made faults noticed, 47,454 numerical comparisons, the corrected gamma function (D-96) and the refusals of K-40 (D-90). They are measurements of that commit, not guarantees for later ones. **M2 is not accepted** until the applicable Release Quality Gate passes and the outstanding acceptance conditions are reviewed.

Every commit after the baseline changes only documents, verification records or verification tools. Checked with `git diff 50bcf70 HEAD`: nothing outside `docs/` changed, so the engine, the skill, the tests, the requirements and the workflow are the baseline's.

| Commit | Kind | What it changes |
|---|---|---|
| `748bdb8` | Verification tool | `run_mutation_tests.py` reports its progress (D-101) |
| `1a07955` | Documents and verification records | This report, the records of the closure, the results of the closure's mutation runs, and the script that measured the memory of the timeout mutants |
| `e5674ed` | Document | The result of CI run 27 in point 11 of the completion report |
| `ee7bfd2` | Document | D-101 placed after D-100 in the decision log |
| `d1cbf52`, on the local branch `proposal/sharded-mutation-ci`, not pushed | Verification tools and workflow | The sharded mutation design of 15.3, held for the product owner's decision |

The commit that adds this section and D-102 to D-110 changes only documents. After it, `git diff 50bcf70 HEAD` still changes nothing outside `docs/`.

The feature branch still has the baseline's 744 tests. The proposal branch adds 34 tests of the sharded design's tools, 778 in all; branch coverage is measured on the engine alone, so they do not change it.

### 15.3 Sharded mutation run

The product owner approved evaluating and implementing a sharded mutation CI if run 28 failed or showed significant resource constraints. It was built and verified while run 28 ran, so that it would be ready either way. Run 28 passed and showed none of the constraints (15.1), so **the condition was not met and the design is not adopted** (D-102). It is kept as commit `d1cbf52` on the local branch `proposal/sharded-mutation-ci`, which is not pushed, for the product owner's decision.

The design runs the mutation analysis as four jobs on four runners, and one job counts the results:

1. **Mutation inventory** lists every mutant once with Cosmic Ray, in a canonical order, and records the commit, a digest of the measured files (the engine, the tests, the two scripts and the locked requirements), a digest of the list, the 30-second limit and the test command.
2. **Mutation shard 0 to 3 of 4** each take every fourth mutant of the list. Before running, each shard checks that its files have the inventory's digest and that Cosmic Ray lists exactly the inventory's mutants on its own runner. Each runs its quarter with 4 workers, the runner's 4 processors, so the load on each processor would be that of run 28's single job, and records each result, its run time and, on Linux, its peak memory.
3. **Mutation score** counts only after every shard has finished (`fail-fast: false`). It refuses to count, listing every problem, if a shard is missing or present twice; a mutant has no result, more than one, or a result in the wrong shard; a mutant is not in the inventory; a shard is incomplete; a result is malformed; a shard has another commit, digest or number of shards than the inventory; the inventory is of other files or another commit than its own checkout; or an equivalence record is missing or invalid. Then it counts exactly as `run_mutation_tests.py` does, with the same 85% threshold and the same check for stale equivalence records.

**What did not change.** Every mutant still runs the whole test suite until its first failure, with the 30-second limit counted as a kill and reported apart. The operators, the equivalence records and their identity, the categories and the threshold are unchanged. No mutant is excluded, and no memory limit was added. Each shard has a limit of 120 minutes as a job, which does not change any result: a shard that reaches it gives no result, and then the score is not counted. The Release Quality Gate requires all three jobs, and the score job requires every shard. `run_mutation_tests.py` on one machine uses the same inventory and checks, as one shard of one.

**Tests.** 34 tests in `tests/test_mutation_shards.py`, on the proposal branch: the shards are disjoint, complete, balanced and the same every time; every refusal above is triggered; the counts equal those of the single run; and the workflow's matrix, commands and dependencies agree with each other.

**Verification on the development machine.** The inventory and the four shards ran at once, four workers each, as CI would run them, on a copy of the working tree whose measured files differ from those of `d1cbf52` only in line endings, checked file by file. Each shard took 38.9 to 39.1 minutes, from 01:52 UTC on 2026-12-16; the score job accepted every result. The report is `docs/validation/mutation-results/closure-verification-sharded-local.json` on the proposal branch. Memory is not measured on Windows, so the peak memory of the shards is not known.

| | CI run 28, one job, 4 workers | Four shards at once, 4 workers each, development machine |
|---|---|---|
| Mutants | 9,626 | 9,626 |
| Killed, of them by timeout | 9,349, 82 | 9,349, 82 |
| Surviving | 277 | 277 |
| Documented equivalent | 211 | 211 |
| Unexplained survivors | 66 | 66 |
| Raw score | 97.12% | 97.12% |
| Adjusted score | 99.30% | 99.30% |
| Time per share | 137.5 to 140.0 minutes, four shares on one runner | 38.9 to 39.1 minutes, each shard with its own 4 workers |

The 66 unexplained survivors and the 82 kills by timeout are the same mutants in both. Against the closure run, both differ in the one time-sensitive mutant described in 15.1.

**Tamper checks.** On the results of a smaller run, the score job refused, with exit status 1, a missing shard, a shard with one result removed, and a shard with another commit, naming each problem.

**Limits of the design.** The digest is taken over the bytes of the files, so a checkout with other line endings gives another digest: all CI jobs check out the same commit on Linux, so they agree, but a digest from Windows cannot be compared with one from CI. Each shard lists the mutants again with Cosmic Ray to check that it sees the inventory's; listing all 9,626 took 0.2 minutes on the development machine.

**If adopted.** Estimated from run 28, not measured: each shard about 35 to 40 minutes on its own runner, the inventory and the score a few minutes each, so the mutation analysis would end about 100 minutes sooner. The runner minutes would stay about the same, roughly 140 plus the set-up of five more jobs, at no cost on standard runners of a public repository. A run would have 25 jobs instead of 20; since the shards start only after the inventory, when most short jobs have finished, it should stay within the 20 jobs that the Free plan runs at once, and any job above that waits in the queue rather than costing anything. The first CI run of the design would measure all of this.

### 15.4 Release Quality Gate

Run 28's Release Quality Gate **succeeded** on `e5674ed`, with every job it waits for successful (15.1). Outside `docs/` that commit is the baseline, so this is the first CI run in which the baseline's engine and tests complete the mutation job and pass the gate: the condition that [decision 7](#14-decisions-requiring-approval) set for accepting M2. No acceptance criterion, limit or threshold was changed to obtain it.

CI also reproduced the baseline's measured results. Both Python 3.14 coverage jobs, on Linux and on Windows, ran 744 tests, all passing; measured 99% branch coverage of the engine, with 4 of 2,596 statements and 4 of 832 branches not covered, as in [point 2](#2-m2-baseline-commit); made 47,454 numerical comparisons without a failure; and noticed 141 of 141 hand-made faults. These are measurements of this commit, not guarantees for later ones.

This section is pushed together with `ee7bfd2`. The push starts the next CI run, on a commit that changes only documents. Its result goes to the product owner with this closure verification and is not recorded here, since recording it would need another commit and another full run.

That run, run 29, did not pass the gate. It is recorded afterwards in [15.12](#1512-ci-run-29), in a commit kept on the development machine so that recording it starts no run.

### 15.5 Performance

The four proposed criteria are quoted in their exact wording in [point 7](#7-performance-criteria-and-results); nothing in them changed (D-107). The two refusals that do not meet criterion 2 were investigated with [experiments](performance.md#experiments-on-the-two-refusals) on the engine patched in memory, three runs each, on the development machine described in point 7:

| Refusal | As it is | Best sound approach measured or estimated | Meets criterion 2? |
|---|---|---|---|
| CSV just over the cell limit | 0.30 to 0.31 s, 188 to 189 MiB | Early rejection gated by an upper bound on the cells: 0.20 to 0.21 s, 68 MiB, with no measurable cost on an accepted file of the same size. Measured step by step in a separate process, the copy of the text that `io.StringIO` makes added 36 MiB | Time yes; memory no: 68 MiB is not near the interpreter's own 21 MiB |
| Workbook just over the cell limit | 11.48 to 11.52 s, 78 to 79 MiB | A counting pass before the engine's scan and before openpyxl: about 2.4 s, estimated from the pass alone. Counting cell tags in the bytes takes 0.12 s but is not sound alone | No |

Reduced allocation, records as tuples, saved only about 10 MiB. Streaming from disk conflicts with checking the whole file's encoding before parsing. **The engine was not changed, criterion 2 stays not met, and no remedy is chosen** (open decision 3 of the [decision log](../decision-log.md#open-decisions)).

**Smaller benchmark** (D-108). Approved as supplementary evidence, provided its dataset sizes, hardware, methodology and limitations are documented, and never as a replacement for the full design. In the records, the smaller benchmark is the [lower-cost design](../benchmark-proposal.md#lower-cost-design) of the AI evaluation: 60 cases, Claude with and without the skill, two repeats, 240 runs within the existing plan. It is not a performance benchmark, although the approval was given under performance. It has not started, because it needs case authors who did not work on the skill.

### 15.6 Independent review

An independent review by a human expert is required before any commercial release (D-105), in addition to the review before v0.3.0 (D-94). The [review package](../validation/independent-review-package.md) lists the ten items, where the evidence is, how to reproduce it, the questions for the reviewer and how to record the result. An AI-assisted review may be added and is labelled as such. No review has been made, and no reviewer is engaged.

### 15.7 OpenStax

An [inquiry](../openstax-permission-inquiry.md) is drafted and **not sent** (D-109). It names both books as recorded here, *Introductory Statistics 2e* and *Introductory Business Statistics 2e*, their license, CC BY-NC-SA 4.0, and the restriction on generative AI recorded from their preface. It classifies each possible use: citations and links appear to need no permission; retrieval by Claude, quotations in the skill's files, adaptation and any commercial redistribution appear to need it. No OpenStax page was opened; the editions, dates and exact wording must be checked by a person before sending.

### 15.8 JSON and XML

JSON first is approved (D-104). The [plan](xml-json-ingestion-assessment.md#json-first-approved) maps each point of the JSON minimum scope to a design; XML stays a high-priority planned extension with its future scope. Neither is implemented or started, and the milestone is not authorized. Estimate: 4 to 7 days for JSON and JSON Lines, 6 to 10 more for generic XML.

### 15.9 ADR-17

The reporting modes are approved as E11 of M3, to be built when M3 is authorized (D-106). The [assessment of k = 10](architecture.md#assessment-of-the-threshold-k--10) covers direct identifiers, quasi-identifiers, small groups, sensitive labels, repeated queries, differencing and aggregated statistics. Its conclusion: k = 10 is a reasonable policy default for business tables and no guarantee of anonymity; it does not stop attribute disclosure in a group whose members share an outcome, differencing across reports, or the disclosure of a dominant value. Not implemented.

### 15.10 Commercial capability backlog

Eleven use cases, U-01 to U-11, are in the [capability matrix](capability-matrix.md#commercial-use-cases-backlog) with the seven attributes requested (D-110). None is added to M3: two groups of U-01 and the Bonferroni part of U-04 are already in its proposed scope, U-05's core is released, and the rest are proposed for later milestones. Development tests and comparative evaluation datasets stay separate.

### 15.11 Effort, blockers and recommendation

Updated after run 29 (15.12). The version written after run 28 is in commit `969f88f`.

**Remaining effort.** Engineering days, Claude-assisted, with about ±50% uncertainty; judgements, not measurements. [Point 13](#13-remaining-effort) updated with the decisions of the closure verification:

| Work | Days |
|---|---|
| M3, essential scope with E11 (D-106) | 7.5 to 12.5 |
| The three optional additions to E11 ([assessment of k = 10](architecture.md#assessment-of-the-threshold-k--10)), if chosen | 2.5 to 3.5 more |
| JSON and JSON Lines first (D-104) | 4 to 7 |
| XML, after JSON | 6 to 10 more |
| M4, M5 and M6 | 9 to 15 |
| The mutation job in CI, needed after run 29 (15.12) | About 0.5 to adopt the sharded design; less to raise the single job's limit instead |
| A remedy for the refusals of criterion 2, if chosen | About 0.5 to 1 for the CSV file's early rejection, 1 to 2 for a workbook counting pass |
| **Total to the v0.3.0 release, without stretch, XML, optional additions or remedies for criterion 2** | **21 to 35** |

The independent review by a person is not engineering time: about 5 to 8 reviewer-days and 2 to 4 more for security, from the [review package](../validation/independent-review-package.md), by someone other than the developer, at a cost not yet approved. The product owner's time is as in point 13, including about 30 minutes for the claude.ai check, which is not done yet.

**Blockers.** For accepting M2, CI is a blocker again. Run 28 passed the gate on the baseline's files. Run 29, on the head of the pull request with the same code, was stopped by the mutation job's limit, so the gate fails on the head of the pull request (15.12). Whether the single job passes depends on the runner it gets. The product owner's review of the outstanding conditions also remains:

- The two refusals that do not meet the proposed criterion 2 (15.5). The four criteria are proposals; none is adopted yet.
- The 66 unexplained survivors, all in `distributions.py`, which count against the score and have their disposition in the [mutation records](../validation/mutation-records.md) (D-96).
- The independent review of D-94, required before v0.3.0, not before M2; and the wider review of D-105 before any commercial release.
- The claude.ai check of [point 10](#10-claudeai-test), not done yet.
- The single mutation job's run time (K-46). For the same code it took 140 minutes in run 28 and more than 240 in run 29. Run 27, on older code, also took more than 240.

For the release of v0.3.0, M3 to M6 are neither authorized nor started, and the reviews above are not done. The OpenStax inquiry blocks nothing: the books are only linked, and Claude does not open them (D-02, D-109).

**Recommendation.** Engineering's; the product owner decides.

1. **Adopt the sharded mutation design (D-102, D-111) on the pull request**, then push once, so that one CI run measures the head of the pull request with it.
   - The earlier approval named run 28, which passed, so adoption needs the product owner's decision.
   - Reason: for the same code, the single job's time depends on the runner. At run 29's pace each shard would take about 62 minutes against its limit of 120, and at run 28's pace about 35. These are estimates from the two runs.
   - In its one verification run the design gave the same results as run 28, and standard runners cost nothing on a public repository.
   - The alternative is to raise the single job's limit to 360 minutes. That would have let run 29 finish, in about 246 minutes, with a margin of about 1.5 times, and it changes no result. The gate would still take four hours or more.
2. **Accept M2 with the baseline `50bcf70`** once that run passes the gate, with the conditions listed under blockers recorded as accepted or as work for later milestones. Run 28 passed the gate on the same code, so the product owner may instead treat run 28 as the applicable gate. If so, record that the head of the pull request has not passed.
3. **Then authorize M3** with the essential scope and E11, when the product owner chooses; nothing of M3 has started.

### 15.12 CI run 29

Run 29 of "Python tests" ([49712987486](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49712987486)) ran on commit `969f88f`, the head of the draft pull request, from 03:48:01 UTC on 2026-12-16. That commit adds sections 15.1 to 15.11 and changes nothing outside `docs/`: its engine, skill, tests, requirements and workflow are the baseline's, as in run 28. The full logs of "Mutation score" and of the gate were read on GitHub. The run was not cancelled or rerun.

| Job | Result | Minutes |
|---|---|---|
| The 18 other jobs: unit tests, coverage and cross-checks, documents, packages | All succeeded | 0.0 to 13.9 each |
| Mutation score | **Cancelled** by GitHub at its limit of 240 minutes, from 03:48:05 to 07:48:20 UTC | 240.2 |
| Release Quality Gate | **Failed**, with the message "mutation: cancelled" | 0.2 |

The 20 jobs took 292.0 runner minutes, 262.5 on Linux and 29.5 on Windows. The billing page, checked after the run, showed $0 billable for Actions in December 2026; the included compute used was unchanged at $2.67 of $12.00, since usage in a public repository is discounted.

**Progress.** Copied from the log, with run 28's totals beside it ([15.1](#151-ci-run-28)). Memory in GiB; swap was 3.0 GiB, all free, in every report and every lowest sample:

| Minutes | Mutants finished, shares 0 to 3 | All | In these 10 minutes | Run 28, all | Memory available; lowest | Load over 1, 5 and 15 minutes |
|---|---|---|---|---|---|---|
| 10 | 71, 93, 90, 84 | 338 | 338 | 622 | 14.2; 14.2 | 5.8, 4.8, 2.6 |
| 20 | 171, 197, 191, 193 | 752 | 414 | 1,290 | 14.2; 14.2 | 5.2, 5.2, 3.9 |
| 30 | 265, 297, 283, 284 | 1,129 | 377 | 1,939 | 14.2; 14.2 | 5.2, 5.3, 4.6 |
| 40 | 366, 384, 370, 390 | 1,510 | 381 | 2,612 | 14.2; 14.1 | 6.0, 5.6, 5.0 |
| 50 | 458, 484, 468, 489 | 1,899 | 389 | 3,345 | 14.2; 14.2 | 5.3, 5.2, 5.1 |
| 60 | 550, 575, 563, 580 | 2,268 | 369 | 4,051 | 14.2; 13.5 | 5.6, 5.3, 5.2 |
| 70 | 641, 675, 659, 672 | 2,647 | 379 | 4,754 | 14.2; 14.1 | 6.0, 5.6, 5.3 |
| 80 | 752, 759, 763, 760 | 3,034 | 387 | 5,464 | 14.2; 13.9 | 5.3, 5.2, 5.2 |
| 90 | 856, 844, 857, 870 | 3,427 | 393 | 6,160 | 14.2; 12.4 | 5.0, 5.4, 5.3 |
| 100 | 952, 937, 963, 967 | 3,819 | 392 | 6,874 | 14.2; 13.3 | 5.4, 5.7, 5.6 |
| 110 | 1,049, 1,029, 1,052, 1,070 | 4,200 | 381 | 7,636 | 14.2; 14.1 | 5.7, 5.6, 5.5 |
| 120 | 1,133, 1,130, 1,165, 1,170 | 4,598 | 398 | 8,342 | 14.2; 14.1 | 4.9, 5.1, 5.3 |
| 130 | 1,246, 1,242, 1,251, 1,266 | 5,005 | 407 | 9,024 | 14.2; 14.1 | 4.7, 5.3, 5.3 |
| 140 | 1,345, 1,328, 1,348, 1,368 | 5,389 | 384 | 9,626, all finished | 14.1; 14.1 | 5.9, 5.6, 5.5 |
| 150 | 1,437, 1,431, 1,450, 1,467 | 5,785 | 396 | | 14.2; 13.2 | 5.5, 5.5, 5.5 |
| 160 | 1,543, 1,529, 1,571, 1,560 | 6,203 | 418 | | 14.1; 14.1 | 5.3, 5.5, 5.5 |
| 170 | 1,648, 1,631, 1,667, 1,655 | 6,601 | 398 | | 14.1; 14.1 | 5.5, 5.4, 5.4 |
| 180 | 1,733, 1,726, 1,764, 1,769 | 6,992 | 391 | | 14.1; 14.1 | 5.2, 5.2, 5.3 |
| 190 | 1,840, 1,833, 1,854, 1,865 | 7,392 | 400 | | 14.1; 13.4 | 4.7, 5.1, 5.2 |
| 200 | 1,961, 1,930, 1,958, 1,961 | 7,810 | 418 | | 14.1; 14.1 | 5.4, 5.2, 5.2 |
| 210 | 2,053, 2,018, 2,065, 2,058 | 8,194 | 384 | | 14.1; 14.1 | 5.5, 5.4, 5.4 |
| 220 | 2,153, 2,108, 2,156, 2,141 | 8,558 | 364 | | 14.1; 14.1 | 5.4, 5.3, 5.3 |
| 230 | 2,245, 2,225, 2,270, 2,234 | 8,974 | 416 | | 14.1; 12.7 | 6.0, 5.5, 5.4 |
| 240 | GitHub cancelled the job at its limit; no report after 230 minutes | | | | | |

**The eight questions, for run 29.** As in 15.1, *measured* is read from the log, *inferred* is reasoned from those measurements, and *not established* has no measurement behind it.

| Question | Measured in run 29 | Conclusion |
|---|---|---|
| Overall execution time | Stopped at 240 minutes. At the last report, at 230 minutes, 8,974 of 9,626 mutants (93.2%) were finished and 652 were left. Every 10 minutes 338 to 418 mutants finished, against 622 to 762 in run 28. At 130 minutes run 29 had 55.5% of run 28's count. 6.15 worker-seconds per mutant, against 3.49 | The same work went about 1.8 times slower than in run 28. Projected from its own pace, not measured: the step would have needed about 246 minutes |
| Stalled workers | Every share finished 71 to 121 mutants in every 10-minute interval | None |
| Uneven workload | The widest gap between shares was 48 mutants, at 220 minutes | None that matters |
| Memory pressure | 14.1 to 14.2 GiB available at every report; the lowest sample was 12.4 GiB, between 80 and 90 minutes | None |
| Swap exhaustion | All 3.0 GiB of swap free in every report and every lowest sample | Swap was not used |
| CPU contention | Load over 1 minute 4.7 to 6.0, against 5.0 to 5.9 in run 28; 4 processors | The same load gave about 56% of run 28's throughput. Inferred: each process ran slower; more processes did not compete. Not measured: the processor's model and speed, and the time other virtual machines on the same host took from it, which the log does not record |
| Mutants with excessive resource use | No sample shows a memory effect. The mutants are the same code as in run 28 | Not a cause: the slowdown is spread evenly over every interval and every share, which a few mutants cannot produce |
| Other infrastructure failures | Run 28's runner setup again: provisioner version 20261111.635, region centralus on Azure, image ubuntu-26.04 version 20261129.15.1, Python 3.14.10, and the same command. No error, retry or warning until GitHub cancelled the job. The cleanup then stopped 8 Python processes | None other than the limit |

**The documents were measured too.** Tests in the suite read some documents, and `969f88f` added documents. On the development machine, the whole suite took a median of 5.47 seconds at `e5674ed` and 5.45 at `969f88f`. Each was run 10 times, in alternation, as each mutant runs it (`python -B -m unittest discover -s tests -f`), and every run took 5.43 to 5.58 seconds. The documents do not make the tests slower.

**Root cause.**

- *Measured:* run 29 ran the same code, command, runner image, region and Python as run 28. The same work went about 1.8 times slower, evenly in every share and interval, with ample memory, no swap and the same load.
- *Inferred:* the runner that `ubuntu-latest` gave run 29 was slower or more contended than run 28's.
- *Not established:* which of the two. The log records neither the processor nor the time taken by other machines.

Two of the last three runs of the single job, 27 and 29, exceeded 240 minutes. Run 27's cause stays not established, since it measured other code and printed no progress. A slower runner, one of its three open explanations, is now the only one consistent with run 29's measurements.

**Consequence.** For the same code, the single job's run time depends on the runner it gets: 140 minutes in run 28 and about 246 in run 29. Its limit of 240 minutes cannot be relied on.

The sharded design ([15.3](#153-sharded-mutation-run)) splits the same work into four jobs of 2,406 or 2,407 mutants. At run 29's pace each would take about 62 minutes against its limit of 120; at run 28's pace, about 35. These are estimates from the two runs, not measurements. Only a runner more than about 1.9 times slower than run 29's would stop a shard. A shard's limit could also be raised without changing any result.

**What was not done.** Run 29 was not rerun. Rerunning the single job until a fast runner is assigned would pass the gate by chance rather than by a change, so it was not tried. No limit, criterion, threshold or test was changed (D-111).

### 15.13 Adoption of the sharded mutation CI

On 2026-12-16 the product owner adopted the sharded design and set the conditions for accepting M2 and starting M3 (D-112 to D-116). The proposal `d1cbf52` was merged into the feature branch with the merge commit `c43d587`, which keeps the proposal's history. It is pushed once, together with `a78c7b0` and this record. PR #5 stays a draft.

**What CI runs now.** The workflow is that of 15.3: one job lists every mutant once, four shards run every fourth mutant each on their own runners, and "Mutation score" counts only after checking that every mutant has exactly one result from the right shard of the same commit and files. The test command, the 30-second limit counted as a kill and reported apart, the operators, the equivalence records and the 85% threshold are unchanged, and no mutant is excluded. The Release Quality Gate requires the inventory, every shard and the score, and its name is unchanged, so the branch rule is unchanged.

**Checked before the push,** on `c43d587`:

| Check | Result |
|---|---|
| The whole suite | 778 tests pass with Python 3.14 and the Excel libraries required, with Python 3.14 alone (51 skipped) and with Python 3.12 (51 skipped). The 34 new tests are those of the shard tools |
| Document consistency | `check_documents.py`: 78 documents agree |
| Packages | Both built from the commit and verified. The skill package's 41 files are identical to those built from `969f88f`; the repository package differs only in the changed documents, the workflow and the three new files |
| Engine and skill | `git diff 50bcf70` shows no change under `.claude/`, where the engine and the skill are. Outside `docs/`, only the workflow and `tests/test_mutation_shards.py` changed |
| Private data, credentials, copyrighted content | No credential pattern, private address, local path or personal detail in any tracked file; the merged files are the project's own code, tests, results and documents, with no textbook text |
| v0.2.0 | The tag `v0.2.0` is still object `00ac97a` on commit `a66fd90`, locally and on GitHub. The release is still the latest, not a draft, published 2026-12-15 01:48:55 UTC, and its three files have the sizes and SHA-256 digests recorded at publication |
| Availability and billing | GitHub's status page showed Actions operational. The billing page showed $0 billable for Actions in December 2026 |

**The first CI run of the design** measures the time of each shard, the elapsed time, the runner minutes and the counts. Its result goes to the product owner in the M2 closure report that the approval asks for, and is recorded in the next commit of the branch.

### 15.14 CI run 30 and the acceptance conditions

[CI run 30](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49750672185), the first run of the sharded design, ran on `a31c535`, the head of PR #5, from 08:10:55 to 09:19:48 UTC on 2026-12-16. It ran as a pull request run, so it checked out GitHub's merge commit `343f3b6`. `main`, at `7fdebb3`, is an ancestor of `a31c535`, so that merge commit has `a31c535`'s files. **All 25 jobs succeeded, and the Release Quality Gate passed.** No job was run again.

**Mutation result.** The score job read the inventory and the four shard files, found nothing to refuse, and counted:

| | Run 30, four shards on four runners | Run 28, one job (15.1) | Four shards on the development machine (15.3) |
|---|---|---|---|
| Mutants in the inventory | 9,626 | 9,626 | 9,626 |
| Results, one for each mutant | 2,407 + 2,407 + 2,406 + 2,406 = 9,626 | 9,626 | 9,626 |
| Killed, of them by timeout | 9,349, 82 | 9,349, 82 | 9,349, 82 |
| Surviving | 277 | 277 | 277 |
| Documented equivalent: equivalent, platform-dependent, nonfunctional | 211: 186, 7, 18 | 211 | 211 |
| Unexplained survivors | 66, all in `distributions.py` | 66 | 66 |
| Raw score | 97.12% | 97.12% | 97.12% |
| Adjusted score, threshold 85% | 99.30% | 99.30% | 99.30% |
| Stale equivalence records | 0 | 0 | 0 |

The 66 unexplained survivors and the 82 kills by timeout are the same mutants as in the development machine's sharded run, compared identifier by identifier. The inventory's digest, `847cc43d…`, is that of the development machine's run. The digest of the measured files, `811ed049…`, equals the digest of `a31c535`'s committed files computed on the development machine, so CI measured exactly that commit. The working tree's own digest differs only because Windows checks the files out with other line endings (15.3).

**Measurements.** Each shard's time is the tool's own measure of its mutants; the job time adds set-up. Worker-seconds per mutant are the shard's time multiplied by its 4 workers and divided by its mutants. Memory is measured on Linux by the tool, as in 15.3.

| Shard | Runner's region | Mutants | Shard time | Job time | Worker-seconds per mutant | Largest process | Lowest memory available | Lowest swap free |
|---|---|---|---|---|---|---|---|---|
| 0 | eastus | 2,407 | 36.9 min | 37.3 min | 3.68 | 1.51 GiB | 12.83 of 15.61 GiB | 3.0 of 3.0 GiB |
| 1 | westus3 | 2,407 | 67.3 min | 67.9 min | 6.71 | 0.20 GiB | 14.13 GiB | 3.0 GiB |
| 2 | westcentralus | 2,406 | 63.3 min | 63.9 min | 6.31 | 2.11 GiB | 13.09 GiB | 3.0 GiB |
| 3 | centralus | 2,406 | 36.0 min | 36.4 min | 3.59 | 2.13 GiB | 12.34 GiB | 3.0 GiB |

| Measure | Run 30 |
|---|---|
| Elapsed time of the run | 68.9 minutes, against 140.3 minutes for run 28's mutation job alone |
| Mutation analysis, from the inventory's start to the score's end | 68.7 minutes; the inventory took 0.5 minutes and the score 0.2 |
| Longest shard | 67.9 minutes of its limit of 120 |
| Runner minutes of the whole run | 257.4: 225.0 on Linux and 32.4 on Windows, or 270 with each job rounded up to a whole minute. Run 28 took 187.0 and run 29, stopped, 292.0 |
| Runner minutes of the mutation jobs | 206.1, against 140.3 for run 28's single job |
| Peak memory | 2.13 GiB in one process; at least 12.34 GiB available on every runner; no swap used |
| Billing | GitHub's timing record of the run shows 0 billable milliseconds for each of its 25 jobs. The billing page, checked after the run, showed $0 billable for Actions in December 2026, $14.26 of usage and $15.07 of discounts. The included compute used was $2.90 of $12.00, against $2.67 after run 29; the page does not show which usage added the $0.23 |

**Two runner speeds.** Shards 1 and 2 needed 6.3 to 6.7 worker-seconds per mutant; shards 0 and 3 needed 3.6 to 3.7. All four had the same image, `ubuntu-26.04` version 20261129.15.1, the same provisioner and the same Python 3.14.10. Each shard takes every fourth mutant of the same list, and on the development machine the four shards took 38.9 to 39.1 minutes each, so the shards hold the same work. Measured: within one run, two runners were about 1.8 times slower than the other two. This is the same ratio as between run 29 and run 28 (6.15 and 3.49), so it supports D-111's inference that run 29 ran on a slower runner. The region does not explain it alone: run 28 and run 29 both ran in centralus, and shard 3 ran there at the fast pace. What makes a runner slower is not established, since the log does not record the processor.

**Against the estimate of 15.3.** The shards were estimated at 35 to 40 minutes each and the mutation runner minutes at about those of run 28, roughly 140. Two shards were as estimated, but the other two took 63 to 68 minutes, so the mutation jobs took 206.1 runner minutes, about 66 more than estimated. At no cost on standard runners of a public repository. If all four runners had been slow, the longest shard would still have taken about 68 minutes, within its limit of 120. The six mutants that used 4.6 to 6.7 GiB on the development machine (15.1) stayed below 2.2 GiB here, as a slower processor computes less in 30 seconds.

**Commits after the baseline.** The baseline stays `50bcf70` (D-103). Every later commit changes documents, verification records, verification tools or the workflow, and `git diff 50bcf70` still shows no change under `.claude/`, where the engine and the skill are:

| Commit | Kind | What it changes |
|---|---|---|
| `748bdb8`, `1a07955`, `e5674ed`, `ee7bfd2` | As in 15.2 | |
| `d1cbf52` | Verification tools, tests and workflow | The sharded mutation design and its 34 tests (15.3) |
| `969f88f` | Documents and verification records | Run 28 and the closure verification (D-102 to D-110) |
| `a78c7b0` | Document | Run 29 (D-111) |
| `c43d587` | Merge | `d1cbf52` into the feature branch (D-112) |
| `a31c535` | Documents | The adoption and the decisions of 2026-12-16 (D-112 to D-116) |
| The commit that adds this section | Documents | Run 30 and the acceptance conditions (D-117) |

**The ten conditions of D-113,** each checked against run 30 or the records:

| # | Condition | Evidence | Holds? |
|---|---|---|---|
| 1 | Every required CI job passes on the development head | 25 of 25 jobs succeeded on `a31c535`: 10 unit test jobs on Python 3.10 to 3.14, Linux and Windows; 4 coverage and cross-check jobs; documents; 3 package jobs; the inventory, 4 shards and the score; and the gate | Yes |
| 2 | The Release Quality Gate passes | Succeeded, 09:19:41 to 09:19:47 UTC, with all its required jobs successful | Yes |
| 3 | The whole mutation inventory is accounted for | 9,626 listed, 9,626 results, each mutant exactly once, from the right shard, of the same commit and files; the score job refuses anything else (15.3) | Yes |
| 4 | The engine's function is unchanged | No change under `.claude/` since `50bcf70`. Outside `docs/`, only the workflow and `tests/test_mutation_shards.py` changed | Yes |
| 5 | Every applicable numerical cross-check passes | All four coverage and cross-check jobs succeeded. In the Linux Python 3.14 job's log: 778 tests pass; branch coverage of the engine 99%, with 4 of 2,596 statements and 4 of 832 branches not covered, as at the baseline; `validate_engine.py` 0 mismatches against exact fractions, a second reader, the original numbers and a second rule; `check_special_functions.py` 1,194 points, none above a relative difference of 1e-12; 141 of 141 hand-made faults noticed | Yes |
| 6 | The 47,454 comparisons still pass, or any change is explained | `validate_statistics.py`: 47,454 comparisons, `failure_count` 0, in the same job's log | Yes, unchanged |
| 7 | Compatibility with v0.2.0 is verified | Of the 251 test methods of v0.2.0, 250 are unchanged at `a31c535`, compared by syntax tree, and none is missing. The other, `test_engine_reproduces_every_worked_example`, was extended in M2 to read the arguments of the new worked examples from `inputs`; the four released entries keep `counts` and are checked as before (D-84). All 251 pass in run 30. The `audit` and `ab` commands of the tag `v0.2.0` and of `a31c535`, run on the same 18 inputs (the three acceptance files and the example, each with three option sets, and six `ab` cases, including invalid counts and a missing assertion of independence), give byte-identical output and exit status. The contract tests check that requests of interface 1.0.0 give the same result under 1.1.0 | Yes |
| 8 | The remaining distribution mutants are documented with their residual risks | The 66 unexplained survivors are those of the [records](../validation/mutation-records.md#unexplained-survivors-of-distributionspy), each with its measured effect and disposition (D-96), and they count against both scores | Yes |
| 9 | The security and performance limitations stay documented | [Security verification](security-verification.md) lists what was not verified; [performance](performance.md) and the [risk register](risk-register.md) record the two refusals that do not meet criterion 2, which is not reported as passing (D-114) | Yes |
| 10 | No new material numerical or security defect is unresolved | Run 30 found none, and none is open in the risk register. The runner speed above is a property of CI, not of the engine | Yes |

**One correction to an earlier record.** Point 19 of the [M2 completion report](m2-completion-report.md#19-backward-compatibility) says that the v0.2.0 tests pass unchanged. Precisely, 250 of the 251 are unchanged and one was extended as described in condition 7. That report is kept as written; this section corrects it.

**Result.** All ten conditions hold on `a31c535`, and run 30 raised no new material issue. Under D-113, M2 is accepted with `50bcf70` as its functional baseline, and M3 starts with the essential scope E1 to E11 (D-117). This acceptance is not commercial readiness, independent statistical validation or approval of public file uploads.

**Not done.** This record is committed on the development machine and not pushed, since a push would start another full run; the approval of 2026-12-16 allowed one push. No job of run 30 was run again, and no limit, threshold or criterion was changed.
