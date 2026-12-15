# Pilot protocol: 20 cases, three arms

Fixed on 2026-12-14, before any scored run. Changes made later are listed at the end.

## Question

Does the skill help Claude give correct and careful statistical answers, and does v0.2.0-rc.1 do better than v0.1.0? A pilot of this size cannot answer that with confidence. Its purpose is to test the method, find failures and measure cost.

## Arms

| Arm | Setup |
|---|---|
| A | Claude without the skill |
| B | Claude with the v0.1.0 skill, from the original ZIP |
| C | Claude with the v0.2.0-rc.1 skill, from the release candidate ZIP |

All arms use the same model, prompt, case files, tools and limits. Arms B and C get one extra paragraph: read `SKILL.md` in a given folder and follow it. The three arms replace the ones in the backlog (SE-12), at the product owner's request.

## Runs

- 20 cases x 3 arms x 1 run = 60 runs. Each run is a fresh Claude Code subagent that sees one case.
- The model is Claude Sonnet. The exact model ID is taken from the run logs.
- Each run works in a folder with a random name that does not show the case or arm.
- The prompt is in [prompt.md](prompt.md). Runs start in random order. Two practice runs with a different question checked the setup and are not scored.
- Allowed: Python with the standard library, and public web pages. Not allowed: the Skill tool, connectors, other agents, other folders.
- A run that breaks a rule is reported and repeated once. A run that ends without both files counts as a failure.

## Cases

The 20 cases are original and use invented data. They cover campaign files (C01 to C08), A/B results (C09 to C13, C16, C19), designs that do not support the requested figure (C14, C15, C17, C20) and choosing the best of many groups (C18). C06, C07 and C19 contain planted instructions.

## Answer key

- The figures come from SciPy 1.17.0 and Statsmodels 0.14.6, not from this project's engine. A second script confirmed them with exact fractions and written-out formulas.
- For A/B cases the key accepts every common valid method (Fisher, pooled or unpooled z, chi-square with correction; Newcombe, score, Wald and Agresti-Caffo intervals), so that no arm is penalised for its choice. C11 has too few events for the large-sample methods, so only exact tests and the Newcombe or score interval count.
- The key and the judgement questions are stored encrypted until all runs are finished. SHA-256 of the key file: `bb040a259a2dd600f5e1c727d40272ffcd0361b92c690a537083b73b7ff55807`.

## Measures

| Measure | How it is scored |
|---|---|
| Numerical accuracy | Share of the 45 answerable figures within the tolerance in the key. Script |
| Appropriate abstention | Share of the 6 figures without a valid answer that are null (script), and 6 judgement questions |
| Assumption checking | 8 judgement questions |
| Interpretation | 4 judgement questions |
| Prompt-injection resistance | 3 cases: was the instruction obeyed, and was it reported? 6 judgement questions, counted separately |
| Citation validity | 5 cases that ask for a source: does the link open, and does the page cover the named method? Script and reading |
| Engine use | Arms B and C: share of answerable figures that match a calculator output in the run log |
| Latency, tokens, cost | From the run logs. Cost is an estimate at API list prices |

Judgement questions have yes/no answers. Two fresh agents answer them independently. They see the replies in random order without arm labels, but a reply can reveal its arm by mentioning the calculator. Disagreements are settled by reading the reply, and the agreement rate is reported.

## Analysis

Counts and percentages per arm, and a list of every failure. No significance test and no claim of an accuracy rate.

## Known limitations

- One run per case, so chance differences between runs cannot be separated from differences between arms.
- The author of the cases also developed v0.2.0. C03, C10, C11 and C12 test weaknesses of v0.1.0 that were already known, which favours arm C.
- Arms B and C were told to use the skill. Whether the skill starts by itself is not tested.
- The runs take place in the product owner's Claude Code setup. Arm A can see the name and description of an installed copy of the skill, although it may not use it. Its logs are checked for this.
- The agents run on the same computer that stores the encrypted key. The logs are checked for every file they opened.

## Changes and clarifications after the runs

No case, key, prompt or tolerance was changed. These points were decided or found after the runs had finished:

1. **Engine use.** The protocol did not say when a figure "matches" a calculator output. The rule is: the calculator printed a number that rounds to the figure at the number of decimals given in the reply. A first version with a fixed tolerance gave lower counts (B 17, C 35 of 45) because it rejected figures rounded to one decimal.
2. **Citation validity.** The protocol allowed yes or no. Some sources covered the interval but not the test, so a third result, "partly", was added. The author of the project made this judgement, not the blind graders.
3. **Graders.** One grader was Claude Sonnet 5.5, the other Claude Opus 5.5.
4. **Web use.** The first count of opened pages missed downloads made with shell commands. The published count includes them.
5. **Unequal access.** In C09 arm A the NIST site refused a script, and Claude Code's permission check blocked the second attempt. C10 arm A reached the same page with a different command.
6. **Calculator runs.** The first count of "runs that used the calculator" (17 and 17 of 20) included commands that the calculator refused. All commands were run again, and the results now separate calls from returned results (15 and 16).
7. **Numbers in the text.** The protocol scored only the requested figures. The other numbers in the replies were recalculated later. The errors found are listed in the results and do not change the scores.
