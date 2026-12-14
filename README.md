# StatEvidence AI

**A textbook-referenced statistical reasoning skill with deterministic calculation tools and explicit evidence checks.**

> v0.1.0 | Portfolio prototype | No API key or Python dependencies required for the calculator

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

## Quick start (Python 3.10+)
From the repository root:
```bash
python -m unittest discover -s tests -v
python .claude/skills/statistical-evidence/scripts/analyze.py audit examples/synthetic_campaign.csv
python .claude/skills/statistical-evidence/scripts/analyze.py ab --a-success 20 --a-total 100 --b-success 30 --b-total 100 --independent-units
```
The last command is an illustrative independent-unit experiment, not an actual trial.

## Claude installation
Use the separate `statistical-evidence-skill.zip` release asset (or zip the `.claude/skills/statistical-evidence` folder with the `SKILL.md` inside it). In Claude, enable code execution/file creation if required, open Customize > Skills, choose Create/Upload a skill, and upload the ZIP. UI and permissions can vary. For Claude Code, open this repository as a project; the skill is in the conventional `.claude/skills` directory.

Official guidance: [Agent Skills](https://github.com/anthropics/skills) and [Claude custom skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills).

Try: “Use Statistical Evidence to audit the attached synthetic campaign CSV. Reconcile the counts, show every rate's denominator, flag missing data and explain what I can and cannot conclude.”

## Demonstration
The synthetic campaign has 12 rows: 5 yes, 5 no, 1 unknown, 1 invalid. The observed response rate is **5/10 = 50%**; among all 12 rows, sensitivity bounds are **41.7%–58.3%**, not a confidence interval. Seven purchase amounts are missing; none are imputed as zero. See [actual machine-generated output](examples/campaign_report.json) and [case study](docs/product-case-study.md).

## Evaluation and limits
The unit tests check known examples and failure conditions. See [evaluation report](docs/evaluation.md). Unit-test success is not proof that Claude selects the correct method, retrieves accurate citations or produces reliable narratives. The skill has not yet been tested inside Claude. No external textbook content, private company data, or real customer records are bundled.

## Product roadmap
| Release | Focus | Exit criteria |
|---|---|---|
| v0.1 | Audit + binary comparison | Local regression tests pass; synthetic demo reproducible |
| v0.2 | Textbook retrieval + guided tutoring | Source-level attribution and independently reviewed examples |
| v0.3 | Broader inference | Validated regression, paired tests, intervals for effects, power analysis |
| v0.4 | Agent evaluation | Fixed benchmark of 100+ original cases; compare base assistant vs skill |
| v1.0 | Usability and distribution | Demonstrated installation, usability testing, security and license review |

## Repository map
- `.claude/skills/statistical-evidence/`: installable instructions, scripts, references
- `examples/`: synthetic dataset and reproducible output
- `tests/`: deterministic calculation and data-validation tests
- `docs/`: product case study and evaluation report
- `.github/workflows/`: proposed CI (runs after push to GitHub)

## Academic references and licensing
See [source index](.claude/skills/statistical-evidence/references/sources.md). Links are provided rather than redistributing textbook files. No software license has been selected yet; review and choose one before inviting external reuse. Publication does not itself grant a license to reuse third-party content.
