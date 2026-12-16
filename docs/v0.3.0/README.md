# StatEvidence AI v0.3.0: plan and progress

This folder holds the plan for v0.3.0 and the evidence for the work done so far. It is for the product owner and for reviewers who want to check a claim. **Status on 2026-12-16:** milestones M0 and M1 are done on the branch `feature/v0.3.0-statistical-engine`, after the product owner's [decisions A to F](#decisions-of-the-product-owner). The M1 baseline is commit `aaafd48`, recorded without a tag (D-68). The product owner approved M2 with conditions on 2026-12-15. M2 is implemented and tested on the same branch ([completion report](m2-completion-report.md)). The closure activities that the product owner authorized on 2026-12-15 are done ([closure report](m2-closure-report.md)), and M2 waits at its approval gate. In CI run 27 the mutation job did not finish within its limit of 240 minutes. In run 28, on the baseline's engine and tests, it finished in 140 minutes and the Release Quality Gate passed; run 27's cause is not established ([closure verification](m2-closure-report.md#15-closure-verification), D-102). In run 29, on the head of the pull request with the same code, the job was stopped at 240 minutes again, so the gate failed there. The same work went about 1.8 times slower than in run 28 (D-111). On 2026-12-16 the product owner adopted a mutation run in four shards (D-112) and set ten conditions for accepting M2, after which M3 may start without a further approval (D-113). In CI run 30, the first sharded run, all 25 jobs and the Release Quality Gate passed and all ten conditions held, so **M2 is accepted** with `50bcf70` as its functional baseline ([run 30](m2-closure-report.md#1514-ci-run-30-and-the-acceptance-conditions), D-117). This is not commercial readiness, independent statistical validation or approval of public file uploads. The product owner authorized M3 with the essential scope E1 to E11 ([scope proposal](m3-scope-proposal.md)). **M3 is implemented, tested and validated locally on 2026-12-16 and waits at its approval gate:** inference for one mean, two independent means (Welch), paired means and one proportion, with assumptions, reason codes, an inference contract 1.0.0, the Bonferroni option and the three reporting modes of ADR-17 ([M3 validation](../validation/m3-inference-validation.md), D-118 to D-126). CI has not run the M3 work: it stays in local commits until the product owner approves a push. The branch is pushed for CI in a draft pull request (decision D); nothing of v0.3.0 is merged or released. The current release is still [v0.2.0](../decision-log.md#publication-of-v020).

