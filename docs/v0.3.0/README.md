# StatEvidence AI v0.3.0: plan and progress

This folder holds the plan for v0.3.0 and the evidence for the work done so far. It is for the product owner and for reviewers who want to check a claim. **Status on 2026-12-15:** milestone M0 is done and the first part of M1 is implemented and tested, on the local branch `feature/v0.3.0-statistical-engine`. Nothing of v0.3.0 is pushed, merged or released. The current release is still [v0.2.0](../decision-log.md#publication-of-v020).

**Goal of v0.3.0.** A general statistical engine that runs on its own, without a language model, an AI subscription or a network connection. The AI layer, today the Claude skill, explains its results but never calculates them. See the [architecture](architecture.md#adr-01-separate-the-deterministic-engine-from-the-ai-layer).

## Status words

Every record in this folder uses these words in this sense:

| Word | Meaning |
|---|---|
| Planned | Written down; no code exists |
| Implemented | Code exists on the branch |
| Tested | Automated tests of that code pass on the branch |
| Validated | Shown fit for its use with independent evidence: for a method, agreement with an independent reference; for a user-facing feature, a test by users. The data quality report is not validated yet: it has not been tried by users or on real files, which this milestone does not collect |
| Released | Part of a published GitHub release. Only v0.2.0 is released |

## Records

| Record | What it answers |
|---|---|
| [Baseline](baseline.md) | Was v0.2.0 intact before the first change? |
| [Product requirements](product-requirements.md) | Vision, scope, personas and jobs (hypotheses), requirements, [release acceptance criteria](product-requirements.md#release-acceptance-criteria-for-v030), [commercialization readiness](product-requirements.md#commercialization-readiness), [milestones](product-requirements.md#milestones) and [estimated costs](product-requirements.md#estimated-development-costs) |
| [Capability matrix](capability-matrix.md) | 28 capabilities with 14 attributes each, the [recommended scope](capability-matrix.md#summary-and-recommended-scope) and the [gap analysis](capability-matrix.md#gap-analysis) |
| [Architecture](architecture.md) | Layers, versioned contracts, [decision records](architecture.md#architecture-decisions) ADR-01 to ADR-10 and the [dependency assessment](architecture.md#dependency-assessment) |
| [Method registry](method-registry.md) | Each released and planned method with its source, or "none found" |
| [Data quality report](data-quality-report.md) | How to run `profile`, the user's decisions, every finding and rejection, limits and privacy |
| [Verification strategy](verification-strategy.md) | Software, method and interpretation quality kept apart; the [AI evaluation strategy](verification-strategy.md#ai-interpretation-quality) |
| [Risk register](risk-register.md) | Risks K-19 to K-33, in addition to the unchanged v0.2.0 register |
| [Backlog and traceability](backlog.md) | The [ordered backlog](backlog.md#prioritized-backlog) and the [path](backlog.md#traceability) from each requirement to code and tests |
| [Decision log](../decision-log.md) | Decisions D-43 to D-53 of this milestone, after the unchanged D-01 to D-42 |

Customer evidence: none. Personas, jobs and commercial relevance are hypotheses; no interviews, adoption, market or willingness-to-pay data exist.

## M1 results

What is implemented: the command `profile`, which reads a CSV or other delimited file and reports its data quality without changing it. It checks the file's size and format, never guesses the encoding or delimiter, reports value kinds, missing values, possible missing-value codes, ambiguous numbers and dates, repeated records and keys, formula-like cells, hidden characters and possible personal data, and asks the user for each decision. Excel workbooks are inspected without being opened and are refused with advice ([decision A](#decisions-that-need-the-product-owner)). `audit` and `ab` are unchanged.

Measured on 2026-12-15 on the development machine (Windows 11, Python 3.14.11 unless stated):

| Check | Result |
|---|---|
| Tests | 432 pass on Python 3.14.11 and 3.12.10: the 251 tests of v0.2.0, whose files are unchanged, and 181 new tests |
| Output of v0.2.0 | `audit` of the example file is identical to `main` and to `examples/campaign_report.json`; `ab` is identical to `main` for three samples: two tested with the exact test, one of them with no successes in one group, and one large sample tested with the z-test |
| Cross-checks of v0.2.0 methods | All pass against SciPy and statsmodels; largest difference 3.3e-15, as at the baseline |
| Branch coverage | 99%: 967 statements, 1 missed; 262 branches, 1 partial. The gap is the same line as in v0.2.0, the call of `main()` when the script runs |
| Hand-picked faults | 102 of 102 noticed: the 73 of v0.2.0 and 29 new |
| Mutation score | 99.96% without documented equivalents (raw 97.64%): 2,674 mutants, 2,611 killed, 62 equivalents, 1 survivor. The survivor was killed afterwards by a corrected test, checked by applying that mutant by hand; the full run was not repeated. The first run of M1 gave 92.13%; its survivors led to the tests in `tests/test_data_quality_boundaries.py` and to 45 new documented equivalents, each with its reason in `docs/validation/equivalent_mutants.json`. Four of them depend on how CPython, which CI uses, stores integers and strings |
| Engine independence | A test fails if any engine module imports a package outside the standard library or a networking module; it was seen to fail with a planted `import urllib.request` |
| CI | Not run: CI runs for pull requests and `main` ([decision D](#decisions-that-need-the-product-owner)). Python 3.10 and 3.11 and Linux are therefore not yet tested |

Time and memory at the limits, measured with another job running (so the times are upper estimates for this machine, and the sandbox in claude.ai may differ):

| File | Size | Records × columns | Time | Peak memory |
|---|---|---|---|---|
| Numbers | 15.5 MiB | 499,999 × 4 | 10.8 s | 444 MiB |
| Distinct text | 22.0 MiB | 290,000 × 4 | 7.9 s | 304 MiB |
| Many columns | 5.5 MiB | 1,999 × 1,000 | 8.4 s | 162 MiB |
| Mixed kinds | 10.1 MiB | 249,999 × 8 | 8.5 s | 277 MiB |

What M1 still needs: Excel reading per decision A, column roles declared by the user (SE-17b), a JSON Schema for the report, the skill text that tells Claude to profile first, and CI. See the [backlog](backlog.md#prioritized-backlog).

## Decisions that need the product owner

Work stops here until the product owner decides. Each recommendation is engineering's; the decision is the product owner's.

**A. Reading Excel worksheets** (C-02, SE-35b). Today `.xlsx` files are inspected and refused.

| Option | For | Against |
|---|---|---|
| 1. openpyxl with defusedxml, as an optional package | Mature; about 1 to 2 days of work | Two packages to install, lock and follow; may be missing in the claude.ai sandbox; openpyxl needs defusedxml to resist XML attacks; no openpyxl release since 2024-06-28 |
| 2. **Recommended:** a reader of our own with the standard library | Nothing to install; the same rules as for CSV: cell types read as stored, formulas never evaluated, the user chooses the worksheet; XML declarations that expand entities refused, after the archive checks | 2 to 4 days; the protection against XML attacks is ours to verify. openpyxl would be the independent reference in CI, which is a new development tool and needs this approval |
| 3. Keep refusing until v0.4.0 | No work, no risk | Users must save a CSV copy first |

**B. Packages at run time for statistical methods** ([ADR-09](architecture.md#adr-09-runtime-dependencies-for-statistical-methods)).

| Option | For | Against |
|---|---|---|
| 1. **Recommended:** standard library only; SciPy and statsmodels as independent references in CI, as in v0.2.0 (D-06) | Nothing to install; references stay independent | More own numerical code to verify; slower on large data |
| 2. SciPy and statsmodels at run time | Mature numerics, less own code | the newest NumPy and SciPy need Python 3.12 or later, so 3.10 and 3.11 would be dropped or older releases pinned; packages in the claude.ai sandbox unknown (trial E); validation then needs another independent reference |
| 3. Standard library for v0.3.0 methods, packages later for methods that need them (such as regression with several predictors) | Defers the cost to when it pays | The decision returns in v0.4.0 |

**C. Where the engine lives** ([ADR-08](architecture.md#adr-08-keep-the-engine-inside-the-skill-folder-for-v030)). **Recommended:** keep it in the skill folder for v0.3.0. Alternative: a top-level package copied into the skill at build time, better for an API, but it changes packaging, CI and the release checks.

**D. Run CI on the branch.** CI runs only for pull requests and `main`. **Recommended:** push the branch and open a draft pull request that is not merged, so that CI runs on Python 3.10 to 3.14 on Linux and Windows. This publishes the unreleased code in the public repository. Alternative: keep it local until M1 is finished.

**E. Trial of packages in claude.ai** (SE-34). Needed only if B is option 2 or 3: a short session in which the product owner checks which packages the skill's sandbox has. No paid evaluation.

**F. Scope and next milestone.** Approve or change the [recommended scope](capability-matrix.md#summary-and-recommended-scope): 21 capabilities in v0.3.0; chi-square tests, correlation and simple linear regression (C-16, C-19, C-20) only if time allows; C-17, C-18, C-21 and C-24 deferred to v0.4.0 or later. Then approve finishing M1 and starting M2 (descriptive statistics, exploration and distributions). M2 is not started.
