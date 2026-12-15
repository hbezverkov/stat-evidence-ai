# Architecture: v0.3.0

Prepared 2026-12-15 for milestone M0. It describes how the campaign calculator of v0.2.0 grows into a general statistical engine. The first layers (ingestion, validation, profiling and the data quality report) are implemented and tested on the branch `feature/v0.3.0-statistical-engine`. Everything else here is a plan.

## Principles

1. **The engine calculates; the AI layer explains.** Every number comes from deterministic code. The AI layer (today Claude with the skill text) chooses what to run, asks the user for decisions and words the result. It never replaces a number.
2. **The engine runs alone.** It needs no language model, no AI subscription, no network connection and no external API. It is plain Python and is run from the command line or imported.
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
| Ingestion | Read bytes within limits; recognise the format; decode without guessing; split records | `statevidence/input_file.py`, `delimited_table.py`, `workbook_check.py`; v0.2.0: `campaign_file.py` | Implemented and tested (CSV, workbook inspection) |
| Validation | Say what each cell holds; find hidden characters, formula-like text, personal data | `cell_values.py`, `personal_data.py`; v0.2.0: `amounts.py`, `outcomes.py`, `customer_ids.py`, `untrusted_text.py` | Implemented and tested |
| Profiling | Summarise columns and duplicate records | `column_profile.py`, `duplicate_records.py` | Implemented and tested |
| Statistical computation | Estimates, intervals, tests, power | v0.2.0: `proportions.py`, `comparison.py` | v0.2.0 methods released; the rest planned |
| Method selection | Map a question and declared roles to a method | – | Planned (C-25) |
| Assumption assessment | Checked and user-confirmable assumptions per method | v0.2.0: independence statement in `analyze.py` | Planned (C-26) |
| Evidence and reference management | Method index, sources and licences | `references/methods_index.json`, `references/sources.md` | v0.2.0 released; entries for new methods planned |
| Visualization | Chart data from results; images only in an application | – | Deferred (C-24) |
| Structured results and reporting | Findings, status, contracts | `data_quality.py`, `quality_findings.py`; v0.2.0: `campaign_audit.py` | Data quality report implemented and tested |
| AI interpretation | Ask, explain, cite, keep to the numbers | `SKILL.md` | v0.2.0 released; not changed on this branch |
| Application integration | Command line; later other interfaces | `analyze.py` | `profile` command added; `audit` and `ab` unchanged |

A test (`tests/test_engine_independence.py`) checks principle 2: every engine module imports only the Python standard library and its own package, and none imports a networking module.

## Contracts

### Inputs

| Interface | Form |
|---|---|
| `python scripts/analyze.py profile PATH [--encoding E] [--delimiter D] [--number-format F] [--date-order O] [--key COLUMN ...]` | Command line; JSON on standard output; exit status 2 with `Error: …` for invalid options or an unreadable path |
| `statevidence.data_quality.profile_file(path, encoding=None, delimiter=None, number_format=None, date_order=None, key=(), limits=LIMITS)` | Python function for local files |
| `statevidence.data_quality.profile_bytes(data, file_name, …)` | Python function for data already in memory, such as an upload to a future application |
| `audit` and `ab` | Unchanged from v0.2.0 |

Invalid options raise `ValueError` (exit status 2). Every problem with the file itself is part of the report, never an exception, so that an application can always show a result.

### Outputs

| Contract | Version | Produced by | Described in |
|---|---|---|---|
| `data_quality` | 1.0.0 | `profile` | [Data quality report](data-quality-report.md) |
| Campaign audit | v0.2.0 output, no contract field | `audit` | [references/methods.md](../../.claude/skills/statistical-evidence/references/methods.md) |
| Two-proportion comparison | v0.2.0 output, no contract field | `ab` | [references/methods.md](../../.claude/skills/statistical-evidence/references/methods.md) |

Version rules for a contract: **major** when a field is removed or renamed or its meaning changes; **minor** when a field or a finding code is added; **patch** when only wording changes. A consumer must ignore fields it does not know. The v0.2.0 outputs stay as they are; adding a contract field to them is a minor change that can be made when a method reuses them.

## Architecture decisions

### ADR-01 Separate the deterministic engine from the AI layer

