# Completion report: milestone M1 of v0.3.0

This report is for the product owner. It answers the 19 points that the authorization of 2026-12-15 asked for at the end of M1. Each point gives the result and links to the record that holds the evidence. Status words are those of the [overview](README.md#status-words). **M1 is done on the branch; nothing of v0.3.0 is merged, tagged or released, and M2 is not started.**

## 1. Requirements status

| Requirements | Status |
|---|---|
| V3-R-01 to V3-R-11: delimited files, encodings, workbook inspection, missing values, value kinds, duplicates, untrusted content, limits, contract version, no networking, v0.2.0 unchanged | Implemented and tested |
| V3-R-12: roles declared by the user | Implemented and tested for `profile`; its acceptance criterion applies to the analysis commands of M2 to M4 |
| V3-R-13: `.xlsx` worksheets | Implemented and tested under the controls of decision A |
| V3-R-22: skill text, profile first | Implemented in `SKILL.md` in the repository and tested for consistency with the engine; not evaluated (development cases are M5) |
| V3-R-23 to V3-R-25, added in M1: JSON Schemas, application interface, processing kept apart from findings | Implemented and tested |
| V3-R-14 to V3-R-21: statistical methods, method selection | Planned (M2 to M5) |

Nothing is validated in the sense of the status words: the data quality report has not been tried by users or on real files. See [product requirements](product-requirements.md#requirements).

## 2. Architecture decisions

ADR-11 to ADR-16 are new: openpyxl as an optional package (ADR-11), a separate scan of each worksheet to check openpyxl (ADR-12), limits on what the reader holds in memory (ADR-13), a profile is not a verdict on the data (ADR-14), a provider-independent application interface (ADR-15), and a path to extract the engine into a package (ADR-16). ADR-04 is superseded by ADR-11, ADR-08 is accepted on the conditions of decision C, and ADR-09 is accepted with the modifications of decision B. The decision log records D-54 to D-67. See the [architecture](architecture.md#architecture-decisions) and the [decision log](../decision-log.md).

## 3. Dependency inventory and licences

The statistical core and `profile` for CSV files need only the Python standard library. Reading `.xlsx` workbooks needs three optional packages, pinned with their hashes in `requirements/excel.txt`:

| Package | Version | Licence | Role |
|---|---|---|---|
| openpyxl | 3.1.5 | MIT | Reads one worksheet in read-only mode |
| et-xmlfile | 2.0.0 | MIT; includes code from Python's standard library under the Python licence | Needed by openpyxl |
| defusedxml | 0.7.1 | Python Software Foundation licence | Protects openpyxl's XML parsing |

Each has the ten-point review of decision B in the [dependency assessment](architecture.md#workbook-packages). NumPy, SciPy, statsmodels, matplotlib and pandas are approved for evaluation only and are not used at run time; SciPy and statsmodels remain independent references in CI, as in v0.2.0. The development tools in `requirements/validation.txt` and `requirements/mutation.txt` are unchanged.

## 4. Excel capabilities and limitations

`profile` reads one worksheet of an `.xlsx` workbook. The archive is checked before anything is parsed, any document type declaration is refused, the worksheet is chosen explicitly when there are several, values keep the kind the workbook stores (identifiers, leading zeros and spaces stay as text), and differences between the shown and the stored value are reported, never applied. Formulas are never run: the report reads the saved results and counts formulas and formulas without saved results. Macro-enabled, binary, legacy `.xls` and encrypted workbooks, workbooks with external links and workbooks with two worksheets of one name are refused; links and macros are found by their part names and by what declares them. Without the optional packages, a workbook is refused with advice to save a CSV UTF-8 copy.

Limitations: a saved formula result may be out of date; in the 1904 date system a serial number below 1 is read as a time of day; rich text, comments, data validation, conditional formatting and colours are not reported; `max_workbook_elements` can refuse a real workbook with very many links; data connections and embedded objects are reported only when their parts have the usual names. See [read workbooks](data-quality-report.md#read-workbooks).

## 5. Report schema

Three JSON Schemas (draft 2020-12) are part of the engine, in `scripts/statevidence/schemas/`: the report (`data_quality` 1.0.0) and the request and response of the application interface (1.0.0). A test validates reports of many inputs with a validator written in the tests, not in the engine (`tests/json_schema_subset.py`). See the [contracts](architecture.md#contracts) and [fields of the report](data-quality-report.md#fields-of-the-report).

## 6. Automated tests

557 tests: the 251 tests of v0.2.0, whose 18 files are unchanged, and 306 new ones. All pass on Python 3.14.11 and 3.12.10 without the workbook packages (49 workbook tests skipped) and on Python 3.14.11 with them, where none may be skipped. Branch coverage is 99%: 1,626 statements with 2 missed and 488 branches with 2 partial; the gaps are the call of `main()` when the script runs, a write mode the reader never uses, and a line of the check for document type declarations that no part can reach. All 120 hand-picked faults were noticed, among them 18 new ones for workbooks, roles, the interface and the report's status. The SciPy and statsmodels cross-checks of the v0.2.0 methods pass with a largest difference of 3.3e-15. See [M1 results](README.md#m1-results).

## 7. Mutation analysis

Cosmic Ray generated every mutant its operators allow in the engine, and the full test suite ran against each, with the workbook packages installed. Two complete runs were made; both are reported.

**First run, on commit `a9fa927`** (2026-12-15, 12:55 to 13:22 UTC, 27 minutes):

| Mutants | Killed | Survived | Documented as equivalent | Unexplained | Raw score | Adjusted score |
|---|---|---|---|---|---|---|
| 3,875 | 3,691 | 184 | 61 | 123 | 95.25% | 96.78% |

The raw score is killed divided by all mutants; the adjusted score leaves out survivors documented as equivalent. The run failed: one documented explanation no longer matched any mutant, because the code it described had been rewritten, and the runner treats that as an error. The project's rule is that each unexplained survivor gets a test, or is documented as equivalent when no input can reveal it. Working through the 123 found two security problems, which were fixed (see [security verification](security-verification.md#problems-found-and-fixed-during-m1)): links to other files and macros were found only by their usual part names, and a choice between two worksheets of one name was a silent guess.

**Second run, on the final commit** `9da0883` (2026-12-15, 13:54 to 14:19 UTC, 25 minutes, from a clean worktree of the commit):

| Mutants | Killed | Survived | Documented as equivalent | Unexplained | Stale explanations | Raw score | Adjusted score |
|---|---|---|---|---|---|---|---|
| 3,894 | 3,786 | 108 | 108 | 0 | 0 | 97.23% | 100% |

The run passed. The adjusted score of 100% means only that every survivor has a documented reason; it is as sound as those 108 reasons. They were written and checked by the developer against the code, not by an independent reviewer. The raw score, 97.23%, does not depend on them. Each exclusion and its reason is in [`equivalent_mutants.json`](../validation/equivalent_mutants.json); by kind:

| Kind | Mutants | Example |
|---|---|---|
| A comparison or index that cannot give another result, given what the code before it guarantees | 67 | A set of names is never longer than the list it was made from, so `<` and `!=` agree |
| The size of each read from a workbook part | 18 | Reading in pieces of another size gives the same facts; a size of zero or less reads the whole part at once. These change memory use, which the tests do not measure, not results |
| `is` in place of `==` or `!=` | 14 | Equal on CPython because it keeps one object for small integers, `True` and `False`, types and names written in the program. Equivalent on CPython only, which the engine and CI use |
| An argument or setting that no call uses differently | 7 | `zipfile` opens parts of an archive read from bytes only with mode `'r'` |
| Refused before it could matter | 1 | `keep_links=True`: a workbook that declares a link is refused before openpyxl would read it |
| Unreachable | 1 | A `return` after a parse that always ends by raising |

Between the two runs, 46 survivors were added to the list of equivalents, 1 was added for the new worksheet-name check, and the stale entry was removed; 77 survivors of the first run are now killed by new tests.

## 8. Cross-platform CI

[Run #25](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49556884975) of the workflow "Python tests", for the draft pull request on commit `9da0883`, succeeded on 2026-12-15 in 24 minutes 36 seconds. All 19 jobs passed:

| Jobs | What they check |
|---|---|
| Unit tests, Python 3.10, 3.11, 3.12, 3.13 and 3.14, each on Linux (`ubuntu-latest`) and Windows (`windows-latest`): 10 jobs | Every test with the standard library only, the workbook tests skipped; then every test again with openpyxl and defusedxml installed from `requirements/excel.txt`, where the workbook tests must run |
| Coverage and cross-checks, Python 3.12 and 3.14 on Linux and Windows: 4 jobs | Branch coverage of at least 95% with the workbook packages; the v0.2.0 methods against SciPy, statsmodels and exact arithmetic, failing above a difference of 1e-12; every hand-picked fault noticed |
| Documents and evaluation results | Links, anchors and the product description of every document; the answer keys and tables of the pilot and targeted evaluations, recomputed from their published data |
| Release packages on Linux and on Windows, and the same packages on both | Both packages build from the commit and pass their checks, and both systems produce identical files |
| Mutation score (Python 3.14, Linux) | The complete run gave the same figures as the local run: 3,894 mutants, 3,786 killed, 108 survived, all documented as equivalent; raw 97.23%, 100% without them |
| Release Quality Gate | Every job above succeeded |

So Linux, and Python 3.10, 3.11 and 3.13, are now tested, by CI only. The commit that adds this report changes only Markdown documents; CI runs again for it, and its result is on the pull request.

## 9. Security verification

Each threat that the authorization of 2026-12-15 named has its controls, the tests that show them, the problems found and fixed during M1, and what is not verified: embedded prompt injection, sensitive data, spreadsheet formulas, malformed documents, resource exhaustion, ambiguous identifiers, ambiguous dates and numbers, external references, unsupported formats and third-party packages. Eight problems were found and fixed during M1, among them a document type declaration hidden behind a long comment, a 20 KB workbook that used 534 MiB, and two found by the mutation analysis: links to other files and macros were found only by their usual part names, and a choice between two worksheets of one name was a silent guess. Not verified: no independent security review, penetration test or fuzzing beyond the generated inputs; the behaviour of the skill in claude.ai. See [security verification](security-verification.md).

## 10. Performance

At the default limit of 2,000,000 cells, CSV files took 7 to 10 seconds with a peak of 152 to 315 MiB, and workbooks 15 to 28 seconds with 194 to 407 MiB, on the development machine. M1 lowered the CSV peak by 7 to 29 percent, from 444 to 314 MiB for the largest file, at the same speed. The slowest case within the limits, a workbook combining every limit, took 45 seconds and 514 MiB. Files beyond a limit are refused in under a second at about 50 MiB. The engine has no memory or time limit of its own; a host must set them. Four acceptance criteria are proposed, none in force. See [performance](performance.md).

## 11. Backward compatibility

`audit` and `ab` keep every option and output field of v0.2.0. Their output is identical to `main` in seven compared runs, and `audit` of the example file is identical to `examples/campaign_report.json`. The 18 test files of v0.2.0 are unchanged; `tests/support.py` only gained helpers. The version stays 0.2.0 until release (ADR-10). The published v0.2.0 release, its assets and its tag are unchanged: the tag still points to `a66fd90`, and the asset checksums on GitHub match those recorded at publication.

## 12. Risk register

K-20, K-25, K-26 and K-28 were updated, and K-34 to K-40 added: openpyxl internals, a legitimate workbook refused by the element limit, no time limit, supply chain, out-of-date formula results, XML or JSON work started before approval, and data connections or embedded objects not reported because their parts have unusual names. See the [risk register](risk-register.md).

## 13. Traceability matrix

Every requirement links to its backlog items, code and test classes, including V3-R-22 to V3-R-25. See [traceability](backlog.md#traceability).

## 14. Changed-file inventory

57 files differ from `main`: 48 added and 9 changed. Nothing was deleted or renamed.

| Area | Added | Changed |
|---|---|---|
| Engine (`scripts/statevidence/`) | 14 modules for reading files, profiling columns, workbooks, roles and the interface, and 3 JSON Schemas | `__init__.py` (its description), `analyze.py` (the `profile` command) |
| Skill | | `SKILL.md`: profile a file first, treat data as data |
| Tests (`tests/`) | 11 test files, a JSON Schema validator for the tests and a builder of workbook files | `support.py`: helpers only. The 18 test files of v0.2.0 are unchanged |
| Validation (`docs/validation/`) | `measure_profile.py` | `check_test_strength.py` (new faults), `equivalent_mutants.json` (new reasons, and one stale entry removed) |
| CI | | `.github/workflows/tests.yml`: each unit-test job runs the tests a second time with the workbook packages, which must then run; the coverage and mutation jobs install them too |
| Dependencies | `requirements/excel.in` and `requirements/excel.txt`, pinned with hashes | |
| Records | 15 documents in `docs/v0.3.0/`, among them this report | `docs/decision-log.md` (D-43 to D-67), `docs/development.md` (the workbook packages and the new checks) |

The full list is in the [pull request](#15-draft-pull-request).

## 15. Draft pull request

[hbezverkov/stat-evidence-ai#5](https://github.com/hbezverkov/stat-evidence-ai/pull/5), "v0.3.0 M1: data foundation (draft, do not merge)", opened on 2026-12-15 as a draft from `feature/v0.3.0-statistical-engine` into `main` under decision D. GitHub does not allow a draft pull request to be merged. It is not merged, and no tag or release was made.

## 16. Remaining effort

Engineering days, Claude-assisted, with about ±50% uncertainty, from the [milestone estimates](product-requirements.md#estimated-development-costs): M2 3 to 5, M3 5 to 8, M4 3 to 5, M5 3 to 5, M6 3 to 5, so 17 to 28 days for the full scope. Without the stretch capabilities, mainly sample size and power (M4), it is 14 to 23 days. The product owner's time is about 10 to 17 hours of review, development cases and the acceptance test in claude.ai. M1 was not timed, so its estimate of 2 to 8 days cannot be checked. No expense is needed.

## 17. Minimum viable scope

The ten priorities of decision F are the minimum: CSV and Excel ingestion and data quality are implemented and tested; exploratory analysis, descriptive statistics, confidence intervals, hypothesis tests, method selection, assumption assessment, structured reporting of method results and reference traceability for new methods remain. Probability and sampling distributions, sample size and power, and the deferred methods are stretch. See [minimum viable scope](capability-matrix.md#minimum-viable-scope).

## 18. Decisions requiring approval

1. Start M2.
2. Approve, change or reject the [XML and JSON assessment](xml-json-ingestion-assessment.md).
3. Adopt, change or reject the [performance criteria](performance.md#recommended-acceptance-criteria).
4. Run the [10-minute check in claude.ai](claude-ai-check.md) when convenient.
5. Keep probability distributions as stretch.

Not to be decided now, and not done: merging this pull request, a v0.3.0 tag or release, the benchmark, and asking OpenStax. See [decisions after M1](README.md#decisions-after-m1).

## 19. Plan for M2

M2 adds the first analysis on top of the profile, in this order:

1. **Describe a numeric column** (SE-19, C-07): count, mean, median, standard deviation, quartiles with the definition named, range, with `n` and the excluded cells. Verified against the NIST StRD certified values for univariate summary statistics and against exact fractions.
2. **Explore a whole table** (SE-36, C-06): a summary of each column by its declared role, counts and shares of categories, and outliers reported by a stated rule, never removed.
3. **Missing-value codes for an analysis** (SE-43, C-04): codes that the user declares, recorded in the result.
4. **Probability distributions** (SE-18, C-08), only if they stay in scope as stretch.

Each method gets a result contract with a version and a schema, an assumption list, a reference entry with an original worked example, and an independent reference that does not share code with it. Exit criteria: V3-R-14 and V3-R-19 for these methods, all tests and checks passing, and a mutation score of at least 85%. Estimated 3 to 5 engineering days. M2 starts only with the product owner's approval.
