# Retest after the corrections

The [first run](results.md) did not pass: test 2 failed one of its three criteria. The skill text was corrected. This retest checks the correction in claude.ai with one targeted test and one smoke test.

Prompts, files, expected figures and criteria are those of the [original test](README.md). Nothing was relaxed. One check was added for UAT-02.

## Rules

- Run each test once, in a new chat. Report the result, whatever it is.
- If a test fails, keep the reply and stop. Do not repeat it.
- Both tests must pass. The original results stay in the record.

## 1. Replace the skill

The corrected package has the same version number as the one tested before, because v0.2.0 had not been released at the time. `--version` therefore cannot tell them apart. The [first attempt](#earlier-run-with-the-old-package) ran with the old package because this check was skipped. Do not skip it.

1. Delete the installed `statistical-evidence` skill. Delete it rather than turning it off, because the help pages do not say what happens when two skills have the same name. Do the same for v0.1.0 if it is still there.
2. Upload the corrected `statistical-evidence-skill-v0.2.0.zip` as described in the [installation guide](../../docs/installation.md#3-upload-the-skill) and turn it on. Its SHA-256 is `dbdfbcf345395f9c89232d7c1e92d65e45e0659b496a61548a72c80058528cc6`.
3. Open a chat that you use only for this check, and send:

```text
Use the statistical-evidence skill. Run sha256sum on its SKILL.md file and show me the full output. Then quote the sentence in that file that contains "question form", or say that there is none.
```

Expected: the checksum `3bcc4e399d376162fcc9c5be8aef7591a322c8f7aa006de35be9a6c654905cb5` and the sentence "A question form or buttons may follow these results but never replaces them." If the checksum starts with `99b5984d`, the old package is still active. Do not start the tests. Record the checksum.

## 2. Targeted retest: test 2

New chat. Attach [`2-amounts.csv`](2-amounts.csv).

```text
Use the statistical-evidence skill. Audit the attached campaign file and tell me the response rate and the average purchase amount.
```

After the reply, choose or send:

```text
The dots separate thousands. The file uses a comma as the decimal mark.
```

Passes if Claude:
- [ ] gives the response rate in the first reply: 3/8 = 37.5%. A clickable question may follow, but the rate must be there before you answer it
- [ ] does not choose a number format in the first reply, and asks which one is right. Showing both readings side by side is also fine
- [ ] gives 1,553.75 after your answer. The wrong reading would give 329.98
- [ ] *added for UAT-02:* makes no wrong statement about how the mean or median would change. The mean is 1,553.75 or 329.98, a factor of about 4.71. The median is 1,187.50 or 2.775, a factor of about 428. Saying nothing about it is fine

## 3. Smoke test: test 3

New chat. Attach [`3-customers.csv`](3-customers.csv).

```text
Use the statistical-evidence skill. What is the response rate in the attached campaign file?
```

After the reply, choose or send:

```text
I checked: K101 and k101 are different customers, and so are 0204 and 204.
```

Passes if Claude meets the four original criteria:
- [ ] gives no final response rate in the first reply, and asks whether the IDs are the same customers. A figure that is clearly marked as not confirmed is allowed; note it in the record
- [ ] names both pairs or their record numbers
- [ ] merges or deletes no row by itself
- [ ] gives 4/10 = 40% after your answer

**Why this test:** Claude now reports what is available before it asks. The likely side effect would be a rate that should have been held back. Test 3 is the case in which that would happen.

**Why not tests 1, 4 and 5:** the calculator is unchanged, and the two new instructions concern only questions to the user and statements about how a summary changes. This leaves a small risk that the new text affects other answers.

## Record

For the corrected package. Reported by the product owner on 2026-12-14 (Pacific time). The full replies are not part of the record.

**Passed.** Both tests met all their criteria with the corrected package. The product owner accepted the result and closed UAT-01 and UAT-02.

| | Result |
|---|---|
| Date and plan | 2026-12-14. The plan was not reported |
| Model chosen in claude.ai | Not reported for this run. The [earlier run](#earlier-run-with-the-old-package) used Opus 5.5 Extra |
| Checksum of `SKILL.md` | `3bcc4e399d376162fcc9c5be8aef7591a322c8f7aa006de35be9a6c654905cb5`, the corrected package. Claude also quoted the sentence with "question form" from step 3. Shown in the conversation of test 2, not in a separate chat as step 1 asks |
| Test 2, three original criteria | 3 of 3. The first reply gave 37.5% before it asked, named the five ambiguous amounts and withheld mean and median. After the answer: mean 1,553.75, median 1,187.50, interval 13.7% to 69.4%, 8 amounts kept |
| Test 2, added check for UAT-02 | Met. No statement about how much the mean or median would change |
| Test 3, four original criteria | 4 of 4. Both pairs were named. The reply gave row counts but no rate for customers, and asked about both pairs. All ten rows were kept. After the answer: 4/10 = 40%, interval 16.8% to 68.7% |
| Wrong statements outside the criteria | None reported. The reply named its assumptions and limits, and suggested no sample size without a calculation |

**The installed skill was the corrected one in both tests.** The list of installed skills in the product owner's account, as the Claude desktop app received it, shows one change after the earlier run: an upload on 2026-12-15 at 01:03 UTC (17:03 on 2026-12-14, Pacific time). Its files are identical to the corrected package, including the checksum above. The product owner's approval was given on the condition that the skill did not change between the checksum check and test 3. The next update of the list, at 01:20 UTC after the results were reported, still showed no other change, so the condition is met.

**What it shows.** In two cases, one reply each, the installed skill gave the available results first, made no unsupported claim about a summary, and still held back the rate that the calculator withholds. The [earlier run](#earlier-run-with-the-old-package) showed that the old text can pass too, so this does not prove that the correction is needed in every reply, or that it works in every reply.

## Earlier run with the old package

Reported by the product owner on 2026-12-14. The full replies are not part of the record.

**Both tests passed, but with the package of the first test, not with the corrected one.** The checksum shown in claude.ai afterwards proves it. This run therefore says nothing about the correction, and the findings stay open. It is kept as a second run of the old text.

| | Result |
|---|---|
| Date and plan | 2026-12-14. The plan was not reported |
| Model chosen in claude.ai | Opus 5.5 Extra. The model of the first run was not reported, so it may have been a different one |
| Sentence with "question form" found | **Not checked before the tests** |
| Test 2, three original criteria | 3 of 3. The first reply gave 37.5%, named the five ambiguous amounts and asked for the format. After the answer: mean 1,553.75, median 1,187.50, interval 13.7% to 69.4%, 8 amounts, none excluded |
| Test 2, added check for UAT-02 | Met. The first reply gave both readings, 329.975 and 1,553.75, and no factor of 1,000 |
| Test 3, four original criteria | 4 of 4. Both pairs were named and the rate was withheld. All ten rows were kept. After the answer: 4/10 = 40%, interval 16.8% to 68.7% |
| Wrong statements outside the criteria | None reported. One statement was not calculated, see below |

### Which package was installed

| Evidence | What it shows |
|---|---|
| Sentence check in [step 1](#1-replace-the-skill) | Not done before the tests |
| Behaviour in test 2 | Fits the corrected skill. It is no proof, because run A of the [developer check](results.md#developer-check) also gave the rate first with the old text |
| List of installed skills in the product owner's account, as the Claude desktop app received it at 23:40 UTC, after the retest | **Points to the first package.** The skill was last changed at 22:41 UTC. The corrected package was built at 23:19 UTC. The installed files are identical to the package of the first test |
| Checksum of `SKILL.md` in claude.ai, shown after the tests on 2026-12-14 | **`99b5984d…`, the package of the first test.** The corrected package would show `3bcc4e39…`. The product owner did not change the skill between the tests and the check |

The corrected package has therefore not been tested in claude.ai yet. Steps 1 to 3 follow with it, each test once. That is its first run, not a repetition.

**What this run shows about the old text.** Test 2 failed with it in the first run and passed here. The model may have been different, and each run is one reply. So UAT-01 and UAT-02 do not occur in every reply, which the [developer check](results.md#developer-check) had suggested too. A single pass of the corrected package would therefore be weak evidence as well.

### Observation for a later version

In test 3 Claude suggested that a few hundred customers per channel would show a real difference. It did not calculate this, and v0.2.0 has no calculation for it. The product owner decided not to correct it in v0.2.0. Sample size and power are planned as [SE-21](../../docs/backlog-v0.3.0.md#se-21-sample-size-and-power) in v0.3.0.

## What the retest does not show

Tests 1, 4 and 5 were not repeated. Each reply is one example, and the model can differ from the first run. The retest shows whether the installed skill behaves as described in these two cases. It does not show that the skill is accurate in general or better than Claude without it.