**Status:** accepted (continues D-06 of v0.2.0). **Decision:** the engine is plain Python with no AI SDK, no network access and no model calls. The AI layer calls the engine and reads its JSON. **Reason:** results must be reproducible and verifiable without an AI service, and the same engine must serve other AI providers and applications. **Consequence:** any explanation that needs language is produced outside the engine and evaluated separately ([verification strategy](verification-strategy.md#three-kinds-of-quality)).

### ADR-02 Versioned output contracts

**Status:** accepted for new outputs. **Decision:** every new output carries `report`, `contract_version` and `engine_version`. **Reason:** an API, a website and the skill will read the same outputs and must detect changes. **Alternative not chosen:** add version fields to the v0.2.0 outputs now; unnecessary churn for released consumers.

### ADR-03 Report, never transform

**Status:** accepted (the product owner's instruction of 2026-12-15). **Decision:** the engine never corrects, removes, imputes or reinterprets data. Ambiguities become `decision` findings with a resolution, and the user's decision is passed back as an option and echoed under `decisions`. **Consequence:** some files need a second run before they can be analysed. That is intended.

### ADR-04 Excel workbooks: inspect without opening

**Status:** accepted for M1; reading is [decision A](README.md#decisions-that-need-the-product-owner). **Decision:** the engine reads only the ZIP archive's list of parts, with the sizes it declares. It reports macros, external links, data connections, embedded objects and worksheets, and refuses the workbook with advice to export a CSV copy. **Reason:** reading XML from an untrusted workbook needs protection against entity expansion and decompression bombs, and a correct reader of shared strings, dates and number formats is substantial work. **Alternative not chosen yet:** openpyxl with defusedxml, or an own reader.

### ADR-05 Encodings are never guessed

**Status:** accepted. **Decision:** a byte order mark or valid UTF-8 decides the encoding; anything else needs the user's declaration from a fixed list. **Reason:** the same bytes mean different letters in different encodings; a guessing library can be wrong without a sign. **Alternative not chosen:** a character-detection package.

### ADR-06 No cell values in reports

**Status:** accepted. **Decision:** reports hold counts, record numbers, column names in the safe display form of v0.2.0, codes chosen by the program (such as the missing-value code as written, from a fixed list), the file's base name and its SHA-256. They never repeat cell text. **Reason:** reports may be shown to an AI service or shared; personal data and planted instructions in cells must not travel with them.

### ADR-07 Limits are checked before work

**Status:** accepted. **Decision:** size is checked before reading, declared archive sizes before decompression (nothing is decompressed in M1), and columns, records and cells while reading. **Measured** on 2026-12-15 on the development machine (Windows, Python 3.14, another job running): at 2,000,000 cells, profiling took 8 to 11 seconds with a peak working set of 162 to 444 MiB. Limits: 25 MiB, 1,000 columns, 500,000 records, 2,000,000 cells; archives up to 10,000 parts, 500 MiB declared size, and a compression ratio of 200 for parts over 1 MiB. The limits are a `Limits` value that an application can lower.

### ADR-08 Keep the engine inside the skill folder for v0.3.0

**Status:** proposed; [decision C](README.md#decisions-that-need-the-product-owner). **Decision:** the engine stays at `.claude/skills/statistical-evidence/scripts/statevidence/`, where the skill package and the release process of v0.2.0 expect it. **Alternative:** move it to a top-level package (for example `src/statevidence`) and copy it into the skill at build time. That suits an API and other integrations, but changes packaging, CI and the release checks, so it belongs to the milestone that starts an API.

### ADR-09 Runtime dependencies for statistical methods

**Status:** proposed; [decision B](README.md#decisions-that-need-the-product-owner). See the [dependency assessment](#dependency-assessment). **Recommendation:** standard-library core for the methods of v0.3.0, with SciPy and statsmodels as independent references in CI only (as in v0.2.0, D-06). This keeps the skill free of installations and keeps every reference independent of the implementation.

### ADR-10 Version number during development

**Status:** accepted. **Decision:** `__version__` stays `0.2.0` on the development branch until the first v0.3.0 release candidate, as it did before v0.2.0-rc.1. **Reason:** the release tests tie the version to `SKILL.md` and the changelog, which change only for a candidate.

## Dependency assessment

Checked on PyPI on 2026-12-15: newest version, upload date, licence, supported Python versions and reported vulnerabilities. **No package was installed into the engine, and no code of these packages was reviewed.** "None reported" means that PyPI listed no known vulnerability for the newest version on that day.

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

**Compatibility.** CI tests the engine on Python 3.10 to 3.14. The newest NumPy and SciPy need Python 3.12, and pandas 3.11, so a runtime dependency would either drop Python 3.10 and 3.11 or pin older releases. The skill's sandbox in claude.ai has packages whose versions are not documented; trial SE-34 would find them out.

**Security.** openpyxl's documentation says that by default it does not guard against "quadratic blowup or billion laughs" XML attacks and advises defusedxml. Python's own documentation says that Expat versions lower than 2.7.2 may be vulnerable to these attacks. Any XML reader must therefore run with protection and after the archive checks of ADR-07. Locked versions with hashes, as for the development tools of v0.2.0, would apply to every runtime package.

**Maintenance.** Each package adds updates to follow, licence notices to ship and a supply-chain risk. openpyxl and defusedxml had no new release for more than 18 months and 5 years at the check; that is not a defect, but their maintenance cannot be assumed.

**Computational limits.** The standard-library core is slower than NumPy for large data; the measured limits above are set for that. Methods with iterative numerics (regression with several predictors, exact tests on large tables) are where SciPy or statsmodels would bring the most accuracy and speed, and where an own implementation needs the hardest verification.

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
