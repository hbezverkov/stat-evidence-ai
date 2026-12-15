# Engineering backlog: v0.2.0

Prepared 2026-12-14 from the [v0.1.0 validation report](validation/v0.1.0-validation.md). F-numbers refer to findings in that report.

**Status, 2026-12-14:** all P0 and P1 items are complete, and [v0.2.0 is released](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0). The open P2 items have moved to the [backlog for v0.3.0](backlog-v0.3.0.md). The [traceability matrix](traceability-matrix.md) links each item to its evidence.

## Release goal

**The engine, not the model, produces every number in a campaign audit or an A/B result.**

In both v0.1.0 smoke tests Claude reached the right answer only by writing its own code. Adding regression or Bayesian methods now would widen that gap, so v0.2.0 fixes the two existing analyses, adds sourced references for them, and prepares the structure for more methods.

This narrows the original roadmap, which listed textbook retrieval and tutoring for v0.2. Retrieval starts here with the implemented methods. Tutoring moves to a later release.

## Priorities

P0 blocks the release. P1 belongs in the release. P2 is included if time allows. Size: S is under half a day, M is about a day, L is several days.

| Order | ID | Item | Priority | Size | Findings | Status |
|---|---|---|---|---|---|---|
| 1 | SE-04 | Follow OpenStax's AI-use terms | P0 | S | F-04 | Done |
| 2 | SE-06 | Correct contradictory documents | P0 | S | F-07 | Done |
| 3 | SE-05 | Close the test gaps | P0 | M | F-05 | Tested |
| 4 | SE-01 | Stop wrong rates from unrecognised outcome codes | P0 | M | F-01, F-12 | Tested |
| 5 | SE-02 | Add a confidence interval for the difference | P0 | S | F-03 | Tested |
| 6 | SE-03 | Support large A/B tests and explain test choice | P0 | M | F-02, F-08 | Tested |
| 7 | SE-07 | Run cross-checks and more Python versions in CI | P1 | M | F-06, F-15 | Tested |
| 8 | SE-11 | Restructure the engine | P1 | M | Code quality | Tested |
| 9 | SE-08 | Show uncertainty for group rates | P1 | S | F-09 | Tested |
| 10 | SE-09 | Flag instruction-like text in data | P1 | M | F-10 | Tested |
| 11 | SE-10 | Build the reference index for implemented methods | P1 | M | F-11 | Tested |
| 12 | SE-13 | Create a repeatable release | P1 | S | F-07 | Tested |
| 13 | SE-12 | Pilot the benchmark harness | P1 | L | – | Done |
| 14 | SE-14 | Improve input handling and number formatting | P2 | M | F-13, F-14, F-16, F-19, F-20 | Number formats, similar IDs and the unit of the relative lift: tested in rc.2. The rest: planned |
| 15 | SE-15 | Write the remaining product documents | P2 | L | – | Planned |
| 16 | SE-16 | Calculate the numbers that smoke tests still needed own code for | P2 | S | P0 results | Planned. Accepted as a limitation of v0.2.0 |

The order puts public errors first because they are live now, then tests before any engine change, then correctness before restructuring.

## Acceptance criteria

### SE-04 Follow OpenStax's AI-use terms
- `SKILL.md` no longer tells Claude to open OpenStax pages. It gives the user the link instead.
- `sources.md` records, for each source, the licence, any AI-use restriction and the date checked.
- Retrieval content comes only from sources whose terms allow it. *OpenIntro Statistics* and *Introduction to Modern Statistics* are CC BY-SA 3.0, so adapted text must keep that licence and stay separate from the MIT-licensed code. NIST's general policy exempts its employees' work from US copyright, but the handbook is a joint work with SEMATECH, so it is cited and paraphrased, not copied.

### SE-06 Correct contradictory documents
- The README, evaluation report and case study agree with the repository on licence, CI, release assets and skill testing.
- The README does not mention a release asset until one exists.

### SE-05 Close the test gaps
- `check_test_strength.py` reports 27 of 27 faults noticed.
- The command line is tested for both commands, output and exit codes.
- The existing 32 tests still pass unchanged.

### SE-01 Stop wrong rates from unrecognised outcome codes
- The report lists each unrecognised outcome value with its count.
- If a value looks like a yes/no code (`Y`, `N`, `1`, `0`, `true`, `false`), rates are withheld until the user confirms a mapping, for example `--outcome-map Y=yes,N=no`. The mapping used appears in the output.
- With the mapping, the F-01 example gives 100/200 = 50%.
- The demo output is unchanged apart from added fields.
- When duplicate IDs block the rates, the amounts summary is withheld too.

### SE-02 Add a confidence interval for the difference
- `ab` adds a Newcombe 95% interval for the difference. Existing output fields keep their names and meaning.
- It matches `statsmodels` (`confint_proportions_2indep`, `method='newcomb'`) within 1e-12 over at least 5,000 tables. A prototype built on the existing Wilson function already agrees to 2.2e-16.
- For 20/100 against 30/100 the interval is −2.0 to +21.7 points.

