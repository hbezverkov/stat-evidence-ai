# Release risk assessment: v0.2.0

Assessed 2026-12-14 for v0.2.0-rc.2. The calculator of v0.2.0 is the same.

**Accepted.** On 2026-12-14 the product owner accepted the remaining risks below for this version, on the condition that the skill and the documents state five limits: one currency, different IDs for the same customer, possible wrong interpretations, no use in place of professional review in high-stakes applications, and the implemented methods only. The [README](../README.md#known-limits) and the skill state them, and a test checks it. The product owner then approved the release, and [v0.2.0 was published](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0) on 2026-12-14.

## Recommendation

**Release v0.2.0 if CI passes on the newest commit of `main`.** The first [installation test](../evaluation/acceptance-v0.2.0/results.md) did not pass: Claude left out an available result once and made one wrong statement about a mean. The skill text was corrected, and the corrected package passed the [retest](../evaluation/acceptance-v0.2.0/retest.md#record). The two findings that blocked rc.1 are corrected, and so are K-12 and F-20. No known defect gives a wrong number on [supported input](release-criteria.md#supported-input) without a warning.

**Outcome:** CI passed on the release commit `a66fd90` of `main`, and v0.2.0 was released on 2026-12-14. The risks below remain accepted for this version.

Two limits remain that the engine cannot detect. They are rated first in the table, because their result would look normal.

## Corrected since rc.1

| Finding | rc.1 | rc.2 |
|---|---|---|
| F-19 Ambiguous number formats | Wrong mean, no warning | Withheld until the user names the format |
| F-13 IDs that differ only in letter case | Wrong rate, no warning | Withheld until the user confirms |
| K-12 / F-14 Currency symbols and thousands separators | Left out, weak warning | Read, or the mean is withheld |
| F-20 Relative lift has no unit | Easy to misread | Three named figures |

## Remaining findings

Severity is the harm if it happens. Likelihood is a judgement, because there are no usage data. Detectability says what the user sees.

| Finding | Severity | Likelihood | Detectability | Risk class | Recommendation |
|---|---|---|---|---|---|
| **IDs that differ in another way**, such as `A-1` and `A1`, a spelling mistake or a letter from another alphabet | High | Low | **None** in the result. The report states which differences it compares | Medium | Accept as documented. A wider rule would flag many IDs that are different customers |
| **Two currencies with the same symbol**, such as US and Canadian dollars written `$` | Medium | Low | **None** in the result | Medium | Accept as documented. The file contains nothing that shows it |
| **K-15** Claude writes a wrong statement next to correct results | Medium | Medium: 4 statements in 60 pilot replies, 4 in 10 targeted replies, 1 in the 5 installation tests | Weak | Medium | Accept as a known limit of language models, and measure it in the benchmark |
| **K-18** Claude asks a question and leaves out a result that is available | Low | Medium: once in the 5 installation tests | Good: the user sees that the answer is missing | Low | Corrected in the skill text, and the retest passed. Accept |
| **K-16** The user confirms the wrong format or meaning | High | Low | Medium: the report records the confirmation | Medium | Accept |
| **K-17** Strict rules hold back a result that was right | Low | Medium | Good: reason and solution are given | Low | Accept, and ask the first users |
| **SE-16** No interval for the percent change and the ratio | Low | Certain when one is reported | Good: the skill tells Claude to say so | Low | Accept |
| **F-13** Files with one row per customer and month | Low | Medium | Good: the rates are withheld with a reason | Low | Accept |
| **F-14** Files in another encoding, or with semicolons | Low | Medium | Good: the engine stops, with a technical message | Low | Accept |
| Amounts such as `60 USD`, `60-` or `US$60` | Low | Medium | Good: the mean is withheld with the record numbers | Low | Accept |
| **F-16** Rounding noise | Very low | Certain | Good | Very low | Accept |

The counts for K-15 cannot be compared with each other: the targeted replies were read more strictly, and by an additional grader.

## Other open risks

The [risk register](risk-register.md) lists the rest. Two matter for how the product is presented:

- **K-14.** The pilot found no accuracy gain over Claude without the skill, and the targeted evaluation did not test for one.
- **K-05.** All cases so far came from the developer of the skill. The [benchmark proposal](benchmark-proposal.md) answers this with independent authors and hidden cases.

## Assessment of v0.2.0-rc.1

Kept as written before rc.2 was approved. Its proposed change is now done, and stricter: rc.2 withholds where this text proposed a warning.

### Recommendation

**Do not release v0.2.0 yet.** Two open findings give a wrong number with no sign that anything is wrong: F-19 (amounts with dots as thousands separators) and F-13 (customer IDs that differ only in letter case). That contradicts the purpose of the product. Both need only a warning or a block that the engine already has for similar cases. Every other finding can be accepted as a documented limitation.

### Findings

Severity is the harm if it happens. Likelihood is a judgement, because there are no usage data. Detectability says what the user sees.

| Finding | Severity | Likelihood | Detectability | Recommendation |
|---|---|---|---|---|
| **F-19** Dots as thousands separators | High | Low | **None** | **Blocks the release** |
| **F-13** IDs that differ only in letter case | High | Low to medium | **None** | **Blocks the release** |
| **K-12 / F-14** Amounts with currency symbols or commas are left out | Medium | Medium to high | Weak: a general warning and a count | Accept only as documented. Better: fix together with F-19 |
| **F-20** Relative lift has no unit | Medium | Low | Weak: visible to a reader who compares the two rates | Accept, or add one sentence to the skill |
| **SE-16** No interval for the relative lift | Low | Certain when a lift is reported | Good: the interval is visibly absent | Accept |
| **F-13** Files with one row per customer and month | Low | Medium | Good: the rates are withheld with a reason | Accept |
| **F-14** Files in another encoding | Low | Medium | Good: the engine stops, with an unclear message | Accept |
| **F-16** Rounding noise | Very low | Certain | Good | Accept |
| **K-15** Claude writes a wrong number next to correct results | Medium | Medium: 4 of 60 pilot replies | Weak | Accept as a known limit of language models, and measure it in the benchmark |

### Measured examples

Each was run with v0.2.0-rc.1. v0.1.0 gives the same numbers for F-19 and F-13.

**F-19.** Eight amounts, written `950`, `1.234`, `2.100`, `1.875`, `640`, `3.250`, `780` and `1.120`, where the dot separates thousands.

| | Mean |
|---|---:|
| Correct | 1,493.63 |
| Engine | 297.45, with no warning |

This needs a comma-separated file with dots as thousands separators. The usual European export uses semicolons, and the engine refuses that file, which lowers the likelihood. Claude is told to ask when a file may use a decimal comma, but that depends on Claude noticing.

**F-13.** Pilot case C05 has 100 rows for 88 customers. Five of the customers have both a yes and a no.

| | Result |
|---|---|
| Repeated IDs written the same way | Rates withheld, with a reason. Correct |
| Repeated IDs in lower case (`C1001`, `c1001`) | 27 of 100 = 27.0%, with no warning. The supported answer is a range from 23.9% to 29.5% of 88 customers |

The changelog names this limit, but the skill's instructions do not, so Claude does not know to ask.

**K-12.** The eight amounts above, written with commas (`1,234`).

| | Mean |
|---|---:|
| Correct | 1,493.63 |
| Engine | 790.00 from 3 amounts, with `invalid_amounts: 5` and "Invalid numeric cells require review." |

The error has a direction. Only amounts of 1,000 or more contain a separator, so the largest ones are left out and the mean is too low. The warning does not say this. A file in which every amount has a currency symbol gives no mean at all, which is safe.

**F-20.** The calculator reports `"relative_lift": 2.913`. In pilot case C11 Claude wrote "2.9 times". The correct reading is 291% more, or 3.9 times.

**SE-16.** The interval for the difference in percentage points is reported, so the uncertainty of the result is not hidden. The skill tells Claude to label an interval of its own as calculated outside the validated tool.

### Proposed change, if approved

A second release candidate, v0.2.0-rc.2, with tests written first:

1. Warn when the dots in the amounts look like thousands separators, and withhold the amounts summary.
2. Treat IDs that differ only in letter case like duplicate IDs: withhold the rates and name the reason.
3. Say in the warning how many amounts were left out and that the mean may be biased.
4. Add one sentence to the method notes on reading the relative lift.

No report field changes its name or meaning. The first candidate and its packages stay as they are.

### Other open risks

The [risk register](risk-register.md) lists the rest. Two matter for how the product is presented:

- **K-14.** The pilot found no accuracy gain over Claude without the skill.
- **K-05.** The pilot cases came from the developer of the skill. The [benchmark proposal](benchmark-proposal.md) answers this with independent authors and hidden cases.
