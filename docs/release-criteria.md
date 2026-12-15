# Release criteria: v0.2.0

Measured on 2026-12-14 on a Windows 11 computer and in GitHub Actions. The calculator of v0.2.0 is the one measured as v0.2.0-rc.2; only its version number has changed. **Verdict: released. All 12 gates passed, with the limits listed below.** Gate 12 did not pass in the first run and passed after a correction and a [retest](../evaluation/acceptance-v0.2.0/retest.md#record). CI passed on `main`, the packages built there contain the tested skill files, and the product owner approved the release. [v0.2.0 was published](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0) on 2026-12-14 (D-41 in the [decision log](decision-log.md#publication-of-v020)).

## Gates

| # | Gate | Result | Status |
|---|---|---|---|
| 1 | All six P0 findings and the four mandatory corrections are verified | P0: reproduced in v0.1.0, checked again in rc.2. F-19, K-12, F-13 and F-20: reproduced in rc.1, corrected in rc.2. See the [traceability matrix](traceability-matrix.md) and the [before-and-after report](validation/v0.2.0-rc.2-corrections.md) | Pass |
| 2 | The original 32 tests pass | 32 of 32, file unchanged | Pass |
| 3 | All new regression tests pass | 219 of 219 (251 in total) on Python 3.12 and 3.14. CI repeats them on Python 3.10 to 3.14, on Linux and Windows | Pass |
| 4 | Branch coverage of the engine is at least 95% | 99% (430 statements, 100 branches) | Pass |
| 5 | Mutation score of non-equivalent mutants is at least 85% | 99.83%; raw 98.87% | Pass |
| 6 | All critical statistical faults are detected | 73 of 73 hand-picked faults | Pass |
| 7 | Cross-checks against independent references pass | Largest difference 3.3e-15; limit 1e-12. No mismatch in the checks of numbers, IDs and relative effect | Pass |
| 8 | No known silent incorrect calculation on supported inputs | The two found in rc.1 (F-19, F-13) are corrected. The supported input is defined [below](#supported-input) | Pass |
| 9 | No unauthorised use of academic content | No textbook text is stored. The skill forbids opening OpenStax books. None of the 10 runs of the targeted evaluation requested a web page | Pass |
| 10 | CI is green on GitHub | [Run for commit `d72a3b3`](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49394292530), which contains all changes of rc.2: 19 of 19 jobs pass. `Release Quality Gate` passed on the newest commit of pull request 2, `0186c9d`, before the merge, and again on the release commit `a66fd90` on `main`: [20 of 20 checks](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49438287956) | Pass |
| 11 | Installation and execution are reproducible | Builds of one commit on Linux and Windows are identical. The skill folder works outside the repository. claude.ai accepted the package on 2026-12-14 | Pass |
| 12 | The installation test in claude.ai passes | First run: [18 of 19 criteria](../evaluation/acceptance-v0.2.0/results.md), one of five tests failed. All final figures were right. Two findings, UAT-01 and UAT-02, were in the text Claude writes, not in the calculator. After a correction of the skill text, the corrected package passed the [retest](../evaluation/acceptance-v0.2.0/retest.md#record) of tests 2 and 3. The product owner closed both findings | Pass |

The result for rc.1 was "not ready": gate 8 failed. The reasons are kept in the [risk assessment](release-risk-assessment.md#assessment-of-v020-rc1).

## Supported input

Gate 8 makes a statement about these inputs only:

- A comma-separated UTF-8 file with the documented columns and one row per customer.
- Amounts in one currency, in the formats of the [method notes](../.claude/skills/statistical-evidence/references/methods.md#amounts).
- The same customer always has the same ID, apart from letter case, leading zeros, a trailing `.0`, look-alike characters and surrounding spaces. The engine finds these differences and asks.
- A/B tests with a yes/no outcome, independent units and at most 100,000,000 units.

Input outside this list is refused or withheld where the engine can recognise it. Two cases cannot be recognised and would give a wrong number without a warning: one customer under IDs that differ in another way, such as `A-1` and `A1`, and two currencies that share the symbol `$`.

## Three different measures of test quality

They answer different questions and must not be quoted as one number.

| Measure | Result | What it means |
|---|---|---|
| Branch coverage | 99% | Nearly every path in the engine is executed by a test. It does not show that a wrong result would be noticed |
| Mutation score | 1,751 of 1,771 generated changes noticed (98.87%). 17 of the other 20 cannot change any result and are [explained one by one](validation/equivalent_mutants.json), which gives 99.83% | Cosmic Ray changes every operator and number it can. This is the broad measure |
| Hand-picked faults | 73 of 73 | Plausible mistakes chosen by a person: 52 from rc.1 and 21 for the new behaviour. The list shows that known risks are covered. It is not a score |

The three unexplained survivors are in the start-up code of the command line wrapper `analyze.py`. None is in a formula, the number reader or the ID check.

## Cross-checks

| Check | Cases | Reference | Largest difference |
|---|---:|---|---:|
| Fisher, all tables with arms up to 12 | 8,100 | Exact fractions | 0 |
| Fisher, the same tables | 8,100 | SciPy 1.17.0 | 2.2e-16 |
| Fisher, random tables up to 10,000 units | 300 | SciPy | 3.3e-15 |
| Fisher, rare events in large samples | 300 | Exact fractions | 0 |
| Fisher, lopsided samples | 300 | Exact fractions | 0 |
| Wilson interval, every count for n up to 200 | 20,300 | Statsmodels 0.14.6 | 3.3e-16 |
| Newcombe interval | 5,000 | Statsmodels | 7.3e-17 |
| Pooled z-test p-value | 5,000 | Statsmodels | 2.8e-16 |
| Percent change and ratio | 5,000 | Exact fractions | 0 mismatches |
| Percent change and ratio | 5,000 | SciPy | 2.8e-16 (relative) |
| Amounts, every text of up to 9 characters from a 4-character alphabet | 349,524 | Second reader, written separately | 0 mismatches |
| Amounts written from known numbers in different formats | 20,000 | The original numbers | 0 mismatches |
| Mean and median of whole files | 200 | Exact fractions | 0 |
| Similar IDs, every pair | 340 IDs | Second rule, written separately | 0 mismatches |

For rare events in large samples SciPy itself is off by up to 7.5e-9, so exact fractions are the reference there. The second reader and the second ID rule were written by the same developer. They can catch a slip in the code, but not a rule that was wrong from the start.

## Sample sizes and run times

A/B comparisons are tested up to 100,000,000 units in total. Larger totals are refused. This is a limit of what was checked, not a claim about unlimited scale.

| Comparison | Time |
|---|---:|
| Exact test, 10,000 units, equal arms | 0.01 s |
| Exact test, 1,000,000 units, slowest shape found | 0.02 s |
| Exact test, 10,000,000 units, slowest shape found | 0.3 s |
| Exact test, 100,000,000 units, slowest shape found | 3.0 s |
| z-test, 100,000,000 units, equal arms | Under 0.001 s |

"Slowest shape" is a small arm with a similar number of successes overall. It was found by search, so a slower one could exist. Times depend on the computer. Campaign files are read into memory completely; large files were not tested.

## What is not covered

- **macOS.** It was not tested.
- **Python 3.10, 3.11 and 3.13 for the cross-checks with SciPy and Statsmodels.** They run on 3.12 and 3.14. An earlier version of this document said the same about rc.1, but the jobs named "3.12" had installed 3.14 (F-21). Since rc.2 the log of the job shows Python 3.12.
- **Wrong confirmations.** If the user names the wrong number format or calls duplicate customers different, the engine follows and records it.
- **The interval for the percent change and the ratio (SE-16).** Accepted by the product owner as a limitation of v0.2.0.
- **How accurate Claude is with the skill.** The [pilot](../evaluation/pilot/results.md) is too small and too easy to say, and does not establish a gain over Claude without the skill. The [targeted evaluation](../evaluation/targeted-rc2/results.md) shows that Claude followed the new instructions in 10 development cases. Three of the 10 replies also contain wrong or misleading statements.
- **Whether the skill starts by itself.** Every evaluated run that had the skill was told to use it.

## How to repeat the measurements

See the [development guide](development.md). The mutation run takes a few minutes, depending on the number of parallel workers.

## To release

1. The product owner accepts the [remaining risks](release-risk-assessment.md). *Done on 2026-12-14.*
2. The product owner runs the [installation test](../evaluation/acceptance-v0.2.0/README.md) in claude.ai. *Done on 2026-12-14: [not passed](../evaluation/acceptance-v0.2.0/results.md). The corrected package passed the [retest](../evaluation/acceptance-v0.2.0/retest.md#record), and the product owner approved the result.*
3. `Release Quality Gate` passes on the newest commit of pull request 2. It is merged into `main` with a merge commit, and CI passes on `main`. *Done on 2026-12-14: merge commit `a66fd90`, [20 of 20 checks](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49438287956).*
4. The packages are built from that commit of `main` and verified. Their skill files must be the ones that were tested in claude.ai. *Done on 2026-12-14: three identical builds, and the skill files are the tested ones.*
5. The product owner approves the tag `v0.2.0` and the GitHub release with the [release notes](releases/v0.2.0.md). *Done on 2026-12-14: [released](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0). The [publication record](decision-log.md#publication-of-v020) gives the checksums and the checks after publication.*

GitHub description, approved by the product owner and in use since 2026-12-14: "A textbook-referenced statistical analysis skill with a tested Python calculation engine, reproducible evaluations, and evidence-based business analytics."
