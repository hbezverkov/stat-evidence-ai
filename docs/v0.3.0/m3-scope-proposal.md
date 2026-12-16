# M3 scope proposal: estimation and one- and two-sample inference

**Status: proposed at the M2 closure on 2026-12-15. On 2026-12-16 the product owner approved the essential scope, E1 to E11, on a condition: M3 starts when the ten acceptance conditions of M2 hold and no new material issue needs the product owner (D-113). The ten conditions held in CI run 30, so M3 started on 2026-12-16 with the essential scope (D-117). The stretch scope is not approved.** This proposal is for the product owner and for the reviewer of D-94. It covers what the M2 closure asked for (point 13):

- the methods and how they are split between essential and stretch;
- dependencies, statistical references, verification, effort and risks.

M3 adds methods that answer questions about one or two groups: what is the average or the proportion, how certain is it, and does it differ from a standard or between two groups. It builds on what M2 verified: exact summaries, the t, normal and binomial distributions, and the data quality report.

## Principles

These carry over from M2 and apply to every M3 method:

- **The engine decides nothing for the user.** The user states the design: one sample, two independent samples or paired samples; the hypothesis and its direction; the confidence level. The report echoes each choice. The engine never infers pairing, independence or the direction of a test from the data.
- **No number without its conditions.** A result names its method, convention, alternative hypothesis, confidence level, n, every excluded value and why, and the assumptions that were checked, could not be checked, or are the user's to confirm.
- **Too little data is refused, not estimated.** When a quantity is undefined or a method does not apply, the engine returns a reason code and no number.
- **The engine stays independent of AI services.** It runs without a language model, network connection or API (architecture principle 2), and the skill keeps interpretation separate from calculation.
- **Each method has the M2 standard of evidence.** That means a versioned result contract, an entry in `methods_index.json` with a checked source, and verification against references that share no code with the engine.

## Essential scope

| ID | Capability | Methods | Backlog |
|---|---|---|---|
| E1 | Point estimates and confidence intervals for one mean | Sample mean with a t interval | SE-37, C-10, C-11 |
| E2 | One-sample test for a mean | One-sample t test, two-sided or one-sided as the user states | SE-44, C-12 |
| E3 | Two independent means | Welch t test and the interval for the difference | SE-20, C-13 |
| E4 | Paired means | Paired t test and the interval for the mean difference, on pairs the user declares | SE-20, C-14 |
| E5 | One proportion | Exact binomial test and the score test; the existing Wilson interval (v0.2.0) for one proportion | SE-37, SE-44, C-11, C-15 |
| E6 | Effect sizes on the scale of the data | The difference in means or proportions, and the mean paired difference, each with its interval. The two-proportion methods of v0.2.0 stay as they are | SE-20, C-13 |
| E7 | Assumptions | For each method, a list of its assumptions with what the engine checked (counts, missing values, outliers flagged by M2, skewness from the M2 summaries) and what only the user can confirm (independence, random sampling, the pairing) | SE-36, V3-R-19, C-26 |
| E8 | Insufficient data | Reason codes instead of numbers, for example fewer than 2 values for a t interval, zero variance, all paired differences zero, an empty group, or a proportion with no trials | V3-R-19 |
| E9 | Structured results and evidence traceability | An `inference` result contract 1.0.0 and interface 1.2.0, with 1.0.0 and 1.1.0 still accepted. Each result carries its method entry, the data quality findings of the columns it used, and the user's decisions | C-27, C-28 |
| E10 | Multiple comparisons, limited | When one request asks for several tests, the report states how many and offers the Bonferroni adjustment as an option the user chooses. The full correction for many comparisons (SE-24) stays in v0.4.0 | Part of SE-24 |
| E11 | ADR-17 reporting modes | The privacy-preserving, standard analytical and detailed local modes, if the product owner approves them (D-95). Grouped results show labels, so M3 is where the modes matter first | ADR-17, K-43 |

