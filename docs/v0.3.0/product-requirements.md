# Product requirements: v0.3.0

Prepared 2026-12-15 for milestone M0. **Status: proposal for the product owner's approval.** Requirements marked "implemented and tested" exist on the development branch; nothing in v0.3.0 is released.

## Evidence and assumptions

| Kind | What exists |
|---|---|
| Validated customer evidence | **None.** No customer or user interviews, surveys, market validation, adoption figures or willingness-to-pay data exist. |
| Product owner direction | The v0.3.0 brief of 2026-12-15 and the ten priority topics of 2026-12-14 ([D-39](../decision-log.md)). |
| Internal evidence from v0.2.0 | A pilot of 20 runs on easy, project-written cases and an acceptance test of 5 tasks by the product owner in claude.ai. They show where Claude needed the calculator; they say nothing about a market. The pilot did not establish an overall accuracy advantage over unassisted Claude ([evaluation](../evaluation.md)). |
| Everything else here | Assumptions and hypotheses, marked as such. |

## Vision

Anyone who has to decide something from data can get statistics that are correct, reproducible, traceable to a published source and honest about what they do not show, whatever AI assistant or application they use.

## Product goal for v0.3.0

Turn the campaign-specific calculator into a general statistical engine that reads any CSV file, says what needs attention before an analysis, and computes the common estimates, intervals, tests and sample sizes, each with an independent check. The engine runs without any AI service; the skill lets Claude use it.

## Scope

