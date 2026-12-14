# StatEvidence AI

**A textbook-referenced statistical reasoning skill with deterministic calculation tools and explicit evidence checks.**

> v0.1.0, with v0.2.0 in development | Portfolio prototype | No API key or Python dependencies required for the calculator

## The problem
AI assistants can write persuasive analytical summaries even when counts conflict, missing outcomes are treated as failures, or a statistical test does not fit the study design. A confident narrative is not a substitute for defensible evidence.

StatEvidence AI combines an installable Agent Skill, an academic source index and a reproducible Python calculation layer. It is designed for business analysts, product managers and statistics learners. It does not train or fine-tune a language model.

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

## What works in v0.1
- CSV audit: schema, missingness, duplicate IDs, invalid numeric cells and outcome normalization.
- Response rates with explicit denominators, missing-outcome sensitivity bounds and reconciled breakdowns by channel, offer and month.
- Binary A/B comparison: absolute change, relative lift, Wilson arm intervals and two-sided Fisher exact test with an explicit independence gate.
- Claude skill instructions, original method notes, source links, synthetic demo data and automated tests.

## Added for v0.2 (tested, not released)
- Outcome codes such as Y/N or 1/0 no longer distort the response rate. Rates are withheld until you confirm the meaning with `--outcome-map Y=yes,N=no`, and every unrecognised value is listed with its count.
- Newcombe 95% interval for the A/B difference.
- A/B tests above 10,000 units. The report names the test it used and why: Fisher exact, or a pooled z-test for large samples.
- A note when the interval and the test disagree, so borderline evidence is not oversold.

## Quick start (Python 3.10+)
From the repository root:
```bash
python -m unittest discover -s tests -v
python .claude/skills/statistical-evidence/scripts/analyze.py audit examples/synthetic_campaign.csv
python .claude/skills/statistical-evidence/scripts/analyze.py ab --a-success 20 --a-total 100 --b-success 30 --b-total 100 --independent-units
```
The last command is an illustrative independent-unit experiment, not an actual trial.

## Claude installation
Zip the `.claude/skills/statistical-evidence` folder with the `SKILL.md` inside it. In Claude, enable code execution/file creation if required, open Customize > Skills, choose Create/Upload a skill, and upload the ZIP. UI and permissions can vary. For Claude Code, open this repository as a project; the skill is in the conventional `.claude/skills` directory.

Official guidance: [Agent Skills](https://github.com/anthropics/skills) and [Claude custom skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills).

Try: “Use Statistical Evidence to audit the attached synthetic campaign CSV. Reconcile the counts, show every rate's denominator, flag missing data and explain what I can and cannot conclude.”

## Demonstration
The synthetic campaign has 12 rows: 5 yes, 5 no, 1 unknown, 1 invalid. The observed response rate is **5/10 = 50%**; among all 12 rows, sensitivity bounds are **41.7%–58.3%**, not a confidence interval. Seven purchase amounts are missing; none are imputed as zero. See [actual machine-generated output](examples/campaign_report.json) and [case study](docs/product-case-study.md).

## Evaluation and limits
The unit tests check known examples and failure conditions. See [evaluation report](docs/evaluation.md). Unit-test success is not proof that Claude selects the correct method, retrieves accurate citations or produces reliable narratives. The v0.1.0 skill was installed in the Claude desktop app and passed two [smoke tests](docs/validation/v0.1.0-validation.md#skill-tests-in-claude); that shows it runs, not how accurate it is. Upload through claude.ai has not been tested. No external textbook content, private company data, or real customer records are bundled.

## Product roadmap
| Release | Focus | Exit criteria |
|---|---|---|
| v0.1 | Audit + binary comparison | Local regression tests pass; synthetic demo reproducible |
| v0.2 | Reliable audit and A/B results, reference index for implemented methods | [Backlog](docs/backlog-v0.2.0.md) P0 and P1 criteria met |
| v0.3 | Broader inference, guided tutoring | Validated means, regression, paired tests and power analysis; independently reviewed examples |
| v0.4 | Agent evaluation | Fixed benchmark of 100+ original cases; compare base assistant vs skill |
| v1.0 | Usability and distribution | Demonstrated installation, usability testing, security and license review |

## Repository map
- `.claude/skills/statistical-evidence/`: installable instructions, scripts, references
- `examples/`: synthetic dataset and reproducible output
- `tests/`: deterministic calculation and data-validation tests
- `docs/`: product case study, evaluation report, [validation report](docs/validation/v0.1.0-validation.md) and [v0.2.0 backlog](docs/backlog-v0.2.0.md)
- `.github/workflows/`: CI that runs the unit tests on every push and pull request

## Academic references and licensing
See [source index](.claude/skills/statistical-evidence/references/sources.md). Links are provided rather than redistributing textbook files. The code and original documentation are available under the [MIT License](LICENSE). That licence does not cover the linked sources, which keep their own terms.
