# Release risk assessment: v0.2.0

Assessed 2026-12-14 for v0.2.0-rc.1. This is a recommendation. The product owner decides, and no risk below counts as accepted until then.

## Recommendation

**Do not release v0.2.0 yet.** Two open findings give a wrong number with no sign that anything is wrong: F-19 (amounts with dots as thousands separators) and F-13 (customer IDs that differ only in letter case). That contradicts the purpose of the product. Both need only a warning or a block that the engine already has for similar cases. Every other finding can be accepted as a documented limitation.

## Findings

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

## Measured examples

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

## Proposed change, if approved

A second release candidate, v0.2.0-rc.2, with tests written first:

1. Warn when the dots in the amounts look like thousands separators, and withhold the amounts summary.
2. Treat IDs that differ only in letter case like duplicate IDs: withhold the rates and name the reason.
3. Say in the warning how many amounts were left out and that the mean may be biased.
4. Add one sentence to the method notes on reading the relative lift.

No report field changes its name or meaning. The first candidate and its packages stay as they are.

## Other open risks

The [risk register](risk-register.md) lists the rest. Two matter for how the product is presented:

- **K-14.** The pilot found no accuracy gain over Claude without the skill.
- **K-05.** The pilot cases came from the developer of the skill. The [benchmark proposal](benchmark-proposal.md) answers this with independent authors and hidden cases.
