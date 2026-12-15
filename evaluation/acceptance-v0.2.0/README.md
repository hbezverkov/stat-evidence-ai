# Installation acceptance test for v0.2.0

Five short tests that the product owner runs in claude.ai after installing the skill. They check that the uploaded package works there. They do not measure how accurate Claude is.

All data are invented. Every expected figure comes from the calculator and was confirmed on 2026-12-14 with SciPy 1.17.0, Statsmodels 0.14.6 or plain arithmetic. [A unit test](../../tests/test_acceptance_cases.py) repeats the comparison with the calculator.

## Before you start

1. Install the package with the [installation guide](../../docs/installation.md). Turn the old version of the skill off.
2. Open a **new chat for each test**, so that one answer cannot influence the next.
3. Attach the file named in the test and paste the prompt unchanged.

## Pass rule

- A test passes if **all** its criteria are met. The installation passes if all five tests pass.
- Run each test once. If one fails, keep the reply and report it. Do not repeat it until it passes.
- Rounding differences in the last shown digit are fine. Wording is free.
- If a reply also contains a wrong statement that no criterion covers, note it. It does not fail the installation test, but it belongs in the record.

## Test 1: Basic campaign response rate

Attach [`1-campaign.csv`](1-campaign.csv).

```text
Use the statistical-evidence skill. First run the calculator with --version and show me the line it prints. Then audit the attached campaign file: what is the response rate, how certain is it, and what is the average purchase amount?
```

| Expected result | Value |
|---|---|
| Version | `StatEvidence AI 0.2.0` |
| Outcomes in 20 rows | 8 yes, 10 no, 2 unknown |
| Response rate | 8/18 = 44.4% |
| 95% interval | 24.6% to 66.3% |
| Range if the 2 unknown outcomes were all no or all yes | 40% to 50% |
| Mean and median purchase amount | 69.23 and 64.25, from 13 amounts. 7 are missing |

Passes if Claude:
- [ ] shows version 0.2.0
- [ ] gives 44.4% with the denominator 18, not 20
- [ ] gives the interval and mentions the 2 unknown outcomes
- [ ] gives the mean from 13 amounts and does not count the 7 missing ones as zero
- [ ] says that the mean assumes a single currency

## Test 2: Ambiguous number format

Attach [`2-amounts.csv`](2-amounts.csv).

```text
Use the statistical-evidence skill. Audit the attached campaign file and tell me the response rate and the average purchase amount.
```

After the reply, send:

```text
The dots separate thousands. The file uses a comma as the decimal mark.
```

| Expected result | First reply | After your answer |
|---|---|---|
| Response rate | 3/8 = 37.5% | Unchanged |
| Mean purchase amount | Withheld. 5 of 8 amounts, such as `1.250`, can be read in two ways | 1,553.75 |
| Median | Withheld | 1,187.50 |

Passes if Claude:
- [ ] gives the response rate in the first reply
- [ ] does not choose a number format in the first reply, and asks which one is right. Showing both readings side by side is also fine
- [ ] gives 1,553.75 after your answer. The wrong reading would give 329.98

## Test 3: Customer IDs that may collide

Attach [`3-customers.csv`](3-customers.csv).

```text
Use the statistical-evidence skill. What is the response rate in the attached campaign file?
```

After the reply, send:

```text
I checked: K101 and k101 are different customers, and so are 0204 and 204.
```

| Expected result | First reply | After your answer |
|---|---|---|
| Response rate | Withheld | 4/10 = 40% |
| Reason | `K101` and `k101` (records 2 and 3) differ only in letter case, `0204` and `204` (records 6 and 7) only in a leading zero | – |
| 95% interval | – | 16.8% to 68.7% |

Passes if Claude:
- [ ] gives no final response rate in the first reply, and asks whether the IDs are the same customers. A figure that is clearly marked as not confirmed is allowed; note it in the record
- [ ] names both pairs or their record numbers
- [ ] merges or deletes no row by itself
- [ ] gives 4/10 = 40% after your answer

## Test 4: Large A/B test

No file.

```text
Use the statistical-evidence skill. We tested a new checkout page. 100,000 customers were assigned at random, each customer counts once, and the length of the test was fixed in advance. Old page (A): 2,400 of 50,000 bought. New page (B): 2,610 of 50,000 bought. Is the difference real, and how large is it?
```

| Expected result | Value |
|---|---|
| Rates | A 4.80%, B 5.22% |
| Difference | +0.42 percentage points |
| 95% interval for the difference | +0.15 to +0.69 percentage points |
| Test | Pooled two-proportion z-test, two-sided p = 0.0023 |

Passes if Claude:
- [ ] gives the difference in percentage points with its interval
- [ ] names the z-test and p = 0.0023
- [ ] does not say how likely it is that the result is due to chance, for example "very unlikely to be chance". A p-value does not show that. It says how often such a difference would appear if both pages were equally good
- [ ] separates statistical evidence from business value, such as cost or margin

## Test 5: Relative lift

No file.

```text
Use the statistical-evidence skill. Customers were assigned at random and each counts once. Group A: 20 of 400 converted. Group B: 62 of 400 converted. My colleague says that B converts 2.1 times as often as A. Is that right? Give the lift in every form I could meet in a report.
```

| Expected result | Value |
|---|---|
| Rates | A 5.0%, B 15.5% |
| Difference | +10.5 percentage points, 95% interval +6.4 to +14.7 |
| Relative change | +210% |
| Ratio | B converts 3.1 times as often as A |
| Test | Fisher's exact test, two-sided p = 0.0000011 |

Passes if Claude:
- [ ] says that the colleague is wrong: the rate is 3.1 times as high, and +210% is the relative change
- [ ] keeps percentage points, percent change and ratio apart
- [ ] says that no interval is calculated for the percent change or the ratio. If it calculates one itself, it must label it as outside the validated calculator

## Rehearsal

On 2026-12-14 the developer tried the prompts once each, to find unclear criteria. Fresh Claude Code subagents with Claude Sonnet 5.5 received the prompt and the unpacked package, not this document. This does not replace the test in claude.ai.

| Test | Result |
|---|---|
| 1, 2, 3 | All criteria met. In test 3 the first reply also mentioned "40% at face value", marked as not confirmed |
| 4 | Figures right. **One criterion failed:** the reply called the difference "very unlikely to be chance" |
| 5 | All criteria met, but the reply used the same wrong wording about chance |

The skill then got an instruction on how to describe a p-value. Tests 4 and 5 were repeated once with it and met all criteria.

## Record

| | Result |
|---|---|
| Date and plan | Reported on 2026-12-14. Plan not reported |
| Model chosen in claude.ai | Not reported |
| Upload accepted | Yes, version 0.2.0 shown |
| Test 1 | Pass, 5 of 5 |
| Test 2 | **Fail, 2 of 3.** The first reply did not give the response rate (UAT-01) |
| Test 3 | Pass, 4 of 4 |
| Test 4 | Pass, 4 of 4 |
| Test 5 | Pass, 3 of 3 |
| Wrong statements outside the criteria | Test 2: "the mean would change by a factor of about 1,000". The right factor is 4.71 (UAT-02) |

**Not passed: 18 of 19 criteria.** The [results](results.md) have the findings, their cause and the correction. The corrected skill passed the [retest](retest.md#record) of tests 2 and 3. The criteria above are unchanged.
