# Release criteria: v0.2.0

Measured on 2026-12-14 on a Windows 11 computer and in GitHub Actions. **Verdict: not ready to release.** Ten of eleven gates pass. Gate 8 fails because of two findings that give a wrong number without a warning.

## Gates

| # | Gate | Result | Status |
|---|---|---|---|
| 1 | All six P0 findings are verified | Each one reproduced in v0.1.0 and checked in v0.2.0-rc.1. See the [traceability matrix](traceability-matrix.md). The GitHub description, the last part of F-07, was corrected on 2026-12-14 | Pass |
| 2 | The original 32 tests pass | 32 of 32, file unchanged | Pass |
| 3 | All new regression tests pass | 124 of 124 (156 in total) on Python 3.10 to 3.14, on Linux and Windows | Pass |
| 4 | Branch coverage of the engine is at least 95% | 99% (266 statements, 60 branches) | Pass |
| 5 | Mutation score of non-equivalent mutants is at least 85% | 99.71%; raw 98.99% | Pass |
| 6 | All critical statistical faults are detected | 52 of 52 hand-picked faults | Pass |
| 7 | Cross-checks against independent libraries pass | Largest difference 3.3e-15; limit 1e-12 | Pass |
| 8 | No silent incorrect calculation on supported inputs | Two found. IDs that differ only in letter case count as different customers (F-13), and `1.234` meant as 1,234 is misread (F-19). An earlier version of this table rated the gate as passed, which was too generous | **Not passed.** See the [risk assessment](release-risk-assessment.md) |
| 9 | No unauthorised use of academic content | No textbook text is stored. The skill forbids opening OpenStax books. 0 of 20 pilot runs with v0.2.0 requested one | Pass |
| 10 | CI is green on GitHub | [First run](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49383520379), commit `c8bfd0d`: 19 of 19 jobs pass. The newest commit of a pull request must pass too before it is merged | Pass |
| 11 | Installation and execution are reproducible | Builds of one commit on Linux and Windows are identical. The skill folder works outside the repository. Upload through claude.ai is not tested | Pass, with a documented limit |

## Three different measures of test quality

They answer different questions and must not be quoted as one number.

| Measure | Result | What it means |
|---|---|---|
| Branch coverage | 99% | Nearly every path in the engine is executed by a test. It does not show that a wrong result would be noticed |
| Mutation score | 1,371 of 1,385 generated changes noticed (98.99%). 10 of the other 14 cannot change any result and are [explained one by one](validation/equivalent_mutants.json), which gives 99.71% | Cosmic Ray changes every operator and number it can. This is the broad measure |
| Hand-picked faults | 52 of 52 | Plausible mistakes chosen by a person: 27 from the v0.1.0 validation, 17 more at the end of P0 (44) and 8 more during P1. The list shows that known risks are covered. It is not a score |

The four unexplained survivors are all in the command line wrapper `analyze.py`, in start-up code and in the setting that rejects invalid JSON numbers. None is in a formula.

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

For rare events in large samples SciPy itself is off by up to 7.5e-9, so exact fractions are the reference there.

## Sample sizes and run times

A/B comparisons are tested up to 100,000,000 units in total. Larger totals are refused. This is a limit of what was checked, not a claim about unlimited scale.

| Comparison | Time |
|---|---:|
| Exact test, 10,000 units, equal arms | 0.01 s |
| Exact test, 1,000,000 units, slowest shape found | 0.02 s |
| Exact test, 10,000,000 units, slowest shape found | 0.3 s |
| Exact test, 100,000,000 units, slowest shape found | 3.4 s |
| z-test, 100,000,000 units, equal arms | Under 0.001 s |

"Slowest shape" is a small arm with a similar number of successes overall. It was found by search, so a slower one could exist. Times depend on the computer. Campaign files are read into memory completely; large files were not tested.

## What is not covered

- **macOS.** It was not tested. The cross-checks with SciPy and Statsmodels run on Python 3.12 and 3.14 only, because the locked versions need at least 3.12.
- **Number formats (F-19).** An amount such as `1.234` is read as 1.234 without a warning, even if the file means 1,234. The method notes define the supported format and tell Claude to ask.
- **IDs that differ only in letter case (F-13)** count as different customers without a warning.
- **How accurate Claude is with the skill.** The [pilot](../evaluation/pilot/results.md) is too small and too easy to say, and does not establish a gain over Claude without the skill.
- **Whether the new version of the skill starts by itself.** Arms B and C of the pilot were told to use it.

## How to repeat the measurements

See the [development guide](development.md). The mutation run took about 90 seconds with 14 parallel workers.

## To release

1. Product owner decides on the findings in the [release risk assessment](release-risk-assessment.md).
2. CI passes on the newest commit.
3. Product owner reviews and merges the pull requests and tests the package in claude.ai.
4. Version changes from `0.2.0-rc.1` to `0.2.0`, and the packages are rebuilt.
5. Product owner approves the tag and the GitHub release.

GitHub description, approved by the product owner and in use since 2026-12-14: "A textbook-referenced statistical analysis skill with a tested Python calculation engine, reproducible evaluations, and evidence-based business analytics."
