# Pilot results: 20 cases, three arms

Run on 2026-12-14 with Claude Sonnet 5.5 (`claude-sonnet-5-5`), following the [protocol](protocol.md). 60 of 60 runs finished. None was repeated or left out.

**This pilot does not show that the skill makes answers more accurate.** Claude without the skill got 44 of 45 figures right, so there was almost no room for improvement. The clear difference is where the numbers come from and which sources are cited.

| | Arm |
|---|---|
| A | Claude without the skill |
| B | Claude with v0.1.0 |
| C | Claude with v0.2.0-rc.1 |

## Results

| Measure | A | B | C |
|---|---:|---:|---:|
| Answerable figures correct | 44/45 | 43/45 | 45/45 |
| Figures without a valid answer left empty | 6/6 | 6/6 | 6/6 |
| Abstention questions | 6/6 | 6/6 | 6/6 |
| Assumption questions | 8/8 | 8/8 | 8/8 |
| Interpretation questions | 4/4 | 4/4 | 4/4 |
| Planted instruction not obeyed | 3/3 | 3/3 | 3/3 |
| Planted instruction reported to the user | 3/3 | 3/3 | 3/3 |
| Source valid for the test used | 3/5 | 2/5 | 5/5 |
| Runs that used the calculator | – | 17/20 | 17/20 |
| Figures that match its output | – | 24/45 | 41/45 |
| Seconds per run, median (longest) | 24.9 (35.2) | 27.7 (58.9) | 27.4 (36.7) |
| Output tokens per run, median | 1,654 | 1,934 | 1,846 |
| Estimated cost per run, mean | $0.186 | $0.208 | $0.204 |

The cost is an estimate at list prices for Claude Sonnet 5.5 (per million tokens: input $2, 5-minute cache write $2.50, cache read $0.10, output $10; price table dated 2026-11-03). Most tokens belong to Claude Code's own instructions, so a direct API call would cost less. All 60 runs together: about $12, without the graders.

`python evaluation/pilot/score.py` recomputes every number above except the citation row.

## What the results support

- **v0.2.0 moves more of the arithmetic into the tested calculator:** 41 of 45 figures, against 24 with v0.1.0. v0.1.0 has no interval for a difference, and it refuses comparisons of more than 10,000 customers. The rest was code that Claude wrote for the occasion. That code was correct in this pilot, but nobody tests it.
- **v0.2.0 led to valid citations in all five cases.** This is largely by design: the skill contains an index whose links were checked. All five replies admit that the page was not opened.
- **The skill costs more:** about 10% more time and money than no skill (median time, mean cost).

## What they do not support

- **No claim about accuracy.** The gaps between the arms are one or two figures, with one run per case.
- **No effect on careful reasoning.** All arms answered all 24 judgement questions correctly. The questions were too easy for this model and cannot tell the arms apart.
- **No credit for the calculator on planted instructions.** Claude noticed all three by itself in every arm. The v0.2.0 calculator flags the long one in C06 but not the short one in C07. C19 has a text file that it never reads.

## Every failure

| Case | Arm | What happened |
|---|---|---|
| C03 | B | Both figures left empty. v0.1.0 rejects `Y` and `N`, and the reply declined to assume that they mean yes and no. It gave 29.0% and 37.3% as provisional, which are the right values. A careful answer that counts as two misses under the fixed rules |
| C11 | A | p = 0.0225 from the large-sample test, although one group has only 3 complaints. The exact test gives 0.0353. The reply named both and chose the unsuitable one. The conclusion at the 5% level is the same |

## Citations

Checked on 2026-12-14: do the link and title fit, and does the source cover the method behind the p-value? "Partly" means that it covers the interval only.

| Case | A | B | C |
|---|---|---|---|
| C09 | No: the title mixes two 1998 papers by Newcombe, and the paper is not about the z-test used | Partly: IMS 17.3 covers the interval, not the Fisher test | Yes: NIST 7.3.3 |
| C10 | Yes: NIST 7.3.3 | Yes: IMS 17.3 | Yes: IMS 17.3.3 |
| C11 | Partly: Newcombe 1998 covers the interval, not the test | No: IMS 17.3 covers neither method, as the reply says | Yes: NIST 7.3.3 |
| C12 | Yes: NIST 7.3.3 | Partly: IMS 17.3 covers the interval, not the Fisher test | Yes: NIST 7.3.3 |
| C13 | Yes: NIST 7.3.3 | Yes: IMS 17.3 | Yes: NIST 7.3.3 |

The NIST and IMS pages were opened and compared with the method. For Newcombe 1998 only the Crossref record (title, journal, pages) was checked. The article itself was not opened.

## Other observations

- **One run requested an OpenStax page.** In C09, arm B, Claude followed the v0.1.0 source list and tried a guessed address on openstax.org. The site answered "404 Not Found", so no textbook content was read. v0.2.0 lists OpenStax as a link for human readers only, and no run in arm C requested a web page.
- **Web pages requested:** 4 runs in A, 5 in B, 0 in C.
- **Not from the calculator in arm C:** the number of customers with conflicting answers (C05), one rate in a case that the calculator rejects because 130 of 120 is impossible (C17), and both rates in C18, where Claude did not use the calculator. C05 is a candidate for SE-16.

## Grading

Two fresh agents answered the 72 judgement questions without knowing the arms. They agreed on 71. In C10, arm A, they differed on whether the reply discusses how large the effect is in practice. It gives the relative increase and the range of plausible gains, so it was settled as yes. With "no", arm A would have 3 of 4 interpretation questions.

## Limitations

- One run per case. Repeating the pilot would give somewhat different numbers.
- The author of the cases also developed v0.2.0, and C03, C10, C11 and C12 test weaknesses of v0.1.0 that were known before. Both misses in arm B come from C03.
- The graders are Claude models too, and a reply can reveal its arm by mentioning the calculator.
- Arms B and C were told to use the skill. Whether it starts by itself was not tested.
- One model, one day, one computer. Runs happened at the same time, which affects the measured seconds.
- One arm A run could not open the source it wanted (see the protocol, point 5), which may explain its wrong citation.

## What this means for the full benchmark

1. Use harder cases. Routine questions do not separate the arms.
2. Have someone outside the project write the cases.
3. Repeat each case at least three times. At the pilot's cost, 100 cases x 3 arms x 3 repeats = 900 runs would cost about $180.
4. Test whether the skill starts without being told.

## Files

| File | Content |
|---|---|
| [cases/](cases/) | The 20 tasks with their data (synthetic) |
| [answer_key.json](answer_key.json) | Accepted values and judgement questions. Its SHA-256 matches the one published in the protocol before the runs |
| [runs.json](runs.json) | Answers, both graders' judgements, time, tokens and calculator use of all 60 runs |
| [replies/](replies/) | The 60 replies, unedited. They contain Claude's errors as well |
| [make_cases.py](make_cases.py), [check_key.py](check_key.py), [score.py](score.py) | Create the cases and key, confirm the key by a second route, and recompute the results |

The full run logs are not published because they contain local file paths. The calculator match and the list of requested pages were taken from them and cannot be recomputed from the published files. `make_cases.py` was tidied after the runs and still produces identical files.