**In scope (recommended):** capabilities C-01 to C-15, C-22, C-23 and C-25 to C-28 of the [capability matrix](capability-matrix.md#summary-and-recommended-scope), with Excel limited by [decision A](README.md#decisions-of-the-product-owner). Decision F of 2026-12-15 made these 21 a maximum and set the [minimum viable scope](capability-matrix.md#minimum-viable-scope).

**Out of scope for v0.3.0:** ANOVA, nonparametric tests, multiple regression and images of charts (deferred); a website, an API, a Copilot integration, other AI providers, paid editions and any hosted service (strategic directions only); imputation of missing values (not planned: the engine reports, the user decides).

## Strategic directions

These are directions named by the product owner. **They are not existing capabilities and not approved commercial commitments.** The MIT-licensed Community release stays freely available, and no licence term changes without the product owner's approval.

| Direction | Relation to v0.3.0 |
|---|---|
| Claude skill | The released product; v0.3.0 extends it |
| Standalone website | The engine's in-memory entry point (`profile_bytes`) and versioned contracts prepare for it |
| Microsoft Copilot integration | Needs an API; not started |
| Provider-independent AI | The engine has no AI dependency ([ADR-01](architecture.md#adr-01-separate-the-deterministic-engine-from-the-ai-layer)) |
| Statistical analysis API | Needs decision C and a security design; not started |
| Free Community edition | Stays MIT-licensed and free |
| Future Professional edition | Not designed. Possible differences are hypotheses only |
| Business and regulated-industry applications | Not designed. No compliance is claimed |

## Personas (hypotheses)

None of these was validated. They come from the product owner's direction and the goal of v0.2.0. Each needs interviews before it guides priorities.

| ID | Persona | Context | What would show the hypothesis is wrong |
|---|---|---|---|
| P-1 | Business graduate student | Coursework in statistics; uses Claude; needs to check reasoning and cite sources | Students mainly need explanations, not calculations, or course rules forbid AI use |
| P-2 | Business analyst | Marketing, sales or operations data in CSV or Excel; answers questions for managers | Analysts already use spreadsheet tools that answer these questions well enough |
| P-3 | Instructor or tutor | Prepares examples; wants methods traced to open textbooks | Instructors avoid AI tools in teaching |
| P-4 | Developer | Wants a tested statistical engine behind an application or another AI provider | Developers prefer established libraries directly |
| P-5 | Analyst in a regulated industry | Needs traceable, reproducible results | Requirements there need validation and controls far beyond this project |

## Jobs to be done (hypotheses)

| ID | Job | Personas | Capabilities | How to test the hypothesis (planned, not done) |
|---|---|---|---|---|
| J-1 | When I receive a data file, I want to know whether I can trust it, so that I do not report a wrong number | P-1, P-2 | C-01 to C-05 | Five interviews per persona, asking about the last file they received |
| J-2 | When I compare two groups, I want a correct test and an honest statement of what it shows, so that my recommendation holds | P-1, P-2 | C-11 to C-15, C-26, C-27 | Interviews; review of real (anonymised, permitted) questions |
| J-3 | When I plan a test, I want to know how many units I need, so that the test can answer the question | P-2 | C-22, C-23 | Interviews with people who run experiments |
| J-4 | When I explain a method, I want a source I may cite, so that my reasoning can be checked | P-1, P-3 | C-28 | Interviews with instructors |
| J-5 | When I build an application, I want an engine whose results are verified and versioned, so that I can rely on it | P-4 | Architecture | Developer interviews |
| J-6 | When I report to a regulator or auditor, I want reproducible results with their evidence | P-5 | All | Not planned before a separate decision |

## Requirements

Status words are defined in the [overview](README.md#status-words). The requirements of v0.2.0 (R-01 to R-23) stay in force unchanged.

| ID | Requirement | Accepted when | Capability | Status |
|---|---|---|---|---|
| V3-R-01 | Read any delimited text file with comma, semicolon, tab or pipe, keeping every cell as written | Tests for each delimiter, quoting, line ends and blank lines pass; generated tables in 4 delimiters and 3 encodings give identical reports | C-01 | Implemented and tested |
| V3-R-02 | Never guess an encoding or a delimiter | Non-UTF-8 files without a byte order mark and files with two possible delimiters give a `decision` finding | C-01 | Implemented and tested |
| V3-R-03 | Never read, decompress or run the content of a workbook in M1; report macros, links, connections and embedded objects | Workbook tests pass; archives are refused by declared size, part count and ratio | C-02 | Implemented and tested. Replaced for reading by V3-R-13 on 2026-12-15 (decision A); the archive checks still run before any workbook is read |
| V3-R-04 | Report blank cells, space-only cells, possible missing-value codes and spreadsheet errors per column, without counting codes as missing | Tests and generated-table properties pass | C-04 | Implemented and tested |
| V3-R-05 | Report the kinds of values per column; ambiguous numbers and dates stay ambiguous until the user decides | Kind tests pass; declared format and order resolve them | C-05 | Implemented and tested |
| V3-R-06 | Report repeated records, records repeated after trimming, and missing, repeated and similar keys; never merge | Tests pass; counts agree with an independent count | C-03 | Implemented and tested |
| V3-R-07 | Report formula-like cells, hidden characters, long text and possible personal data; repeat no cell values | Privacy test finds no cell text in the report | C-03 | Implemented and tested |
| V3-R-08 | Refuse files above the limits before the work that the limit protects | Limit tests pass at and above each limit | C-01 to C-03 | Implemented and tested |
| V3-R-09 | Every report has a contract name and version | Contract fields tested | Architecture | Implemented and tested for `profile` and the interface |
| V3-R-10 | The engine imports only the standard library and no networking module | `test_engine_independence.py` passes | Architecture | Implemented and tested. Since decision B, the workbook reader may import its optional packages, and only when a workbook is read |
| V3-R-11 | `audit` and `ab` keep every option and output field of v0.2.0 | The 251 tests of v0.2.0 pass unchanged | All | Tested |
| V3-R-12 | The user declares the role of each column used in an analysis | Analysis commands refuse undeclared roles | C-05 | Implemented and tested for `profile`, which records the roles and checks the values. The criterion applies to the analysis commands of M2 to M4 |
| V3-R-13 | Read `.xlsx` worksheets safely, or refuse them, per decision A | Depends on the decision | C-02 | Implemented and tested with openpyxl and defusedxml, under the controls that decision A lists ([ADR-11](architecture.md#adr-11-read-xlsx-worksheets-with-openpyxl-as-an-optional-package)) |
| V3-R-14 | Describe numeric and categorical columns, with `n` and excluded cells | NIST certified values agree | C-06, C-07 | Implemented and tested (M2) |
| V3-R-15 | Probabilities and quantiles of six distributions | Published values agree within the stated tolerance | C-08 | Five distributions implemented and tested (M2); Poisson planned (D-83), so the criterion is not yet met |
| V3-R-16 | Every estimate has an interval and a method name | Tests check every result | C-10, C-11 | Tested (M3), not released |
| V3-R-17 | One-sample, Welch two-sample, paired and one-proportion tests | Independent references agree; assumptions listed | C-12 to C-15 | Tested and validated locally (M3): no failures in 15,116 comparisons; CI has not run it; not released |
| V3-R-18 | Sample size and power for proportions and means | Simulation reaches the stated power | C-22, C-23 | Planned (M4) |
| V3-R-19 | Each result lists checked and user-confirmable assumptions | Constructed violations trigger each check | C-26 | Tested for exploration (M2) and inference (M3); planned for M4 |
| V3-R-20 | Each method has a reference entry with an original worked example | Index tests pass; a person read each cited section | C-28 | Entries and passing index tests for the M2 and M3 methods (D-84, D-125); not met until a person reads each cited section |
| V3-R-21 | A rules table maps question and design to the implemented methods | The design table written beforehand agrees | C-25 | Planned (M5) |
| V3-R-22 | The skill text tells Claude to profile a file first and to ask for each decision | Development cases published | C-27 | Implemented in `SKILL.md` on the branch (M1) and tested for consistency with the engine; not evaluated: the development cases are M5 |
| V3-R-23 | The report and the interface are described by versioned JSON Schemas, and every report matches its schema | Reports of many inputs pass a validator that does not come from the engine | Architecture | Implemented and tested (added 2026-12-15, decision C) |
| V3-R-24 | Other programs can call the engine through an interface that needs no AI service, reads files by path only where allowed, and returns structured errors | Interface tests pass; responses match their schema | Architecture | Implemented and tested (added 2026-12-15, decision C) |
| V3-R-25 | A report keeps successful processing apart from its findings and states what it does not establish | Every report has `processing`, `status`, `status_meaning` and `not_established` | C-03 | Implemented and tested (added 2026-12-15, the product owner's instruction) |
| V3-R-26 | A report says what it withholds and why, whether labels were withheld, whether it shows anything of fewer records than the threshold, the limits of aggregate statistics, and that withholding is not anonymization; privacy-preserving is the default, and the threshold can be raised by the caller, never lowered below 10 | `disclosure.withheld` (item and reason), `small_groups_shown`, `limitations` and the threshold are tested in every mode, and required by the disclosure schema | E11 | Implemented and tested (M3, D-121, D-128); not released |
| V3-R-27 | A series of reports of the same data cannot together disclose a value that each report withholds (repeated-query disclosure) | To be set with the design; constructed series of queries must not recover a withheld count or value | E11 | Planned, not scheduled (SE-51, D-128) |
| V3-R-28 | Reports that differ by a filter, a grouping or the threshold cannot be subtracted to recover a withheld count or value (differencing attacks) | To be set with the design; constructed differencing attacks fail | E11 | Planned, not scheduled (SE-52, D-128) |
| V3-R-29 | A hosted service limits each request's time, memory, data size and concurrency, can cancel a request, isolates uploaded files and returns structured errors | The criteria of the [resource-control design](hosted-resource-controls.md) | Architecture | Design proposed, not built (SE-53, D-130); no hosting is built |

## Release acceptance criteria for v0.3.0

v0.3.0 can be released when all of these hold. They extend the [12 gates of v0.2.0](../release-criteria.md) and are fixed now, before the work, so that they cannot be adjusted to fit a result.

1. Every test of v0.2.0 passes unchanged, and the example outputs of `audit` and `ab` are identical to v0.2.0.
2. Every method in scope meets rules 1 to 8 of "[Done means](../backlog-v0.3.0.md#done-means-for-every-method)", including a reference independent of the implementation.
3. Branch coverage is at least 95%, the mutation score at least 85%, and every hand-picked fault is detected.
4. CI passes on Python 3.10 to 3.14 on Linux and Windows.
5. The privacy test passes: no report repeats cell text.
6. The limits are measured on the CI runners and documented.
7. Every Markdown link and anchor resolves.
8. Development cases with the new skill text are run within the existing plan and published unedited.
9. The product owner's acceptance test in claude.ai passes with the installed package confirmed by checksum.
10. No runtime package is added without decision B.
11. The release notes separate implemented, tested, validated and released capabilities and repeat the approved v0.2.0 pilot conclusion unchanged.
12. No document claims regulatory compliance, universal accuracy or superiority over Claude without the skill.

## Commercialization readiness

Assessed 2026-12-15. **Overall: not ready for a commercial offer.** That is expected at this stage and is not a defect of v0.3.0.

| Dimension | State | Gap |
|---|---|---|
| Problem and customer | Hypotheses P-1 to P-5 and J-1 to J-6 only | Interviews; no cost, but time of the product owner |
| Pricing and willingness to pay | No data | Cannot be assessed before discovery |
| Product | Community skill released (v0.2.0); general engine in development | v0.3.0 scope |
| Licensing | MIT for the code; textbook terms recorded per source | Third-party licences if packages are added; any edition change needs approval |
| Security and privacy | Local engine; reports without cell values | A threat model and privacy review before any hosted service |
| Compliance | None claimed | Out of scope; regulated use needs its own programme |
| Operations and support | None | Needed only for a hosted or paid offer |
| Distribution | GitHub release | – |

## Milestones

| Milestone | Content | Exit criteria | Status |
|---|---|---|---|
| M0 | Baseline, requirements, architecture, plan | The records in this folder; decisions listed | Done on the branch; awaiting review |
| M1 | Data foundation: CSV, Excel per decision A, data quality report, column roles, skill text for profiling | V3-R-01 to V3-R-13; V3-R-23 to V3-R-25 added by decision C and the product owner's instruction | Implemented and tested on the branch; see the [M1 results](README.md#m1-results) |
| M2 | Descriptive statistics, exploration, distributions | V3-R-14, V3-R-15, V3-R-19 for these methods | Approved with conditions on 2026-12-15; implemented and tested on the branch; accepted on 2026-12-16 after CI run 30 (D-117) |
| M3 | Estimation and one- and two-sample inference | V3-R-16, V3-R-17 | Approved on 2026-12-16 with scope E1 to E11; implemented, tested and validated locally, waiting at the M3 approval gate |
| M4 | Sample size and power | V3-R-18 | Not started |
| M5 | Method selection, skill text, development cases | V3-R-21, V3-R-22 | Not started |
| M6 | Release candidate, acceptance test, release | The 12 criteria above | Not started |

C-16, C-19 and C-20 can join M5 if time allows; otherwise they move to v0.3.x.

## Estimated development costs

**Cash.** No paid infrastructure, domain, hosted service or paid AI evaluation is needed for M0 to M6. Development runs within the existing Claude plan, whose cost is not attributed to the project here. Optional and only with the product owner's approval: the smaller benchmark of the [benchmark proposal](../benchmark-proposal.md#lower-cost-design), estimated there at $85 to $170, or the full design at about $275 to $550.

**Time.** Engineering days, Claude-assisted, as estimates with about ±50% uncertainty. They follow the sizes in the [backlog](../backlog-v0.3.0.md#priorities) and assume decision B is "standard-library core".

| Milestone | Engineering | Product owner |
|---|---|---|
| M1 (rest) | 2 to 4 days, plus 0 to 4 for reading Excel worksheets (decision A) | Decisions A to F; review, 2 to 3 hours |
| M2 | 3 to 5 days | Review, 1 to 2 hours |
| M3 | 5 to 8 days | Review, 2 hours |
| M4 | 3 to 5 days | Review, 1 hour |
| M5 | 3 to 5 days | Development cases, 2 to 4 hours |
| M6 | 3 to 5 days | Acceptance test in claude.ai, 4 to 8 hours |
| **Total** | **19 to 36 days** | **12 to 20 hours** |

The estimates of v0.2.0 were not compared with actual time, so their accuracy is unknown.