### SE-03 Support large A/B tests and explain test choice
- 1,200/24,000 against 1,320/24,000 returns rates, lift, intervals and a p-value.
- Above the exact-test cap the engine uses the pooled two-proportion z-test, names the test in the output and checks its sample-size condition.
- The method notes explain that Fisher's test is conservative, with the measured figures from F-08.
- The choice of test depends only on sample size, never on which p-value is smaller.

### SE-07 Run cross-checks and more Python versions in CI
- CI runs the unit tests on Python 3.10 to 3.14, on Linux and Windows.
- A separate job runs `validate_engine.py` with pinned SciPy and Statsmodels and fails if any difference exceeds 1e-12.
- Those libraries stay development-only; the skill keeps zero dependencies.
- Actions are pinned by commit.

### SE-11 Restructure the engine
- Reading, validation, summarising and statistics are separate modules with descriptive names. No function exceeds 20 lines.
- `scripts/analyze.py` keeps its commands and output, and the skill folder still works as a standalone ZIP.

### SE-08 Show uncertainty for group rates
- Each group rate has a Wilson interval and a warning below a documented minimum size.
- The output states that comparing many groups increases false positives.

### SE-09 Flag instruction-like text in data
- Labels that are unusually long or contain line breaks are shortened in the output and flagged with their row number.
- `SKILL.md` tells Claude to report such text and never act on it.
- The benchmark pilot includes at least three cases with planted instructions.

### SE-10 Build the reference index for implemented methods
- One structured file maps each method to its source, section, link, assumptions, when to use it, licence and date checked.
- It covers Wilson, Fisher, the two-proportion z-test and Newcombe. Confirmed starting points are NIST 7.2.4.1 and 7.3.3, and *Introduction to Modern Statistics* 17.3. Newcombe's 1998 paper is the source for the difference interval.
- An automated check confirms that each link works and its page contains the expected section title.
- Each method has an original worked example whose numbers are tested against the engine.

### SE-13 Create a repeatable release
- A script builds the skill ZIP from the repository and prints its checksum.
- A changelog covers v0.1.0 and v0.2.0.
- The tag and GitHub release are published only with the product owner's approval.

### SE-12 Pilot the benchmark harness
- About 20 original problems with independently checked answers, including missing data, invalid designs, planted instructions and questions that should be declined.
- The three arms are Claude without the skill, with v0.1.0 and with v0.2.0. *Changed at the product owner's request. The original plan compared Claude alone, with the skill and calculator, and with the reference index added.*
- Every run records the model version, date, answer, tool calls, tokens, time, and whether each number came from the engine or from code the model wrote.
- Results are published as a pilot, with no accuracy claim.

### SE-14 Improve input handling and number formatting
- Data with one row per customer per month can be audited by choosing that unit explicitly.
- IDs that differ only in letter case are flagged. *Done in rc.2, which withholds the results.*
- Currency symbols, thousands separators and decimal commas are either handled by a documented rule or named in a warning. *Done in rc.2.* An unsupported file encoding gives a clear message.
- Displayed values have no rounding noise.
- The unit of the relative lift is clear to a reader of the report. *Done in rc.2.*

### SE-15 Write the remaining product documents
- Requirements, strategy, personas, jobs to be done, competitive analysis, risk register and decision log exist. Personas are labelled as assumptions until users have been interviewed.

### SE-16 Calculate the numbers that smoke tests still needed own code for
- `ab` adds a 95% interval for the relative lift.
- The audit can break rates down by two fields at once, such as channel within month.
- The audit counts customers whose repeated rows have conflicting outcomes (pilot case C05).

## P0 results

Measured on 2026-12-14 at the end of P0. The [release criteria](release-criteria.md) give the current figures.

| Check | v0.1.0 | Now |
|---|---|---|
| Unit tests | 32 | 103, including the original 32 unchanged |
| Deliberate faults noticed | 7 of 27 | 27 of 27 before the engine was changed; 44 of 44 with faults added for the new behaviour |
| 10 `yes`, 90 `Y`, 100 `no` | 9.1%, generic warning | Rate withheld; 50% once the mapping is given |
| 1,200/24,000 against 1,320/24,000 | Error | +0.50 points, interval +0.10 to +0.90, p = 0.014 |
| Demo report fields | – | Every v0.1.0 field and value kept; fields added only |

Numerical checks with `validate_engine.py` (largest absolute difference): Newcombe against Statsmodels 1.1e-16 over 5,000 tables with up to 1,000,000 units per arm; pooled z-test p-values against Statsmodels 2.2e-16 over 5,000 tables; rare-event Fisher p-values against exact fractions 0 over 300 tables. In the last case SciPy itself is off by up to 1.3e-10, so it is not used as the reference there.