E10 moves part of a deferred item into M3; E11 depends on a separate decision. Both need the product owner's approval as part of the scope.

## Stretch scope

| ID | Capability | Why it is stretch |
|---|---|---|
| S1 | Pooled-variance two-sample t test, when the user states equal variances | Welch's test covers the same question without that assumption |
| S2 | Standardized effect sizes, such as Cohen's d and Hedges' g, with intervals | No source has been checked yet, and several interval methods exist |
| S3 | Holm's adjustment for multiple comparisons | No source has been checked yet |
| S4 | Exact (Clopper–Pearson) interval for one proportion | The NIST section on intervals for a proportion mentions exact intervals; the method has not been checked against a source in detail |
| S5 | Interval for the ratio and percent change of two proportions | Backlog SE-16; needs a source |
| S6 | Bootstrap and randomization methods | The cited chapters of IMS teach them, but they need a contract for random numbers and their reproducibility |
| S7 | Poisson distribution | Deferred unless an approved M3 method needs it (D-93); no essential method does |

## Statistical references

Each section below was opened on 2026-12-15 and its number and title checked; the terms named were found on the page. None was read in full by a person, which V3-R-20 requires before a method is released. No OpenStax book was opened.

| Source | Section | Used for | Terms found |
|---|---|---|---|
| NIST/SEMATECH e-Handbook of Statistical Methods | 1.3.5.2 Confidence Limits for the Mean | E1 | Title |
| The same | 1.3.5.3 Two-Sample t-Test for Equal Means | E3, E4 | "paired", "unequal", "Welch", "degrees of freedom" |
| The same | 7.2.2 Are the data consistent with the assumed process mean? | E2 | Title |
| The same | 7.3.1 Do two processes have the same mean? | E3 | Title |
| The same | 7.2.4 Does the proportion of defectives meet requirements? | E5 | Title |
| The same | 7.2.4.1 Confidence intervals | E5, S4 | "Wilson", "exact"; already in `methods_index.json` |
| The same | 7.4.7 How can we make multiple comparisons? | E10 | "Bonferroni", "Tukey", "Scheff" (Scheffé) |
| The same | 7.4.7.3 Bonferroni's method | E10 | Title |
| Introduction to Modern Statistics, 2nd edition (CC BY-SA 3.0 US) | 16 Inference for a single proportion (16.2 Mathematical model for a proportion) | E5 | Chapter and section titles |
| The same | 19 Inference for a single mean (19.2 Mathematical model for a mean) | E1, E2 | Chapter and section titles |
| The same | 20 Inference for comparing two independent means (20.3, 20.4) | E3 | Chapter and section titles |
| The same | 21 Inference for comparing paired means (21.3) | E4 | Chapter and section titles |
| NIST Digital Library of Mathematical Functions | 8.17 and the sections already used in M2 | t and binomial tails behind every method | Checked in M2 |

No source has been checked for S2, S3 or S5. Writing an entry in `methods_index.json` for a method requires its source to pass `check_sources.py`.

## Dependencies

- **M2, verified:** exact sums and moments (`exact_numbers.py`, `descriptive.py`); the t, normal and binomial distributions (`distributions.py`); the data quality report and the declared roles and missing-value codes of `explore`.
- **The gamma correction of the M2 closure (D-96)**, for any method that uses the chi-square or gamma tails. No essential method does.
- **Decisions:** ADR-17 modes (E11); whether part of SE-24 moves into M3 (E10).
- **The independent review of D-94**, which covers the high-risk implementations that M3 uses: the t and binomial tails and quantiles.

### Standard library or SciPy

The product owner asked for each future method to be assessed for a standard-library or an optional SciPy-backed implementation (M2 closure, point 6; D-91).

