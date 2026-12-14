# Changelog

Versions follow [Semantic Versioning](https://semver.org/). Every field of a v0.1.0 report keeps its name, meaning and value for the published examples.

## [0.2.0-rc.1] - not released

Release candidate for review. It has not been published.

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