**Goal of v0.3.0.** A general statistical engine that runs on its own, without a language model, an AI subscription or a network connection. The AI layer, today the Claude skill, explains its results but never calculates them. See the [architecture](architecture.md#adr-01-separate-the-deterministic-engine-from-the-ai-layer).

## Status words

Every record in this folder uses these words in this sense:

| Word | Meaning |
|---|---|
| Planned | Written down; no code exists |
| Implemented | Code exists on the branch |
| Tested | Automated tests of that code pass on the branch |
| Validated | Shown fit for its use with independent evidence: for a method, agreement with an independent reference; for a user-facing feature, a test by users. The data quality report is not validated yet: it has not been tried by users or on real files, which this milestone does not collect. A report that processed a file successfully is not evidence that the data are accurate, complete or fit for a decision ([ADR-14](architecture.md#adr-14-a-profile-is-not-a-verdict-on-the-data)) |
| Released | Part of a published GitHub release. Only v0.2.0 is released |

## Records

| Record | What it answers |
|---|---|
| [Baseline](baseline.md) | Was v0.2.0 intact before the first change? |
| [Product requirements](product-requirements.md) | Vision, scope, personas and jobs (hypotheses), requirements, [release acceptance criteria](product-requirements.md#release-acceptance-criteria-for-v030), [commercialization readiness](product-requirements.md#commercialization-readiness), [milestones](product-requirements.md#milestones) and [estimated costs](product-requirements.md#estimated-development-costs) |
| [Capability matrix](capability-matrix.md) | 30 capabilities with 14 attributes each, the [minimum viable scope](capability-matrix.md#minimum-viable-scope), the [stretch capabilities](capability-matrix.md#stretch-capabilities) the [gap analysis](capability-matrix.md#gap-analysis) and the [commercial use cases](capability-matrix.md#commercial-use-cases-backlog), a backlog not added to M3 |
| [Architecture](architecture.md) | Layers, versioned contracts, [decision records](architecture.md#architecture-decisions) ADR-01 to ADR-17 and the [dependency assessment](architecture.md#dependency-assessment), including [SciPy for distributions](architecture.md#scipy-for-distributions) |
| [Method registry](method-registry.md) | Each released, implemented and planned method with its source, or "none found" |
| [Data quality report](data-quality-report.md) | How to run `profile` on CSV files and workbooks, the user's decisions, every finding and rejection, limits and privacy |
| [Security verification](security-verification.md) | Each threat that the product owner named, with its controls, the tests that show them, and what is not verified |
| [Performance](performance.md) | Time and memory by file size and kind, behaviour when resources run out, limits, hosting, and proposed acceptance criteria |
| [Check in claude.ai](claude-ai-check.md) | Decision E: what was checked here, and a 10-minute manual check for the product owner |
| [XML and JSON assessment](xml-json-ingestion-assessment.md) | Feasibility, dependencies, security risks, effort and priority; approved as planned extensions (D-92), no code |
| [Verification strategy](verification-strategy.md) | Software, method and interpretation quality kept apart; the [AI evaluation strategy](verification-strategy.md#ai-interpretation-quality) |
| [Risk register](risk-register.md) | Risks K-19 to K-51, in addition to the unchanged v0.2.0 register |
| [Backlog and traceability](backlog.md) | The [ordered backlog](backlog.md#prioritized-backlog) and the [path](backlog.md#traceability) from each requirement to code and tests |
| [Decision log](../decision-log.md) | Decisions D-43 to D-131 of v0.3.0, after the unchanged D-01 to D-42 |
| [M2 closure report](m2-closure-report.md) | CI run 27, the proposed M2 baseline, mutation results, K-40, performance criteria, ADR-17, the claude.ai test, remaining risks and effort, and the decisions at the M2 gate; and the [closure verification](m2-closure-report.md#15-closure-verification): CI run 28, the baseline and later commits, a sharded mutation design held as a proposal, the gate, the answers to the other points of the closure verification, CI run 29, the adoption of the sharded design, and CI run 30 with the ten acceptance conditions |
| [M3 scope proposal](m3-scope-proposal.md) | Essential and stretch scope of M3, with references, dependencies, verification, effort and risks; the essential scope E1 to E11 was approved on 2026-12-16, the stretch items S1 to S7 were not |
| [M3 completion report](m3-completion-report.md) | What M3 built, its numerical verification, security, privacy, performance, traceability, CI status, residual risks and the decisions at the M3 gate |
| [M3 inference validation](../validation/m3-inference-validation.md) | How the inference methods were checked against exact and independent references, the first run's two failures and their cause, and what the checks do not cover |
| [Score test: actual significance level](../validation/m3-score-test-size.md) | Investigation of the score test's Type I error over every count, its cause, and the safeguards (D-129) |
| [Resource controls for hosted execution](hosted-resource-controls.md) | Design for a host: time, memory, size, concurrency, cancellation, isolation of uploads and errors; not built (D-130) |
| [M3X proposal: JSON and JSON Lines](m3x-json-ingestion-proposal.md) | Implementation proposal and the path to XML; not approved, no code (D-130) |
| [Mutation records](../validation/mutation-records.md) | The six kinds of mutation result kept apart, the disposition of each unexplained survivor, and the independent review requirement |
| [Independent review package](../validation/independent-review-package.md) | What the independent reviews of D-94 and D-105 cover, where the evidence is, and how to record a review; no review made yet |
| [OpenStax inquiry](../openstax-permission-inquiry.md) | A draft request for permission, not sent (D-109) |

Customer evidence: none. Personas, jobs and commercial relevance are hypotheses; no interviews, adoption, market or willingness-to-pay data exist.

## M1 results

### End of M1

What is implemented: `profile` reads CSV and other delimited files and one worksheet of an `.xlsx` workbook, under the controls of decision A, and reports their data quality without changing them. The user can declare column roles. Every report has a versioned JSON Schema, keeps successful processing apart from its findings, and lists what it does not establish. Other programs can call the engine through an application interface that needs no AI provider. `SKILL.md` in the repository tells Claude to profile a file first. `audit` and `ab` are unchanged. The [completion report](m1-completion-report.md) answers the product owner's 19 questions.

Measured on 2026-12-15 on the development machine (Windows 11, Python 3.14.11 unless stated), on commit `9da0883`, the last commit that changes the engine, its tests or its checks; later commits change only Markdown documents:

| Check | Result |
|---|---|
| Tests | 557 pass: the 251 tests of v0.2.0, whose 18 files are unchanged, and 306 new tests. On Python 3.14.11 and 3.12.10 without the workbook packages, 49 workbook tests are skipped; on Python 3.14.11 with openpyxl 3.1.5 and defusedxml 0.7.1, none is skipped |
| Each commit | `03961ca`, `a9fa927`, `a473875` and `9da0883` each pass all tests on their own, checked in a clean worktree |
| Output of v0.2.0 | `audit` and `ab` give output identical to `main` in 7 runs, including errors and `--version`; `audit` of the example file is identical to `examples/campaign_report.json` |
| Cross-checks of v0.2.0 methods | All pass against SciPy 1.17.0 and statsmodels 0.14.6; largest difference 3.3e-15, as at the baseline |
| Branch coverage | 99%, with the workbook packages: 1,626 statements, 2 missed; 488 branches, 2 partial. The gaps are the call of `main()` when the script runs, a write mode the reader never uses, and a line of the check for document type declarations that no part can reach |
| Hand-picked faults | 120 of 120 noticed: the 73 of v0.2.0, 29 from the first part of M1 and 18 new; three of the earlier ones were updated because the code they change was rewritten |
| Mutation score | Complete run on `9da0883`: 3,894 mutants, 3,786 killed, 108 survived, all documented as equivalent with a reason; raw score 97.23%, 100% without the documented equivalents, which is only as sound as their reasons. The first complete run, on `a9fa927`, scored 95.25% raw and 96.78% adjusted and failed on a stale explanation; see the [completion report](m1-completion-report.md#7-mutation-analysis) |
| Packages | Both packages build from the commit, pass their checks and contain the schemas and the new modules. They are not published |
| Documents | 71 documents agree (links, anchors, product description), checked on the commit that adds this table |
| CI | [Run #25](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49556884975) on the draft pull request, commit `9da0883`: all 19 jobs passed, including the unit tests on Python 3.10 to 3.14 on Linux and Windows without and with the workbook packages, coverage, cross-checks and hand-picked faults on Linux and Windows, documents, packages and the complete mutation run, which gave the same figures as the local run |

Time and memory: see [performance](performance.md). Security: see [security verification](security-verification.md).

### First part of M1

Recorded before decisions A to F and kept as it was. Some of it no longer describes the branch: workbooks are now read (decision A), and the time and memory were reduced (see [performance](performance.md#csv-files-before-and-after-m1)).

What is implemented: the command `profile`, which reads a CSV or other delimited file and reports its data quality without changing it. It checks the file's size and format, never guesses the encoding or delimiter, reports value kinds, missing values, possible missing-value codes, ambiguous numbers and dates, repeated records and keys, formula-like cells, hidden characters and possible personal data, and asks the user for each decision. Excel workbooks are inspected without being opened and are refused with advice ([decision A](#decisions-of-the-product-owner)). `audit` and `ab` are unchanged.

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
| CI | Not run: CI runs for pull requests and `main` ([decision D](#decisions-of-the-product-owner)). Python 3.10 and 3.11 and Linux are therefore not yet tested. It ran later, at the [end of M1](#end-of-m1) |

Time and memory at the limits, measured with another job running (so the times are upper estimates for this machine, and the sandbox in claude.ai may differ):

| File | Size | Records × columns | Time | Peak memory |
|---|---|---|---|---|
| Numbers | 15.5 MiB | 499,999 × 4 | 10.8 s | 444 MiB |
| Distinct text | 22.0 MiB | 290,000 × 4 | 7.9 s | 304 MiB |
| Many columns | 5.5 MiB | 1,999 × 1,000 | 8.4 s | 162 MiB |
| Mixed kinds | 10.1 MiB | 249,999 × 8 | 8.5 s | 277 MiB |

What M1 still needs: Excel reading per decision A, column roles declared by the user (SE-17b), a JSON Schema for the report, the skill text that tells Claude to profile first, and CI. See the [backlog](backlog.md#prioritized-backlog).

## Decisions of the product owner

Engineering asked for these six decisions after the first part of M1. The options and recommendations stay as they were proposed; the product owner's decision of 2026-12-15 follows each one, and the decision log records them as D-54 to D-65.

**A. Reading Excel worksheets** (C-02, SE-35b). Today `.xlsx` files are inspected and refused.

| Option | For | Against |
|---|---|---|
| 1. openpyxl with defusedxml, as an optional package | Mature; about 1 to 2 days of work | Two packages to install, lock and follow; may be missing in the claude.ai sandbox; openpyxl needs defusedxml to resist XML attacks; no openpyxl release since 2024-06-28 |
| 2. **Recommended:** a reader of our own with the standard library | Nothing to install; the same rules as for CSV: cell types read as stored, formulas never evaluated, the user chooses the worksheet; XML declarations that expand entities refused, after the archive checks | 2 to 4 days; the protection against XML attacks is ours to verify. openpyxl would be the independent reference in CI, which is a new development tool and needs this approval |
| 3. Keep refusing until v0.4.0 | No work, no risk | Users must save a CSV copy first |

**Decided: option 1, with modifications.** openpyxl with defusedxml as optional packages, with read-only processing, checks of the archive before parsing, size and element limits, explicit worksheet selection, formulas reported and never run, external links refused, values kept as stored, CSV as the fallback, and no `.xls`, macro-enabled or encrypted workbooks. A reader of our own only if an assessment shows that the packages cannot meet the requirements. See [ADR-11](architecture.md#adr-11-read-xlsx-worksheets-with-openpyxl-as-an-optional-package).

**B. Packages at run time for statistical methods** ([ADR-09](architecture.md#adr-09-runtime-dependencies-for-statistical-methods)).

| Option | For | Against |
|---|---|---|
| 1. **Recommended:** standard library only; SciPy and statsmodels as independent references in CI, as in v0.2.0 (D-06) | Nothing to install; references stay independent | More own numerical code to verify; slower on large data |
| 2. SciPy and statsmodels at run time | Mature numerics, less own code | the newest NumPy and SciPy need Python 3.12 or later, so 3.10 and 3.11 would be dropped or older releases pinned; packages in the claude.ai sandbox unknown (trial E); validation then needs another independent reference |
| 3. Standard library for v0.3.0 methods, packages later for methods that need them (such as regression with several predictors) | Defers the cost to when it pays | The decision returns in v0.4.0 |

**Decided: modular dependencies, with modifications.** The standard-library core must work without optional packages. openpyxl and defusedxml, NumPy and SciPy, statsmodels, matplotlib (later) and pandas (for controlled data handling, never automatic interpretation) are approved for evaluation, each after a ten-point assessment and its own decision record. Verified v0.2.0 calculations are not replaced without need. M1 uses only the workbook packages. See [ADR-09](architecture.md#adr-09-runtime-dependencies-for-statistical-methods).

**C. Where the engine lives** ([ADR-08](architecture.md#adr-08-keep-the-engine-inside-the-skill-folder-for-v030)). **Recommended:** keep it in the skill folder for v0.3.0. Alternative: a top-level package copied into the skill at build time, better for an API, but it changes packaging, CI and the release checks.

**Decided: approved on conditions:** versioned contracts, modules that import on their own, explicit dependency boundaries, an interface that needs no AI provider, no Claude dependency for calculations, computation apart from interpretation and presentation, structured errors, and extension points for a website and an API, which are not built in M1. See [ADR-15](architecture.md#adr-15-a-provider-independent-application-interface) and [ADR-16](architecture.md#adr-16-a-path-to-extract-the-engine-into-a-package).

**D. Run CI on the branch.** CI runs only for pull requests and `main`. **Recommended:** push the branch and open a draft pull request that is not merged, so that CI runs on Python 3.10 to 3.14 on Linux and Windows. This publishes the unreleased code in the public repository. Alternative: keep it local until M1 is finished.

**Decided: approved.** Push the branch and open a draft pull request after checking that it holds no credentials, personal information, private data or textbook content, that every file suits the MIT-licensed Community project, and that the v0.2.0 release and tag are unchanged. Run the full CI matrix. Do not merge. No proprietary commercial functionality on this public branch without approval.

**E. Trial of packages in claude.ai** (SE-34). Needed only if B is option 2 or 3: a short session in which the product owner checks which packages the skill's sandbox has. No paid evaluation.

**Decided: a limited assessment with existing resources.** Check that the optional packages are available and supported, that the skill works without them, that its errors are clear and that it stays portable; give exact instructions where the product owner must take part. No paid API calls, evaluations or subscriptions. See the [check in claude.ai](claude-ai-check.md).

**F. Scope and next milestone.** Approve or change the [recommended scope](capability-matrix.md#summary-and-recommended-scope): 21 capabilities in v0.3.0; chi-square tests, correlation and simple linear regression (C-16, C-19, C-20) only if time allows; C-17, C-18, C-21 and C-24 deferred to v0.4.0 or later. Then approve finishing M1 and starting M2 (descriptive statistics, exploration and distributions). M2 is not started.

**Decided:** the 21 capabilities are a maximum. Priority: CSV and Excel ingestion, data quality, exploratory analysis, descriptive statistics, confidence intervals, hypothesis testing, method selection, assumption assessment, structured evidence and reporting, academic reference traceability. The minimum viable scope is documented apart from the stretch capabilities ([capability matrix](capability-matrix.md#minimum-viable-scope)). XML and JSON reading are to be assessed as optional M1 extensions, not built until approved. M2 needs the product owner's approval.

## Decisions after M1

These were the decisions open at the end of M1; the product owner decided them on 2026-12-15 in the M2 approval, except those still listed as [open decisions](../decision-log.md#open-decisions). The decisions open at the M2 gate are in the [M2 completion report](m2-completion-report.md#22-decisions-requiring-approval).

Each recommendation is engineering's; the decision is the product owner's.

1. **Start M2.** Descriptive statistics, exploratory analysis and the missing-value codes of an analysis (SE-19, SE-36, SE-43), then probability distributions (SE-18) if they stay in scope. **Recommended:** approve, after reviewing the draft pull request.
2. **XML and JSON reading.** Approve, change or reject the [assessment](xml-json-ingestion-assessment.md). **Recommended:** neither in v0.3.0; JSON first when a user needs it.
3. **Acceptance criteria for performance.** Adopt, change or reject the [four proposals](performance.md#recommended-acceptance-criteria); none is in force.
4. **Check in claude.ai.** Run the [10-minute check](claude-ai-check.md) when convenient. Nothing waits on it before M6.
5. **Probability distributions in v0.3.0.** Decision F's priorities do not name them, so the capability matrix lists C-08 as stretch. **Recommended:** keep them as stretch, since confidence intervals and tests need only the distributions that the engine computes internally.
