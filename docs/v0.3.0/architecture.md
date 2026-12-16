# Architecture: v0.3.0

Prepared 2026-12-15 for milestone M0 and updated at the end of M1 and during M2. It describes how the campaign calculator of v0.2.0 grows into a general statistical engine. Implemented and tested on the branch `feature/v0.3.0-statistical-engine`: ingestion of CSV files and `.xlsx` worksheets, validation, profiling, the data quality report and the application interface (M1); descriptive statistics, the exploration report and five probability distributions (M2). None of it is released. Everything else here is a plan.

## Principles

1. **The engine calculates; the AI layer explains.** Every number comes from deterministic code. The AI layer (today Claude with the skill text) chooses what to run, asks the user for decisions and words the result. It never replaces a number.
2. **The engine runs alone.** It needs no language model, no AI subscription, no network connection and no external API. It is plain Python and is run from the command line or imported. Its core uses only the standard library; optional packages serve single capabilities, such as reading `.xlsx` worksheets, and the core works without them ([ADR-11](#adr-11-read-xlsx-worksheets-with-openpyxl-as-an-optional-package)).
3. **Local by default.** The engine reads files from the local disk and writes JSON to standard output. It sends nothing anywhere. A customer dataset is never transmitted to an external AI service without the customer's explicit authorization; this is a rule for every integration below.
4. **Report, never transform.** Ambiguous data are reported and the user decides. The engine does not correct, remove, fill in or reinterpret values. A decision that changes a result is an explicit option, and it is repeated in the output.
5. **Versioned contracts.** Every output names its contract and version. Field names and meanings of a published contract do not change within a major version.
6. **Backward compatibility.** The `audit` and `ab` commands of v0.2.0 keep their options and every output field. The 251 tests of v0.2.0 run unchanged.

## Layers

```mermaid
flowchart TB
    A[Application integration<br/>command line today; API, website, other AI providers later] --> B[AI interpretation<br/>skill text; separate from the engine]
    A --> C[Structured results and reporting<br/>versioned JSON contracts]
    C --> D[Method selection<br/>rules over implemented methods]
    D --> E[Assumption assessment]
    E --> F[Statistical computation]
    F --> G[Profiling]
    G --> H[Validation]
    H --> I[Ingestion]
    C --> J[Evidence and reference management]
    C --> K[Visualization data]
```

Arrows point from a layer to the layers it uses. No lower layer imports a higher one, and no engine layer imports the AI layer.

| Layer | Responsibility | Modules (under `.claude/skills/statistical-evidence/scripts/`) | Status |
|---|---|---|---|
| Ingestion | Read bytes within limits; recognise the format; decode without guessing; split records; read one worksheet of a workbook | `statevidence/input_file.py`, `delimited_table.py`, `workbook_check.py`, `workbook_archive.py`, `workbook_sheet.py`, `workbook_reader.py`; v0.2.0: `campaign_file.py` | Implemented and tested (CSV; `.xlsx` with the optional packages) |
| Validation | Say what each cell holds; find hidden characters, formula-like text, personal data; check values against the roles the user declares | `cell_values.py`, `personal_data.py`, `column_roles.py`; v0.2.0: `amounts.py`, `outcomes.py`, `customer_ids.py`, `untrusted_text.py` | Implemented and tested |
| Profiling | Summarise columns and duplicate records | `column_profile.py`, `duplicate_records.py` | Implemented and tested |
| Statistical computation | Descriptive statistics, distributions, estimates, intervals, tests, power | `exact_numbers.py`, `descriptive.py`, `categorical.py`, `distributions.py`; v0.2.0: `proportions.py`, `comparison.py` | v0.2.0 methods released; descriptive statistics and the normal, t, chi-square, F and binomial distributions implemented and tested (M2); the rest planned |
| Method selection | Map a question and declared roles to a method | – | Planned (C-25) |
| Assumption assessment | Checked and user-confirmable assumptions per method | v0.2.0: independence statement in `analyze.py` | Planned (C-26) |
| Evidence and reference management | Method index, sources and licences | `references/methods_index.json`, `references/sources.md` | v0.2.0 released; entries for new methods planned |
| Visualization | Chart data from results; images only in an application | – | Deferred (C-24) |
| Structured results and reporting | Findings, status, contracts and their JSON Schemas | `data_quality.py`, `quality_findings.py`, `exploration.py`, `schemas/`; v0.2.0: `campaign_audit.py` | Data quality and exploration reports implemented and tested |
| AI interpretation | Ask, explain, cite, keep to the numbers | `SKILL.md` | v0.2.0 released; on this branch, step 2 tells Claude to profile a table first, how to act on its status and how to run and report `explore`, and step 7 how to use `distribution` |
| Application integration | Command line; the application interface for other callers | `analyze.py`, `interface.py` | `profile`, `explore` and `distribution` commands and interface 1.1.0 added; `audit` and `ab` unchanged |

A test (`tests/test_engine_independence.py`) checks principle 2: every engine module imports only the Python standard library and its own package, the workbook reader is imported only when a workbook is read, and no module imports a networking module.

## Contracts

### Inputs

| Interface | Form |
|---|---|
| `python scripts/analyze.py profile PATH [--encoding E] [--delimiter D] [--number-format F] [--date-order O] [--key COLUMN ...] [--sheet NAME] [--header-row ROW] [--role COLUMN=ROLE ...]` | Command line; JSON on standard output; exit status 2 with `Error: …` for invalid options or an unreadable path |
| `statevidence.data_quality.profile_file(path, …, limits=LIMITS, sheet=None, header_row=None, roles=None)` | Python function for local files |
| `statevidence.data_quality.profile_bytes(data, file_name, …)` | Python function for data already in memory, such as an upload to a future application |
| `python scripts/analyze.py explore PATH [the options of profile] [--missing-code COLUMN=CODE ...] [--missing-code-all CODE ...] [--group-by COLUMN] [--percentiles P,P,...] [--percentile-method M] [--rare-count N] [--max-categories N] [--max-groups N]` | Command line; the exploration report as JSON |
| `statevidence.exploration.explore_file(path, limits=LIMITS, **options)` and `explore_bytes(data, file_name, …)` | Python functions; unknown options raise `TypeError`, bad values `ValueError` |
| `python scripts/analyze.py infer [PATH] [the options of profile] [--missing-code …] --analysis JSON [--analysis JSON ...] [--significance-level ALPHA] [--adjustment {none,bonferroni}]` | Command line, added in M3; up to 20 analyses; the file is needed only for analyses of its columns |
| `statevidence.inference.infer_file(path, …)`, `infer_bytes(data, file_name, …)` and `infer_without_file(**options)` | Python functions, added in M3 |
| `--disclosure-mode {privacy_preserving,standard_analytical,detailed_local}`, `--authorize-labels COLUMN`, `--disclosure-threshold K` | Options of `explore` and `infer`, added in M3 ([ADR-17](#adr-17-labels-and-statistics-in-exploration-reports)) |
| `python scripts/analyze.py distribution NAME FUNCTION VALUE [--parameter NAME=VALUE ...]` | Command line; one value of one distribution; exit status 2 also when a result cannot be given reliably |
| `statevidence.distributions.distribution_report(name, function, parameters, value)` | Python function; `ValueError` for a bad request, `NotComputable` (an `ArithmeticError`) when the engine refuses rather than approximates |
| `statevidence.interface.handle(request, allow_paths=False, limits=LIMITS)` | The application interface: a request object in, a response object out ([ADR-15](#adr-15-a-provider-independent-application-interface)) |
| `audit` and `ab` | Unchanged from v0.2.0 |

Invalid options raise `ValueError` (exit status 2). Every problem with the file itself is part of the report, never an exception, so that an application can always show a result.

### Outputs

| Contract | Version | Produced by | Described in |
|---|---|---|---|
| `data_quality` | 1.0.0 | `profile` | [Data quality report](data-quality-report.md); schema `statevidence/schemas/data-quality-report-1.0.0.schema.json` |
| `exploration` | 1.1.0 (M3) | `explore`; the operation `exploratory_analysis` | Schema `exploration-1.1.0.schema.json`; it adds the `disclosure` object, and a value withheld by the mode is null with its reason (D-122). It embeds the data quality report unchanged. The 1.0.0 schema stays in the folder |
| `inference` | 1.0.0 (M3) | `infer`; the operation `statistical_inference` | Schema `inference-1.0.0.schema.json`, with the `disclosure` object as schema `disclosure-1.0.0.schema.json` |
| `probability_distribution` | 1.0.0 | `distribution`; the operation `probability_distribution` | Schema `distribution-1.0.0.schema.json` |
| Interface request and response | 1.2.0 (M3) | `interface.handle` | Schemas `interface-request-1.2.0.schema.json` and `interface-response-1.2.0.schema.json`, which add `statistical_inference` and the disclosure options. The 1.0.0 and 1.1.0 schemas stay unchanged in the same folder, and requests of those versions are still accepted. The response names 1.2.0, and an exploration runs in the privacy-preserving mode unless the request chooses another, so it can withhold what a 1.1.0 response showed (D-122) |
| Campaign audit | v0.2.0 output, no contract field | `audit` | [references/methods.md](../../.claude/skills/statistical-evidence/references/methods.md) |
| Two-proportion comparison | v0.2.0 output, no contract field | `ab` | [references/methods.md](../../.claude/skills/statistical-evidence/references/methods.md) |

Version rules for a contract: **major** when a field is removed or renamed or its meaning changes; **minor** when a field or a finding code is added; **patch** when only wording changes. A consumer must ignore fields it does not know. The v0.2.0 outputs stay as they are; adding a contract field to them is a minor change that can be made when a method reuses them.

The schemas use JSON Schema draft 2020-12. The tests check every report they produce against its schema with a validator in `tests/json_schema_subset.py`, which implements only the keywords the schemas use and refuses any other, so that no rule is skipped silently. Until v0.3.0 is released, version 1.0.0 can still change; the status names changed once on 2026-12-15 (D-57).

## Architecture decisions

### ADR-01 Separate the deterministic engine from the AI layer

**Status:** accepted (continues D-06 of v0.2.0). **Decision:** the engine is plain Python with no AI SDK, no network access and no model calls. The AI layer calls the engine and reads its JSON. **Reason:** results must be reproducible and verifiable without an AI service, and the same engine must serve other AI providers and applications. **Consequence:** any explanation that needs language is produced outside the engine and evaluated separately ([verification strategy](verification-strategy.md#three-kinds-of-quality)).

### ADR-02 Versioned output contracts

**Status:** accepted for new outputs. **Decision:** every new output carries `report`, `contract_version` and `engine_version`. **Reason:** an API, a website and the skill will read the same outputs and must detect changes. **Alternative not chosen:** add version fields to the v0.2.0 outputs now; unnecessary churn for released consumers.

### ADR-03 Report, never transform

**Status:** accepted (the product owner's instruction of 2026-12-15). **Decision:** the engine never corrects, removes, imputes or reinterprets data. Ambiguities become `decision` findings with a resolution, and the user's decision is passed back as an option and echoed under `decisions`. **Consequence:** some files need a second run before they can be analysed. That is intended.

### ADR-04 Excel workbooks: inspect without opening

**Status:** superseded on 2026-12-15 by [ADR-11](#adr-11-read-xlsx-worksheets-with-openpyxl-as-an-optional-package); the checks it describes still run before any workbook is read. **Decision (first part of M1):** the engine reads only the ZIP archive's list of parts, with the sizes it declares. It reports macros, external links, data connections, embedded objects and worksheets, and refuses the workbook with advice to export a CSV copy. **Reason:** reading XML from an untrusted workbook needs protection against entity expansion and decompression bombs, and a correct reader of shared strings, dates and number formats is substantial work. **Alternative not chosen yet:** openpyxl with defusedxml, or an own reader.

### ADR-05 Encodings are never guessed

**Status:** accepted. **Decision:** a byte order mark or valid UTF-8 decides the encoding; anything else needs the user's declaration from a fixed list. **Reason:** the same bytes mean different letters in different encodings; a guessing library can be wrong without a sign. **Alternative not chosen:** a character-detection package.

### ADR-06 No cell values in reports

**Status:** accepted. **Decision:** reports hold counts, record numbers, column names in the safe display form of v0.2.0, codes chosen by the program (such as the missing-value code as written, from a fixed list), the file's base name and its SHA-256. They never repeat cell text. **Reason:** reports may be shown to an AI service or shared; personal data and planted instructions in cells must not travel with them.

### ADR-07 Limits are checked before work

**Status:** accepted. **Decision:** size is checked before reading, declared archive sizes before decompression (nothing is decompressed in M1), and columns, records and cells while reading. **Measured** on 2026-12-15 on the development machine (Windows, Python 3.14, another job running): at 2,000,000 cells, profiling took 8 to 11 seconds with a peak working set of 162 to 444 MiB. Limits: 25 MiB, 1,000 columns, 500,000 records, 2,000,000 cells; archives up to 10,000 parts, 500 MiB declared size, and a compression ratio of 200 for parts over 1 MiB. The limits are a `Limits` value that an application can lower. **Updated at the end of M1:** two limits for workbooks were added (ADR-13), and the CSV peaks fell to 151 to 315 MiB ([performance](performance.md)).

### ADR-08 Keep the engine inside the skill folder for v0.3.0

**Status:** accepted on conditions (decision C, 2026-12-15); the conditions are met by ADR-02, ADR-15 and ADR-16. **Decision:** the engine stays at `.claude/skills/statistical-evidence/scripts/statevidence/`, where the skill package and the release process of v0.2.0 expect it. **Alternative:** move it to a top-level package (for example `src/statevidence`) and copy it into the skill at build time. That suits an API and other integrations, but changes packaging, CI and the release checks, so it belongs to the milestone that starts an API.

### ADR-09 Runtime dependencies for statistical methods

**Status:** accepted with modifications (decision B, 2026-12-15). See the [dependency assessment](#dependency-assessment). **Decision:** dependencies are modular. The standard-library core must work without any optional package. NumPy, SciPy, statsmodels, pandas (for controlled data manipulation, never to interpret raw customer data) and, later, matplotlib are approved for evaluation; each needs the ten-point assessment of decision B and its own decision record before it is used. Working, verified calculations of v0.2.0 are not replaced without need, and results computed with a package are verified against published examples, analytical solutions or another independent implementation, never against the same package. **In M1** no statistical method uses a package; only the workbook reader does (ADR-11). **In M2** neither descriptive statistics nor distributions use one; SciPy stays a reference in CI ([SciPy for distributions](#scipy-for-distributions), D-78).

### ADR-10 Version number during development

**Status:** accepted. **Decision:** `__version__` stays `0.2.0` on the development branch until the first v0.3.0 release candidate, as it did before v0.2.0-rc.1. **Reason:** the release tests tie the version to `SKILL.md` and the changelog, which change only for a candidate.

### ADR-11 Read `.xlsx` worksheets with openpyxl as an optional package

**Status:** accepted (decision A, 2026-12-15). **Decision:** one worksheet of an `.xlsx` workbook is read with openpyxl 3.1.5 in read-only mode, with `data_only=True`, `keep_vba=False` and `keep_links=False`, and only when defusedxml is active. The packages are optional and pinned with their hashes in `requirements/excel.txt`; without them, or with an openpyxl outside the reviewed 3.1 line, a workbook is refused with `excel_reader_unavailable` and CSV files work as before. Legacy `.xls`, binary `.xlsb`, macro-enabled and encrypted workbooks are refused.

**Assessment, as decision A requires.** A reader of our own was not needed: every required control could be met around openpyxl.

| Requirement of decision A | How it is met |
|---|---|
| Read-only processing; no formula or macro execution | Read-only mode; formulas are not calculated, because `data_only=True` reads the saved results and openpyxl has no calculation engine; macro-enabled workbooks are refused by their part names before reading, and by what declares them as the reader reads |
| ZIP validation before parsing; compressed and uncompressed size limits; decompression bombs | `workbook_check.py` checks the archive's directory: parts, declared sizes, compression ratio, repeated or encrypted parts ([ADR-07](#adr-07-limits-are-checked-before-work)) |
| Worksheet, row, column and cell limits | A separate scan bounds rows, columns, positions and elements before openpyxl reads the worksheet ([ADR-12](#adr-12-check-openpyxl-against-a-separate-scan-of-the-worksheet)); parts read whole are bounded where they are opened ([ADR-13](#adr-13-limit-what-the-workbook-reader-holds-in-memory)) |
| Explicit worksheet selection | With several worksheets, the user chooses with `--sheet` |
| Formula detection; cached values handled explicitly | The scan counts formulas and formulas without saved results; both are findings |
| No external resource retrieval; external links detected and rejected | Workbooks with external links are refused, by their part names before reading and by what declares them (the workbook's list of external references, a relationship or a content type) as the reader reads; any document type declaration, which external entities need, is refused before reading, as parts are opened, and by defusedxml |
| Identifiers, leading zeros and number formats preserved; no silent conversion | Values keep the kind the workbook stores; differences between shown and stored values are findings |
| Ambiguous dates and numbers | Dates use the workbook's date system; early 1900 dates, dates out of range and numbers beyond 15 digits are findings |
| Actionable errors; CSV fallback | Every refusal says what to do, usually to save the worksheet as CSV UTF-8 |
| Verification not only by openpyxl | Fixtures are written by hand from the Office Open XML parts (`tests/workbook_files.py`) with known expected values, and openpyxl's cells are compared with the separate scan |

**Consequences.** Two packages to follow, licence notices to ship with them, and a dependency on internals of openpyxl 3.1 (ADR-13). openpyxl may be missing in the claude.ai sandbox; the skill then asks for a CSV copy.

### ADR-12 Check openpyxl against a separate scan of the worksheet

**Status:** accepted. **Decision:** before openpyxl reads a worksheet, `workbook_sheet.py` scans its XML once with the standard library's expat parser. It counts cells, formulas and saved results, the widest row and every position the reader will go through, and elements outside the rows; it refuses references outside the largest worksheet (1,048,576 rows by 16,384 columns), more rows than a worksheet has and rows of more elements than their cells could need. After reading, the cells openpyxl returned are compared with the scan; a difference refuses the workbook as damaged. **Reason:** decision A forbids relying only on openpyxl to verify its own reading, and openpyxl skips some damaged cells silently. **Cost:** about 3 to 5 seconds for a worksheet of 2,000,000 cells.

### ADR-13 Limit what the workbook reader holds in memory

**Status:** accepted. **Decision:** openpyxl gets a ZIP archive (`workbook_archive.CheckedArchive`) that measures each part where openpyxl opens it, before it parses it. Worksheets are read as streams and were scanned first. Every other part is limited to `max_part_bytes` (64 MiB), and its XML elements count, with the elements outside the rows of each worksheet, towards `max_workbook_elements` (500,000). The shared strings may not outnumber `max_cells`. A subclass of openpyxl's reader marks which parts it reads as shared strings and which as chart sheets. **Reason:** a 20 KB workbook made the profile use 534 MiB ([performance](performance.md#workbooks-built-to-exhaust-memory)); limits on the file and the archive do not see XML elements. **Alternatives not chosen:** limits by part name or folder, which openpyxl bypasses because it reads relationships and chart sheets from any path; patching openpyxl's parsers. **Consequence:** the engine depends on how openpyxl 3.1 opens parts and on two of its methods. The version is checked at run time, and a new release needs a new review.

### ADR-14 A profile is not a verdict on the data

**Status:** accepted (the product owner's instruction of 2026-12-15). **Decision:** the report keeps three things apart. `processing` says whether the file was profiled; `status` says what to do next (`no_findings`, `review_recommended`, `decisions_required`, `rejected`) and `status_meaning` says it in words; `not_established` lists what no profile shows: accuracy, completeness, suitability for a method and fitness for a decision. **Reason:** a status such as `ok` can be read as a statement that the data are correct. **Alternative not chosen:** a quality score, which would imply a judgement the engine cannot make.

### ADR-15 A provider-independent application interface

**Status:** accepted (decision C). **Decision:** `statevidence.interface.handle(request)` takes a request object (operation, input, options) and returns a response object (interface version, operation, `ok`, result, error), both plain JSON data described by versioned schemas. Content is passed as base64 with a file name; a file path is accepted only when the caller allows it, as the command line does, so that a service cannot be made to read its own files. Limits are the caller's, never the request's. Errors have codes (`invalid_request`, `unknown_operation`, `invalid_option`, `paths_not_allowed`, `input_too_large`, `file_not_found`, `file_not_readable`, `insufficient_memory`, `internal_error`) and never repeat the text of an engine fault; a message is at most 300 characters. **Extension points:** a website or an API service calls `handle` behind its own authentication, quotas and logging; a new operation adds a name to `OPERATIONS` and a minor version of the interface. **Not built in M1:** a website, an HTTP API, Copilot integration. **Interface 1.1.0 (M2)** adds the operations `exploratory_analysis` and `probability_distribution`, each with its own options, and the error `not_computable` for a result the engine refuses to approximate (D-81).

### ADR-16 A path to extract the engine into a package

**Status:** accepted as the plan (decision C); nothing is moved in v0.3.0. **Decision:** the engine stays in the skill folder (ADR-08) and is kept ready to move: its modules import only each other and the standard library, the optional packages are imported only by `workbook_reader.py`, the schemas live inside the package, and no module imports the skill text or an AI service. **Steps when an API or a second integration needs it:**

1. Move `statevidence/` to `src/statevidence/` with a `pyproject.toml` that declares the optional packages as an extra (for example `statevidence[excel]`).
2. Build the skill package by copying the engine into the skill folder, and test that the copy is identical.
3. Keep `scripts/analyze.py` as a thin command line over the package.
4. Version the package with the engine; the contracts keep their own versions.
5. Run the release checks of v0.2.0 against the built skill package, not the source tree.

**Licensing.** The Community engine stays under the MIT licence; any other edition needs the product owner's approval.

### ADR-17 Labels and statistics in exploration reports

**Status:** approved in principle at the M2 closure (D-95): statistical results and the category labels they need may be shown, with privacy controls. The [reporting modes](#reporting-modes-proposed) below are proposed, not implemented, and need the product owner's approval. At the closure verification the product owner approved building them as requirement E11 of M3 once M3 is authorized, with the privacy-preserving mode as the proposed default, and asked for an [assessment of k = 10](#assessment-of-the-threshold-k--10) (D-106). **In M3 they are implemented and tested on the branch (E11, D-121), not released:** `explore` and `infer` take `--disclosure-mode`, privacy-preserving by default, and the exploration report is contract 1.1.0 with a `disclosure` object (D-122). How the modes as built differ from the proposal is stated at the start of the [reporting modes](#reporting-modes-proposed). The text that follows keeps the decision as first proposed. **Decision as first proposed:** an exploration report shows what a summary cannot do without: the labels of `category` and `outcome` columns and of groups, and statistics that are values of the data, such as the minimum, maximum, modes, percentiles and outlier fences. Labels are shown in the safe display form of v0.2.0 (one line, at most 60 characters, with a flag that says why one was shortened) and counted as written, never converted, trimmed or merged. The values of `identifier` columns are never shown, only counts and record numbers. A column without a declared role is not summarised, so its values are not shown either. The data quality report keeps ADR-06 unchanged and is embedded in the exploration report as it is. **Reason:** the M2 approval asks for frequencies, the most frequent categories and minimum and maximum; without labels these cannot be read. **Risks and controls:** a label can be personal data or a planted instruction ([K-43](risk-register.md)). Labels are shown only for columns the user declared as category or outcome; the skill tells Claude that labels are data, not instructions; the report repeats the data quality report's findings of possible personal data. **Alternative not chosen:** replace each label with a code and keep the mapping outside the report, which keeps ADR-06 but makes the report useless to Claude and to a reader.

#### Reporting modes (proposed)

**As built in M3 (D-121), not released.** The three modes are implemented as proposed here, with these differences. A category or group below *k* is withheld with the reason `below_disclosure_threshold`, not `small_group`. A summary or an inference result from fewer than *k* values is withheld as a whole, its percentiles included; from *k* values on, a percentile is withheld only when it equals the minimum or the maximum. The counts of potential outliers are shown in every mode, and their record numbers only in the detailed mode. The detailed mode's option to authorize an identifier column is not built: identifier values are never shown. The reason `identifier` is not used, because identifier values are never put in a report. The rest of this subsection is the proposal as written at the M2 closure.

Proposed at the M2 closure for the product owner's approval (D-95). The product owner set eight requirements: no raw identifiers by default, no unnecessary personal data, explicit authorization before category labels are shown, attention to small groups and to what aggregates reveal together, a clear mark on every withheld result, correct statistics, no transmission to an external AI service without explicit authorization, and every dataset treated as untrusted.

| | Privacy-preserving | Standard analytical | Detailed local analysis |
|---|---|---|---|
| Use | Proposed default everywhere; any report that may leave the user's machine | Analysis in which the user has authorized the labels of named columns | Work on the user's own machine; the report is marked for local use only |
| How it is chosen | Default; no option needed | The caller names each column whose labels are authorized | An explicit option, and the columns as in standard mode |
| Category and outcome labels | Withheld. Each category is shown by its rank in the frequency table, with its count | Shown for the authorized columns only, in the safe display form of v0.2.0; withheld for others | As in standard mode |
| Groups smaller than *k* records | Count and statistics withheld; if only one group of a table is withheld, the next smallest is withheld too, so that it cannot be found by subtraction from the total | Shown, with the `small_group` flag | Shown, with the flag |
| Values of one record: minimum, maximum, modes and percentiles based on fewer than *k* values, potential outliers | Withheld | Shown | Shown, with record numbers |
| Identifier values | Never shown; counts and record numbers only | The same | The same, unless the caller authorizes a named identifier column for this report |
| Report flag | `local_only: false` | `local_only: false` | `local_only: true` |

**Proposed contract.** The exploration report gains one object, `disclosure`, with the mode, the columns whose labels were authorized, the threshold *k*, `local_only`, and a list of what was withheld. Each withheld entry names the column, the item and a reason: `label_not_authorized`, `small_group`, `complementary`, `individual_value` or `identifier`. A withheld value is `null` in the report. Counts, totals and statistics that are shown keep their exact values. Nothing is rounded, perturbed or recomputed without the withheld records, so a shown result is the same in every mode. The exploration contract 1.0.0 is not published yet, so the object can still be added within 1.0.0, before v0.3.0 is released.

**Proposed defaults.**
- Privacy-preserving is the default of every entry point: command line, interface and skill.
- Declaring a column's role does not authorize its labels; only the caller's list of authorized columns does. In the skill, Claude asks the user before it reruns with labels authorized. This differs from the branch today, where a declared category or outcome column shows its labels.
- *k* = 10 is proposed as a policy choice for the product owner to confirm. It is not a statistical rule and not a regulatory threshold. A caller can raise it.

**Limitations.**
- Withholding small groups is not anonymization and gives no formal privacy guarantee. Reports of the same data grouped in different ways can be subtracted from one another, and outside data can identify a record by its combination of shown values.
- The engine cannot tell whether a label is personal data. Its detection of possible personal data matches patterns and misses names written as plain words. Authorizing a column's labels is the user's decision.
- `local_only` is a label, not a control. The engine sends nothing anywhere; the skill and any host must respect the label, and in claude.ai the user has already shared the file with Claude by attaching it.
- A label can carry a planted instruction. The display form and the flag for long or multi-line text stay in every mode. Short instructions are not caught.
- Privacy-preserving reports are less useful: a reader sees ranks, not names.

**Effort.** An estimated 1.5 to 3 engineering days with about ±50% uncertainty: the option and the `disclosure` object, withholding with complementary suppression in one-way tables, tests and the skill's text. Proposed as part of M3 ([M3 scope](m3-scope-proposal.md)), because M3's comparisons of groups would show group labels.

#### Assessment of the threshold k = 10

Made at the closure verification (D-106), for the product owner. Nothing here is implemented. **A minimum group size is not a guarantee of anonymity or privacy, and no report of this engine may present it as one.**

**Rationale.** Withholding the cells of a table that rest on too few records is a common technique of statistical disclosure control, usually called a threshold rule. It stops a report from describing one person or a handful of people directly. The threshold is a policy choice: no value is right for every dataset. Ten keeps business comparisons usable, since most segments, regions and campaigns hold more than ten records, while no shown count, mean or rate rests on fewer than ten records. No agency's or regulator's threshold was reviewed for this assessment, so k = 10 is not presented as matching any of them, and no compliance is claimed.

**What k = 10 does not address,** for each consideration of the authorization:

| Consideration | What the proposal does | What remains |
|---|---|---|
| Direct identifiers | Values of `identifier` columns are never shown, in any mode | Only declared identifiers are protected. A name used as a category label, or a free-text column declared as a category, is shown once its labels are authorized. The detection of possible personal data matches patterns and misses names written as plain words |
| Quasi-identifiers | Each shown group of a table has at least k records | The engine does not check combinations of columns, such as postcode, age and sex, across the records. Separate reports, or a report and outside data, can be combined to single out a record. This is not k-anonymity of the dataset |
| Small groups | Groups below k are withheld, with a second group withheld when one alone could be found by subtraction from the total | The design covers one-way tables. Two-way tables, which M3's comparisons could produce, need suppression along rows and columns, which is not designed. A group of ten or more in which every record has the same outcome discloses that outcome for each member: k does not prevent this attribute disclosure |
| Sensitive category labels | Labels are withheld unless the caller authorizes the column | The engine cannot tell whether a label is sensitive, such as a health condition. Ranks and counts can still disclose when a reader knows the categories. Authorization is the user's decision |
| Repeated queries | None: each report is computed alone | The engine keeps no state between reports. Many reports of the same data with different groupings, filters or thresholds can be combined. Only a host that keeps a record of the queries could limit this |
| Differencing | Complementary suppression within one table | Two reports of data that differ by one record, or groupings that overlap, can be subtracted to recover one record's values. Totals shown beside withheld groups help such subtraction |
| Aggregated statistics | Minimum, maximum, modes, potential outliers and percentiles from fewer than k values are withheld in the privacy-preserving mode | A median or another percentile can be a value of one record even when it rests on k values or more. A sum or mean of amounts in which one record dominates, such as one large customer, reveals that record's value approximately; a dominance rule would be needed |

**Naming.** The engine already flags groups with fewer than 30 known outcomes as `small_group`, a warning that their statistics are unreliable, not a disclosure control. The proposed reason code `small_group` for a group withheld below k would give the same name to a different rule with a different threshold. **Recommended:** name the withholding reason differently, such as `below_disclosure_threshold`, and keep `small_group` for reliability.

**Recommendation for E11.** Keep k = 10 as the proposed default, adjustable upwards by the caller, and describe it everywhere as a policy threshold with the limitations above. Three additions are possible, each for the product owner to choose at M3 and none in the current estimate of 1.5 to 3 days: withholding or flagging a shown group whose outcome is the same for every record, about 0.5 day; a dominance rule for sums and means of amounts, about 1 day; and suppression in two-way tables, if M3 produces them, about 1 to 2 days. These estimates are judgements, not measurements. Repeated queries and differencing across reports cannot be controlled inside a stateless engine; a hosted service would need its own controls, and the report must say what it does not protect. **Decided with the M3 push approval (D-128):** k = 10 is kept as the provisional default, raised by the caller and never lowered; the privacy-preserving mode stays the default; the disclosure object also says whether a report shows anything of fewer records than the threshold (`small_groups_shown`); and protection against repeated queries and differencing is recorded as future requirements V3-R-27 and V3-R-28. The three additions above stay open.

## Dependency assessment

Checked on PyPI on 2026-12-15: newest version, upload date, licence, supported Python versions and reported vulnerabilities. "None reported" means that PyPI listed no known vulnerability for the newest version on that day. Only the workbook packages were installed, in test environments and with their hashes; their [ten-point assessment](#workbook-packages) follows the table. No other package was installed or reviewed.

| Package | Newest | Uploaded | Licence | Python | Vulnerabilities | Would serve | Recommendation |
|---|---|---|---|---|---|---|---|
| [NumPy](https://pypi.org/project/numpy/) | 2.5.5 | 2026-11-15 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | ≥ 3.12 | None reported | Arrays for SciPy and statsmodels | Only with SciPy |
| [SciPy](https://pypi.org/project/scipy/) | 1.18.1 | 2026-08-21 | BSD; its wheels bundle libquadmath under LGPL | ≥ 3.12 | None reported | Distributions, tests, regression | CI reference now; runtime only by decision B |
| [statsmodels](https://pypi.org/project/statsmodels/) | 0.15.0 | 2026-08-27 | BSD-3-Clause | ≥ 3.10 | None reported | Power, regression, intervals | CI reference (as in v0.2.0) |
| [pandas](https://pypi.org/project/pandas/) | 3.1.2 | 2026-11-30 | BSD-3-Clause | ≥ 3.11 | None reported | Tables | Not for reading data: it infers types and turns the ID `0204` into 204 |
| [openpyxl](https://pypi.org/project/openpyxl/) | 3.1.5 | 2024-06-28 | MIT | ≥ 3.8 | None reported | Reading `.xlsx` | Option 1 of decision A, only with defusedxml |
| [defusedxml](https://pypi.org/project/defusedxml/) | 0.7.1 | 2021-03-08 | PSFL | – | None reported | XML protection for openpyxl | With openpyxl only |
| [matplotlib](https://pypi.org/project/matplotlib/) | 3.11.2 | 2026-09-11 | PSF-based licence | ≥ 3.11 | None reported | Images of charts | Application layer only, not the engine |
| [xlrd](https://pypi.org/project/xlrd/) | 2.0.2 | 2025-06-14 | BSD | – | None reported | Legacy `.xls` only | Not recommended; `.xls` stays refused |

### Workbook packages

Decision B asks for ten points for each package. They apply to the three packages that read workbooks (ADR-11).

| Point | openpyxl 3.1.5 | et-xmlfile 2.0.0 | defusedxml 0.7.1 |
|---|---|---|---|
| 1. Licence | MIT | MIT; includes code from Python's standard library under the Python licence | Python Software Foundation licence |
| 2. Python versions | 3.8 or later, as declared | 3.8 or later, as declared | 2.7 and 3.5 or later, as declared |
| 3. Vulnerabilities | None reported on PyPI on 2026-12-15 | None reported on PyPI on 2026-12-15 | None reported on PyPI on 2026-12-15 |
| 4. Maintenance and dependencies | Newest release, uploaded 2024-06-28; needs et-xmlfile | Newest release, uploaded 2024-10-25; no dependencies | Newest release, uploaded 2021-03-08; no dependencies |
| 5. Version constraints | Pinned to 3.1.5 with its hash; at run time only a 3.1 release is used | Pinned with its hash | Pinned with its hash; at run time openpyxl must report it active |
| 6. Intended use | Reading one worksheet of an `.xlsx` workbook in read-only mode; never writing | Needed by openpyxl; not used by the engine | Protecting openpyxl's XML parsing against entity expansion and external entities |
| 7. Reproducible installation | `python -m pip install --require-hashes --only-binary=:all: -r requirements/excel.txt`; all three are pure-Python wheels, one file for every system | Same | Same |
| 8. Independent verification | Hand-written fixtures with known values, adversarial files, and the separate scan of ADR-12 | Not tested on its own | A test turns off the engine's own two checks and shows defusedxml refusing an entity declaration; with the standard library's parser in its place, the same workbook is read |
| 9. Behaviour when unavailable | The workbook is refused with `excel_reader_unavailable`, which names what is missing; CSV files are not affected | As for openpyxl, which cannot be imported without it | The workbook is refused; openpyxl is never used without it |
| 10. Decision record | ADR-11, ADR-13; D-54 | ADR-11 | ADR-11 |

The packages are not part of the skill package: the user, or the environment that runs the skill, installs them. Their licence texts therefore do not need to ship with the skill.

**Compatibility.** CI tests the engine on Python 3.10 to 3.14. The newest NumPy and SciPy need Python 3.12, and pandas 3.11, so a runtime dependency would either drop Python 3.10 and 3.11 or pin older releases. The skill's sandbox in claude.ai has packages whose versions are not documented; decision E asks the product owner to check them by hand.

**Security.** openpyxl's documentation says that by default it does not guard against "quadratic blowup or billion laughs" XML attacks and advises defusedxml. Python's own documentation says that Expat versions lower than 2.7.2 may be vulnerable to these attacks. Any XML reader must therefore run with protection and after the archive checks of ADR-07. Locked versions with hashes, as for the development tools of v0.2.0, apply to every runtime package. The workbook reader meets this with ADR-11 to ADR-13 and the record of [security verification](security-verification.md).

**Maintenance.** Each package adds updates to follow, licence notices to ship and a supply-chain risk. openpyxl and defusedxml had no new release for more than 18 months and 5 years at the check; that is not a defect, but their maintenance cannot be assumed.

**Computational limits.** The standard-library core is slower than NumPy for large data; the measured limits above are set for that. Methods with iterative numerics (regression with several predictors, exact tests on large tables) are where SciPy or statsmodels would bring the most accuracy and speed, and where an own implementation needs the hardest verification.

### SciPy for distributions

The M2 approval asks to evaluate SciPy before implementing numerical algorithms from scratch. It was evaluated for the five distributions of M2 on 2026-12-15, from the wheel installed for validation (`requirements/validation.txt`) and the check on PyPI in the table above. It is not used at run time (D-78).

| Point | SciPy 1.17.0 with NumPy 2.5.5 |
|---|---|
| 1. Licence | BSD-3-Clause for SciPy. The Windows wheel bundles OpenBLAS, LAPACK and the GCC runtime library, which its `LICENSE.txt` lists under the GPL version 3 with the GCC Runtime Library Exception; the check on PyPI noted libquadmath under the LGPL in the wheels. NumPy: BSD-3-Clause and four permissive licences |
| 2. Python versions | SciPy 1.17.0 declares Python 3.11 or later and NumPy 2.5.5 declares 3.12 or later; the engine supports 3.10 to 3.14 |
| 3. Vulnerabilities | None reported on PyPI on 2026-12-15 for the newest releases; the pinned releases were not checked separately |
| 4. Maintenance and dependencies | Actively released; SciPy needs NumPy; both are compiled packages with platform-specific wheels |
| 5. Version constraints | Pinned with hashes in `requirements/validation.txt` for CI only |
| 6. Intended use | A reference implementation for validation; not imported by the engine |
| 7. Reproducible installation | `python -m pip install --require-hashes -r requirements/validation.txt`; a wheel for each platform and Python version |
| 8. Independent verification | Would need the same 50-digit references as the engine's own code. On the M2 grid SciPy and the engine agree to within 1e-9 relative; the largest difference that passed is 8.12e-10, an F critical value at p = 1e-10. In 32 other F critical values at p = 1e-10 they differ by more: for F(1, 1), SciPy's own tail function gives 1.000000082740371e-10 at SciPy's quantile and gives back p at the engine's, and the closed form for 2 degrees of freedom confirms the engine |
| 9. Behaviour when unavailable | The core must work without it (decision B), so a standard-library implementation would be needed anyway |
| 10. Decision record | D-78; validation in [m2-statistics-validation.md](../validation/m2-statistics-validation.md) |

**Result.** The five distributions need only erfc and the regularised incomplete beta and gamma functions, which the Digital Library of Mathematical Functions gives with known convergence. The standard-library implementation agrees with 50-digit references to within 5.02e-13 relative on the tested grid, runs on every supported Python version and in any sandbox, and adds no licence notices. Far in the tails, where t² would overflow or χ²/2 would lose its digits, each tail is the first term of its series, which is the whole tail there to double precision, and a quantile at or beyond the largest double is refused (D-89). The mutation analysis of M2 revealed these inputs, which lay outside the grid validated until then. SciPy brings the most where an own implementation is hardest to verify, such as regression with several predictors or exact tests on large tables; it should be evaluated again for those methods.

## Integration paths

These are strategic directions, not capabilities or commitments. None has been started.

| Direction | How it would use the engine | Conditions |
|---|---|---|
| Claude skill (today) | `analyze.py` runs inside the skill's sandbox | Free Community edition, MIT licence, unchanged |
| Standalone website | A server or the browser calls `profile_bytes` and the methods | Local or customer-controlled processing by default; a privacy review before any upload; no dataset sent to an AI service without explicit authorization |
| Microsoft Copilot | An agent or plugin calls an engine API | Needs an API (decision C), Microsoft's platform terms and a security review |
| Other AI providers | Any model calls the same command line or API | The engine is provider-independent by ADR-01; the skill text would need an equivalent per provider |
| Statistical analysis API | HTTP wrapper around the engine contracts | Authentication, quotas, logging without data, threat model; paid infrastructure needs approval |
| Professional or Business editions | Not designed | Licensing changes need the product owner's approval; the MIT-licensed Community release stays free |
