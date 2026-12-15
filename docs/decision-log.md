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
| D-15 | 2026-12-14 | Build v0.2.0-rc.2. F-19, F-13, K-12 and F-20 must be corrected before a release | Reliability takes precedence over new features | Release with warnings in the documents only | Product owner |
| D-16 | 2026-12-14 | Accept the missing interval for the relative lift (SE-16) as a documented limitation | The interval for the difference is reported | Add the interval now | Product owner |
| D-17 | 2026-12-14 | Read each amount with both decimal marks and use it only if one value is possible. Nothing else decides, also not the other amounts in the column | A file can be mixed, and a wrong guess is off by a factor of 1,000 | Infer the format from the column, the currency symbol or the country | Engineering, following the product owner's instruction |
| D-18 | 2026-12-14 | Withhold the mean and median if one cell with digits cannot be read | Such a cell holds an amount, so leaving it out gives a mean that looks complete | Leave it out with a warning, as in rc.1 | Engineering, following the product owner's instruction |
| D-19 | 2026-12-14 | Withhold customer results when IDs differ only in letter case, leading zeros, a trailing `.0` or look-alike characters. Never merge. The user confirms each kind of difference with `--distinct-ids` | Only the user knows whether two IDs are one customer | Warn only, or merge automatically | Engineering, following the product owner's instruction |
| D-20 | 2026-12-14 | Add `relative_effect` and keep `relative_lift` unchanged | Earlier users may read the old field | Rename or rescale the old field | Engineering, R-11 |
| D-21 | 2026-12-14 | Test the new behaviour with 10 development cases inside the existing Claude plan, and do not change the skill in response to the result | No additional cost, and the published result describes the version that is released | Repeat the pilot | Product owner (scope); engineering (no change afterwards) |
| D-22 | 2026-12-14 | Approve the design of the independent benchmark in principle. Do not approve the first $65 or the 900 runs, and look for cheaper ways | Independent cases, blinded grading and a sound comparison matter more than size | Run the full proposal | Product owner |
| D-23 | 2026-12-14 | Build the rc.2 packages from the last commit of the pull request, after CI has passed, and add no commit afterwards | The rc.1 repository package lacked later documents and CI changes | Build before the last documents are written, as in D-14 | Product owner |
| D-24 | 2026-12-14 | Accept the remaining documented risks for v0.2.0, on the condition that skill and documents state five limits | They are acceptable for a first version, and more reliability work would delay new capabilities | Another round of corrections | Product owner |
| D-25 | 2026-12-14 | Merge pull requests with a merge commit, never squash or rebase | Keeps the validation findings and the history of the work | Squash | Product owner |
| D-26 | 2026-12-14 | Require one CI check, `Release Quality Gate`, that fails if any mandatory job fails or is skipped | Single jobs can be renamed or added without changing the branch rules | Require all 19 jobs by name | Product owner |
| D-27 | 2026-12-14 | Run CI once per commit of a pull request, and again after the merge to `main` | Two runs would report two checks with the same name. GitHub's documentation does not say how they are combined | Run on every push as well | Engineering |
| D-28 | 2026-12-14 | Run the installation test in claude.ai with the v0.2.0 package, not with rc.2 | The skill text has changed since rc.2, and the tested skill must be the released one | Test rc.2 | Engineering |
| D-29 | 2026-12-14 | Shorten the description of the skill from 274 to 190 characters | The help page of claude.ai allows 200. v0.1.0 was installed with 274, so the limit may not be enforced | Keep it | Engineering |
| D-30 | 2026-12-14 | After v0.2.0, work on new statistical methods for graduate business analytics. No paid benchmark | The focus moves from reliability to product capability | More reliability work | Product owner |
| D-31 | 2026-12-14 | Add one instruction to the skill on how to describe a p-value | Claude called results "very unlikely to be chance" in the targeted evaluation and in both rehearsals with a p-value. After the change, two of two repeats were right | Leave it for v0.3.0 | Engineering |
| D-32 | 2026-12-14 | Record the installation test as not passed (18 of 19) and correct UAT-01 and UAT-02 before the merge. The original criteria stay unchanged | The pass rule requires all criteria | Accept both findings as known limits | Product owner |
| D-33 | 2026-12-14 | Correct the skill text only, not the calculator | The calculator returned the rate and withheld only the amounts, as it should | Let the calculator report both means | Product owner (no engine change without a defect); engineering (cause) |
| D-34 | 2026-12-14 | Keep version 0.2.0 for the corrected package, and keep the tested package. The retest tells them apart by a sentence of the skill | v0.2.0 is not released, so this is a test build. A new version number would change the calculator | Version 0.2.1 or a third release candidate | Engineering |
| D-35 | 2026-12-14 | Repeat test 2 once, and run test 3 once as smoke test | Test 2 failed. Test 3 shows the likely side effect: a rate given although it should be held back | Repeat all five tests | Engineering, scope set by the product owner |
| D-36 | 2026-12-14 | Limit the developer's own check to two batches of three runs, planned in writing, each run once and reported | Repeating a test until it passes would prove nothing | No check before the retest, or more rounds | Engineering, following the product owner's instruction |
| D-37 | 2026-12-14 | Merge only after the corrected package is confirmed as installed. The first retest ran with the old package (checksum shown in claude.ai), so it does not count, and the corrected package is tested once | The sentence check was skipped, and both packages show version 0.2.0 | Merge on the reported behaviour alone | Product owner (condition); engineering (evidence) |
| D-38 | 2026-12-14 | Do not correct the sample size that Claude suggested without a calculation in test 3. Add it to SE-21 in v0.3.0 | v0.2.0 has no power calculation, and the finding does not block the release | Another correction round | Product owner |
| D-39 | 2026-12-14 | Order the backlog for v0.3.0 by ten topics, starting with CSV and Excel tables. Established packages may be proposed, but nothing is added or built yet | More value for users than another reliability round | The earlier order, with power before description and without packages | Product owner |
| D-40 | 2026-12-14 | Accept the retest of the corrected package, close UAT-01 and UAT-02, and merge pull request 2 with a merge commit. The first result of 18 of 19 stays in the record | Both tests passed with the installed package confirmed by checksum | Repeat all five tests | Product owner |
| D-41 | 2026-12-14 | Publish v0.2.0 as the latest stable release, with the annotated tag `v0.2.0` on the merge commit `a66fd90`. The [record](#publication-of-v020) below gives the details | All 12 [release gates](release-criteria.md) passed, CI passed on `main`, and the packages built from that commit contain the skill files tested in claude.ai | – | Product owner |
| D-42 | 2026-12-14 | Record the publication in a documentation-only pull request. The calculator, the skill, the release files and the tag stay unchanged. Next: presentation of the portfolio and new statistical methods from the [backlog for v0.3.0](backlog-v0.3.0.md) | v0.2.0 is released; no v0.3.0 work has started | – | Product owner |

## Publication of v0.2.0

| Item | Record |
|---|---|
| Release | [StatEvidence AI v0.2.0 — Statistical Reliability Foundation](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0), stable and marked as the latest release |
| Published | 2026-12-14 at 17:48 US Pacific time (2026-12-15 01:48 UTC), by the product owner's account after the product owner's approval |
| Tag | `v0.2.0`, an annotated tag (object `00ac97a`) |
| Approved release commit | [`a66fd90d565ba9d5ce3233095fb4ad7a857d3cd1`](https://github.com/hbezverkov/stat-evidence-ai/commit/a66fd90d565ba9d5ce3233095fb4ad7a857d3cd1), the merge commit of pull request 2 |
| CI on that commit | [20 of 20 checks passed](https://github.com/hbezverkov/stat-evidence-ai/actions/runs/49438287956), including `Release Quality Gate`, before the tag was created |
| Release gates | [All 12 passed](release-criteria.md). Gate 12 passed after a correction and a retest |
| `statistical-evidence-skill-v0.2.0.zip` | 69,748 bytes, SHA-256 `ea6a10048bfeef52201b30e061729494e28c19bc6e5afd982be7019bcbc5dbb8` |
| `stat-evidence-ai-v0.2.0.zip` | 890,639 bytes, SHA-256 `9190d8bef79881c7cfea495ed99bde4ebad9aa90e218d2f6c7e6032680a3dffc` |
| `SHA256SUMS.txt` | 198 bytes, SHA-256 `3f98de10061be7f8106627be45184f22b537c716bd2d0302db67a41d42755cd3` |

**Checks after publication.** All three files were downloaded from the release without signing in. Each is identical to the file built from the release commit, and GitHub's own checksum of each file agrees. `sha256sum -c SHA256SUMS.txt` passes for both ZIP files. The 15 files of the skill ZIP are identical, byte for byte, to the package that passed the [retest](../evaluation/acceptance-v0.2.0/retest.md#record) in claude.ai, and its `SKILL.md` has the checksum `3bcc4e39…` confirmed there. All 13 links in the release text open. The packages were also built three times from the release commit, with identical results. The rc.1, rc.2 and acceptance-test packages are kept unchanged.

## Open decisions

1. The scope of v0.3.0 and whether the calculator may use SciPy, statsmodels and openpyxl; see the [backlog](backlog-v0.3.0.md#decisions-for-the-product-owner).
2. Whether to run the smaller benchmark in the [benchmark proposal](benchmark-proposal.md#lower-cost-design) and who writes its cases.
3. Whether to ask OpenStax for permission (D-02).

Closed: whether to publish v0.2.0, with its tag and GitHub release (D-41).
