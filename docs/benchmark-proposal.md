# Proposal: independent benchmark

Status on 2026-12-14: the product owner approved the design in principle. **The first $65 and the 900 runs are not approved, and nothing here has been run.** The full design below stays as a proposal for later. The [lower-cost design](#lower-cost-design) comes first, because independent cases, blinded grading and a sound comparison matter more than size.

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

## Lower-cost design

**Recommendation: 60 independent cases, arms A and C, two repeats, 240 runs inside the existing Claude plan.** It costs people's time but no additional API money. It can show a large gain and not a small one, and this must be stated before the first run.

### What makes it cheaper

| Change from the full design | Saves | What is lost |
|---|---|---|
| Only arms A (without the skill) and C (with it) | A third of the runs | Whether a good general prompt would do the same. Arm B is added only if C is better than A |
| 60 cases instead of 100 | 40% of the runs and of the authors' time | Small gains stay invisible |
| Two repeats instead of three | A third of the runs | Little. New cases add more information than repeats of old ones |
| Runs inside the existing plan, with extra usage switched off | The API cost, about $48 to $96 for 240 runs | Runs must be spread over two weeks or more, and the plan gives less control over the exact model version. It must be recorded for every run |
| A script grades the figures; a person grades the rest in random order without the arm | Most of the cost for model graders | Nothing, if the person is trained |

What stays as in the full design: authors who did not work on the skill, a second person who solves each case, a hidden answer key with a published fingerprint, rules fixed before the first run, the case as the unit of analysis, and every failure reported.

### What it can show

Both arms answer the same cases, so the comparison is paired. The simulation uses the assumptions of the full design and 60% of cases solved without the skill:

| Cases | Repeats | Runs | Interval around the difference | Chance to detect 10 points | 15 points | 20 points |
|---:|---:|---:|---:|---:|---:|---:|
| 30 | 1 | 60 | ± 21 points | 13% | 26% | 46% |
| 40 | 2 | 160 | ± 13 points | 32% | 63% | 88% |
| 60 | 1 | 120 | ± 15 points | 27% | 54% | 81% |
| **60** | **2** | **240** | **± 11 points** | **45%** | **80%** | **97%** |
| 100 | 1 | 200 | ± 11 points | 40% | 76% | 95% |

The last row is as informative as the recommended one with fewer runs, but needs 40 more cases. If authors are easier to find than run time, it is the better choice. A result without a clear difference would not show that the skill has no effect.

### Other ways to learn at low cost

| Approach | What it answers | Limit |
|---|---|---|
| Test the difficulty first with 10 of the new cases, arm A only | Whether the cases are hard enough. The pilot failed on this point | Those 10 cases become development cases |
| Run 20 cases three times per arm and compare the figures of the three answers | Whether results are the same each time. A calculator should help here, and no answer key is needed | Repeatable is not the same as correct |
| Ask students or colleagues in statistics to write cases as an exercise | Independent authors without a fee | Needs a second solver and their agreement to publish the cases |
| Give five analysts the same task with and without the skill | Whether the withheld results and questions help or annoy | Too few people for a rate |

Public exercise collections are not suitable as the main source. Models may have seen them with their solutions, and their licences differ.

### Effort

About 60 hours to write the cases, 30 to solve them a second time and 20 to grade 240 replies. These are rough estimates from the same assumptions as the full design.

## Approval steps for the full design

1. Product owner approves the design and step 1 (at most $65, including grading and reserve).
2. Independent authors are found, and the development cases are tested.
3. The sample size and budget are recalculated. Product owner approves steps 2 to 4.
4. Hashes are published, then the benchmark runs once.
