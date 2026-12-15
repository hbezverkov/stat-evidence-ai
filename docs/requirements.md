# Requirements: v0.2.0

What the release must do, and how each requirement is checked. The [traceability matrix](traceability-matrix.md) links each one to its defect, code, tests and results. SE-numbers refer to the [backlog](backlog-v0.2.0.md), F-numbers to the [v0.1.0 validation report](validation/v0.1.0-validation.md), UAT-numbers to the [installation test](../evaluation/acceptance-v0.2.0/results.md).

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
| R-16 | An amount is never read by guessing | `1.234` and `1,234` withhold the mean and median until the user gives the number format. Location, currency symbol, language and other amounts never decide. Amounts with one possible value are read as before | SE-14 (F-19, K-12) |
| R-17 | Every record of the amounts column is accounted for | The report gives total, parsed, missing, ambiguous, invalid and excluded records, the reasons, and whether exclusions can affect the statistics | SE-14 (F-19, K-12) |
| R-18 | Customer IDs are identifiers, not numbers, and are never merged by the engine | IDs that differ only in letter case, leading zeros, a trailing `.0` or look-alike characters withhold customer-level results until the user confirms them. The report states the rule that was applied | SE-14 (F-13) |
| R-19 | The three figures for an effect cannot be mixed up | For 10% against 39% the report gives +29 points, +290% and a ratio of 3.9 as separate figures. Undefined figures are named with the reason | SE-14 (F-20) |
| R-22 | A question to the user never replaces results that are available | The first reply gives every result that is not withheld, and then asks. Passed in claude.ai in [test 2 of the retest](../evaluation/acceptance-v0.2.0/retest.md#record). `tests/test_skill_instructions.py` checks the instruction | UAT-01 |
| R-23 | Statements about how a summary changes are calculated | No reply derives the change of a mean, rate or other summary from the change of single values. Passed in the same retest; the instruction is checked by the same tests | UAT-02 |

## Quality requirements

| ID | Requirement | Accepted when | Backlog |
|---|---|---|---|
| R-08 | The tests notice calculation faults | Every deliberate fault is noticed, branch coverage is at least 95%, and the mutation score is at least 85% | SE-05, SE-07 |
| R-09 | Results are checked against independent libraries automatically | CI compares the engine with SciPy and Statsmodels on every change, on the Python version that the job name gives | SE-07 |
| R-10 | Documents agree with the repository | Claims about licence, CI, releases and testing match what exists | SE-06 |
| R-11 | Existing users are not broken | The original 32 tests pass unchanged. Every v0.1.0 report field keeps its name and meaning | All |
| R-12 | The engine is easy to review | Separate modules, and no function above 20 lines | SE-11 |
| R-13 | A release can be rebuilt and checked | Two builds of one commit give identical packages with published checksums | SE-13 |
| R-14 | Claude's behaviour is measured, not assumed | A pilot compares Claude without the skill, with v0.1.0 and with v0.2.0, and reports every failure. New instructions are tried on development cases | SE-12 |
| R-15 | The calculator stays safe to run | No dependencies, no network access, no execution of input | All |
| R-20 | The accepted limits are stated where they matter | The skill and the README name five limits: one currency, different IDs for the same customer, possible wrong interpretations, no use in place of professional review in high-stakes applications, implemented methods only. `tests/test_product_limits.py` checks it | Condition of the product owner |
| R-21 | One CI check shows whether a commit can be merged | `Release Quality Gate` fails if a mandatory job fails, is cancelled or is skipped. `tests/test_quality_gate.py` checks the decision and the list of jobs | Condition of the product owner |

## Not in this release

- Other statistical methods, a retrieval system, a full benchmark and a web application. See [the backlog](backlog-v0.2.0.md#not-in-v020).
- The rest of SE-14: files with one row per customer and month, other file encodings, and rounding noise.
- SE-15 (remaining product documents).
- SE-16 (interval for the relative lift, two-way breakdowns). The product owner accepted the missing interval as a documented limitation of v0.2.0.
