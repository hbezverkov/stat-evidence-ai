# StatEvidence AI

**A textbook-referenced statistical analysis skill with a tested Python calculation engine, reproducible evaluations, and evidence-based business analytics.**

> v0.2.0, released 2026-12-14 | Portfolio prototype | The calculator needs only Python, no API key or packages | [Download v0.2.0](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0) from the [Releases page](https://github.com/hbezverkov/stat-evidence-ai/releases)

## The problem
AI assistants can write persuasive analytical summaries even when counts conflict, missing outcomes are treated as failures, or a statistical test does not fit the study design. A confident narrative is not a substitute for defensible evidence.

StatEvidence AI combines an installable Agent Skill, an academic source index and a reproducible Python calculation layer. It is designed for business analysts, product managers and statistics learners.

## Architecture
```mermaid
flowchart LR
    A[User question and data] --> B[Agent Skill: define decision and assumptions]
    B --> C[Data audit and validity gates]
    B --> D[Academic source index]
    C --> E[Deterministic Python calculations]
    D --> F[Evidence-based explanation]
    E --> F
    F --> G[Human review and decision]
```

## What it does today
**Campaign files (CSV)**
- Checks the columns, missing values, duplicate customers and invalid numbers.
- Reads amounts such as `$1,234.56` and `€1.234,56`. `1.234` can mean 1.234 or 1,234, so the mean and median are withheld until you name the format with `--number-format`. The report accounts for every amount that was left out.
- Never merges customer IDs. If IDs differ only in letter case or leading zeros, such as `c1` and `C1`, customer-level results are withheld until you confirm them with `--distinct-ids`.
- Reports every response rate with its numerator, denominator and Wilson 95% interval, in total and by channel, offer and month. Small groups are marked.
- Shows how far missing outcomes could move the rate.
- Withholds rates instead of guessing when codes such as Y/N or 1/0 are not explained. You confirm them with `--outcome-map Y=yes,N=no`.
- Shortens and locates unusually long text in labels, because data can contain instructions aimed at an AI.

**A/B tests with a yes/no outcome**
- Difference in percentage points with a Newcombe 95% interval. The percent change and the ratio of the rates are separate figures: 10% to 39% is +29 points, +290%, or 3.9 times.
- Fisher's exact test, or a pooled z-test for large samples. The report names the test and the reason. Tested up to 100 million units in total.
- A note when the interval and the test disagree, so that borderline evidence is not oversold.

**Sources**
- A [reference index](.claude/skills/statistical-evidence/references/methods_index.json) gives each of the four methods a source with section and link, its assumptions and a worked example that the tests recalculate.

The [changelog](CHANGELOG.md) shows what is new since v0.1.0.

## What it is not
- It is a skill for Claude plus a calculator. A standalone agent that works with several AI providers is planned, not built.
- Claude has not been retrained or fine-tuned. The skill gives it instructions and a tool.
- There is no textbook retrieval system. The index covers the four implemented methods only.
- Other statistics, such as means, regression or ANOVA, are outside the tested calculator.

## Quick start (Python 3.10+)
From the repository root:
```bash
python -m unittest discover -s tests -v
python .claude/skills/statistical-evidence/scripts/analyze.py audit examples/synthetic_campaign.csv
python .claude/skills/statistical-evidence/scripts/analyze.py ab --a-success 20 --a-total 100 --b-success 30 --b-total 100 --independent-units
```
The last command is an illustrative independent-unit experiment, not an actual trial.

## Claude installation
Follow the [installation guide](docs/installation.md). In short: get `statistical-evidence-skill-v0.2.0.zip` from the [Releases page](https://github.com/hbezverkov/stat-evidence-ai/releases), or build it with `python tools/build_packages.py`. Turn on code execution in Claude, turn off an older version of the skill, and upload the ZIP. For Claude Code, open this repository as a project.

Try: “Use Statistical Evidence to audit the attached synthetic campaign CSV. Reconcile the counts, show every rate's denominator, flag missing data and explain what I can and cannot conclude.”

## Demonstration
The synthetic campaign has 12 rows: 5 yes, 5 no, 1 unknown, 1 invalid. The observed response rate is **5/10 = 50%**; among all 12 rows, sensitivity bounds are **41.7%–58.3%**, not a confidence interval. Seven purchase amounts are missing; none are imputed as zero. See [actual machine-generated output](examples/campaign_report.json) and [case study](docs/product-case-study.md).

## Evaluation and limits
The calculator and Claude's answers are checked separately.

- **Calculator:** unit tests, comparison with SciPy and Statsmodels, branch coverage and mutation testing. See the [release criteria](docs/release-criteria.md) for the current results.
- **Claude with the skill:** a [pilot with 20 cases](evaluation/pilot/results.md), each answered without the skill, with v0.1.0 and with v0.2.0. The pilot demonstrated improved agreement with the tested statistical calculator and more appropriate methodological citations. However, the limited and relatively easy evaluation cases did not establish an overall accuracy advantage over unassisted Claude. Cases with every figure correct: 16, 16 and 17 of 17. A [harder, independent benchmark](docs/benchmark-proposal.md) is proposed, not run.
- **New behaviour in v0.2.0:** a [targeted evaluation](evaluation/targeted-rc2/results.md) with 10 development cases. Claude withheld, asked or used the confirmed format as instructed in all 10. Three of the replies also contain wrong or misleading statements. This is not evidence of general accuracy. It ran with rc.2; since then the skill text has gained the limits below and instructions on p-values, on questions to the user and on changes of a summary.
- **Installation in claude.ai:** the first [installation test](evaluation/acceptance-v0.2.0/results.md) met 18 of 19 criteria and did not pass. All final figures were right, but Claude once left out an available result and made one wrong statement about a mean. The skill text was corrected, and the corrected package passed the [retest](evaluation/acceptance-v0.2.0/retest.md#record). This shows that the package works in claude.ai, not how accurate Claude is.

## Known limits
- **Currency.** All amounts in a file must be in one currency. The calculator notices two different symbols, but not two currencies that share `$`.
- **Customers.** Different IDs may be the same customer. The calculator asks about IDs such as `c1` and `C1`, but cannot notice `A-1` and `A1` or a spelling mistake.
- **Interpretation.** Correct calculations do not guarantee a correct interpretation. Claude writes the explanation, and the evaluations found wrong statements next to correct numbers. Review the text before you act on it.
- **High stakes.** The skill is not a substitute for professional statistical review in high-stakes applications, such as medical, legal, safety or major financial decisions.
- **Methods.** The calculator covers only the implemented and verified methods listed [above](#what-it-does-today). It gives no interval for the percent change or the ratio. Files with one row per customer and month are not supported; their rates are withheld.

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

## Repository map
- `.claude/skills/statistical-evidence/`: installable instructions, scripts, references
- `examples/`: synthetic dataset and reproducible output
- `tests/`: deterministic calculation and data-validation tests
- `evaluation/pilot/` and `evaluation/targeted-rc2/`: cases, answer keys, replies and results
- `evaluation/acceptance-v0.2.0/`: five installation tests for claude.ai, their results and the retest
- `tools/`: script that builds and verifies the packages
- `docs/`: [requirements](docs/requirements.md), [traceability matrix](docs/traceability-matrix.md), [release criteria](docs/release-criteria.md), [risk register](docs/risk-register.md), [release risk assessment](docs/release-risk-assessment.md), [decision log](docs/decision-log.md), [backlog for v0.2.0](docs/backlog-v0.2.0.md) and [for v0.3.0](docs/backlog-v0.3.0.md), [case study](docs/product-case-study.md), [installation guide](docs/installation.md), [development guide](docs/development.md), [release notes](docs/releases/v0.2.0.md), the [v0.1.0 validation report](docs/validation/v0.1.0-validation.md) and the [corrections in rc.2](docs/validation/v0.2.0-rc.2-corrections.md)
- `.github/workflows/`: CI for tests, cross-checks, coverage and mutation testing

## Academic references and licensing
See [licensing](docs/licensing.md) and the [source index](.claude/skills/statistical-evidence/references/sources.md). Links are provided rather than redistributing textbook files. The code and original documentation are available under the [MIT License](LICENSE). That licence does not cover the linked sources, which keep their own terms.
