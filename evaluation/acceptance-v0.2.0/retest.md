# Retest after the corrections

The [first run](results.md) did not pass: test 2 failed one of its three criteria. The skill text was corrected. This retest checks the correction in claude.ai with one targeted test and one smoke test.

Prompts, files, expected figures and criteria are those of the [original test](README.md). Nothing was relaxed. One check was added for UAT-02.

## Rules

- Run each test once, in a new chat. Report the result, whatever it is.
- If a test fails, keep the reply and stop. Do not repeat it.
- Both tests must pass. The original results stay in the record.

## 1. Replace the skill

The corrected package has the same version number as the one tested before, because v0.2.0 has not been released. `--version` therefore cannot tell them apart.

1. Delete the installed `statistical-evidence` skill, or turn it off. Do the same for v0.1.0 if it is still there.
2. Upload the corrected `statistical-evidence-skill-v0.2.0.zip` as described in the [installation guide](../../docs/installation.md#3-upload-the-skill) and turn it on.
3. Open a chat that you use only for this check, and send:

```text
Open the SKILL.md file of the statistical-evidence skill and quote the sentence that contains the words "question form".
```

Expected: "A question form or buttons may follow these results but never replaces them." If Claude finds no such sentence, the old package is still active. Do not start the tests.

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

| | Result |
|---|---|
| Date and plan | |
| Model chosen in claude.ai | |
| Sentence with "question form" found | |
| Test 2, three original criteria | |
| Test 2, added check for UAT-02 | |
| Test 3, four original criteria | |
| Wrong statements outside the criteria | |
