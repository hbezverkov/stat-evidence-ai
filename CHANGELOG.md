# Changelog

Versions follow [Semantic Versioning](https://semver.org/). Every field of a v0.1.0 report keeps its name, meaning and value for the published examples.

## [0.2.0] - 2026-12-14

[Released on GitHub](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0) on 2026-12-14, with the tag `v0.2.0` on commit `a66fd90`. Dates are US Pacific time.

The calculator is the one of v0.2.0-rc.2. v0.2.0 contains everything listed under rc.1 and rc.2 below. New since rc.2:

### Changed
- The skill tells Claude which limits to state: one currency, different IDs for the same customer, wrong interpretations, high-stakes uses, and the implemented methods.
- The skill tells Claude how to describe a p-value. Before, Claude wrote that a result was "very unlikely to be chance", which a p-value does not show.
- The skill tells Claude to give all available results before it asks a question. In the installation test in claude.ai, the first reply was only a question (UAT-01).
- The skill tells Claude to calculate how a summary changes before saying so. In the same test, Claude wrote that a mean would change by a factor of 1,000; the right factor was 4.71 (UAT-02).
- The description of the skill has 190 characters instead of 274, because the help page of claude.ai allows 200.

### Added
- An [installation guide](docs/installation.md) and five [acceptance tests](evaluation/acceptance-v0.2.0/README.md) for claude.ai, with the [results](evaluation/acceptance-v0.2.0/results.md) and a [retest](evaluation/acceptance-v0.2.0/retest.md).
- One CI check, `Release Quality Gate`, that fails unless every mandatory job succeeded.
- [Release notes](docs/releases/v0.2.0.md) and a [backlog for v0.3.0](docs/backlog-v0.3.0.md).

## [0.2.0-rc.2] - not released

Second release candidate. It corrects four findings in rc.1 that could give a wrong or misread number.

### Fixed
- **Number formats (F-19).** `1.234` and `1,234` are no longer read in one way without asking. The amounts summary is withheld until `--number-format` gives the decimal mark.
- **Currency symbols and thousands separators (K-12, F-14).** `$60`, `$1,200.00`, `€1.234,56` and `($60.00)` are read. A cell with digits that cannot be read withholds the amounts summary. rc.1 left such amounts out, which lowered the mean.
- **Similar customer IDs (F-13).** IDs that differ only in letter case, leading zeros, a trailing `.0` or look-alike characters withhold the rates and the amounts summary. Nothing is merged.
- **Relative effect (F-20).** The report gives the percent change and the ratio of the rates as separate figures with their meaning, and says why they are undefined without successes in arm A.
- The CI jobs for the cross-checks on Python 3.12 installed Python 3.14. They now use the version in their name.

### Added
- `--number-format decimal_point`, `decimal_comma` or `mixed`, and `--distinct-ids`. Both record what the user confirmed.
- `amount_parsing`: how many amounts were read, missing, ambiguous, invalid or excluded, why, and whether this can affect the statistics.
- `customer_ids`: the comparison rule, identical copies, copies that differ only in surrounding spaces, and groups of similar IDs with their record numbers.
- `relative_effect`: `change_percent`, `rate_ratio`, their meaning, and a caution below 10 successes in arm A.
- Independent checks of number reading, ID comparison and the relative effect.
- A [targeted evaluation](evaluation/targeted-rc2/results.md) with 10 development cases for the new behaviour.

### Changed
- An amount with exactly three digits after a single point or comma, such as `12.500`, needs `--number-format`. rc.1 read `12.500` as 12.5.
- Amounts in Python notation, such as `1_000`, are no longer read.
- All fields of rc.1 reports keep their name and meaning. `relative_lift` stays a fraction.

### Known limits
- No interval is calculated for the percent change or the ratio (SE-16).
- Codes such as `60 USD` are not read, and `$` can stand for several currencies.
- Differences such as `A-1` and `A1`, spelling mistakes or letters from another alphabet are not detected in IDs.

## [0.2.0-rc.1] - not released

Replaced by rc.2. It was never released. Its known limits F-19, F-13 and F-20 below are corrected in rc.2.

### Fixed
- Outcome codes such as `Y`/`N` or `1`/`0` no longer distort the response rate. Rates are withheld until `--outcome-map` gives their meaning (SE-01).
- A/B tests above 10,000 units work, up to 100,000,000 units in total (SE-03, F-17).
- The amounts summary is withheld when customer IDs are missing or duplicated (SE-01).
- Claude no longer opens the OpenStax books, whose terms restrict use with generative AI (SE-04).
- The documents agree with the repository (SE-06).

### Added
- Newcombe 95% interval for the A/B difference (SE-02).
- A named significance test with the reason for choosing it, and a note when the interval and the test disagree (SE-03).
- Wilson 95% interval for every response rate, a mark on small groups, and a warning about comparing many groups (SE-08).
- `flagged_text`: the location of long or multi-line labels, which are shortened in the report (SE-09).
- `references/methods_index.json`: source, assumptions and a worked example for each method (SE-10).
- `--version`.
- Cross-checks, branch coverage and mutation testing in CI, with locked tools (SE-07).
- A script that builds and verifies the release packages (SE-13).
- A pilot with 20 cases and three arms, published with its failures and limits. It does not establish an accuracy gain (SE-12).
- Requirements, traceability matrix, release criteria, risk register and decision log.

### Known limits
- Amounts must use a decimal point. `1.234` is read as 1.234 without a warning, even if the file means 1,234. v0.1.0 does the same (F-19).
- Customer IDs that differ only in letter case count as different customers, without a warning (F-13).
- `relative_lift` is a fraction: 2.913 means 291% more, or 3.9 times (F-20).

### Changed
- The engine is split into modules under `scripts/statevidence`. `scripts/analyze.py` keeps its commands (SE-11).
- Labels longer than 60 characters are shortened in reports. v0.1.0 printed them in full (SE-09).

## [0.1.0] - 2026-12-14

First version: campaign audit, response rates with explicit denominators, comparison of two proportions, Claude skill, synthetic example and 32 tests. Its [validation report](docs/validation/v0.1.0-validation.md) lists the defects found later.
