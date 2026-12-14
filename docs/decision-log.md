# Decision log

| ID | Date | Decision | Reason | Alternative not chosen | Decided by |
|---|---|---|---|---|---|
| D-01 | 2026-12-14 | Limit v0.2.0 to making the two existing analyses reliable | Claude wrote its own code for the key numbers in both v0.1.0 smoke tests | Add regression, ANOVA and Bayesian methods now | Product owner, by approving P0 and P1 |
| D-02 | 2026-12-14 | Link to OpenStax for human readers only. Build references on NIST and OpenIntro | OpenStax's terms restrict use with generative AI | Ask OpenStax for written permission. Still possible | Product owner, by approving SE-04 |
| D-03 | 2026-12-14 | Withhold rates when yes/no codes are mixed, instead of guessing | A wrong guess gives a wrong rate with no sign of it | Treat `Y` as `yes` automatically | Product owner, by approving SE-01 |
| D-04 | 2026-12-14 | Use Fisher's exact test up to 10,000 units, the pooled z-test above that, and Fisher again when events are rare | The rule depends on the sample, never on which p-value is smaller | Always use the z-test. It gives too many false positives in small samples | Engineering, recorded in SE-03 |
| D-05 | 2026-12-14 | Refuse A/B totals above 100,000,000 units | That is the largest size tested | No limit | Engineering, F-17 |
| D-06 | 2026-12-14 | Keep SciPy and Statsmodels out of the skill and use them only for checks | The skill must run without installing anything, and a check needs an independent reference | Depend on SciPy in the skill | Engineering, SE-07 |
| D-07 | 2026-12-14 | Report three test-quality figures separately: branch coverage, mutation score and hand-picked faults | Each answers a different question. The hand-picked faults are not a score | One combined figure | Product owner's instruction |
| D-08 | 2026-12-14 | Compare Claude without the skill, with v0.1.0 and with v0.2.0 in the pilot | It shows the effect of this release | The arms planned in SE-12, which would have isolated the reference index | Product owner's instruction |
| D-09 | 2026-12-14 | Fix the cases, protocol and a fingerprint of the answer key before the first pilot run | Nobody can adjust them afterwards without it being visible | Publish everything at the end | Engineering, SE-12 |
| D-10 | 2026-12-14 | Publish the pilot with its neutral result, and do not change the skill in response to it before the release | Tuning the skill to the 20 cases would make them useless for later comparisons | Improve the skill first and report the second run | Engineering, SE-12 |
| D-11 | 2026-12-14 | Publish nothing without explicit approval | Product owner's instruction | – | Product owner |
| D-12 | 2026-12-14 | Push both branches and open two pull requests after an audit. No merge and no release | CI can only run on GitHub | Keep the work local | Product owner |
| D-13 | 2026-12-14 | Use one approved wording for the pilot results, and treat the published cases as development cases only | The pilot is too small and too easy for a claim about accuracy | – | Product owner |
| D-14 | 2026-12-14 | Keep the v0.2.0-rc.1 packages as built from commit `340851c` | One version must not exist with two checksums. Later commits change documents and checks, not the skill | Rebuild rc.1 from each new commit | Engineering, following the instruction to preserve them |

## Open decisions

1. Whether F-19 and F-13 block the release, as the [release risk assessment](release-risk-assessment.md) recommends, and whether to build v0.2.0-rc.2.
2. Whether to accept the other open findings as documented limitations.
3. Whether to approve the design and budget in the [benchmark proposal](benchmark-proposal.md).
4. Whether to ask OpenStax for permission (D-02).
