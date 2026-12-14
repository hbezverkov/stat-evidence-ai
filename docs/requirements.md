# Requirements: v0.2.0

What the release must do, and how each requirement is checked. The [traceability matrix](traceability-matrix.md) links each one to its defect, code, tests and results. SE-numbers refer to the [backlog](backlog-v0.2.0.md), F-numbers to the [v0.1.0 validation report](validation/v0.1.0-validation.md).

## Users and goal

Business analysts, product managers and statistics learners who use Claude to read campaign results and A/B tests. These groups are an assumption; no users have been interviewed.

Goal of the release: the engine, not the model, produces every number in a campaign audit or an A/B result.

## Functional requirements

| ID | Requirement | Accepted when | Backlog |
|---|---|---|---|
| R-01 | Outcome codes never change a rate silently | A file that mixes `yes` with `Y` gets no rate until the meaning of each code is confirmed. 10 `yes`, 90 `Y` and 100 `no` then give 50% | SE-01 |
| R-02 | The uncertainty of an A/B difference is reported | A 95% Newcombe interval matches Statsmodels within 1e-12 over at least 5,000 tables | SE-02 |
| R-03 | Large A/B tests work, and the choice of test is explained | 1,200/24,000 against 1,320/24,000 returns rates, interval and p-value. The choice depends only on sample size and expected counts | SE-03 |
| R-04 | Source terms are respected | The skill never opens or stores OpenStax text. Each source lists its licence and AI-use terms | SE-04 |
| R-05 | Rates for small groups show their uncertainty | Each group rate has a Wilson interval and a mark below 30 known outcomes | SE-08 |
| R-06 | Text in the data cannot pass as an instruction unnoticed | Long or multi-line labels are shortened and listed with their record number. The skill tells Claude to report such text and not act on it | SE-09 |
| R-07 | Each implemented method has a checked source | One index gives the section, link, assumptions, licence and a worked example per method | SE-10 |

## Quality requirements

| ID | Requirement | Accepted when | Backlog |
|---|---|---|---|
| R-08 | The tests notice calculation faults | Every deliberate fault is noticed, branch coverage is at least 95%, and the mutation score is at least 85% | SE-05, SE-07 |
| R-09 | Results are checked against independent libraries automatically | CI compares the engine with SciPy and Statsmodels on every change | SE-07 |
| R-10 | Documents agree with the repository | Claims about licence, CI, releases and testing match what exists | SE-06 |
| R-11 | Existing users are not broken | The original 32 tests pass unchanged. Every v0.1.0 report field keeps its name and meaning | All |
| R-12 | The engine is easy to review | Separate modules, and no function above 20 lines | SE-11 |
| R-13 | A release can be rebuilt and checked | Two builds of one commit give identical packages with published checksums | SE-13 |
| R-14 | Claude's behaviour is measured, not assumed | A pilot compares Claude without the skill, with v0.1.0 and with v0.2.0, and reports every failure | SE-12 |
| R-15 | The calculator stays safe to run | No dependencies, no network access, no execution of input | All |

## Not in this release

- Other statistical methods, a retrieval system, a full benchmark and a web application. See [the backlog](backlog-v0.2.0.md#not-in-v020).
- SE-14 (input formats and number rounding), SE-15 (remaining product documents) and SE-16 (interval for relative lift, two-way breakdowns). They are planned and have no work in this release.