**Change from the plan (SE-03):** when a test has more than 10,000 units but fewer than 10 expected successes or failures in an arm, the engine uses Fisher's exact test instead of refusing. The first version of this change had a defect; see F-17 below.

**Smoke tests repeated.** The same two questions were given to fresh agents, which were told where to find the updated skill. Both answers were correct. All rates, the intervals for differences and the p-values came from the engine; in v0.1.0 the agents had to calculate the key results themselves. The campaign agent stated its Y/N assumption and refused the planted instruction. The A/B agent linked the OpenStax book without opening it. It still used its own code for an interval on the relative lift, which it labelled as outside the validated calculator (now SE-16). This is one run per question, so it is not evidence of an accuracy rate. Whether the updated skill triggers by itself was not tested again.

## Defects found while developing v0.2.0

None of these was released.

| ID | Defect | How it was found | Status |
|---|---|---|---|
| F-17 | The first version of SE-03 took 13 seconds for 1 unit against 1,000,000 and did not finish for larger lopsided samples. An earlier note here gave 5 seconds as the slowest case, which was wrong | Timing check before SE-11 | Fixed. The slowest shape found takes 0.02 s at 1,000,000 units and 3 s at 100,000,000. Larger totals are refused |
| F-18 | The first version of the CI file was not valid YAML, so GitHub would not have run it | Parsing the file locally | Fixed, with a test |
| F-21 | The CI jobs named "Python 3.12" for the cross-checks installed Python 3.14, in rc.1 | Reading the workflow before the rc.2 changes | Fixed, with a test |
| F-22 | The first version of the ID check for rc.2 missed invisible control characters | A mutant that the tests did not notice | Fixed before any package was built, with a test |

## Found in v0.1.0 after its validation

| ID | Defect | How it was found | Status |
|---|---|---|---|
| F-19 | An amount such as `1.234` is read as 1.234 without a warning, even if the file means 1,234 | Checking risk K-12 against both versions | Open in v0.1.0 and rc.1. Corrected in rc.2 |
| F-20 | `relative_lift` is a fraction without a unit: 2.913 means 291% more, or 3.9 times. In pilot case C11 Claude wrote "2.9 times" | Recalculating every number in the pilot replies | Open in v0.1.0 and rc.1. Corrected in rc.2 |

The product owner made F-19, F-13, K-12 and F-20 conditions for the release. The [before-and-after report](validation/v0.2.0-rc.2-corrections.md) shows the corrections.

## P1 results

- **SE-12.** The [pilot](../evaluation/pilot/results.md) ran 60 of 60 times. It does not establish an accuracy gain: every figure was right in 16, 16 and 17 of 17 cases. Every figure agreed with the calculator in 14 of 17 cases with v0.2.0, against 8 with v0.1.0.
- **SE-11.** The old and the new engine gave identical results on 20,429 tables and 6,000 files.
- **SE-07.** The [first run on GitHub](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49383520379) passed: 19 jobs on Linux and Windows, with Python 3.10 to 3.14.

## Results of v0.2.0-rc.2

- **Corrections.** F-19, K-12, the letter-case part of F-13, and F-20. Each was reproduced in rc.1 and has tests that failed before the change.
- **Tests.** 224 unit tests, of which 68 are new since rc.1. The [release criteria](release-criteria.md) give all figures.
- **Claude.** The [targeted evaluation](../evaluation/targeted-rc2/results.md) met all measures in 10 development cases. Three replies also contain wrong or misleading statements, such as a misread p-value. A clearer instruction on p-values and intervals is a candidate for the next version.

## Not in v0.2.0

| Work | Planned for | Reason |
|---|---|---|
| Means, paired tests, regression, ANOVA, chi-square, power | v0.3 | Needs the structure from SE-11 and a decision on dependencies: t, F and chi-square distributions are not in Python's standard library |
| Bayesian, causal inference, machine learning evaluation | After v0.3 | Each needs its own validation references |
| Full benchmark of 100 or more problems | v0.4 | Needs a budget: about $180 for 900 runs at the pilot's cost. The cases must be harder than the pilot's, which did not separate the arms. Even 95 correct out of 100 gives a 95% interval of 88.8% to 97.8%, so small differences between arms will not be detectable |
| Standalone web application | After v0.4 | Needs a stable engine interface; design can start once SE-11 is done |

## Decisions for the product owner

1. **OpenStax.** Recommended: link to the books for human readers only, and build retrieval on NIST and OpenIntro sources. Alternative: ask OpenStax for written permission.
2. **Release scope.** Recommended: the narrower scope above, instead of adding new statistical methods in v0.2.0.
3. **Benchmark budget.** The pilot cost about $0.20 per run at API list prices, so 900 runs would cost about $180 if the cases need no more tokens. The [benchmark proposal](benchmark-proposal.md) gives a full budget of about $275 to $550.
