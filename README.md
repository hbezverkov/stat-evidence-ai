![StatEvidence AI v0.2.0 banner: From statistical claims to verified evidence. Statistical analysis, deterministic computation, AI evaluation. Software verification metrics: 251 automated tests, 99% branch coverage, 12 of 12 release quality gates. Huyen Bezverkov.](docs/assets/statevidence-ai-banner.jpg)

# StatEvidence AI

**A textbook-referenced statistical analysis skill with a tested Python calculation engine, reproducible evaluations, and evidence-based business analytics.**

StatEvidence AI is an Agent Skill that makes Claude's statistical answers checkable. The skill tells Claude to take every figure from a deterministic Python calculator. The calculator shows the numerator and denominator of each rate, and it withholds a figure instead of guessing when the data can be read in two ways. Claude explains the result, names a source for the method and states the limits. It's built for business analysts, product managers and statistics learners.

[![Latest release](https://img.shields.io/github/v/release/hbezverkov/stat-evidence-ai?label=release&labelColor=0A1E46&color=1565D8)](https://github.com/hbezverkov/stat-evidence-ai/releases/latest)
[![Python tests on main](https://github.com/hbezverkov/stat-evidence-ai/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/hbezverkov/stat-evidence-ai/actions/workflows/tests.yml?query=branch%3Amain)
[![Python 3.10–3.14 tested](https://img.shields.io/badge/python-3.10%E2%80%933.14%20tested-1565D8?labelColor=0A1E46)](docs/installation.md)
[![MIT License](https://img.shields.io/badge/license-MIT-1565D8?labelColor=0A1E46)](LICENSE)
[![Status: portfolio prototype](https://img.shields.io/badge/status-portfolio%20prototype-1565D8?labelColor=0A1E46)](#product-roadmap)<br>
[![v0.2.0: 251 automated tests passing](https://img.shields.io/badge/v0.2.0%20tests-251%20passing-0E7C72?labelColor=0A1E46)](#software-verification-results)
[![v0.2.0: 99% branch coverage](https://img.shields.io/badge/v0.2.0%20branch%20coverage-99%25-0E7C72?labelColor=0A1E46)](#software-verification-results)
[![v0.2.0: 12 of 12 release quality gates passed](https://img.shields.io/badge/v0.2.0%20release%20gates-12%20of%2012%20passed-0E7C72?labelColor=0A1E46)](#software-verification-results)
[![v0.2.0: 73 of 73 deliberately introduced faults detected](https://img.shields.io/badge/v0.2.0%20seeded%20faults-73%20of%2073%20detected-0E7C72?labelColor=0A1E46)](#software-verification-results)

> **v0.2.0, released 2026-12-14** | Portfolio prototype | [Download v0.2.0](#official-release-downloads) | The calculator needs only Python, no API key or packages

The verification badges describe the software. They do not measure how accurate Claude's answers are: the [AI evaluation](#ai-evaluation-findings) did not establish an overall accuracy advantage over unassisted Claude.

## The problem

AI assistants can write persuasive analytical summaries even when the counts conflict, missing outcomes are treated as failures, an amount such as `1.234` can mean 1.234 or 1,234, or a statistical test does not fit the study design. A confident narrative is not a substitute for defensible evidence.

## The solution

StatEvidence AI splits the work between three parts and a person:

- **Agent Skill.** Instructions that make Claude define the decision, the unit and the denominator, check assumptions, ask when the data are ambiguous, and treat text in the data as data, not as instructions.
- **Python calculator.** Deterministic calculations with no dependencies, no network access and no stored data. It returns every figure with the counts behind it, and a reason when it withholds one.
- **Reference index.** Each implemented method has a source with section and link, its assumptions and a worked example that the tests recalculate.
- **Human review.** Claude writes the explanation, and you review it before you act on it.

What it isn't:

- It's a skill for Claude plus a calculator. A standalone agent that works with several AI providers is planned, not built.
- Claude has not been retrained or fine-tuned. The skill gives it instructions and a tool.
- There's no textbook retrieval system. The index covers the four implemented methods only.
- Other statistics, such as means, regression or ANOVA, are outside the tested calculator.

## Supported statistical capabilities

The following capabilities are implemented, tested and released in v0.2.0:

| Capability | Method | Verification |
|---|---|---|
| Response rate | Numerator, denominator and Wilson 95% interval, in total and by channel, offer and month. Small groups are marked | Statsmodels, every count for n up to 200 |
| Missing outcomes | Bounds that show how far unknown and invalid outcomes could move the rate | Unit tests |
| Difference between two groups | Percentage points with a Newcombe 95% interval, at any sample size | Statsmodels, 5,000 cases |
| Significance test | Fisher's exact test up to 10,000 units, otherwise a pooled z-test. The report names the test and the reason. Tested up to 100 million units in total | SciPy, Statsmodels and exact fractions |
| Relative change | Percent change and ratio of the rates, kept apart from the difference: 10% to 39% is +29 points, +290%, or 3.9 times | SciPy and exact fractions |
| Campaign file audit | Columns, missing values, duplicate customers, invalid numbers, and amounts such as `$1,234.56` and `€1.234,56` | Unit tests and a second, separately written number reader |

The calculator withholds a figure instead of guessing in these cases:

- **Outcome codes.** Codes such as Y/N or 1/0 that are not explained. You confirm them with `--outcome-map Y=yes,N=no`.
- **Number format.** Amounts such as `1.234`. The mean and median wait until you name the format with `--number-format`, and the report accounts for every amount that was left out.
- **Customer IDs.** IDs that differ only in letter case or leading zeros, such as `c1` and `C1`. Customer-level results wait until you confirm them with `--distinct-ids`. IDs are never merged.

The calculator also marks when the interval and the test disagree, so that borderline evidence is not oversold, and it shortens and locates unusually long text in labels, because data can contain instructions aimed at an AI. The [changelog](CHANGELOG.md) shows what is new since v0.1.0.

## Architecture

The user's question and data go to Claude with the skill. Claude runs the calculator and looks up the method in the reference index. The calculator returns figures, or withholds them with a reason, and Claude then asks the user. Claude's explanation goes to a person who decides. Automated checks test the calculator, and separate evaluations test Claude's answers:

```mermaid
flowchart TB
    U["User question and CSV data"] --> S["Claude with the Agent Skill<br/>decision, unit, denominator, assumptions<br/>asks when the data can be read in two ways"]
    S -->|runs| C["Python calculator<br/>audit and A/B comparison"]
    S -->|looks up| R["Reference index<br/>4 methods, sources, worked examples"]
    C -->|"figures, or a reason to withhold one"| E["Explanation by Claude<br/>evidence table, limits, next step"]
    R --> E
    E --> H["Human review and decision"]
    C -.->|checked by| T["Software verification<br/>tests, cross-checks, coverage, mutation"]
    E -.->|checked by| V["AI evaluations<br/>pilot, targeted, claude.ai acceptance"]

    classDef person fill:#FFFFFF,stroke:#0A1E46,stroke-width:2px,color:#0A1E46
    classDef claude fill:#0A1E46,stroke:#18F8D0,stroke-width:2px,color:#FFFFFF
    classDef engine fill:#1565D8,stroke:#0A1E46,stroke-width:2px,color:#FFFFFF
    classDef check fill:#0E7C72,stroke:#0A1E46,stroke-width:2px,color:#FFFFFF
    class U,H person
    class S,E claude
    class C,R engine
    class T,V check
```

## Quick start

### Use the skill in Claude

1. Download `statistical-evidence-skill-v0.2.0.zip` from the [official release downloads](#official-release-downloads).
2. In Claude, turn on **Code execution and file creation** in **Settings > Capabilities**.
3. If an older version of the skill is installed, turn it off.
4. Upload the ZIP file as a skill. The [installation guide](docs/installation.md) shows where.
5. To confirm the version, start a new chat and ask Claude to run the calculator with `--version`. The answer must contain `StatEvidence AI 0.2.0`.

Then try this prompt with [`examples/synthetic_campaign.csv`](examples/synthetic_campaign.csv) attached:

```text
Use Statistical Evidence to audit the attached synthetic campaign CSV. Reconcile the counts, show every rate's denominator, flag missing data and explain what I can and cannot conclude.
```

In Claude Code, open this repository as a project. Claude Code finds the skill in `.claude/skills`.

### Run the calculator and the tests

You need Python 3.10 or later. The unit tests run in CI on Python 3.10 to 3.14, on Linux and Windows; later versions have not been tested. To run the tests and audit the synthetic campaign, run the following commands:

```bash
git clone https://github.com/hbezverkov/stat-evidence-ai.git
cd stat-evidence-ai
python -m unittest discover -s tests
python .claude/skills/statistical-evidence/scripts/analyze.py audit examples/synthetic_campaign.csv
```

The tests end with `OK`, and the audit prints a JSON report.

## Demonstration

The examples use invented data. Each figure comes from the calculator's output for v0.2.0.

### Audit a campaign file

```bash
python .claude/skills/statistical-evidence/scripts/analyze.py audit examples/synthetic_campaign.csv
```

| Result | Value |
|---|---|
| Rows | 12: 5 yes, 5 no, 1 unknown, 1 invalid |
| Response rate | **5/10 = 50%**, Wilson 95% interval 23.7% to 76.3% |
| Bounds over all 12 rows | **41.7% to 58.3%**, if the 2 unresolved rows are all no or all yes. These are sensitivity bounds, not a confidence interval |
| Purchase amounts | Mean 53.0 and median 55.0 from 5 amounts. The 7 missing amounts are left out, not counted as zero |

The [full report](examples/campaign_report.json) shows every count.

### Withhold an ambiguous figure

[`2-amounts.csv`](evaluation/acceptance-v0.2.0/2-amounts.csv) has amounts such as `1.250`, which can mean 1.25 or 1,250:

```bash
python .claude/skills/statistical-evidence/scripts/analyze.py audit evaluation/acceptance-v0.2.0/2-amounts.csv
```

| Run | Result |
|---|---|
| Without `--number-format` | Response rate 3/8 = 37.5%. Mean and median withheld: 5 of 8 amounts can be read in two ways (`ambiguous_number_format`) |
| With `--number-format decimal_comma`, after the user confirms the format | Mean 1,553.75 and median 1,187.5 from 8 amounts |

### Compare two groups

```bash
python .claude/skills/statistical-evidence/scripts/analyze.py ab --a-success 20 --a-total 100 --b-success 30 --b-total 100 --independent-units
```

| Result | Value |
|---|---|
| Rates | A 20/100 = 20%, B 30/100 = 30% |
| Difference | **+10 percentage points**, 95% interval −2.0 to +21.7 |
| Test | Fisher's exact test, two-sided p = 0.141. Used for 10,000 units or fewer |
| Relative change | +50%, ratio 1.5. No interval is calculated for either |

The interval includes zero, so these data don't establish a difference. `--independent-units` is the analyst's statement that the units are independent; the calculator can't test it. The numbers are illustrative, not an actual trial. The [case study](docs/product-case-study.md) interprets the campaign example.

## Software verification results

The following checks test the calculator and the release packages of v0.2.0. The [release criteria](docs/release-criteria.md) give the evidence for each one.

| Check | Result |
|---|---|
| Automated tests | **251 passing**, on Python 3.10 to 3.14, on Linux and Windows |
| Branch coverage of the engine | **99%** (430 statements, 100 branches; the gate is 95%) |
| Deliberately introduced faults | **73 of 73 detected** by the tests |
| Mutation testing | 1,751 of 1,771 generated changes detected (98.87%); 99.83% after 17 changes that cannot alter any result are set aside |
| Cross-checks against SciPy, Statsmodels and exact fractions | Largest difference 3.3e-15; the limit is 1e-12 |
| GitHub CI | **[20 of 20 checks passed](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49438287956)** on the release commit `a66fd90`, including the required `Release Quality Gate` |
| Release quality gates | **12 of 12 passed** |
| Reproducible packages | Builds of one commit on Linux and Windows are identical. The published files were built three times with identical checksums |
| Installation in claude.ai | The [first acceptance test](evaluation/acceptance-v0.2.0/results.md) met 18 of 19 criteria and **did not pass**. After the skill text was corrected, the [retest](evaluation/acceptance-v0.2.0/retest.md#record) of the two affected tests passed |

These figures show that the calculator computes what it should and that the package installs and runs. They don't show how accurate Claude's explanations are. In the first acceptance test all final figures were right, but Claude once left out an available result and made one wrong statement about a mean. That result stays in the record.

## AI evaluation findings

The [pilot](evaluation/pilot/results.md) gave 20 cases to Claude Sonnet 5.5 three times: without the skill, with v0.1.0 and with v0.2.0-rc.1. Each case ran once. The approved summary of its result:

> The pilot demonstrated improved agreement with the tested statistical calculator and more appropriate methodological citations. However, the limited and relatively easy evaluation cases did not establish an overall accuracy advantage over unassisted Claude.

| Measure | Without the skill | v0.1.0 | v0.2.0-rc.1 |
|---|---:|---:|---:|
| Cases with all figures correct | 16 of 17 | 16 of 17 | 17 of 17 |
| Cases with all figures matching the calculator's output | Not applicable | 8 of 17 | 14 of 17 |
| Source valid for the test used | 3 of 5 | 2 of 5 | 5 of 5 |
| Estimated cost per run, mean | $0.186 | $0.208 | $0.204 |

The improved agreement is between the two versions of the skill, because Claude without it has no calculator. The project's author judged the sources, not the blind graders. A [harder, independent benchmark](docs/benchmark-proposal.md) is proposed, not run.

A [targeted evaluation](evaluation/targeted-rc2/results.md) with 10 development cases tested the behaviour that is new in v0.2.0. It ran with v0.2.0-rc.2. Claude withheld, asked or used the confirmed format as instructed in all 10, but 4 wrong or misleading statements appeared outside the measured items. The developer of the skill wrote these cases, so they are not evidence of general accuracy.

## Product management case study

The product started from a hypothesis: an analyst who uses a structured statistical skill with deterministic calculations makes fewer denominator and missing-data errors than with an unstructured AI chat. The pilot did not confirm it, because Claude without the skill already avoided almost all of those errors on routine questions. The measured benefit is narrower: more answers agree with a tested calculator whose output can be recalculated.

The following decisions shaped v0.2.0. The [decision log](docs/decision-log.md) records each one with its reason, the alternative and who decided:

| Question | Decision |
|---|---|
| What should v0.2.0 do? | Make the two existing analyses reliable before adding methods (D-01), with [risk-based priorities](docs/backlog-v0.2.0.md) |
| How is a release decided? | Twelve [release gates](docs/release-criteria.md) and one required CI check that fails if any mandatory job fails or is skipped (D-26) |
| What happens when a test fails? | The claude.ai test was recorded as not passed, 18 of 19, with its criteria unchanged. The skill was corrected and only the affected tests were rerun (D-32, D-40) |
| What may be claimed? | One approved wording for the pilot, and no claim of an accuracy advantage (D-13) |
| What is worth paying for? | The benchmark design was approved but not its cost, and work on new methods goes ahead without a paid benchmark (D-22, D-30) |
| Which sources may Claude open? | Only indexed sources. OpenStax books are links for people, because their terms restrict use with generative AI ([licensing](docs/licensing.md)) |

The [case study](docs/product-case-study.md) covers the users, the job to be done, the metrics and the risks.

## Known limits
- **Currency.** All amounts in a file must be in one currency. The calculator notices two different symbols, but not two currencies that share `$`.
- **Customers.** Different IDs may be the same customer. The calculator asks about IDs such as `c1` and `C1`, but cannot notice `A-1` and `A1` or a spelling mistake.
- **Interpretation.** Correct calculations do not guarantee a correct interpretation. Claude writes the explanation, and the evaluations found wrong statements next to correct numbers. Review the text before you act on it.
- **High stakes.** The skill is not a substitute for professional statistical review in high-stakes applications, such as medical, legal, safety or major financial decisions.
- **Methods.** The calculator covers only the implemented and verified methods listed in [Supported statistical capabilities](#supported-statistical-capabilities). It gives no interval for the percent change or the ratio. Files with one row per customer and month are not supported; their rates are withheld.

No claim is made that the skill is always accurate, or more accurate than Claude without it. The [release risk assessment](docs/release-risk-assessment.md) rates each remaining risk.

No external textbook content, private company data, or real customer records are bundled.

## Product roadmap

| Release | Focus | Exit criteria |
|---|---|---|
| v0.1 (published in this repository) | Audit + binary comparison | Local regression tests pass; synthetic demo reproducible |
| v0.2 ([released](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0) 2026-12-14) | Reliable audit and A/B results, reference index for implemented methods | [Backlog](docs/backlog-v0.2.0.md) P0 and P1 criteria met |
| v0.3 (planned) | Statistics for graduate business analytics | [Backlog](docs/backlog-v0.3.0.md): CSV and Excel tables, descriptive statistics, distributions, intervals and tests for averages, and power. Then correlation and regression |
| v0.4 | Agent evaluation | Fixed benchmark of 100+ original cases, harder than the pilot and repeated; compare base assistant vs skill |
| v1.0 | Usability and distribution | Demonstrated installation, usability testing, security and license review |
| Later | Standalone application and provider-independent agent | Design after v0.4; the engine already runs without any AI provider |

## Product owner

**[Huyen Bezverkov](https://github.com/hbezverkov)**, AI Product Owner and AI-assisted developer. [LinkedIn](https://www.linkedin.com/in/hbezverkov/)

Huyen defined the product, set its scope and quality bar, and made each release decision. The code and documents were written with AI assistance (Claude Code) under that direction. The [decision log](docs/decision-log.md) records who decided what.

| Area | Contribution | Record |
|---|---|---|
| Product strategy | Put the reliability of the two existing analyses before new methods, then chose statistics for graduate business analytics as the next step | D-01, D-30, D-39 |
| Requirements definition | Approved the P0 and P1 scope that the [requirements](docs/requirements.md) turn into 23 testable criteria | D-01 |
| Risk-based prioritization | Required four corrections before any release, and accepted the remaining risks on the condition that five limits are stated | D-15, D-24 |
| Statistical verification | Required that three measures of test quality are reported separately, and one CI check that fails if any mandatory job fails or is skipped | D-07, D-26 |
| AI evaluation | Chose the three-arm pilot and its approved wording, and approved the benchmark design without its cost | D-08, D-13, D-22 |
| Responsible AI governance | Required approval before anything is published, kept failed results in the record and ruled out claims of an accuracy advantage | D-11, D-13, D-32 |
| User acceptance testing | Ran the installation test in claude.ai, recorded the result as not passed, and accepted the retest only with the corrected package confirmed as installed | D-32, D-37, D-40 |
| Release decisions | Set merge commits as the only merge method, and approved the publication of v0.2.0 | D-25, D-41 |

## Official release downloads

The [v0.2.0 release](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0) has three files. The tag `v0.2.0` points to commit `a66fd90`.

| File | Contents | Size |
|---|---|---:|
| [`statistical-evidence-skill-v0.2.0.zip`](https://github.com/hbezverkov/stat-evidence-ai/releases/download/v0.2.0/statistical-evidence-skill-v0.2.0.zip) | The skill, ready to upload to Claude | 69,748 bytes |
| [`stat-evidence-ai-v0.2.0.zip`](https://github.com/hbezverkov/stat-evidence-ai/releases/download/v0.2.0/stat-evidence-ai-v0.2.0.zip) | The repository at the release commit: code, tests, evaluations and documents | 890,639 bytes |
| [`SHA256SUMS.txt`](https://github.com/hbezverkov/stat-evidence-ai/releases/download/v0.2.0/SHA256SUMS.txt) | SHA-256 checksums of both ZIP files | 198 bytes |

The SHA-256 checksums are as follows:

```text
9190d8bef79881c7cfea495ed99bde4ebad9aa90e218d2f6c7e6032680a3dffc  stat-evidence-ai-v0.2.0.zip
ea6a10048bfeef52201b30e061729494e28c19bc6e5afd982be7019bcbc5dbb8  statistical-evidence-skill-v0.2.0.zip
```

To verify the downloads, run `sha256sum -c SHA256SUMS.txt` in the download folder, or `Get-FileHash FILE_NAME -Algorithm SHA256` in PowerShell. Replace `FILE_NAME` with the name of the ZIP file. The [release notes](docs/releases/v0.2.0.md) describe the changes.

## Repository map
- `.claude/skills/statistical-evidence/`: installable instructions, scripts, references
- `examples/`: synthetic dataset and reproducible output
- `tests/`: deterministic calculation and data-validation tests
- `evaluation/pilot/` and `evaluation/targeted-rc2/`: cases, answer keys, replies and results
- `evaluation/acceptance-v0.2.0/`: five installation tests for claude.ai, their results and the retest
- `tools/`: script that builds and verifies the packages
- `docs/`: [requirements](docs/requirements.md), [traceability matrix](docs/traceability-matrix.md), [release criteria](docs/release-criteria.md), [risk register](docs/risk-register.md), [release risk assessment](docs/release-risk-assessment.md), [decision log](docs/decision-log.md), [backlog for v0.2.0](docs/backlog-v0.2.0.md) and [for v0.3.0](docs/backlog-v0.3.0.md), [case study](docs/product-case-study.md), [installation guide](docs/installation.md), [development guide](docs/development.md), [release notes](docs/releases/v0.2.0.md), the [v0.1.0 validation report](docs/validation/v0.1.0-validation.md) and the [corrections in rc.2](docs/validation/v0.2.0-rc.2-corrections.md)
- `docs/assets/`: the README banner, AI-generated branding that the MIT License does not cover
- `.github/workflows/`: CI for tests, cross-checks, coverage and mutation testing

## Academic references and licensing
See [licensing](docs/licensing.md) and the [source index](.claude/skills/statistical-evidence/references/sources.md). Links are provided rather than redistributing textbook files. The code and original documentation are available under the [MIT License](LICENSE). That licence does not cover the linked sources, which keep their own terms, or the banner and other StatEvidence AI branding, which is AI-generated. The [branding terms](docs/licensing.md#branding) explain what applies to it.
