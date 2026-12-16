# Backlog and traceability: v0.3.0

Prepared 2026-12-15 for milestone M0 and updated at the end of M1. It orders the items of the [backlog proposal of 2026-12-14](../backlog-v0.3.0.md) by milestone and adds the items found while planning (SE-39 onwards). The proposal stays unchanged as the record of what was proposed then. Priorities and sizes follow its definitions.

## Prioritized backlog

| Order | ID | Item | Capabilities | Priority | Size | Milestone | Status |
|---|---|---|---|---|---|---|---|
| 1 | SE-17a | Read any CSV file and report its data quality (`profile`) | C-01, C-03, C-04, C-05 | P0 | L | M1 | Implemented and tested |
| 2 | SE-35a | Inspect workbooks without opening them; refuse with advice | C-02 | P0 | S | M1 | Implemented and tested |
| 3 | SE-39 | Test that the engine imports only the standard library and no networking module | Architecture | P0 | S | M1 | Implemented and tested |
| 4 | SE-35b | Read `.xlsx` worksheets with openpyxl and defusedxml (decision A) | C-02 | P0 | L | M1 | Implemented and tested |
| 5 | SE-17b | Column roles declared by the user, as the input of every analysis | C-05 | P0 | M | M1 | Implemented and tested for `profile` |
| 6 | SE-40 | JSON Schemas for the report and the interface, checked by a test | Architecture | P1 | S | M1 | Implemented and tested |
| 7 | SE-41 | Skill text: profile first, ask for each decision, keep cell values out of replies | C-27 | P0 | M | M1 | Implemented in `SKILL.md` on the branch; not evaluated |
| 8 | SE-42 | Measure time and memory at the limits | C-01 | P1 | S | M1 | Done on the development machine ([performance](performance.md)); not on CI runners, whose timings vary |
| 9 | SE-46 | Application interface for other programs (decision C) | Architecture | P0 | M | M1 | Implemented and tested |
| 10 | SE-47 | Limits on what the workbook reader holds in memory | C-02 | P0 | M | M1 | Implemented and tested |
| 11 | SE-34 | Check of packages in claude.ai, by the product owner (decision E) | Architecture | P1 | S | M1 | [Instructions](claude-ai-check.md) written; not done |
| 12 | SE-19 | Describe a numeric column | C-07 | P0 | S | M2 | Implemented and tested |
| 13 | SE-36 | Explore a whole table | C-06 | P0 | M | M2 | Implemented and tested |
| 14 | SE-18 | Probability distributions | C-08 | P1 (stretch, decision F) | S to M | M2 | Implemented and tested for five distributions; Poisson deferred (D-93, SE-50) |
| 15 | SE-43 | Missing-value codes declared by the user for an analysis | C-04 | P0 | S | M2 | Implemented and tested |
| 16 | SE-37 | Estimate a mean or a proportion with its interval | C-10, C-11 | P0 | M | M3 | Implemented, tested and validated; not released |
| 17 | SE-44 | One-sample tests for a mean and a proportion | C-12, C-15 | P0 | M | M3 | Implemented, tested and validated; not released |
| 18 | SE-20 | Welch two-sample and paired comparisons of means | C-13, C-14 | P0 | M | M3 | Implemented, tested and validated; not released |
| 19 | SE-16 | Interval for the ratio and percent change of two proportions | C-11, C-15 | P0 | S | Not M3: stretch item S5, not approved | Planned; needs a source |
| 20 | SE-21 | Sample size and power | C-22, C-23 | P1 (stretch, decision F) | M | M4 | Planned |
| 21 | SE-27 | Rules from the question to the method | C-25 | P0 (decision F) | M | M5 | Planned |
| 22 | SE-26 | Explanations with textbook references | C-27, C-28 | P1 | M | M5 | Planned |
| 23 | SE-38 | Correlation | C-19 | P1 | S | M5 or v0.3.x | Planned |
| 24 | SE-25 | Simple linear regression | C-20 | P1 | M | M5 or v0.3.x | Planned |
| 25 | SE-22 | Two-way table test | C-16 | P1 | M | M5 or v0.3.x | Planned |
| – | SE-48 | Read JSON files with a declared mapping | C-30 | P2 | M | M3X, proposed after M3 and before the release | Approved as a planned extension with a minimum scope (D-92); milestone subject to an effort review; no code ([scope](xml-json-ingestion-assessment.md#approved-scope-and-proposed-milestone); [implementation proposal](m3x-json-ingestion-proposal.md), D-130) |
| – | SE-49 | Read XML files with a declared mapping | C-29 | P2 | L | M3X, proposed after M3 and before the release | Approved as a planned extension with a minimum scope (D-92); milestone subject to an effort review; no code ([scope](xml-json-ingestion-assessment.md#approved-scope-and-proposed-milestone)) |
| – | SE-50 | Poisson distribution: probabilities, tails and quantiles of counts | C-08 | P2 | S | When an approved method needs it | Deferred (D-93); about half a day, with the incomplete gamma function of M2. Applications noted by the product owner: defect counts, instrument failure events, manufacturing quality incidents, reliability analysis and customer arrival rates. None is a commitment or a measure of demand |
| – | SE-51 | Protection against repeated-query disclosure: series of reports of the same data | E11 | P1 before any hosted or shared use | M | Not scheduled | Planned as a future requirement (V3-R-27, D-128); no design yet |
| – | SE-52 | Mitigation of differencing attacks: reports that differ by a filter, grouping or threshold | E11 | P1 before any hosted or shared use | M to L | Not scheduled | Planned as a future requirement (V3-R-28, D-128); no design yet |
| – | SE-53 | Resource controls for hosted execution | Architecture | P0 before any hosted service | L | Not scheduled | [Design](hosted-resource-controls.md) proposed (V3-R-29, D-130); not built |
| – | SE-23, SE-24 | More than two means; correction for many comparisons | C-17 | P2 | M | v0.4.0 | Deferred |
| – | SE-29 | Rank-based tests | C-18 | P2 | M | v0.4.0 | Deferred; needs a source |
| – | SE-45 | Chart data in results | C-24 | P2 | M | v0.4.0 | Deferred |
| – | SE-28, SE-30 to SE-33 | Logistic regression, classifier evaluation, Bayesian comparison, difference in differences, forecasting | – | P2 | – | Later | Deferred |
| – | SE-14, SE-15 | Rest from v0.2.0 | – | P2 | – | Later | Deferred; SE-17a covers other encodings |

## Traceability

From each requirement in the [product requirements](product-requirements.md#requirements) to the code and the tests that show it. Code paths are relative to `.claude/skills/statistical-evidence/scripts/statevidence/`. Test classes are in `tests/`.

| Requirement | Backlog | Code | Tests | Status |
|---|---|---|---|---|
| V3-R-01 Read any delimited file | SE-17a | `input_file.py`, `delimited_table.py` | `test_tabular_input.py`: `ReadingTheFile`, `Delimiters`, `Records`; `test_data_quality_properties.py`: `GeneratedTables` | Tested |
| V3-R-02 Never guess encoding or delimiter | SE-17a | `input_file.py`, `delimited_table.py` | `test_tabular_input.py`: `Encodings`, `Delimiters`; `test_data_quality.py`: `Ambiguity` | Tested |
| V3-R-03 Inspect, never open, workbooks | SE-35a | `workbook_check.py` | `test_data_quality.py`: `RefusedFiles`; `test_data_quality_boundaries.py`: `ArchiveSizes`; `test_workbook_reading.py`: `ArchiveChecks` | Tested; reading replaced by V3-R-13 |
| V3-R-04 Missing values reported, codes not counted as missing | SE-17a | `cell_values.py`, `column_profile.py` | `test_cell_values.py`: `MissingAndSpecialValues`; `test_data_quality.py`: `MissingValues` | Tested |
| V3-R-05 Value kinds; ambiguity kept until decided | SE-17a | `cell_values.py` | `test_cell_values.py`: `Numbers`, `Dates`, `OtherKinds`; `test_data_quality_boundaries.py`: `Times` | Tested |
| V3-R-06 Duplicates and keys reported, never merged | SE-17a | `duplicate_records.py` | `test_data_quality.py`: `Duplicates`; `test_data_quality_boundaries.py`: `Keys`, `ListedLocations` | Tested |
| V3-R-07 Untrusted content reported; no cell values | SE-17a | `cell_values.py`, `personal_data.py`, `data_quality.py` | `test_cell_values.py`: `FormulaLikeCells`, `HiddenCharacters`, `PersonalData`; `test_data_quality.py`: `UntrustedContent`; `test_data_quality_properties.py` (no leaks) | Tested |
| V3-R-08 Limits before the work | SE-17a, SE-35a, SE-47 | `input_file.py`, `delimited_table.py`, `workbook_check.py`, `workbook_archive.py`, `workbook_sheet.py` | `test_tabular_input.py`: `Limits`; `test_data_quality_boundaries.py`: `DocumentedDefaults`, `ArchiveSizes`, `GrowingFile`; `test_workbook_reading.py`: `Limits`, `SheetScan`, `ReaderMemory` | Tested |
| V3-R-09 Contract name and version | SE-17a | `data_quality.py`, `interface.py` | `test_data_quality.py`: `CleanFile`; `test_interface.py`: `Success` | Tested |
| V3-R-10 Standard library only, no networking | SE-39 | All engine modules; optional packages only in `workbook_reader.py` | `test_engine_independence.py` | Tested |
| V3-R-11 v0.2.0 unchanged | – | `analyze.py` and the v0.2.0 modules | All v0.2.0 test files, unchanged | Tested |
| V3-R-12 Roles declared by the user | SE-17b | `column_roles.py` | `test_column_roles.py` | Tested for `profile` |
| V3-R-13 Excel worksheets | SE-35b, SE-47 | `workbook_reader.py`, `workbook_sheet.py`, `workbook_archive.py` | `test_workbook_reading.py` (the classes that read worksheets need openpyxl and are skipped without it) | Tested |
| V3-R-14 Describe numeric and categorical columns | SE-19, SE-36, SE-43 | `descriptive.py`, `categorical.py`, `exact_numbers.py`, `exploration.py` | `test_numeric_summary.py`: `NistReferenceDatasets`, `Definitions`, `Percentiles`, `Outliers`, `SmallAndDegenerateSamples`; `test_categorical_summary.py`; `test_exact_numbers.py`; `test_exploration.py`; `docs/validation/validate_statistics.py` | Tested |
| V3-R-15 Six distributions | SE-18 | `distributions.py` | `test_distributions.py`: `PrintedTables`, `ClosedForms`, `Quantiles`, `Requests`; `docs/validation/validate_statistics.py` | Five of six tested; Poisson planned (D-83), so the requirement is open |
| V3-R-16 Every estimate has an interval and a method name | SE-37 | `inference.py`, `inference_methods.py` | `test_inference.py`: `ReportingFields`; `test_inference_contract.py`: `Reports`; `test_inference_properties.py`: `TMethods`, `Proportions` | Tested (M3) |
| V3-R-17 One-sample, Welch, paired and one-proportion tests | SE-20, SE-44 | `inference_methods.py`, `inference.py` | `test_inference_methods.py`: `OneMean`, `WelchTwoMeans`, `PairedMeans`, `OneProportionExact`, `OneProportionScore`, `Wilson`; `test_inference.py`: `Designs`, `MultipleComparisons`; `docs/validation/validate_inference.py` | Tested; validated against exact and independent references (M3) |
| V3-R-18, V3-R-21 | SE-21, SE-27 | – | – | Planned |
| V3-R-19 Assumptions listed | SE-36 | `exploration.py` (`assumptions_not_checked`, unit and number-format checks); in M3, `inference.py` (each result's `assumptions`, D-120) | `test_exploration.py`: `MissingValues` (`test_how_numbers_are_written_must_be_clear`, `test_percentages_and_currencies_are_never_mixed`); `test_inference.py`: `Refusals` | Tested for exploration (M2) and inference (M3); open for M4 |
| V3-R-20 Reference entry with a worked example | SE-26 | `references/methods_index.json` (D-84) | `test_methods_index.py`; `docs/validation/check_sources.py` | Entries for the four M2 methods; their sections were checked by Claude for number, title and the terms cited, not read in full by a person. In M3, entries for the six M3 methods; their sections were read by Claude through a web-fetch agent, not by a person |
| V3-R-22 Skill text: profile first | SE-41 | `SKILL.md` | `test_contracts.py`: `SkillText` (consistency with the engine only) | Implemented; not evaluated |
| V3-R-23 JSON Schemas | SE-40 | `schemas/` | `test_contracts.py`: `Validator`, `ReportSchema`, `InterfaceSchemas`; `test_analysis_contracts.py` (exploration 1.0.0 and 1.1.0, distribution 1.0.0, interface 1.2.0, and requests of 1.0.0 and 1.1.0); `test_inference_contract.py` (inference 1.0.0, disclosure 1.0.0) | Tested |
| V3-R-24 Application interface | SE-46 | `interface.py` (1.0.0; 1.1.0 adds `exploratory_analysis` and `probability_distribution`, D-81; 1.2.0 adds `statistical_inference` and the reporting modes, D-122) | `test_interface.py`: `Success`, `Errors`; `test_analysis_contracts.py`; `test_command_line_analysis.py` | Tested |
| V3-R-25 Processing apart from findings | – | `data_quality.py` | `test_data_quality.py`: `CleanFile`; `test_contracts.py`: `ReportSchema` | Tested |
| V3-R-26 What a report withholds, and why | E11 | `disclosure.py`, `exploration.py`, `inference.py`, `schemas/disclosure-1.0.0.schema.json` | `test_disclosure.py`: `Modes`, `Labels`, `Numbers`, `Groups`, `SmallGroupsShown`; `test_inference.py`: `Privacy`; `test_inference_contract.py` | Tested (M3) |
| V3-R-27, V3-R-28, V3-R-29 | SE-51, SE-52, SE-53 | – | – | Planned |

The command line is tested in `test_data_quality.py`: `CommandLine`. Hand-picked faults for these requirements are in `docs/validation/check_test_strength.py`, after the comment "Data quality report (v0.3.0 M1)", and for M3 after the comment "M3: inference (E1-E10) and the reporting modes (E11)". The reporting modes (E11) are tested in `test_disclosure.py`: `Modes`, `Labels`, `Numbers`, `Groups`, `SmallGroupsShown`.
