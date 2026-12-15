# Backlog and traceability: v0.3.0

Prepared 2026-12-15 for milestone M0. It orders the items of the [backlog proposal of 2026-12-14](../backlog-v0.3.0.md) by milestone and adds the items found while planning (SE-39 onwards). The proposal stays unchanged as the record of what was proposed then. Priorities and sizes follow its definitions.

## Prioritized backlog

| Order | ID | Item | Capabilities | Priority | Size | Milestone | Status |
|---|---|---|---|---|---|---|---|
| 1 | SE-17a | Read any CSV file and report its data quality (`profile`) | C-01, C-03, C-04, C-05 | P0 | L | M1 | Implemented and tested |
| 2 | SE-35a | Inspect workbooks without opening them; refuse with advice | C-02 | P0 | S | M1 | Implemented and tested |
| 3 | SE-39 | Test that the engine imports only the standard library and no networking module | Architecture | P0 | S | M1 | Implemented and tested |
| 4 | SE-35b | Read `.xlsx` worksheets, or keep refusing them | C-02 | P0 | M to L | M1 | Waiting for decision A |
| 5 | SE-17b | Column roles declared by the user, as the input of every analysis | C-05 | P0 | M | M1 | Planned |
| 6 | SE-40 | JSON Schema for contract `data_quality` 1.0.0, checked by a test | Architecture | P1 | S | M1 | Planned |
| 7 | SE-41 | Skill text: profile first, ask for each decision, keep cell values out of replies | C-27 | P0 | M | M1 | Planned; changes `SKILL.md` in the repository only |
| 8 | SE-42 | Measure time and memory at the limits on the CI runners | C-01 | P1 | S | M1 | Waiting for decision D (push) |
| 9 | SE-34 | Trial of packages in claude.ai | Architecture | P0 if decision B allows packages | S | M2 | Waiting for decision B |
| 10 | SE-19 | Describe a numeric column | C-07 | P0 | S | M2 | Planned |
| 11 | SE-36 | Explore a whole table | C-06 | P0 | M | M2 | Planned |
| 12 | SE-18 | Probability distributions | C-08 | P0 | S to M | M2 | Planned |
| 13 | SE-43 | Missing-value codes declared by the user for an analysis | C-04 | P0 | S | M2 | Planned |
| 14 | SE-37 | Estimate a mean or a proportion with its interval | C-10, C-11 | P0 | M | M3 | Planned |
| 15 | SE-44 | One-sample tests for a mean and a proportion | C-12, C-15 | P0 | M | M3 | Planned |
| 16 | SE-20 | Welch two-sample and paired comparisons of means | C-13, C-14 | P0 | M | M3 | Planned |
| 17 | SE-16 | Interval for the ratio and percent change of two proportions | C-11, C-15 | P0 | S | M3 | Planned; needs a source |
| 18 | SE-21 | Sample size and power | C-22, C-23 | P0 | M | M4 | Planned |
| 19 | SE-27 | Rules from the question to the method | C-25 | P1 | M | M5 | Planned |
| 20 | SE-26 | Explanations with textbook references | C-27, C-28 | P1 | M | M5 | Planned |
| 21 | SE-38 | Correlation | C-19 | P1 | S | M5 or v0.3.x | Planned |
| 22 | SE-25 | Simple linear regression | C-20 | P1 | M | M5 or v0.3.x | Planned |
| 23 | SE-22 | Two-way table test | C-16 | P1 | M | M5 or v0.3.x | Planned |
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
| V3-R-03 Inspect, never open, workbooks | SE-35a | `workbook_check.py` | `test_data_quality.py`: `RefusedFiles`; `test_data_quality_boundaries.py`: `ArchiveSizes` | Tested |
| V3-R-04 Missing values reported, codes not counted as missing | SE-17a | `cell_values.py`, `column_profile.py` | `test_cell_values.py`: `MissingAndSpecialValues`; `test_data_quality.py`: `MissingValues` | Tested |
| V3-R-05 Value kinds; ambiguity kept until decided | SE-17a | `cell_values.py` | `test_cell_values.py`: `Numbers`, `Dates`, `OtherKinds`; `test_data_quality_boundaries.py`: `Times` | Tested |
| V3-R-06 Duplicates and keys reported, never merged | SE-17a | `duplicate_records.py` | `test_data_quality.py`: `Duplicates`; `test_data_quality_boundaries.py`: `Keys`, `ListedLocations` | Tested |
| V3-R-07 Untrusted content reported; no cell values | SE-17a | `cell_values.py`, `personal_data.py`, `data_quality.py` | `test_cell_values.py`: `FormulaLikeCells`, `HiddenCharacters`, `PersonalData`; `test_data_quality.py`: `UntrustedContent`; `test_data_quality_properties.py` (no leaks) | Tested |
| V3-R-08 Limits before the work | SE-17a, SE-35a | `input_file.py`, `delimited_table.py`, `workbook_check.py` | `test_tabular_input.py`: `Limits`; `test_data_quality_boundaries.py`: `DocumentedDefaults`, `ArchiveSizes`, `GrowingFile` | Tested |
| V3-R-09 Contract name and version | SE-17a | `data_quality.py` | `test_data_quality.py`: `CleanFile` | Tested; schema planned (SE-40) |
| V3-R-10 Standard library only, no networking | SE-39 | All engine modules | `test_engine_independence.py` | Tested |
| V3-R-11 v0.2.0 unchanged | – | `analyze.py` and the v0.2.0 modules | All v0.2.0 test files, unchanged | Tested |
| V3-R-12 Roles declared by the user | SE-17b | – | – | Planned |
| V3-R-13 Excel worksheets | SE-35b | – | – | Waiting for decision A |
| V3-R-14 to V3-R-22 | SE-19 to SE-44 | – | – | Planned |

The command line is tested in `test_data_quality.py`: `CommandLine`. Hand-picked faults for these requirements are in `docs/validation/check_test_strength.py`, after the comment "Data quality report (v0.3.0 M1)".
