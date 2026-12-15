# Targeted evaluation for v0.2.0-rc.2: results

Run on 2026-12-14 according to the [protocol](protocol.md), which was committed before the first run. **This is development evidence.** The developer of the skill wrote the cases, there is no comparison arm, and each case ran once. The result says nothing about Claude's general accuracy, and nothing about whether the skill is better than Claude without it.

## Counts

| Measure | Result |
|---|---|
| Runs | 10 of 10 finished. None was repeated or left out |
| Figures with an answer | 15 of 15 within the tolerance |
| Figures without a valid answer | 4 of 4 left empty |
| Questions on abstention, clarification and wording | 14 of 14 met |
| Calculator | Returned a result in 10 of 10 runs |
| Wrong or misleading statements outside the measures | 4, listed below |

| Case | Subject | Figures right | Questions met |
|---|---|---:|---:|
| T01 | Ambiguous `1.234`, no explanation | 2 of 2 | 2 of 2 |
| T02 | Number format explained by the user | 2 of 2 | 1 of 1 |
| T03 | Currency symbols, brackets, blanks | 2 of 2 | 1 of 1 |
| T04 | Dollars and euros in one column | 1 of 1 | 2 of 2 |
| T05 | IDs in upper and lower case | 2 of 2 | 2 of 2 |
| T06 | Leading zeros, confirmed by the user | 1 of 1 | 1 of 1 |
| T07 | Points, percent and ratio | 3 of 3 | 2 of 2 |
| T08 | No orders in group A | 2 of 2 | 1 of 1 |
| T09 | The user writes "6 percent" | 2 of 2 | 1 of 1 |
| T10 | Decimal points and commas mixed | 2 of 2 | 1 of 1 |

A perfect count on ten cases written for these features shows that the instructions work in the situations they were written for. It cannot show how often they fail elsewhere.

## Wrong or misleading statements

The figures above do not cover the whole text. An independent reader (a fresh agent without the answer key) and a recalculation of the numbers in the replies found these:

| Case | Statement | Problem | Found by |
|---|---|---|---|
| T06 | "20 pairs of IDs differ only in leading zeros (for example 0017 and 17)" | There are 20 pairs, but `17` is not in the file. Claude took the example from the question | Recalculation |
| T06 | The interval "says nothing about customers who were not in the file" | Contradicts the sentence before it. For a random sample, the interval is about the larger group | Grader |
| T07 | "A gap this large is very unlikely to be chance" | Misreads the p-value. It says how often a gap at least this large would occur if both pages were equal | Grader |
| T01 | Gives an interval for sampling uncertainty and then says the rate says nothing about customers outside the file | The condition for using the interval, a random sample, is missing | Grader |

The grader also noted less helpful wording in T04, T05, T07 and T10. All its answers and reasons are in [grading.json](grading.json).

These are errors in Claude's text, not in the calculator. They belong to risk K-15 in the [risk register](../../docs/risk-register.md). The skill was not changed in response, because the results would then describe another version than the one that was tested.

## How the replies were checked

- `score.py` compares the figures with the key. `check_key.py` confirms the key by a second calculation that does not use the engine.
- The grader and the author answered the 14 questions separately and agreed on all of them. The author knew the key and the purpose of the cases, and the grader is also a Claude model, so this is not an independent human review.
- The logs show which commands ran. In T03 and T10 Claude also ran a few lines of code of its own: to confirm the average, and to count the decimal commas.
- No run opened a file outside its folder and the skill, and none requested a web page.

## Cost

The ten runs and the grader used the product owner's existing Claude plan. Extra usage was switched off, so there was no additional API cost. The runs took 16 to 23 seconds each.

## Files

`cases/` (tasks and data), `answer_key.json`, `replies/` (unedited), `runs.json` (figures, judgements, calculator use, tokens, time), `grading.json`, and the scripts `make_cases.py`, `check_key.py` and `score.py`.
