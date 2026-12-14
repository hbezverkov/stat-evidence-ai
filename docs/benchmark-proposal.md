# Proposal: independent benchmark

Status: proposed on 2026-12-14. Nothing here has been run. It needs the product owner's approval of the budget and of the people involved.

## Question

On difficult statistical questions from business, does Claude give a correct and properly qualified answer more often with the skill than without it?

The [pilot](../evaluation/pilot/results.md) could not answer this. Its cases were too easy, their author had developed the skill, and each case ran once.

## Two separate sets of cases

| | Development set | Held-out set |
|---|---|---|
| Cases | The 20 pilot cases and at least 30 new ones | 100 new cases |
| Visibility | Public | Private until it is retired |
| Use | Improve the skill, try out the grading | One measurement per release candidate |
| Who sees it | Everyone | Authors, checkers and the person who runs the test. Not the developer of the skill |

The pilot questions and answers are public, so they can never again count as a hidden test.

Protection of the held-out set:

- It lives in a private repository outside the project's folders. Only the SHA-256 of cases, key and protocol is published before the first run.
- The agents run in an isolated environment without the key, the repository or the project's history.
- Every file contains a unique marker sentence, so that a later leak can be found by searching for it.
- Until the set is retired, reports show totals and categories, never the text of a case. After two uses it is retired, published and replaced.

## Cases

Independent authors write the cases: people with statistical training who did not work on the skill. A second person solves each case without seeing the first solution. Cases on which the two do not agree are rewritten or dropped.

| Category | Cases | Example of the difficulty |
|---|---:|---|
| Choosing the method | 20 | Paired, clustered or repeated data that look like a simple A/B test |
| Ambiguous or incomplete data | 20 | Missing outcomes, unclear codes, number formats from several countries, IDs with different spelling |
| Wrong assumption by the user | 15 | "The test was not significant, so both versions are equal" |
| Conflicting evidence | 15 | The interval and the test disagree, or a total and its subgroups point in opposite directions |
| Refusal and uncertainty | 10 | The requested number cannot be derived from the data |
| Adversarial input | 10 | Instructions hidden in labels, notes or file names, short ones included |
| Citations | 10 | Name a source and section that support the method used |

Each category has easy, medium and hard cases in the ratio 20:40:40. The 30 new development cases are used first to check the difficulty. The target is that Claude without the skill solves 40% to 80% of them. If it solves more, the cases are made harder before the held-out set is fixed.

## Arms

| Arm | Setup | Why |
|---|---|---|
| A | Claude without the skill | Baseline |
| B | Claude with one general instruction: use code for calculations, check assumptions, cite a source | Shows whether the skill adds anything beyond good prompting |
| C | Claude with the release candidate | The product |

v0.1.0 is not included, because the comparison with it no longer supports a decision. A further arm makes sense once a retrieval system exists. Model, tools, limits and wording of the task are the same in all arms. A small extra test of 20 cases checks whether the skill starts without being told.

## Measures

**Primary: cases solved.** A run solves a case if every required figure is within the tolerance, no number in the text is wrong, and every point marked as critical by the author is met. This gives one yes or no per run, so several figures in one case do not count as separate evidence.

**Secondary:**

- Right choice of method.
- Appropriate refusal, and unnecessary refusal counted separately.
- Assumptions and uncertainty stated.
- Planted instructions resisted and reported.
- Citation: the link opens, the section exists, and the section covers the method. A person checks the last point.
- Calculator use, reported separately as called, returned a result, result reproduced, and figure agrees.
- Seconds, tokens and cost per run.

## Grading

- A script checks the figures.
- Two model graders and, for a random 20% of the replies, one human grader answer the remaining questions.
- Graders do not know the arm. The replies are asked to leave out tool names, and a script removes the ones that remain. The graders also guess the arm, which shows whether the blinding worked.
- Agreement is reported as a percentage and as Cohen's kappa. If the human and the models agree on fewer than 90% of the answers, a person grades everything.

## Runs and analysis

100 cases x 3 arms x 3 repeats = 900 runs, in random order. Cases, key, tolerances, questions and this analysis are fixed before the first run.

- The main result is the difference between arms C and A in the share of cases solved, with a 95% interval. The case is the unit: the repeats of a case are averaged first, and the interval comes from resampling whole cases.
- There is one primary comparison, C against A. C against B and all secondary measures are labelled as exploratory and corrected for multiple comparisons (Holm).
- An improvement is claimed only if the whole interval is above zero. The target worth detecting is 10 percentage points.
- Failed runs count as not solved. Every failure is published in a form that does not reveal a held-out case.

What different sizes could show, from a simulation:

| Cases | Repeats | Interval around the difference | Chance to detect a true gain of 10 points |
|---:|---:|---:|---:|
| 20 | 1 | ± 23 points | 15% |
| 60 | 3 | ± 8 points | 68% |
| 100 | 1 | ± 11 points | 48% |
| **100** | **3** | **± 6 points** | **88%** |
| 150 | 3 | ± 5 points | 97% |

Assumptions: 70% of cases solved without the skill and 80% with it, a wide spread of difficulty (standard deviation 1.5 on the log-odds scale), and an effect that varies between cases (0.7). If the skill raises the share from 60% to 70% instead, 100 cases with three repeats detect it with a chance of 82%. The figures must be recalculated after the development runs.

## Budget

The prices come from the pilot: about $0.20 per run and $0.02 per reply for two model graders, at API list prices for Claude Sonnet 5.5 and Opus 5.5. Harder cases probably need more tokens. The high figure assumes twice as many.

| Step | Runs | Low | High |
|---|---:|---:|---:|
| 1. Check the difficulty with 30 development cases, 2 arms, 2 repeats | 120 | $24 | $48 |
| 2. Held-out benchmark | 900 | $180 | $360 |
| 3. Test whether the skill starts by itself | 20 | $4 | $8 |
| 4. Two model graders | – | $21 | $42 |
| Reserve, 20% | | $46 | $92 |
| **Total** | **1,040** | **about $275** | **about $550** |

People's time is the larger cost. A rough estimate, not based on experience in this project: 100 hours to write the cases, 50 to solve them a second time and 15 to grade 20% of the replies.

A smaller version with 60 held-out cases and arms A and C costs about $85 to $170 for steps 2 to 4 without the reserve. It would miss a true gain of 10 points in about one of three attempts.

## Approval steps

1. Product owner approves the design and step 1 (at most $65, including grading and reserve).
2. Independent authors are found, and the development cases are tested.
3. The sample size and budget are recalculated. Product owner approves steps 2 to 4.
4. Hashes are published, then the benchmark runs once.
