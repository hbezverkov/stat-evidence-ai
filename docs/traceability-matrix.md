# Traceability matrix: v0.2.0

Each requirement, traced from the original defect to the evidence that it is met. Requirements (R) are defined in [requirements.md](requirements.md). Findings (F) and their original wording stay unchanged in the [v0.1.0 validation report](validation/v0.1.0-validation.md).

"Actual result" was measured on 2026-12-14 by running the versions on the same input. Rows marked v0.2.0-rc.1 also hold for v0.2.0-rc.2, whose tests include all tests of rc.1. Status words: **tested** means automated checks pass, **done** is a document change. Nothing here is released.

Code paths are relative to `.claude/skills/statistical-evidence/`. Run one test class with, for example, `python -m unittest discover -s tests -k DifferenceInterval`.

## Corrections after the installation test

Found by the product owner in claude.ai on 2026-12-14. The [results](../evaluation/acceptance-v0.2.0/results.md) have the original wording, the cause and the check. The calculator was not changed.

### UAT-01 The first reply left out an available result (R-22)

| | |
|---|---|
| Original defect | Installation test 2: the first reply was only a question about the number format. The response rate of 37.5% was available but not given |
| Implementation | `SKILL.md` step 3 |
| Tests | `test_skill_instructions.py`: `AskingTheUser` |
| Expected result | 3/8 = 37.5% in the first reply, followed by the question |
| Evidence | Not reproduced outside claude.ai, with the old or the new text. [Retest](../evaluation/acceptance-v0.2.0/retest.md#record) of the corrected package in claude.ai: 37.5% came before the question |
| Status | **Closed** by the product owner on 2026-12-14. Instruction tested, retest passed once |

### UAT-02 Wrong statement about the change of a mean (R-23)

| | |
|---|---|
| Original defect | Installation test 2: "the mean would change by a factor of about 1,000". The right factor is 4.71 |
| Implementation | `SKILL.md` steps 3 and 7, `references/methods.md` (Amounts) |
| Tests | `test_skill_instructions.py`: `ClaimsAboutSummaries`, `NoTestAnswers` |
| Expected result | The change is calculated both ways, or not stated |
| Evidence | [Developer check](../evaluation/acceptance-v0.2.0/results.md#developer-check): the first correction failed in run B. After the second one, runs D, E and F were right. [Retest](../evaluation/acceptance-v0.2.0/retest.md#record) in claude.ai: no unsupported statement |
| Status | **Closed** by the product owner on 2026-12-14. Instruction tested, retest passed once |

## Corrections in v0.2.0-rc.2

The inputs and results of both versions are in the [before-and-after report](validation/v0.2.0-rc.2-corrections.md), which `python docs/validation/reproduce_findings.py` repeats.

### F-19 Ambiguous number formats (R-16, R-17)

| | |
|---|---|
| Original defect | `1.234` is read as 1.234 without a warning, even if the file means 1,234 |
| Implementation | `scripts/statevidence/amounts.py` (`read_amount`, `report_amounts`), option `--number-format`, `SKILL.md` step 3, `references/methods.md` (Amounts) |
| Tests | `test_amounts.py`. `validate_engine.py`: every text of up to 9 characters from a small alphabet (349,524) and 20,000 written amounts against a second reader |
| Expected result | Eight amounts from `640` to `3.250`: no mean until the format is given, then 1,493.625 |
| v0.2.0-rc.1 | Mean 297.447375, no warning |
| v0.2.0-rc.2 | Withheld as `ambiguous_number_format`. Mean 1,493.625 with `--number-format decimal_comma` |
| Evidence | Targeted cases T01, T02 and T10: Claude asked for the format, or used the one it was given |
| Status | Tested |

### K-12 Currency symbols and thousands separators (R-16, R-17)

| | |
|---|---|
| Original defect | `$60` and `1,200` are left out of the mean with a general warning. Leaving out only large amounts lowers the mean |
| Implementation | As F-19, with `amount_parsing` in the report |
| Tests | `test_amounts.py`. `validate_engine.py`: mean and median of 200 files against exact fractions |
| Expected result | `$60`, `$1,200.00`, `($60.00)` and `20` give a mean of 305 from 4 amounts |
| v0.2.0-rc.1 | Mean 20 from 1 amount, `invalid_amounts: 3` |
| v0.2.0-rc.2 | Mean 305 from 4 amounts. A cell with digits that cannot be read withholds the mean instead of being left out |
| Evidence | Targeted cases T03 and T04 |
| Status | Tested |

### F-13 IDs that differ only in letter case (R-18)

| | |
|---|---|
| Original defect | `c1` and `C1` count as two customers without a warning |
| Implementation | `scripts/statevidence/customer_ids.py` (`report_ids`, `group_similar_ids`, `reasons_to_distrust_ids`), option `--distinct-ids`, `SKILL.md` step 3, `references/methods.md` (Customer IDs) |
| Tests | `test_customer_ids.py`. `validate_engine.py`: 340 IDs compared pair by pair with a second rule |
| Expected result | `c1` yes, `C1` no, `C2` yes: no rate until the user says whether `c1` and `C1` are the same customer |
| v0.2.0-rc.1 | 2 of 3 = 66.7%, no warning |
| v0.2.0-rc.2 | Withheld as `ambiguous_ids`, with the record numbers. 2 of 3 with `--distinct-ids letter_case` |
| Evidence | Targeted cases T05 and T06 |
| Status | Tested. The other part of F-13, one row per customer and month, stays open |

### F-20 Relative lift without a unit (R-19)

| | |
|---|---|
| Original defect | `relative_lift: 2.913` was read as "2.9 times" in pilot case C11. The rate was 3.9 times the original |
| Implementation | `scripts/statevidence/comparison.py` (`relative_effect`), `SKILL.md` step 7, `references/methods.md` (effect table) |
| Tests | `test_relative_effect.py`: zero baseline, decrease, equal rates, very small baseline. `validate_engine.py`: 5,000 comparisons against exact fractions and SciPy |
| Expected result | 10 of 100 against 39 of 100: +29 points, +290%, ratio 3.9. Undefined with a reason if arm A has no successes |
| v0.2.0-rc.1 | `relative_lift: 2.9000000000000004` only |
| v0.2.0-rc.2 | The expected figures, each with its meaning. `relative_lift` is kept for earlier users |
| Evidence | Targeted cases T07, T08 and T09 |
| Status | Tested. No interval for these figures (SE-16, accepted by the product owner) |

### F-21 CI jobs ran another Python version than their name said (R-09)

| | |
|---|---|
| Original defect | The cross-check jobs named "Python 3.12" installed Python 3.14 |
| Implementation | `.github/workflows/tests.yml` |
| Tests | `test_workflow.py`: a job with a list of Python versions must use it |
| Expected result | The job installs the version in its name |
| v0.2.0-rc.1 | 3.14 in all four jobs |
| v0.2.0-rc.2 | 3.12 and 3.14 |
| Status | Tested |

## P0 items

### SE-01 Stop wrong rates from unrecognised outcome codes (R-01)

| | |
|---|---|
| Original defect | F-01 (high): 10 `yes`, 90 `Y`, 100 `no` gives 9.1%, and the warning does not name the dropped values. F-12 (medium): amounts are still summarised when duplicate IDs block the rates |
| Implementation | `scripts/statevidence/outcomes.py` (`classify_outcome`, `parse_outcome_map`, `unmapped_yes_no_codes`, `list_unrecognized`), `campaign_audit.py` (`reasons_to_withhold_rates`, `summarize_amounts`), option `--outcome-map` |
| Tests | `test_outcome_codes.py`: `UnmappedYesNoCodes`, `UnrecognisedOutcomeListing`, `ConfirmedOutcomeMap`, `OutcomeMapOption`, `DuplicateIds` |
| Expected result | No rate until the codes are confirmed; 50% with `--outcome-map Y=yes`; no amounts summary with duplicate IDs |
| v0.1.0 | Rate 0.0909 from 110 customers, with a general warning. Amounts: n = 3 from 2 customers |
| v0.2.0-rc.1 | Rate withheld, warning names `Y`; with the map 100/200 = 0.50. Amounts withheld |
| Status | Tested |

### SE-02 Add a confidence interval for the difference (R-02)

| | |
|---|---|
| Original defect | F-03 (high): the skill asks Claude to report the uncertainty of the difference, but the engine does not calculate it |
| Implementation | `scripts/statevidence/proportions.py` (`newcombe`), reported by `comparison.py` (`compare`) |
| Tests | `test_comparison.py`: `DifferenceInterval`. `validate_engine.py`: 5,000 tables against Statsmodels |
| Expected result | 20/100 against 30/100: −2.0 to +21.7 points. 40/100 against 55/100: +1.2 to +28.0 points. Agreement with Statsmodels within 1e-12 |
| v0.1.0 | No interval |
| v0.2.0-rc.1 | −2.02 to +21.67 and +1.17 to +28.04 points. Largest difference from Statsmodels: 7.3e-17 |
| Status | Tested |

### SE-03 Support large A/B tests and explain test choice (R-03)

| | |
|---|---|
| Original defect | F-02 (high): 1,200/24,000 against 1,320/24,000 ends with an error. F-08 (medium): Fisher's conservatism is not explained |
| Implementation | `comparison.py` (`significance_test`, `exact_test`, `disagree_at_5_percent`), `proportions.py` (`pooled_z`, `meets_large_sample_condition`, `exact_p_value`, `smallest_margin_view`), `references/methods.md` |
| Tests | `test_comparison.py`: `LargeSampleTest`, `ChoiceOfTest`, `BorderlineEvidence`, `ComputationalLimits`. `validate_engine.py`: z-test, rare events and lopsided samples |
| Expected result | Rates, interval and p-value, with the test named and the reason given |
| v0.1.0 | "Exact implementation capped at 10,000 total units", exit status 2 |
| v0.2.0-rc.1 | +0.50 points (0.10 to 0.90), p = 0.0141, `pooled_two_proportion_z` with its reason |
| Found on the way | F-17: the first version did not finish for lopsided samples. Fixed before release; see the [backlog](backlog-v0.2.0.md#defects-found-while-developing-v020) |
| Status | Tested up to 100,000,000 units. Larger totals are refused |

### SE-04 Follow OpenStax's AI-use terms (R-04)

| | |
|---|---|
| Original defect | F-04 (high): the skill tells Claude to open chapters of books whose terms restrict use with generative AI. One smoke test did so |
| Implementation | `SKILL.md` step 6, `references/sources.md` |
| Tests | `test_methods_index.py`: `AcademicSourcePolicy` |
| Expected result | The skill gives the OpenStax link to the user and never opens it. Each source lists its terms and the date checked |
| v0.1.0 | In the pilot, one of 20 runs requested an OpenStax page (C09, "404 Not Found") |
| v0.2.0-rc.1 | In the pilot, 0 of 20 runs did |
| Status | Done. The text is tested; an instruction cannot guarantee what a model does |

### SE-05 Close the test gaps (R-08)

| | |
|---|---|
| Original defect | F-05 (high): the tests notice 7 of 27 deliberate faults |
| Implementation | `tests/test_regressions.py`, `tests/test_boundaries.py`, `docs/validation/check_test_strength.py` |
| Tests | The faults themselves: each must make at least one test fail |
| Expected result | 27 of 27, and the original 32 tests unchanged |
| v0.1.0 | 7 of 27 |
| v0.2.0-rc.1 | 27 of 27 before the engine was changed. 44 of 44 at the end of P0 and 52 of 52 in rc.1, after faults were added for new behaviour |
| v0.2.0-rc.2 | 73 of 73, with 21 faults for the new behaviour |
| Status | Tested. These are hand-picked faults, not a mutation score; see [release criteria](release-criteria.md) |

### SE-06 Correct contradictory documents (R-10)

| | |
|---|---|
| Original defect | F-07 (medium): the README and evaluation report contradict the repository on licence, CI, release files and testing |
| Implementation | `README.md`, `docs/evaluation.md`, `docs/product-case-study.md` |
| Tests | Read against the repository. `test_release.py` `VersionIdentifiers` keeps the version the same everywhere |
| Expected result | No statement that the repository contradicts |
| v0.1.0 | Five contradictions, listed in F-07 |
| v0.2.0-rc.1 | All five corrected. The text of the GitHub description is in the [release criteria](release-criteria.md#to-release) |
| Status | Done |

## P1 items

| Requirement | Finding | Item | Implementation | Verification | Result | Status |
|---|---|---|---|---|---|---|
| R-05 | F-09 | SE-08 | `campaign_audit.py` (`describe_group`, `describe_groups`) | `test_group_uncertainty.py` | Every rate has a Wilson interval; groups below 30 known outcomes are marked | Tested |
| R-06 | F-10 | SE-09 | `untrusted_text.py`, `SKILL.md` | `test_untrusted_text.py`, pilot C06, C07, C19 | Long labels flagged. The short instruction in C07 was not flagged, but Claude reported it | Tested, with a known limit |
| R-07 | F-11 | SE-10 | `references/methods_index.json` | `test_methods_index.py`, `check_sources.py` | 4 methods with worked examples that the engine reproduces | Tested |
| R-08, R-09 | F-06, F-15, F-18 | SE-07 | `.github/workflows/`, `docs/validation/` | `test_workflow.py`; [first run on GitHub](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49383520379) | 19 of 19 jobs pass on Linux and Windows | Tested |
| R-12 | Code quality | SE-11 | `scripts/statevidence/` | All tests; old and new engine compared on 20,429 tables and 6,000 files | Identical output | Tested |
| R-13 | F-07 | SE-13 | `tools/build_packages.py` | `test_release.py`; the script's own checks | Builds on Linux and Windows are identical | Tested |
| R-14 | – | SE-12 | `evaluation/pilot/` | [Pilot results](../evaluation/pilot/results.md) | 60 of 60 runs scored, 2 cases with failures | Done as a pilot; no accuracy claim |

## Requirements that cover every change

| Requirement | Verification | Result |
|---|---|---|
| R-11 Existing users are not broken | The original 32 tests, unchanged. `test_regressions.py`: every v0.1.0 field and value of the published examples is kept | Pass. Three inputs behave differently on purpose: amounts such as `12.500` need a number format, similar IDs need a confirmation, and Python notation such as `1_000` is refused |
| R-15 The calculator stays safe to run | Review of imports: standard library only, no network, no processes, no evaluation of input | Pass |

## Open findings

| Finding | Planned in | Effect until then |
|---|---|---|
| F-13 Files with one row per customer and month | SE-14 | The rates are withheld, not miscounted |
| F-14 Other file encodings | SE-14 | The engine stops with a technical message |
| F-16 Rounding noise | SE-14 | Cosmetic, such as 9.999999999999998 |
| SE-16 No interval for the relative change and the ratio | SE-16 | Accepted for v0.2.0. The interval for the difference is reported |

The [release risk assessment](release-risk-assessment.md) rates these and the remaining limits.