| Criterion | Assessment for E1 to E10 |
|---|---|
| Standard library | Sufficient. Every essential method needs only exact sums and the t, normal and binomial tails and quantiles, all built and verified in M2 |
| Numerical reliability | The tails and quantiles were validated within 1e-12 on the tested grid. Welch's test needs t quantiles at fractional degrees of freedom such as 7.3, which the grid does not contain yet. M3 adds such points |
| Performance | One t quantile takes milliseconds; the summaries are bounded by the M2 limits |
| Portability | Pure Python, as now. SciPy would add a compiled dependency to the skill package |
| Maintenance | No new numerical algorithm is needed; the formulas of E1 to E10 are short |
| Independent verification | SciPy and Statsmodels stay verification-only, so they remain an independent reference |

**Recommendation:** implement E1 to E10 with the standard library, and keep SciPy for verification only. This is not a decision to avoid libraries: if a stretch method needs an algorithm that SciPy implements reliably and that would be hard to implement and verify here, such as some intervals for S2, an architecture decision will be proposed first.

## Verification

Each method gets:

1. **Exact cases.** Small samples whose results follow from fractions and printed or 50-digit quantiles, written by hand in the tests.
2. **Worked examples from the cited sources**, where a section prints one, used as test references once a person has read the section.
3. **Comparison with SciPy and Statsmodels**, verification-only, over generated samples, including fractional degrees of freedom for Welch's test. Statistics computed exactly are compared at 1e-12 relative difference, as in M2.
4. **Refusals.** A test for each reason code of E8; a test that no number appears with a refusal.
5. **Properties.** Each interval contains its estimate. A test and its interval agree at the same level. Swapping two groups changes only the sign of the difference.
6. **Coverage simulation**, as a check on the method and not as a proof. For example, 10,000 simulated normal samples should give coverage near the nominal 95%, with the simulation's own error stated.
7. **Mutation testing and hand-picked faults**, with the 85% threshold of the [verification strategy](verification-strategy.md#test-types), the raw score reported beside the adjusted one (D-69) and the separate records of D-94.
8. **The skill**, if the product owner approves an AI test: whether Claude chooses between paired and independent correctly and states what it could not check. No paid evaluation without approval.

## Effort

Engineering days, Claude-assisted, with about ±50% uncertainty. These are judgements, not measurements, and M2 was not timed against its estimate.

| Part | Days |
|---|---|
| E1 to E6: the methods | 4 to 6 |
| E7 to E9: assumptions, refusals, contracts and traceability | 1.5 to 2.5 |
| E10: count and Bonferroni option | 0.5 to 1 |
| E11: ADR-17 modes, if approved | 1.5 to 3 |
| Essential total | 7.5 to 12.5 (6 to 9.5 without E11) |
| Stretch S1 to S5 | 3 to 5 more, after their sources are checked |

The product owner's time: about 3 to 5 hours to review the scope and the results, and to read or arrange the reading of the cited sections (V3-R-20).

## Risks

| Risk | Mitigation in M3 | What remains |
|---|---|---|
| A paired design is analysed as independent, or the reverse | The user declares the design; the report echoes it; the skill asks when it is unclear | The engine cannot tell from the data |
| Small or skewed samples make t methods unreliable | Report n, skewness and flagged outliers next to the result; refuse below the minimum n | No rule says how small is too small; the user decides |
| Many tests, and the best one reported | E10 counts the tests and offers Bonferroni | Tests run in separate requests are not counted |
| A p-value is read as the probability that the hypothesis is true | The skill's existing wording rules; the report gives the definition | Interpretation is not verified by the engine |
| Fractional degrees of freedom outside the validated grid | Add such points to `validate_statistics.py` | Accuracy is claimed only at the tested points (D-89) |
| Labels in grouped results disclose personal data | E11, if approved; until then the M2 rules of K-43 | Withholding small groups is not anonymization |
| Scope grows | Stretch items only after the essential ones pass their gates | The product owner decides |
| Commercial claims | Methods serve the priority areas of D-98, such as comparing two process means in manufacturing or two campaign variants in marketing | No claim of market demand, regulatory compliance or readiness for regulated decisions |
