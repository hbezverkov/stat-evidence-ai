# Engineering backlog: v0.2.0

Prepared 2026-12-14 from the [v0.1.0 validation report](validation/v0.1.0-validation.md). Everything here is **planned**; nothing has been implemented. F-numbers refer to findings in that report.

## Release goal

**The engine, not the model, produces every number in a campaign audit or an A/B result.**

In both v0.1.0 smoke tests Claude reached the right answer only by writing its own code. Adding regression or Bayesian methods now would widen that gap, so v0.2.0 fixes the two existing analyses, adds sourced references for them, and prepares the structure for more methods.

This narrows the README roadmap, which lists textbook retrieval and tutoring for v0.2. Retrieval starts here with the implemented methods. Tutoring moves to a later release.

## Priorities

P0 blocks the release. P1 belongs in the release. P2 is included if time allows. Size: S is under half a day, M is about a day, L is several days.

| Order | ID | Item | Priority | Size | Findings |
|---|---|---|---|---|---|
| 1 | SE-04 | Follow OpenStax's AI-use terms | P0 | S | F-04 |
| 2 | SE-06 | Correct contradictory documents | P0 | S | F-07 |
| 3 | SE-05 | Close the test gaps | P0 | M | F-05 |
| 4 | SE-01 | Stop wrong rates from unrecognised outcome codes | P0 | M | F-01, F-12 |
| 5 | SE-02 | Add a confidence interval for the difference | P0 | S | F-03 |
| 6 | SE-03 | Support large A/B tests and explain test choice | P0 | M | F-02, F-08 |
| 7 | SE-07 | Run cross-checks and more Python versions in CI | P1 | M | F-06, F-15 |
| 8 | SE-11 | Restructure the engine | P1 | M | Code quality |
| 9 | SE-08 | Show uncertainty for group rates | P1 | S | F-09 |
| 10 | SE-09 | Flag instruction-like text in data | P1 | M | F-10 |
| 11 | SE-10 | Build the reference index for implemented methods | P1 | M | F-11 |
| 12 | SE-13 | Create a repeatable release | P1 | S | F-07 |
| 13 | SE-12 | Pilot the benchmark harness | P1 | L | – |
| 14 | SE-14 | Improve input handling and number formatting | P2 | M | F-13, F-14, F-16 |
| 15 | SE-15 | Write the remaining product documents | P2 | L | – |

The order puts public errors first because they are live now, then tests before any engine change, then correctness before restructuring.

## Acceptance criteria

### SE-04 Follow OpenStax's AI-use terms
- `SKILL.md` no longer tells Claude to open OpenStax pages. It gives the user the link instead.
- `sources.md` records, for each source, the licence, any AI-use restriction and the date checked.
- Retrieval content comes only from sources whose terms allow it. *OpenIntro Statistics* and *Introduction to Modern Statistics* are CC BY-SA 3.0, so adapted text must keep that licence and stay separate from the MIT-licensed code. NIST staff work is generally free of US copyright.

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
- It covers Wilson, Fisher, the two-proportion z-test and Newcombe. Confirmed starting points are NIST 7.2.4.1 and 7.3.3, and *Introduction to Modern Statistics* 17.3. A source for Newcombe still has to be found.
- An automated check confirms that each link works and its page contains the expected section title.
- Each method has an original worked example whose numbers are tested against the engine.

### SE-13 Create a repeatable release
- A script builds the skill ZIP from the repository and prints its checksum.
- A changelog covers v0.1.0 and v0.2.0.
- The tag and GitHub release are published only with the product owner's approval.

### SE-12 Pilot the benchmark harness
- About 20 original problems with independently checked answers, including missing data, invalid designs, planted instructions and questions that should be declined.
- The three arms differ by one thing each: Claude alone; with the skill and calculator; with the skill, calculator and reference index.
- Every run records the model version, date, answer, tool calls, tokens, time, and whether each number came from the engine or from code the model wrote.
- Results are published as a pilot, with no accuracy claim.

### SE-14 Improve input handling and number formatting
- Data with one row per customer per month can be audited by choosing that unit explicitly.
- IDs that differ only in letter case are flagged.
- Currency symbols and thousands separators are either handled by a documented rule or named in the error. An unsupported file encoding gives a clear message.
- Displayed values have no rounding noise.

### SE-15 Write the remaining product documents
- Requirements, strategy, personas, jobs to be done, competitive analysis, risk register and decision log exist. Personas are labelled as assumptions until users have been interviewed.

## Not in v0.2.0

| Work | Planned for | Reason |
|---|---|---|
| Means, paired tests, regression, ANOVA, chi-square, power | v0.3 | Needs the structure from SE-11 and a decision on dependencies: t, F and chi-square distributions are not in Python's standard library |
| Bayesian, causal inference, machine learning evaluation | After v0.3 | Each needs its own validation references |
| Full benchmark of 100 or more problems | v0.4 | Needs the pilot's cost figures. Even 95 correct out of 100 gives a 95% interval of 88.8% to 97.8%, so small differences between arms will not be detectable |
| Standalone web application | After v0.4 | Needs a stable engine interface; design can start once SE-11 is done |

## Decisions for the product owner

1. **OpenStax.** Recommended: link to the books for human readers only, and build retrieval on NIST and OpenIntro sources. Alternative: ask OpenStax for written permission.
2. **Release scope.** Recommended: the narrower scope above, instead of adding new statistical methods in v0.2.0.
3. **Benchmark budget.** The pilot and the full benchmark use paid model calls. 100 problems, three arms and three repeats make 900 runs. The pilot will measure the cost per run before the full benchmark is approved.
