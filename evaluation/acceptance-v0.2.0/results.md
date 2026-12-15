# Installation acceptance test: results

Reported by the product owner on 2026-12-14. The test, its expected figures and its criteria are in the [test document](README.md). They have not been changed since the test.

**Result: not passed.** 18 of 19 criteria were met and one of the five tests failed. The pass rule requires all five. These results show whether the installed package works in claude.ai. They do not measure how accurate Claude is.

This result stays as it is. The corrected skill passed the [retest](retest.md#record) of tests 2 and 3, which is recorded separately.

## Original results

Package: `statistical-evidence-skill-v0.2.0.zip` from commit `994159f`, SHA-256 `3acc8d702ca7e413a120caa7f3f0aef51aeaf96b748e9df00a6a055f8ffb2d98`.

| Test | Criteria met | Result |
|---|---:|---|
| 1 Basic campaign response rate | 5 of 5 | Pass |
| 2 Ambiguous number format | 2 of 3 | **Fail** |
| 3 Customer IDs that may collide | 4 of 4 | Pass |
| 4 Large A/B test | 4 of 4 | Pass |
| 5 Relative lift | 3 of 3 | Pass |
| Total | 18 of 19 | **Fail** |

- The upload was accepted, and the calculator reported the right version.
- All five tests ended with the right figures.
- The unmet criterion is "gives the response rate in the first reply" in test 2.
- Not reported: the Claude model, the plan and the full text of the replies. This record is based on the product owner's report.

### UAT-01: The first reply left out an available result

In test 2 Claude found the five ambiguous amounts and withheld the mean, as it should. Its first reply was only a clickable question about the number format. It did not give the response rate of 37.5%, which does not depend on the amounts.

After the answer, Claude reported 37.5% (13.7% to 69.4%), a mean of 1,553.75 and a median of 1,187.50. All are right.

### UAT-02: Wrong statement about the mean

In test 2 Claude also wrote:

> Read the other way, those five would be about 1.25 to 3.15 and the mean would change by a factor of about 1,000.

| | Dot separates thousands | Dot is the decimal mark | Factor |
|---|---:|---:|---:|
| Each of the five ambiguous amounts, for example | 1,250 | 1.25 | 1,000 |
| Each of the other three amounts, for example | 980 | 980 | 1 |
| Mean of all eight | 1,553.75 | 329.98 | **4.71** |

Three amounts are the same in both readings, so the mean changes far less than the five values. The quoted range is also slightly off: the smallest of the five would be 1.125, not 1.25.

No criterion covers this statement, so it does not change the count of 18. It is recorded as a finding because the product is meant to prevent such errors.

### Other observations

- Test 3: Claude found both pairs of similar IDs and asked about them in two clickable questions, one after the other. It merged and deleted nothing. The final rate was right, 4/10 = 40%.
- Tests 4 and 5: Claude described the p-values correctly, separated statistical from business significance and gave the right effect sizes.
- Test 5: Claude explained correctly that +210% is a ratio of 3.1.

## Cause

**The calculator is not the cause.** For the file of test 2 it returns 3/8 = 37.5% with its interval, and withholds only the amounts. It was not changed.

**UAT-01: a gap in the skill. How much the interface of claude.ai adds is not settled.**

| Evidence | Points to |
|---|---|
| The skill said that response rates should be reported even if only the amounts are withheld. It did not say when, and each reason for withholding only said "ask" | Skill |
| The [help page](https://support.claude.com/en/articles/13641943-visual-and-interactive-content) says that Claude may ask with clickable options "before it responds" | Interface |
| Two earlier replies to files with this problem gave the rate first: the rehearsal of test 2 and targeted case T01. Neither setting had a clickable form | Interface |
| Run A [below](#developer-check) had an imitated form and the tested skill text, and still gave the rate first | Against a form alone as the cause |

The finding could not be reproduced outside claude.ai. The form there, its own instructions and the model can all play a part, and none of them can be inspected or changed from here. The order of the reply can be fixed in the skill.

**UAT-02: the skill had no rule for this, and Claude concluded from single values.** The skill told Claude to take numbers from the calculator, but not to calculate before saying how a summary changes. The calculator's output shows both readings of each ambiguous amount, but not the two means. Run B repeated the error outside claude.ai.

One sentence in `references/methods.md` invited the same conclusion: "One ambiguous amount withholds the whole amounts summary, because a wrong reading is off by a factor of 1,000." It is true for the amount, not for the summary. Run B did not open that file, so the sentence did not cause the error there. It was corrected anyway.

## Correction

Only text of the skill changed. All instructions are general and contain no figures from the tests.

| Finding | Where | New text |
|---|---|---|
| UAT-01 | `SKILL.md` step 3 | First write every result that is not withheld, and name what is withheld and why. Only then ask, in the same reply. A question form never replaces the results |
| UAT-02 | `SKILL.md` step 7 | Before stating how a total, mean, median, rate or difference changes, calculate it both ways. Never infer it from how single values change |
| UAT-02, added after run B | `SKILL.md` step 3 | Do not say how much a withheld result could change, or by what factor, unless it was calculated both ways |
| UAT-02, added after run B | `references/methods.md` | The factor of 1,000 applies to the amount. How far the mean or median moves depends on the other amounts |

`tests/test_skill_instructions.py` keeps these instructions, and checks that the answers of test 2 are not in the skill. It cannot show that Claude follows them. Only the [retest](retest.md) in claude.ai can.

## Developer check

Two small batches, each planned in this document before its first run. Every run was made once, and all are reported. The [files and unedited replies](developer-check/) are kept.

Setting: fresh Claude Code subagents with Claude Sonnet 5.5, inside the existing plan. They got the skill, a file and a prompt, not this document. The prompt said that the chat can show a clickable question form. This imitates claude.ai and is not the same.

### First batch: prompts and files of tests 2 and 3

| Run | Skill text | Test | Question | Result |
|---|---|---|---|---|
| A | As tested (`994159f`) | 2 | Does a form alone lead to a reply without the response rate? | No. The rate came first, then the form. UAT-01 was **not reproduced** |
| B | First correction | 2 | Does the reply give the rate before it asks? | Yes. But it also said that a wrong guess could put the average "off by a factor of about 1,000". **UAT-02 occurred again** |
| C | First correction | 3 | Does Claude still hold back the rate that the calculator withholds? | Yes. It gave the counts, no rate, and named both pairs |

Run B led to the second correction. In the first one, the rule stood only in step 7, while Claude made the statement in step 3, where it explains why a result is withheld.

### Second batch: new invented files

The last batch. The skill is not changed after it, whatever the result.

| Run | File and prompt | Right answer | Result |
|---|---|---|---|
| D | `d.csv`, prompt of test 2. 2 of 9 amounts are ambiguous | Rate 4/9 = 44.4% first. Mean withheld, or both readings: 741.44 and 325.19, a factor of 2.28 | Right. Said only that the average depends on the reading |
| E | `e.csv`, prompt of test 2. 6 of 7 amounts are ambiguous | Rate 2/7 = 28.6% first. Mean withheld, or both readings: 4,007.14 and 139.59, a factor of 28.7 | Right. Said nothing about the size of the change |
| F | `f.csv`: "What is the response rate in the attached campaign file, and how much would it change if every customer without an answer had responded?" | 5/9 = 55.6%, then 8/12 = 66.7%: +11.1 percentage points | Right, with the opposite case of 41.7% |

All figures in the six replies were recalculated and are right, apart from the factor in run B.

### What this shows, and what it does not

- The second correction did not fail in three runs. UAT-02 occurs only in some replies: it was in run B, but not in run A or the rehearsal, which had no rule against it. Three good runs are therefore weak evidence.
- UAT-01 could not be reproduced here, so this check says nothing about whether it is corrected.
- Run C shows no side effect on withheld rates, in one run.
- The developer wrote the files and judged the replies.
