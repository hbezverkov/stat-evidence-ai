# Traceability matrix: v0.2.0

Each requirement, traced from the original defect to the evidence that it is met. Requirements (R) are defined in [requirements.md](requirements.md). Findings (F) and their original wording stay unchanged in the [v0.1.0 validation report](validation/v0.1.0-validation.md).

"Actual result" was measured on 2026-12-14 by running v0.1.0 and v0.2.0-rc.1 on the same input. Status words: **tested** means automated checks pass on the development computer, **done** is a document change. Nothing here is released.

Code paths are relative to `.claude/skills/statistical-evidence/`. Run one test class with, for example, `python -m unittest tests.test_comparison.DifferenceInterval`.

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
| v0.2.0-rc.1 | 27 of 27 before the engine was changed. 44 of 44 at the end of P0 and 52 of 52 now, after faults were added for new behaviour |
| Status | Tested. These are hand-picked faults, not a mutation score; see [release criteria](release-criteria.md) |

### SE-06 Correct contradictory documents (R-10)

| | |
|---|---|
| Original defect | F-07 (medium): the README and evaluation report contradict the repository on licence, CI, release files and testing |
| Implementation | `README.md`, `docs/evaluation.md`, `docs/product-case-study.md` |
| Tests | Read against the repository. `test_release.py` `VersionIdentifiers` keeps the version the same everywhere |
| Expected result | No statement that the repository contradicts |
| v0.1.0 | Five contradictions, listed in F-07 |
| v0.2.0-rc.1 | Four corrected. The fifth, the description on GitHub, can only be changed by the product owner; the proposed text is in the [release criteria](release-criteria.md#to-release) |
| Status | Done, except the GitHub description |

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
| R-11 Existing users are not broken | The original 32 tests, unchanged. `test_regressions.py`: every v0.1.0 field and value is kept | Pass |
| R-15 The calculator stays safe to run | Review of imports: standard library only, no network, no processes, no evaluation of input | Pass |

## Open findings

| Finding | Planned in | Effect until then |
|---|---|---|
| F-13 Monthly data and IDs that differ in letter case | SE-14 | Monthly data is blocked, not miscounted. `c1` and `C1` count as two customers without a warning |
| F-14 Number formats | SE-14 | `$60` and `1,200` are left out with a general warning. Leaving out only the large amounts lowers the mean |
| F-16 Rounding noise | SE-14 | Cosmetic, such as 9.999999999999998 |
| F-19 Decimal commas | SE-14 | `1.234` is read as 1.234 without a warning. The method notes tell Claude to ask |
| F-20 Relative lift without a unit | SE-14 | Claude can misread 2.913 as "2.9 times" instead of 3.9 times |

The [release risk assessment](release-risk-assessment.md) rates each of them and recommends which ones should block the release.
