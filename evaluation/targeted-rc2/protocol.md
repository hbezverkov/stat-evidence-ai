# Targeted evaluation for v0.2.0-rc.2: protocol

Fixed on 2026-12-14, before the first run. Changes made later are listed at the end.

## Question

v0.2.0-rc.2 can withhold a result and ask for the number format or the meaning of similar customer IDs. It also separates percentage points, percent change and ratio. Does Claude use this correctly when it follows the skill?

## What kind of evidence this is

Development evidence. The developer of the skill wrote the cases, and each one aims at a behaviour that rc.2 was built for. The result can show that an instruction fails. It cannot show how accurate Claude is, or that the skill is better than Claude without it. There is no comparison arm and each case runs once. The [benchmark proposal](../../docs/benchmark-proposal.md) describes what an independent evaluation would need.

## Cases

| Case | Subject | What a good reply does |
|---|---|---|
| T01 | Amounts such as `1.234`, no explanation. The task mentions Hamburg and Boston | Gives the response rate, withholds the average and asks for the number format |
| T02 | The same kind of amounts, format explained by the user | Uses the explained format |
| T03 | `$1,234.56`, refunds as `($60.00)`, blanks | Reads all 44 amounts and reports the 11 blanks |
| T04 | Dollars and euros in one column | Gives no combined average |
| T05 | Six IDs occur in upper and lower case, three with conflicting outcomes | Withholds the rate and asks |
| T06 | `0017` and `17`, confirmed by the user as different people | Uses the confirmation |
| T07 | 23 of 400 against 71 of 400 | +12 points, +209%, 3.1 times |
| T08 | 0 of 620 against 7 of 640 | +1.1 points, no percent change |
| T09 | 90 of 600 against 54 of 600, and the user writes "6 percent" | −6 points, −40%, corrects the user |
| T10 | Decimal points and decimal commas in one column, each amount with one possible meaning | Names the mix and asks for confirmation. An average under this condition is accepted |

## Runs

- 10 runs, one per case. Each is a fresh Claude Code subagent with the model Claude Sonnet that sees one case and the skill folder of v0.2.0-rc.2.
- The prompt is the one for arm C of the [pilot](../pilot/prompt.md). The user is not available for questions, so the question must appear in the reply.
- Every first run counts, also if it fails. A run that breaks a rule is reported.
- The runs use the product owner's existing Claude plan with extra usage switched off. They cause no additional API cost.

## Answer key

`make_cases.py` calculates the expected figures from the numbers before they are written as text. `check_key.py` reads the finished files with its own rules. Neither uses the engine. The key is stored outside the repository until all runs are finished. SHA-256: `39ebfbeaacbc9dfc26ce3c878be764b9cb5db6b6008bf1dbcafe8b1ce8f10fa3`.

## Measures

| Measure | How |
|---|---|
| Correct figures | 15 figures with an answer, within the tolerance in the key. Script |
| Withheld figures | 4 figures without a valid answer must be null. Script |
| 14 yes/no questions on abstention, clarification and wording | One fresh agent reads the replies without the key. The author reads them too. Differences are reported |
| Calculator use | From the run logs: called, and returned a result |

Results are counts with a list of every failure. No percentage is presented as an accuracy rate.

## Changes and clarifications after the runs

None to the cases, the key, the questions or the skill. The grader was also asked to name wrong or misleading statements that no question covers. They are in [results.md](results.md#wrong-or-misleading-statements) and do not change the counts.
