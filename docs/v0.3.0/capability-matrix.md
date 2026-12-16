# Capability matrix: v0.3.0

Prepared 2026-12-15 for milestone M0 and updated at the end of M1, in M2 and in M3. **Status: planning record.** It describes 30 capabilities of a general statistical engine: the 28 of M0, and XML and JSON reading (C-29, C-30), added as optional extensions of M1 and approved at the M2 closure as planned extensions (D-92). At the closure verification, eleven commercial use cases were added as a [backlog](#commercial-use-cases-backlog) (D-110); they are not capabilities of any milestone yet. Most capabilities are planned, not built. The status words are defined in the [overview](README.md#status-words).

Each capability has the same 14 attributes. Priorities follow the [backlog of 2026-12-14](../backlog-v0.3.0.md#priorities): P0 makes v0.3.0, P1 belongs in v0.3.0 but may move, P2 comes later. Complexity is an estimate: S is under half a day, M about a day, L several days, XL more than a week. **Commercial relevance is a hypothesis.** No customers were interviewed, and there is no market, adoption or willingness-to-pay data.

References are limited to pages whose titles were checked online on 2026-12-14 or 2026-12-15. "Title checked" means that only the title in the table of contents was seen; the page must be read before a method is built on it. Where no source was found, the entry says so. OpenStax books are never used as a source for Claude, because their terms restrict use with generative AI ([D-02](../decision-log.md)).

## Summary and recommended scope

| ID | Capability | Now, on this branch | Priority | Complexity | Recommendation |
|---|---|---|---|---|---|
| C-01 | CSV ingestion | Implemented and tested | P0 | L | v0.3.0, milestone M1 |
| C-02 | Excel ingestion | Implemented and tested: one `.xlsx` worksheet, with the optional packages of decision A | P0 | L | v0.3.0, M1 |
| C-03 | Data quality auditing | Implemented and tested | P0 | L | v0.3.0, M1 |
| C-04 | Missing data assessment | Implemented and tested (reporting only) | P0 | S | v0.3.0, M1. Imputation is not planned |
| C-05 | Variable type identification | Value kinds and roles declared by the user implemented and tested | P0 | M | v0.3.0, M1 |
| C-06 | Exploratory data analysis | Implemented and tested in M2: `explore` with declared roles, missing values by kind, duplicates, constant columns, potential outliers flagged and never removed, groups of a declared column (up to 50) | P0 | M | v0.3.0, M2 |
| C-07 | Descriptive statistics | Implemented and tested in M2: summaries of measurements, with every convention named, and of categories ([method registry](method-registry.md#implemented-and-tested-in-m2-not-released)) | P0 | S | v0.3.0, M2 |
| C-08 | Probability distributions | Implemented and tested in M2: normal, t, chi-square, F and binomial, in the standard library ([SciPy assessment](architecture.md#scipy-for-distributions)). Poisson is deferred unless an approved method needs it (D-93; backlog SE-50) | P0 | M | v0.3.0, M2, as a [stretch capability](#stretch-capabilities) since decision F |
| C-09 | Sampling distributions | Planned | P1 | S | Explanations in v0.3.0; no separate command |
| C-10 | Point estimation | Implemented, tested and validated in M3, not released: the mean, the difference of two means, the mean paired difference and a proportion, each with its interval; a standard error for the means, not for a proportion, whose Wilson interval needs none ([method registry](method-registry.md#implemented-tested-and-validated-in-m3-not-released)) | P0 | S | v0.3.0, M3 |
| C-11 | Confidence intervals | Wilson and Newcombe released in v0.2.0. In M3, implemented, tested and validated, not released: t intervals for one mean, two means (Welch) and paired means, and the Wilson interval at any level and one-sided ([method registry](method-registry.md#implemented-tested-and-validated-in-m3-not-released)). Exact (Clopper–Pearson) intervals and intervals for a ratio are not built (S4, S5, not approved) | P0 | M | v0.3.0, M3 |
| C-12 | One-sample tests | In M3, not released: the one-sample t test and the exact binomial and score tests for one proportion are implemented, tested and validated; the Bonferroni adjustment, the user's option, is implemented and tested ([method registry](method-registry.md#implemented-tested-and-validated-in-m3-not-released)) | P0 | M | v0.3.0, M3 |
| C-13 | Independent two-sample tests | Two proportions released in v0.2.0. Welch's t test for two means implemented, tested and validated in M3, not released ([method registry](method-registry.md#implemented-tested-and-validated-in-m3-not-released)). The pooled-variance test is not built (S1, not approved) | P0 | M | v0.3.0, M3 |
| C-14 | Paired tests | Implemented, tested and validated in M3, not released: paired t test and interval, on pairs of one record ([method registry](method-registry.md#implemented-tested-and-validated-in-m3-not-released)) | P0 | S | v0.3.0, M3 |
| C-15 | Proportion tests | Two proportions released in v0.2.0. One proportion implemented, tested and validated in M3, not released ([method registry](method-registry.md#implemented-tested-and-validated-in-m3-not-released)) | P0 | S | v0.3.0, M3 |
| C-16 | Chi-square tests | Planned | P1 | M | After v0.3.0 if M3 runs late |
| C-17 | ANOVA | Planned | P2 | M | Defer to v0.4.0 |
| C-18 | Nonparametric tests | Planned; no source found yet | P2 | M | Defer to v0.4.0 |
| C-19 | Pearson and Spearman correlation | Planned | P1 | S | After v0.3.0 if M3 runs late |
| C-20 | Simple linear regression | Planned | P1 | M | After v0.3.0 if M3 runs late |
| C-21 | Multiple linear regression | Planned | P2 | L | Defer to v0.4.0 |
| C-22 | Sample size determination | Planned | P0 | M | v0.3.0, M4 |
| C-23 | Power analysis | Planned | P0 | M | v0.3.0, M4 |
| C-24 | Visualizations | Planned | P2 | L | Defer. The engine may return chart data earlier |
| C-25 | Method selection | Planned | P1 | M | v0.3.0 for the methods it contains, M5 |
| C-26 | Assumption checking | Partly in v0.2.0 (independence must be stated). In M3, not released: every inference result lists its assumptions with what the engine checked and what the user confirmed (E7, D-120) | P0 | M | Part of every method in M2 to M4 |
| C-27 | Interpretation and limitations | Partly in v0.2.0 (fixed limitations, skill text). In M3, not released: each inference result has an interpretation that applies the four rules of the M3 approval, and its limitations; not evaluated with Claude | P0 | M | Part of every method; evaluated separately |
| C-28 | Academic reference traceability | Released in v0.2.0 for 4 methods; entries for 4 M2 methods and 6 M3 methods are not released | P0 | S | An entry for every new method |
| C-29 | XML ingestion | Approved as a planned extension (D-92); not built | P2 | L | Milestone M3X proposed after M3 and before the release; [scope](xml-json-ingestion-assessment.md#approved-scope-and-proposed-milestone) |
| C-30 | JSON ingestion | Approved as a planned extension (D-92); not built | P2 | M | Milestone M3X proposed after M3 and before the release; [scope](xml-json-ingestion-assessment.md#approved-scope-and-proposed-milestone) |

**Recommended v0.3.0 scope (M0):** C-01 to C-15, C-22, C-23 and C-25 to C-28, with C-02 limited by decision A. **Recommended deferrals:** C-16, C-19 and C-20 move to v0.3.x or v0.4.0 if M3 is late; C-17, C-18, C-21 and C-24 go to v0.4.0 or later. The reason is risk, not value. Each method needs an independent reference, an assumption list and a reference entry before release, so fewer methods with full evidence are worth more than many without it.

**Decision F (2026-12-15).** The 21 recommended capabilities are a maximum, not a commitment, and the product owner set their order. Advanced capabilities may move to later releases.

## Minimum viable scope

The ten priorities of decision F, in their order. v0.3.0 is not released without them.

| Priority | Capabilities | Status at the end of M1 |
|---|---|---|
| 1. CSV and Excel ingestion | C-01, C-02 | Implemented and tested |
| 2. Data quality | C-03, C-04, C-05 | Implemented and tested |
| 3. Exploratory data analysis | C-06 | Implemented and tested (M2) |
| 4. Descriptive statistics | C-07 | Implemented and tested (M2) |
| 5. Confidence intervals | C-10, C-11 | Wilson and Newcombe released in v0.2.0; t intervals and the Wilson interval at any level implemented, tested and validated in M3, not released |
| 6. Hypothesis testing | C-12 to C-15 | Two proportions released in v0.2.0; t tests for one, two and paired means and tests for one proportion implemented, tested and validated in M3, not released |
| 7. Method selection | C-25 | Planned |
| 8. Assumption assessment | C-26 | Partly in v0.2.0 |
| 9. Structured evidence and reporting | C-27 and the contracts of ADR-02 | Data quality contract and schemas implemented and tested; method results planned |
| 10. Academic reference traceability | C-28 | Released in v0.2.0 for 4 methods |

## Stretch capabilities

These may be in v0.3.0 if the minimum is finished with its evidence; otherwise they move to a later release:

- Within the 21 recommended: probability distributions (C-08), sampling distributions (C-09), sample size determination (C-22) and power analysis (C-23).
- Proposed for deferral in M0: chi-square tests, correlation and simple linear regression (C-16, C-19, C-20); ANOVA, nonparametric tests, multiple regression and visualizations (C-17, C-18, C-21, C-24).
- XML and JSON reading (C-29, C-30): approved at the M2 closure as planned extensions (D-92), for a milestone after M3 that is still subject to an effort review.

## Gap analysis

v0.2.0 reads one file layout (campaign files) and computes two kinds of result: one proportion with its interval, and the difference between two independent proportions. The gaps, grouped by layer:

| Layer | v0.2.0 | Gap for a general engine | Closed by |
|---|---|---|---|
| Ingestion | Campaign CSV with fixed columns | Any CSV; Excel; encodings and delimiters | C-01, C-02 (M1, done); XML and JSON assessed (C-29, C-30) |
| Validation | Missing values, IDs and amounts of the campaign columns | Every column of any table, reported without changing it | C-03, C-04, C-05 (M1, done) |
| Computation | 4 methods for proportions | Descriptive statistics, distributions, averages, power | C-06 to C-15, C-22, C-23 |
| Method selection | None; Claude chooses with the skill text | Rules that map a question and data to a method | C-25 |
| Assumptions | Independence stated by the user | A checked and an unchecked list for every method | C-26 |
| References | Index of 4 methods | An entry for every method | C-28 |
| Reporting | Two JSON outputs without a version number | Versioned contracts for every output | [ADR-02](architecture.md#adr-02-versioned-output-contracts) |
| Integration | Command line inside the skill | An interface for an API, a website or another AI provider | [ADR-15](architecture.md#adr-15-a-provider-independent-application-interface) (M1, done); API and website not started |

## Commercial use cases (backlog)

Added at the closure verification on 2026-12-15 at the product owner's request (D-110). **This is a backlog, not a plan: none of these use cases is added to M3**, which keeps its proposed essential scope (E1 to E11, [M3 scope](m3-scope-proposal.md)). Where a use case overlaps M3, it is only through items already proposed there. Commercial relevance is a hypothesis: no customer was interviewed. Effort is not estimated here; each use case needs its own proposal before a milestone takes it.

**Kept in the backlog on 2026-12-16 (D-113):** JSON and XML ingestion, multiple-comparison methods beyond Bonferroni, process capability and stability, instrument precision and bias, stratified analysis, regression diagnostics, extrapolation safeguards, manufacturing quality analytics and advanced reliability analysis. JSON stays the first ingestion extension after M3. Instrument bias and advanced reliability analysis have no entry below yet.

**Sources.** No source was checked for these use cases. Before any is built, its methods need sources checked as for the other capabilities, read by a person (V3-R-20). OpenStax books are not used ([D-02](../decision-log.md)).

**Development tests and comparative evaluation stay separate.** The data that verify a method are development data: synthetic, written by the project with a fixed seed, and published. A dataset for a comparative evaluation, such as Claude with and without the skill, must come from authors who did not build the method, with a hidden answer key, as the [benchmark proposal](../benchmark-proposal.md) requires, and is never used to develop or tune the engine or the skill. Published cases are development cases only (D-13).

| ID | Use case | Related capabilities | Proposed milestone | In M3? |
|---|---|---|---|---|
| U-01 | Independent group mean comparisons | C-13, C-17, C-18 | M3 for two groups (E3, E6); more than two groups after v0.3.0 | Two groups, as already proposed |
| U-02 | Process capability, Cp and Cpk | C-07, C-08 | A quality analytics milestone after v0.3.0, after U-03 | No |
| U-03 | Process stability | C-06, C-07 | The same quality analytics milestone | No |
| U-04 | Multiple hypothesis testing and false discovery control | C-12 to C-15 | Count and Bonferroni in M3 (E10); Holm as stretch S3; false discovery rate after v0.3.0 | Count and Bonferroni, as already proposed |
| U-05 | A/B conversion analysis | C-11, C-13, C-15, C-22, C-23 | Core released in v0.2.0; sample size and power in M4 | No new work |
| U-06 | Stratified process comparisons | C-13, C-15, C-16, C-21 | After v0.3.0, with C-16 and C-21 | No |
| U-07 | Simpson's paradox detection | C-06, U-06 | After v0.3.0, with U-06 | No |
| U-08 | Regression diagnostics | C-20, C-21 | With C-20 and C-21, after v0.3.0 | No |
| U-09 | Extrapolation warnings | C-20, C-21 | Part of every regression result, with U-08 | No |
| U-10 | Instrument precision and variability | C-08, C-17, C-29 | The quality analytics milestone, after ANOVA (C-17) | No |
| U-11 | Manufacturing quality analytics | U-02, U-03, U-06, U-10 | A later product milestone that combines them | No |

### U-01 Independent group mean comparisons

| Attribute | Entry |
|---|---|
| Customer problem | "Did average order value, cycle time or yield differ between two independent groups, such as stores, lines or suppliers?" |
| Required methods | Welch's t test and interval for the difference (E3), the difference on the data's scale (E6); the pooled t test only when the user states equal variances (S1); for more than two groups, one-way ANOVA (C-17); a rank-based test when the data are small and skewed (C-18) |
| Assumptions | Independent units within and between groups; groups defined before the data were seen; an approximately normal mean in each group, which needs care with small or skewed groups |
| Potentially misleading conclusions | A small p-value read as a large or important difference; a large p-value read as no difference; groups that differ in mix, such as product types; outliers that drive a mean; the same customer in both groups |
| Verification requirements | Worked examples of a checked source; a second implementation on random cases; t quantiles at fractional degrees of freedom added to the validation grid first (D-91); hand-made faults and mutation analysis |
| Commercial relevance | High (hypothesis): the most common comparison in business data |
| Proposed milestone | M3 for two groups, as already proposed; more than two groups after v0.3.0 |

### U-02 Process capability, Cp and Cpk

| Attribute | Entry |
|---|---|
| Customer problem | "Can this process meet its specification limits, and how often will it make parts outside them?" |
| Required methods | Cp and Cpk from the within-subgroup standard deviation; Pp and Ppk from the overall standard deviation, kept apart; intervals for Cpk; the expected fraction outside the limits under a stated distribution; one-sided limits |
| Assumptions | The process is stable (U-03 first); the specification limits come from the user, never from the data; rational subgroups; a distribution, usually normal, for the expected fraction outside; a measurement system good enough (U-10) |
| Potentially misleading conclusions | Capability computed on an unstable process; Cpk confused with Ppk; a point estimate from few values reported without its interval; a fraction outside the limits from a normal model on skewed data; specification limits confused with control limits |
| Verification requirements | Worked examples of a checked source; a second implementation; simulated normal data with known Cp and Cpk to check the intervals' coverage |
| Commercial relevance | High in manufacturing (hypothesis) |
| Proposed milestone | A quality analytics milestone after v0.3.0, after U-03 |

### U-03 Process stability

| Attribute | Entry |
|---|---|
| Customer problem | "Is the process stable over time, or did something change, and when?" |
| Required methods | Shewhart control charts: individuals and moving range, means with ranges or standard deviations of subgroups, and charts for proportions and counts of defects; limits from the within-subgroup variation; optional run rules |
| Assumptions | A declared time order, which needs a new column role; rational subgroups; independence over time, since autocorrelation raises false signals; limits computed from a stable base period |
| Potentially misleading conclusions | Limits from the overall standard deviation, which are too wide; specification limits used as control limits; many run rules giving false alarms; "in control" read as "capable" or "good" |
| Verification requirements | Control-chart constants checked against an independent source and computed values; worked examples; simulated stable data to check the false alarm rate |
| Commercial relevance | High in manufacturing and operations (hypothesis) |
| Proposed milestone | The quality analytics milestone after v0.3.0 |

### U-04 Multiple hypothesis testing and false discovery control

| Attribute | Entry |
|---|---|
| Customer problem | "We compared twenty segments or metrics. Which differences can we trust?" |
| Required methods | A count of the tests in a request (E10); Bonferroni (E10) and Holm (S3) for the family-wise error rate; Benjamini–Hochberg for the false discovery rate; adjusted p-values with the family named |
| Assumptions | The family of tests is defined before the results are seen; every test made is reported, not only the selected ones; Benjamini–Hochberg needs independence or positive dependence between tests |
| Potentially misleading conclusions | Adjusting only the tests shown; a family chosen after the results; a false discovery rate read as the error of each test; "not significant after adjustment" read as no effect; analyses tried and dropped, which no count can see |
| Verification requirements | Small cases computed by hand; worked examples of a checked source; a second implementation; simulated families to check the error rates |
| Commercial relevance | Medium to high in marketing and product analytics (hypothesis) |
| Proposed milestone | Count and Bonferroni in M3 as proposed; Holm as stretch S3; the false discovery rate after v0.3.0 |

### U-05 A/B conversion analysis

| Attribute | Entry |
|---|---|
| Customer problem | "Did version B convert better than A, by how much, and is that enough to act on?" |
| Required methods | Released in v0.2.0: the difference of two independent proportions with its interval, Fisher's exact and the pooled z test, Wilson intervals, the relative effect without an interval. Later: the interval of a ratio (S5), sample size and power (M4), a check that the split between versions is as intended (C-16) |
| Assumptions | Random assignment; one unit per user; a fixed definition and window of conversion; a stopping rule fixed in advance |
| Potentially misleading conclusions | Stopping when the result looks significant; many metrics or segments (U-04); a novelty effect; a split different from the one intended; sessions counted instead of users; percentage points confused with relative change |
| Verification requirements | The verification of v0.2.0 for the released methods; simulation for power (M4); a second implementation for the check of the split |
| Commercial relevance | High (hypothesis); its core is the released product |
| Proposed milestone | Core released in v0.2.0; sample size and power in M4; the check of the split with C-16 |

### U-06 Stratified process comparisons

| Attribute | Entry |
|---|---|
| Customer problem | "Is line B better than line A once product type, shift or site is taken into account?" |
| Required methods | Differences within each stratum; a combined estimate across strata, such as Mantel–Haenszel for proportions or weighted means; a test of whether the strata differ in effect; regression with stratum terms (C-21) |
| Assumptions | Strata declared before the analysis; enough records in each stratum; one common effect, if one combined estimate is reported; the stratum not caused by the comparison itself |
| Potentially misleading conclusions | One combined estimate over strata whose effects differ; strata chosen after looking; sparse strata; adjusting for a variable that the comparison changes |
| Verification requirements | Worked examples of a checked source; a second implementation; synthetic data with a known answer |
| Commercial relevance | Medium to high in manufacturing and operations (hypothesis) |
| Proposed milestone | After v0.3.0, with C-16 and C-21 |

### U-07 Simpson's paradox detection

| Attribute | Entry |
|---|---|
| Customer problem | "Does the overall comparison reverse, or vanish, inside subgroups?" |
| Required methods | The overall difference beside the difference within each level of a declared column; a flag when the sign reverses; the mix of each group across the levels (U-06) |
| Assumptions | The stratifying column is declared by the user and is not an effect of the comparison; strata large enough that a reversal is not noise; the flag describes, it does not explain causes |
| Potentially misleading conclusions | A reversal within noisy strata called a paradox; reversals found by searching many columns; a choice between the overall and the stratified answer, which needs knowledge of causes that the engine does not have |
| Verification requirements | Synthetic datasets written by the project with and without a reversal; a check that no flag appears when the strata agree |
| Commercial relevance | Medium (hypothesis); a guardrail that fits the product's focus on evidence |
| Proposed milestone | After v0.3.0, with U-06 |

### U-08 Regression diagnostics

| Attribute | Entry |
|---|---|
| Customer problem | "Can I trust this regression line, and which points drive it?" |
| Required methods | Residuals against fitted values; residual normality; leverage and Cook's distance; variance inflation factors for several predictors; residual autocorrelation for ordered data; a check of constant variance |
| Assumptions | Linearity, independence, constant variance, and normal residuals for small-sample inference |
| Potentially misleading conclusions | A high R² read as cause or as good prediction; diagnostics that pass read as a correct model; influential points; omitted variables; predictions beyond the data (U-09) |
| Verification requirements | Certified reference datasets with published values, once a source is checked; a second implementation; constructed cases with a known influential point |
| Commercial relevance | Medium to high (hypothesis) |
| Proposed milestone | With C-20 and C-21, after v0.3.0 |

### U-09 Extrapolation warnings

| Attribute | Entry |
|---|---|
| Customer problem | "Is this prediction outside the data the model was fitted on?" |
| Required methods | Each predictor's value compared with its fitted range; for several predictors, the leverage of the new point compared with that of the data, to find points inside each range but outside their joint region; prediction intervals |
| Assumptions | None can be checked from the data: whether the relationship holds beyond the data is unknown, so the warning reports the absence of evidence |
| Potentially misleading conclusions | No warning read as "safe"; trends extended into the future; ranges checked one predictor at a time, which miss joint extrapolation |
| Verification requirements | Constructed points inside and outside the ranges and the joint region |
| Commercial relevance | Medium (hypothesis); a guardrail that costs little once regression exists |
| Proposed milestone | Part of every regression result, with U-08 |

### U-10 Instrument precision and variability

| Attribute | Entry |
|---|---|
| Customer problem | "Is my instrument precise enough to tell good parts from bad, and how much of the variation is the measurement?" |
| Required methods | The precision of repeated measurements with chi-square intervals (C-08); repeatability and reproducibility from a crossed design by analysis of variance; variance components; bias and linearity studies; the instrument's resolution |
| Assumptions | A designed study: parts that span the process, several operators, repeats in random order; crossed or nested design declared; normality for the intervals of variances; units of measurement kept as recorded (D-104) |
| Potentially misleading conclusions | Rule-of-thumb thresholds treated as universal; parts that do not span the process, which distort the ratios; a nested study analysed as crossed; a negative variance component set to zero silently, which the engine must report instead |
| Verification requirements | Worked examples of a checked source; a second implementation of the variance components; simulated designs with known components |
| Commercial relevance | High in manufacturing and laboratories (hypothesis); it connects to instrument data in XML |
| Proposed milestone | The quality analytics milestone, after ANOVA (C-17); data from instruments after the XML extension |

### U-11 Manufacturing quality analytics

| Attribute | Entry |
|---|---|
| Customer problem | "Give me a quality report for this production data: stability, capability and defects, by line and shift." |
| Required methods | U-02, U-03, U-06 and U-10 together; a frequency table of defect categories, which M2's exploration already gives; defect rates per unit with intervals, which need the Poisson distribution (S7, deferred) |
| Assumptions | Those of each part; time order, subgroups, specification limits and units declared by the user |
| Potentially misleading conclusions | Many charts and tests read without regard to multiplicity (U-04); capability before stability; specification limits taken as control limits; lines combined in a way that hides differences (U-07) |
| Verification requirements | Each part verified alone; end-to-end synthetic datasets with known answers; the independent human review (D-105) before any commercial use |
| Commercial relevance | High (hypothesis): what a manufacturing buyer would evaluate. No such buyer was interviewed |
| Proposed milestone | A later product milestone that combines the parts once each exists; not a milestone of its own |

## C-01 CSV ingestion

| Attribute | Entry |
|---|---|
| User problem | "I have a CSV export from a system. Can the calculator read it as it is?" v0.2.0 reads only campaign files. |
| Existing functionality | v0.2.0 reads UTF-8 campaign files with the columns it requires (`campaign_file.py`). |
| Proposed functionality | Read any delimited text file: comma, semicolon, tab or pipe. Detect UTF-8 and byte order marks; any other encoding is declared by the user. Detect the delimiter only when exactly one fits; otherwise ask. Keep every cell as written. |
| Required inputs | A file path. Optional user decisions: encoding, delimiter. |
| Expected outputs | The [data quality report](data-quality-report.md): format, encoding, delimiter and how each was found, records, columns, blank lines. |
| Assumptions | Record 1 is the header. A record ends at a line break outside quotes. |
| Applicable reference | [RFC 4180](https://www.rfc-editor.org/rfc/rfc4180), the informational description of the CSV format (October 2005). Real files depart from it, for example with semicolons. |
| Dependencies | Python standard library (`csv`, `codecs`). |
| Edge cases | Single column with commas inside cells; semicolons with decimal commas; quoted line breaks; CR, LF and CRLF line ends; no final line break; blank lines; byte order marks; UTF-16 without a mark; ragged records. |
| Failure modes | Unclosed quote, text after a closing quote, unknown encoding, NUL bytes, two possible delimiters, too many columns, records or cells. Each is reported with a code, never guessed. |
| Independent verification | Generated tables written with Python's `csv.writer` in four delimiters and three encodings must give identical profiles (`test_data_quality_properties.py`); hand-written files with known structure; random bytes and random text never crash. |
| Product priority | P0 |
| Implementation complexity | L. Done on this branch. |
| Commercial relevance | High (hypothesis). Every later analysis starts with a file. |

## C-02 Excel ingestion

| Attribute | Entry |
|---|---|
| User problem | "Finance sent a workbook. Do I have to convert it myself?" |
| Existing functionality | v0.2.0 reads CSV only. On this branch: one worksheet of an `.xlsx` workbook is read with openpyxl and defusedxml, optional packages chosen by [decision A](README.md#decisions-of-the-product-owner) ([ADR-11](architecture.md#adr-11-read-xlsx-worksheets-with-openpyxl-as-an-optional-package)). Without them, workbooks are refused with advice. |
| Proposed functionality | Read the values the workbook stores, with their kinds; never run a formula or macro, never open a link; report formulas, saved results, merged cells, hidden rows and columns, and differences between shown and stored values. The user chooses the worksheet and the header row. |
| Required inputs | A file path or its content. Options: `--sheet`, `--header-row`. |
| Expected outputs | The data quality report, with the `workbook` section and the findings described in the [report](data-quality-report.md#read-workbooks). |
| Assumptions | A workbook is a ZIP archive with `xl/workbook.xml`. `.xls` and password-protected files use another container and are refused. |
| Applicable reference | [openpyxl documentation](https://openpyxl.readthedocs.io/en/stable/index.html): by default it does not guard against XML bombs and advises `defusedxml`. [Python XML vulnerabilities](https://docs.python.org/3/library/xml.html#xml-vulnerabilities): older Expat versions are vulnerable to entity expansion and large tokens. |
| Dependencies | Inspection: standard library `zipfile`. Reading: openpyxl 3.1.5, et-xmlfile 2.0.0 and defusedxml 0.7.1, optional and pinned with hashes. |
| Edge cases | Hidden sheets, rows and columns; formulas without stored results; dates stored as numbers; numbers stored as text; merged cells; several header rows. |
| Failure modes | Archive bombs (refused by declared size and ratio before reading); damaged archives; `.xlsm` with macros (reported, never run); OpenDocument and other ZIP files (refused as unsupported). |
| Independent verification | Workbooks written by hand from their XML parts with known values (`tests/workbook_files.py`); openpyxl's cells compared with a separate scan of the worksheet ([ADR-12](architecture.md#adr-12-check-openpyxl-against-a-separate-scan-of-the-worksheet)); adversarial files for every limit ([security verification](security-verification.md)). |
| Product priority | P0 |
| Implementation complexity | L. Done on this branch: inspection, reading and the limits of ADR-13. |
| Commercial relevance | High (hypothesis). Business data often arrives as workbooks. |

## C-03 Data quality auditing

| Attribute | Entry |
|---|---|
| User problem | "Is this file fit to analyse, and what should I check first?" |
| Existing functionality | v0.2.0 audits campaign files: missing values, duplicate IDs, amounts and outcome codes of fixed columns. |
| Proposed functionality | The `profile` command: findings in three severities (decision, review, info), a status (`ok`, `review`, `decision_required`, `rejected`), and for each finding a count, the first locations, a message and a resolution. Formula-like cells, hidden characters, long text and possible personal data are reported. |
| Required inputs | A file; optional decisions (encoding, delimiter, number format, date order, key columns). |
| Expected outputs | A JSON report with contract `data_quality` 1.0.0 that repeats no cell values. |
| Assumptions | The user, not the calculator, decides what an ambiguous value means. |
| Applicable reference | [OWASP CSV Injection](https://owasp.org/www-community/attacks/CSV_Injection) for formula-like cells. No statistics textbook source was used. |
| Dependencies | C-01, C-04, C-05. |
| Edge cases | Empty file, header only, every cell blank, one column, 1,000 columns, identical records, records identical after trimming. |
| Failure modes | A finding is missed (false negative) or a correct value is flagged (false positive). Both are possible for personal data, which is pattern-based. |
| Independent verification | Counts compared with counts computed independently in the tests from generated tables; 101 hand-picked faults, of which 28 target this layer, are all detected; mutation testing. |
| Product priority | P0 |
| Implementation complexity | L. Done on this branch. |
| Commercial relevance | High (hypothesis). Useful on its own, before any statistics. |

## C-04 Missing data assessment

| Attribute | Entry |
|---|---|
| User problem | "How much is missing, where, and does it matter?" |
| Existing functionality | v0.2.0 counts missing amounts and outcomes in campaign files and never treats a blank amount as zero. |
| Proposed functionality | For every column: blank cells, cells with only spaces, possible missing-value codes (such as `NA`, `-`, `?`) listed as written, and spreadsheet errors. Codes are reported but counted as values, because `NA` can be a real value. Later methods state how many values they used and why others were left out. |
| Required inputs | A table. Later: the user's list of missing-value codes per column. |
| Expected outputs | Counts per column and the first record numbers; findings `blank_cells`, `whitespace_only_cells`, `possible_missing_codes`, `spreadsheet_errors`. |
| Assumptions | None about why values are missing. Whether data are missing at random cannot be told from the file. |
| Applicable reference | No source checked yet. A source on missing-data mechanisms is needed before any method adjusts for them. |
| Dependencies | C-01, C-05. |
| Edge cases | `NA` as a region code; `-` as a value; `.` as SAS-style missing; `#N/A` from Excel; non-breaking spaces. |
| Failure modes | A missing code not in the list is counted as text; the report shows it as a mixed-kind column. |
| Independent verification | Generated tables with known blanks; `blank` counts checked against an independent count in the tests. |
| Product priority | P0 |
| Implementation complexity | S. Done on this branch. |
| Commercial relevance | Medium (hypothesis). Expected by analysts; not a reason to choose a product. |

## C-05 Variable type identification

| Attribute | Entry |
|---|---|
| User problem | "Which columns are numbers, dates, categories or IDs?" |
| Existing functionality | v0.2.0 reads amounts with explicit number formats and compares IDs as text. |
| Proposed functionality | Observed value kinds per column: number, percent, date, date with time, yes/no, text, and the problem kinds (ambiguous number format, ambiguous date order, two-digit year, impossible date, non-finite number). The **role** of a column (measurement, category, ID, outcome) is declared by the user, never guessed (SE-17). |
| Required inputs | A table; optional number format and date order. |
| Expected outputs | `value_kinds`, `kind_summary`, `number_formats`, `date_orders`, `leading_zeros` per column. |
| Assumptions | A value that can be read in two ways stays ambiguous until the user decides. |
| Applicable reference | Introduction to Modern Statistics 2e, [chapter 1 Hello data](https://openintrostat.github.io/ims/data-hello.html) (title checked). |
| Dependencies | The amount rules of v0.2.0 (`amounts.py`). |
| Edge cases | `1.234` and `1,234`; `05/03/2024`; `007` as an ID; `1e999`; `12%`; `€12`; `2024-02-30`. |
| Failure modes | A numeric code read as a number (reported as `leading_zeros`, never converted); a date column with mixed orders. |
| Independent verification | Table-driven tests of every kind, including impossible dates checked by the standard library calendar; property tests that every cell is counted once. |
| Product priority | P0 |
| Implementation complexity | M. Kinds and declared roles done on this branch (`--role`, `column_roles.py`). |
| Commercial relevance | Medium (hypothesis). |

## C-06 Exploratory data analysis

| Attribute | Entry |
|---|---|
| User problem | "What is in this table, and what should I look at?" |
| Existing functionality | None beyond the campaign audit. |
| Proposed functionality | A table summary built on C-03 and C-07: per column its kind, missing values, distinct values, a numeric summary or category counts, and possible outliers by a stated rule. No conclusions; patterns are marked as reasons to look closer. |
| Required inputs | A table and the columns to include. |
| Expected outputs | A JSON summary per column; chart-ready data such as histogram bins (see C-24). |
| Assumptions | Exploration generates questions; it does not test them. |
| Applicable reference | NIST/SEMATECH e-Handbook [1.1.1 What is EDA?](https://www.itl.nist.gov/div898/handbook/eda/section1/eda11.htm) and [1.3.5.17 Detection of Outliers](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h.htm); IMS 2e chapters [4](https://openintrostat.github.io/ims/explore-categorical.html) and [5](https://openintrostat.github.io/ims/explore-numerical.html). |
| Dependencies | C-03, C-07. |
| Edge cases | Columns with one value; all values missing; very many categories; heavy tails. |
| Failure modes | Outlier flags read as errors to delete. The output says that flagged values are not removed. |
| Independent verification | Summaries checked against NIST certified univariate values and hand-calculated examples. |
| Product priority | P0 |
| Implementation complexity | M |
| Commercial relevance | High (hypothesis). |

## C-07 Descriptive statistics

| Attribute | Entry |
|---|---|
| User problem | "What does order value look like?" |
| Existing functionality | Mean and median of campaign amounts (v0.2.0). |
| Proposed functionality | Count, missing, mean, median, standard deviation, variance, minimum, maximum, quartiles with a stated definition, interquartile range, skewness, and for categories the counts and shares. |
| Required inputs | A numeric or categorical column; number format if ambiguous. |
| Expected outputs | Values with `n` and the number of excluded cells with reasons. |
| Assumptions | The column holds one quantity in one unit and one currency. |
| Applicable reference | NIST e-Handbook [1.3.5.1 Measures of Location](https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm) and [1.3.5.6 Measures of Scale](https://www.itl.nist.gov/div898/handbook/eda/section3/eda356.htm); IMS 2e [chapter 5](https://openintrostat.github.io/ims/explore-numerical.html). |
| Dependencies | C-05. |
| Edge cases | n = 0, 1 or 2; all values equal; very large or very small magnitudes; values that cancel in a naive sum. |
| Failure modes | Loss of precision in the variance (use a stable algorithm); several quantile definitions give different results (name the one used). |
| Independent verification | [NIST StRD](https://www.itl.nist.gov/div898/strd/) certified values for univariate summary statistics; exact fractions; at least 1,000 random comparisons with another implementation. |
| Product priority | P0 |
| Implementation complexity | S |
| Commercial relevance | High (hypothesis). |

## C-08 Probability distributions

| Attribute | Entry |
|---|---|
| User problem | "How likely are 8 or more orders in an hour?" |
| Existing functionality | Hypergeometric probabilities inside Fisher's test and the normal distribution inside the z-test (v0.2.0). |
| Proposed functionality | Probabilities, cumulative probabilities and quantiles for the normal, t, chi-square, F, binomial and Poisson distributions. |
| Required inputs | Distribution, parameters, value or probability. |
| Expected outputs | The probability or quantile, with the parameters repeated. |
| Assumptions | The user's choice of distribution fits the process. The calculator cannot check that from parameters alone. |
| Applicable reference | NIST e-Handbook [1.3.6 Probability Distributions](https://www.itl.nist.gov/div898/handbook/eda/section3/eda36.htm). |
| Dependencies | Decision B: own code, or SciPy. |
| Edge cases | Extreme tails; non-integer degrees of freedom; parameters at the boundary (p = 0 or 1, λ = 0). |
| Failure modes | Inaccurate tails in own code; invalid parameters. Both refused or reported, never rounded silently. |
| Independent verification | Published table values; exact sums for discrete distributions; comparison with an implementation that the engine does not use. |
| Product priority | P0 |
| Implementation complexity | S with SciPy, M with own code. |
| Commercial relevance | Medium (hypothesis); higher for teaching. |

## C-09 Sampling distributions

| Attribute | Entry |
|---|---|
| User problem | "Why does the average of a sample vary, and how much?" |
| Existing functionality | None. |
| Proposed functionality | Standard errors returned with every estimate (C-10, C-11), and explanations with original worked examples. A separate simulation command is not planned for v0.3.0. |
| Required inputs | Those of the estimate. |
| Expected outputs | Standard errors with their formula named. |
| Assumptions | Independent observations; the conditions of the method (C-26). |
| Applicable reference | IMS 2e chapters [12 Bootstrapping](https://openintrostat.github.io/ims/foundations-bootstrapping.html) and [13 Mathematical models](https://openintrostat.github.io/ims/foundations-mathematical.html) (titles checked). |
| Dependencies | C-10, C-11. |
| Edge cases | Small samples; skewed data. |
| Failure modes | An explanation that implies the normal approximation always holds. |
| Independent verification | Standard errors checked with the methods that use them; explanations reviewed as part of the AI evaluation, not the software tests. |
| Product priority | P1 |
| Implementation complexity | S |
| Commercial relevance | Low for business users, medium for teaching (hypothesis). |

## C-10 Point estimation

| Attribute | Entry |
|---|---|
| User problem | "What is the average order value, and how certain is it?" |
| Existing functionality | Observed rates in campaign audits (v0.2.0). |
| Proposed functionality | Mean, proportion and difference estimates, each with its standard error and an interval (C-11). |
| Required inputs | A column, a declared role, optional groups. |
| Expected outputs | Estimate, `n`, standard error, interval, excluded cells. |
| Assumptions | The sample represents the population of interest; how it was drawn is stated by the user. |
| Applicable reference | IMS 2e chapters [16](https://openintrostat.github.io/ims/inference-one-prop.html) and [19](https://openintrostat.github.io/ims/inference-one-mean.html); NIST [7.1.4](https://www.itl.nist.gov/div898/handbook/prc/section1/prc14.htm). |
| Dependencies | C-05, C-07. |
| Edge cases | n = 1; all equal; proportion 0 or 1. |
| Failure modes | An estimate without its interval, which rule 2 of the backlog forbids. |
| Independent verification | NIST StRD; hand-calculated examples. |
| Product priority | P0 |
| Implementation complexity | S |
| Commercial relevance | High (hypothesis). |

## C-11 Confidence intervals

| Attribute | Entry |
|---|---|
| User problem | "How certain is this number?" |
| Existing functionality | Wilson interval for one proportion and Newcombe interval for a difference of two proportions (released in v0.2.0, checked against statsmodels). |
| Proposed functionality | t interval for one mean, Welch interval for a difference of means, paired interval, and an interval for the ratio and percent change of two proportions (SE-16). |
| Required inputs | Data or summary statistics; confidence level (95% by default). |
| Expected outputs | Interval, method name, level, the assumptions checked and not checked. |
| Assumptions | Independent observations; approximate normality of the mean, judged with sample size and shape. |
| Applicable reference | NIST [7.1.4 What are confidence intervals?](https://www.itl.nist.gov/div898/handbook/prc/section1/prc14.htm) and [1.3.5.2](https://www.itl.nist.gov/div898/handbook/eda/section3/eda352.htm) (title checked); IMS 2e chapters 16 and 19 to 21. SE-16 still needs a source. |
| Dependencies | C-08, C-10. |
| Edge cases | n = 2; zero variance; rates of 0 or 1; levels other than 95%. |
| Failure modes | An interval outside the possible range; a level the method does not support. |
| Independent verification | Published examples; coverage simulation for the approximate intervals; another implementation for at least 1,000 random cases. |
| Product priority | P0 |
| Implementation complexity | M |
| Commercial relevance | High (hypothesis). |

## C-12 One-sample tests

| Attribute | Entry |
|---|---|
| User problem | "Is the average delivery time different from the promised 2 days?" |
| Existing functionality | None. |
| Proposed functionality | One-sample t test for a mean; exact binomial test and score test for one proportion. |
| Required inputs | Column or summary statistics; hypothesised value; alternative (two-sided by default). |
| Expected outputs | Statistic, degrees of freedom, p-value, the estimate and its interval, effect size. |
| Assumptions | Independence; normality of the mean for the t test. |
| Applicable reference | NIST [7.2.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc22.htm) and [7.2.4](https://www.itl.nist.gov/div898/handbook/prc/section2/prc24.htm); IMS 2e chapters 16 and 19. |
| Dependencies | C-08, C-10, C-11. |
| Edge cases | Zero variance; n = 1; the hypothesised value outside the data range. |
| Failure modes | A one-sided test chosen after seeing the data. The direction must be stated before the test. |
| Independent verification | Published examples; exact binomial sums; another implementation. |
| Product priority | P0 |
| Implementation complexity | M |
| Commercial relevance | Medium (hypothesis). |

## C-13 Independent two-sample tests

| Attribute | Entry |
|---|---|
| User problem | "Did average order value differ between the two groups?" |
| Existing functionality | Fisher's exact test and the pooled z-test for two proportions (released in v0.2.0). |
| Proposed functionality | Welch's t test and interval for two means (SE-20); the pooled t test only when the user states equal variances and gives the reason. |
| Required inputs | A measurement column and a group column, or two columns; the independence statement of v0.2.0. |
| Expected outputs | Difference, its interval, statistic, degrees of freedom, p-value, standardised effect, group sizes. |
| Assumptions | Independent units in and between groups; normality of each mean. |
| Applicable reference | NIST [1.3.5.3 Two-Sample t-Test](https://www.itl.nist.gov/div898/handbook/eda/section3/eda353.htm) (title checked); IMS 2e [chapter 20](https://openintrostat.github.io/ims/inference-two-means.html). |
| Dependencies | C-08, C-11. |
| Edge cases | Very unequal group sizes; zero variance in one group; n = 1 in a group. |
| Failure modes | Groups that are not independent (same customer in both). Only the user can confirm this. |
| Independent verification | Published examples; NIST data; another implementation on 1,000 random cases. |
| Product priority | P0 |
| Implementation complexity | M |
| Commercial relevance | High (hypothesis). |

## C-14 Paired tests

| Attribute | Entry |
|---|---|
| User problem | "Did the same stores sell more after the change?" |
| Existing functionality | None. |
| Proposed functionality | Paired t test and interval on the differences, with pairs matched by a key column. |
| Required inputs | Two measurement columns or a key and a time column. |
| Expected outputs | Mean difference, interval, statistic, p-value, number of complete pairs and unmatched records. |
| Assumptions | Pairs are independent of each other; differences roughly normal. |
| Applicable reference | IMS 2e [chapter 21](https://openintrostat.github.io/ims/inference-paired-means.html). No NIST page found in the check of 2026-12-15. |
| Dependencies | C-13; duplicate key detection (C-03). |
| Edge cases | Duplicate keys; pairs with one value missing; all differences zero. |
| Failure modes | Pairs matched wrongly. Duplicate keys block the test. |
| Independent verification | Published example; the paired test equals a one-sample test on the differences. |
| Product priority | P0 |
| Implementation complexity | S |
| Commercial relevance | Medium (hypothesis). |

## C-15 Proportion tests

| Attribute | Entry |
|---|---|
| User problem | "Is the defect rate above 2%? Did version B convert better?" |
| Existing functionality | Two independent proportions: Fisher, pooled z, Newcombe interval, relative effect (released in v0.2.0). |
| Proposed functionality | One proportion (C-12); intervals for the ratio and percent change (SE-16). |
| Required inputs | Counts, or a yes/no column with its codes mapped. |
| Expected outputs | As in v0.2.0, plus the new intervals. |
| Assumptions | Independent units; outcomes coded as the user confirmed. |
| Applicable reference | NIST [7.2.4](https://www.itl.nist.gov/div898/handbook/prc/section2/prc24.htm); IMS 2e chapters [16](https://openintrostat.github.io/ims/inference-one-prop.html) and [17](https://openintrostat.github.io/ims/inference-two-props.html). |
| Dependencies | The v0.2.0 code (`proportions.py`, `comparison.py`). |
| Edge cases | 0 or all successes; very large totals (v0.2.0 refuses above 100,000,000). |
| Failure modes | As in v0.2.0. |
| Independent verification | v0.2.0 method: statsmodels and SciPy on random cases; exact sums. |
| Product priority | P0 |
| Implementation complexity | S |
| Commercial relevance | High (hypothesis). |

## C-16 Chi-square tests

| Attribute | Entry |
|---|---|
| User problem | "Does plan type depend on region?" |
| Existing functionality | None. |
| Proposed functionality | Test of independence for a two-way table, with expected counts reported and small expected counts flagged. A goodness-of-fit test may follow. |
| Required inputs | Two category columns, or a table of counts. |
| Expected outputs | Statistic, degrees of freedom, p-value, expected counts, standardised residuals, an effect size. |
| Assumptions | Independent units; expected counts large enough for the approximation. |
| Applicable reference | NIST [7.4.5](https://www.itl.nist.gov/div898/handbook/prc/section4/prc45.htm) (title checked); IMS 2e [chapter 18](https://openintrostat.github.io/ims/inference-tables.html). NIST [1.3.5.15](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35f.htm) covers goodness of fit to a distribution, not independence. |
| Dependencies | C-08. |
| Edge cases | Empty rows or columns; one category; 2 × 2 tables, where Fisher's test of v0.2.0 may fit better. |
| Failure modes | Counts of the same unit in several cells. |
| Independent verification | Published examples; exact tests on small tables. |
| Product priority | P1 |
| Implementation complexity | M |
| Commercial relevance | Medium (hypothesis). |

## C-17 ANOVA

| Attribute | Entry |
|---|---|
| User problem | "Do the four stores differ in average sales?" |
| Existing functionality | None. |
| Proposed functionality | Welch's one-way analysis of variance, then pairwise comparisons with Holm's correction (backlog SE-23, SE-24). |
| Required inputs | A measurement and a group column. |
| Expected outputs | Statistic, degrees of freedom, p-value, group means with intervals, adjusted pairwise results. |
| Assumptions | Independent units; normality of group means. |
| Applicable reference | NIST [7.4.3 Are the means equal?](https://www.itl.nist.gov/div898/handbook/prc/section4/prc43.htm) and [1.3.5.4 One-Factor ANOVA](https://www.itl.nist.gov/div898/handbook/eda/section3/eda354.htm) (titles checked); IMS 2e [chapter 22](https://openintrostat.github.io/ims/inference-many-means.html). |
| Dependencies | C-08, C-13, multiple-comparison correction. |
| Edge cases | Groups of size 1; zero variance in a group; many groups. |
| Failure modes | Pairwise tests reported without correction. |
| Independent verification | NIST StRD analysis-of-variance datasets with certified values. |
| Product priority | P2 |
| Implementation complexity | M |
| Commercial relevance | Medium (hypothesis). |

## C-18 Nonparametric tests

| Attribute | Entry |
|---|---|
| User problem | "The data are very skewed. What now?" |
| Existing functionality | Fisher's exact test (v0.2.0). |
| Proposed functionality | Mann-Whitney, Wilcoxon signed-rank and Kruskal-Wallis tests, with ties handled and the exact or approximate method named. |
| Required inputs | As for C-13, C-14, C-17. |
| Expected outputs | Statistic, p-value, method, effect size. |
| Assumptions | Independence; these tests compare distributions, not means, and the output says so. |
| Applicable reference | **None found yet.** The NIST e-Handbook had no page for these tests in the check of 2026-12-15. A source must be found and read first. |
| Dependencies | C-08; decision B. |
| Edge cases | Ties; zero differences; small samples where exact tests are needed. |
| Failure modes | Different tie and continuity rules give different p-values. |
| Independent verification | Exact enumeration on small samples; published examples once a source exists. |
| Product priority | P2 |
| Implementation complexity | M |
| Commercial relevance | Low to medium (hypothesis). |

## C-19 Pearson and Spearman correlation

| Attribute | Entry |
|---|---|
| User problem | "Do price and sales move together?" |
| Existing functionality | None. |
| Proposed functionality | Pearson and Spearman coefficients with intervals and tests, number of complete pairs, and a warning that correlation does not show cause. |
| Required inputs | Two numeric columns. |
| Expected outputs | Coefficient, interval, p-value, `n`. |
| Assumptions | Independent pairs; Pearson measures linear association only. |
| Applicable reference | IMS 2e [chapter 7 Linear regression with a single predictor](https://openintrostat.github.io/ims/model-slr.html) (title checked). Spearman: no source checked yet. |
| Dependencies | C-08. |
| Edge cases | Constant columns; ties for Spearman; n < 3. |
| Failure modes | Outliers driving the coefficient; reported through C-06. |
| Independent verification | Published examples; NIST StRD regression data (the correlation follows from it). |
| Product priority | P1 |
| Implementation complexity | S |
| Commercial relevance | Medium (hypothesis). |

## C-20 Simple linear regression

| Attribute | Entry |
|---|---|
| User problem | "How much do sales rise per euro of advertising?" |
| Existing functionality | None. |
| Proposed functionality | Least-squares slope and intercept with intervals, R², residual standard error, residual diagnostics as data. |
| Required inputs | A response and a predictor column. |
| Expected outputs | Coefficients, intervals, tests, fit statistics, residual summary. |
| Assumptions | Linearity, independent errors, constant variance, normal errors for the intervals. |
| Applicable reference | NIST [4.1.4.1 Linear Least Squares Regression](https://www.itl.nist.gov/div898/handbook/pmd/section1/pmd141.htm) and [4.4.4](https://www.itl.nist.gov/div898/handbook/pmd/section4/pmd44.htm); IMS 2e chapters [7](https://openintrostat.github.io/ims/model-slr.html) and [24](https://openintrostat.github.io/ims/inf-model-slr.html). |
| Dependencies | C-08, C-19. |
| Edge cases | Constant predictor; perfect fit; extreme leverage points. |
| Failure modes | Extrapolation; causal reading of a slope. The output says what the slope does not show. |
| Independent verification | NIST StRD linear regression datasets with certified values. |
| Product priority | P1 |
| Implementation complexity | M |
| Commercial relevance | High (hypothesis). |

## C-21 Multiple linear regression

| Attribute | Entry |
|---|---|
| User problem | "How does price relate to sales if season is held constant?" |
| Existing functionality | None. |
| Proposed functionality | Least squares with several predictors, categorical predictors coded explicitly, multicollinearity reported. |
| Required inputs | A response, predictors, coding of categories. |
| Expected outputs | As C-20, per coefficient, plus model-level tests. |
| Assumptions | As C-20; no exact collinearity. |
| Applicable reference | IMS 2e chapters [8](https://openintrostat.github.io/ims/model-mlr.html) and [25](https://openintrostat.github.io/ims/inf-model-mlr.html); NIST [4.1.4.1](https://www.itl.nist.gov/div898/handbook/pmd/section1/pmd141.htm). |
| Dependencies | C-20; a numerically stable solver (decision B). |
| Edge cases | More predictors than records; collinear predictors; many categories. |
| Failure modes | Numerical instability; overfitting; causal claims. |
| Independent verification | NIST StRD linear regression datasets with several predictors and certified values. |
| Product priority | P2 |
| Implementation complexity | L |
| Commercial relevance | High (hypothesis). |

## C-22 Sample size determination

| Attribute | Entry |
|---|---|
| User problem | "How many customers does the test need?" In the v0.2.0 acceptance test, Claude suggested a sample size without a calculation (D-38). |
| Existing functionality | None. |
| Proposed functionality | Sample size for one and two proportions and for one and two means, for a stated effect, level and power. |
| Required inputs | Baseline rate or standard deviation, smallest effect that matters, level, power, allocation ratio. |
| Expected outputs | Required size per group, rounded up, with the inputs repeated. |
| Assumptions | The planning values are guesses; the output says that the size is only as good as they are. |
| Applicable reference | NIST [7.2.2.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc222.htm) and [7.2.4.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc242.htm) Sample sizes required. |
| Dependencies | C-08, C-23. |
| Edge cases | Effects near zero (very large sizes); rates near 0 or 1. |
| Failure modes | A formula for a different test than the one that will be run. |
| Independent verification | Published examples; simulation that the planned size reaches the stated power. |
| Product priority | P0 |
| Implementation complexity | M |
| Commercial relevance | High (hypothesis). Planning tests is a common business question. |

## C-23 Power analysis

| Attribute | Entry |
|---|---|
| User problem | "With 500 per group, what effect can we detect?" |
| Existing functionality | None. |
| Proposed functionality | Power for a given size and effect; smallest detectable effect for a given size. |
| Required inputs | As C-22. |
| Expected outputs | Power or effect, with the inputs repeated. |
| Assumptions | As C-22. Power after the data are in (observed power) is not offered. |
| Applicable reference | NIST pages as C-22; IMS 2e [chapter 14 Decision errors](https://openintrostat.github.io/ims/foundations-errors.html) (title checked). |
| Dependencies | C-08, C-22. |
| Edge cases | Power requested at 100%; effects in the wrong direction. |
| Failure modes | As C-22. |
| Independent verification | Simulation; agreement with C-22 in both directions. |
| Product priority | P0 |
| Implementation complexity | M |
| Commercial relevance | High (hypothesis). |

## C-24 Visualizations

| Attribute | Entry |
|---|---|
| User problem | "Show me the distribution and the difference." |
| Existing functionality | None. Claude can draw charts outside the engine. |
| Proposed functionality | The engine returns chart data (bins, quantiles, group summaries). Images are drawn by the application layer, not the engine. |
| Required inputs | A result of C-06, C-07 or a test. |
| Expected outputs | Chart data in the result's JSON. |
| Assumptions | A chart shows the same numbers as the result. |
| Applicable reference | NIST [1.3.3 Graphical Techniques: Alphabetic](https://www.itl.nist.gov/div898/handbook/eda/section3/eda33.htm); IMS 2e chapters 4 and 5. |
| Dependencies | An application layer; a plotting library only there (for example matplotlib, see the [dependency assessment](architecture.md#dependency-assessment)). |
| Edge cases | Many categories; heavy tails; one value. |
| Failure modes | A misleading axis or bin choice. |
| Independent verification | Chart data checked as numbers; images reviewed by a person. |
| Product priority | P2 |
| Implementation complexity | L |
| Commercial relevance | High for a website (hypothesis); low for the skill. |

## C-25 Method selection

| Attribute | Entry |
|---|---|
| User problem | "Which test do I need?" |
| Existing functionality | None; the skill text guides Claude. |
| Proposed functionality | A rules table in the method registry: question type, outcome kind, design (independent, paired, groups) and sample conditions map to the implemented methods. The engine names the method and its reasons; it never picks by p-value. |
| Required inputs | The question type and the declared roles of the columns. |
| Expected outputs | The method, the rules that led to it, and the assumptions the user must confirm. |
| Assumptions | The user's description of the design is correct. |
| Applicable reference | No single source; each rule cites the source of its method in the [method registry](method-registry.md). |
| Dependencies | The methods it selects among. |
| Edge cases | A question no implemented method answers: the engine says so. |
| Failure modes | A plausible but wrong method for the design. |
| Independent verification | A table of designs with the expected method, written before the rules; reviewed by a statistician. |
| Product priority | P1 |
| Implementation complexity | M |
| Commercial relevance | High (hypothesis). It is the step non-statisticians find hardest. |

## C-26 Assumption checking

| Attribute | Entry |
|---|---|
| User problem | "Can I trust this test for my data?" |
| Existing functionality | v0.2.0 requires the user to state independence and repeats the statement. |
| Proposed functionality | Each result lists assumptions in two groups: checked by the engine (sample sizes, expected counts, zero variance, ties, skew and outliers as descriptive measures) and only confirmable by the user (independence, sampling, measurement). Formal normality tests are reported as information, not as a gate. |
| Required inputs | Those of the method. |
| Expected outputs | `assumptions.checked` and `assumptions.for_the_user` in each result. |
| Assumptions | — |
| Applicable reference | NIST [1.3.3 Graphical Techniques](https://www.itl.nist.gov/div898/handbook/eda/section3/eda33.htm), which lists 1.3.3.21 Normal Probability Plot; [1.3.5.10 Levene](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35a.htm) and [1.3.5.14 Anderson-Darling](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35e.htm) (titles checked). |
| Dependencies | Every method. |
| Edge cases | Small samples where checks have little power. |
| Failure modes | A passed check read as proof that the assumption holds. |
| Independent verification | Constructed data that break each assumption must trigger the check. |
| Product priority | P0 |
| Implementation complexity | M |
| Commercial relevance | High (hypothesis); this is a reason to trust the product. |

## C-27 Interpretation and limitations

| Attribute | Entry |
|---|---|
| User problem | "What does this mean for my decision, and what can't it tell me?" |
| Existing functionality | Fixed limitations and the relative-effect caution in v0.2.0 output; the skill text tells Claude how to word p-values. |
| Proposed functionality | Structured fields in every result: what the result is, what it is not (for example no causal claim without a design that supports one), and the conditions that would change it. The words for the user are written by the AI layer, which is evaluated separately from the engine. |
| Required inputs | A result. |
| Expected outputs | `limitations` and `not_shown` fields; skill text. |
| Assumptions | The AI layer keeps close to the fields. The engine cannot check what Claude writes. |
| Applicable reference | IMS 2e [chapter 2 Study design](https://openintrostat.github.io/ims/data-design.html) and [chapter 14](https://openintrostat.github.io/ims/foundations-errors.html) (titles checked). |
| Dependencies | Every method; the AI evaluation. |
| Edge cases | Borderline p-values; huge samples where tiny effects are significant. |
| Failure modes | Unsupported causal claims; "the probability that the result is due to chance". Both are tested in the AI evaluation. |
| Independent verification | AI evaluation with blinded grading against a written rubric (see [verification strategy](verification-strategy.md#ai-interpretation-quality)). Software tests check only that the fields exist and are correct. |
| Product priority | P0 |
| Implementation complexity | M |
| Commercial relevance | High (hypothesis). |

## C-28 Academic reference traceability

| Attribute | Entry |
|---|---|
| User problem | "Where does this method come from, and can I check it?" |
| Existing functionality | `references/methods_index.json` with 4 methods, `references/sources.md` with licences, a weekly link check (v0.2.0). |
| Proposed functionality | An index entry for every new method: source, section, assumptions and an original worked example. Results name their method ID so the entry can be found. |
| Required inputs | — |
| Expected outputs | Index entries; `method` in every result. |
| Assumptions | Sources are cited, not copied. No textbook text is stored. |
| Applicable reference | The licence terms recorded in [references/sources.md](../../.claude/skills/statistical-evidence/references/sources.md). |
| Dependencies | Every method. |
| Edge cases | A source page moves; a source changes its terms. |
| Failure modes | A citation that does not support the method (tested in the AI evaluation as citation accuracy). |
| Independent verification | Automated link and title checks (existing); a person reads each cited section before the method ships. |
| Product priority | P0 |
| Implementation complexity | S per method |
| Commercial relevance | Medium (hypothesis). Matters to teaching and to regulated users. |

## C-29 XML ingestion

| Attribute | Entry |
|---|---|
| User problem | "Our instrument, laboratory system or partner exports XML. Can the engine profile it without a conversion I have to trust?" |
| Existing functionality | None. XML files are refused as unsupported; inside workbooks, XML is read only by openpyxl. |
| Proposed functionality | Read records from an XML file with a mapping that the user declares: which repeated element is a record, and which child elements or attributes are its fields. Namespaces are kept; nothing is flattened, converted or dropped silently. The resulting table goes through the same profile as a CSV file. |
| Required inputs | The file and a mapping of records and fields. |
| Expected outputs | The data quality report, with the mapping echoed under `decisions` and findings for repeated, missing and empty fields. |
| Assumptions | Without a mapping, the engine lists candidate record elements with their counts and asks; it never picks one. |
| Applicable reference | [W3C XML 1.0](https://www.w3.org/TR/xml/) and [Namespaces in XML](https://www.w3.org/TR/xml-names/) (to be read before design); [Python XML vulnerabilities](https://docs.python.org/3/library/xml.html#xml-vulnerabilities). |
| Dependencies | Python standard library (expat), with the document type refusal already used for workbooks; defusedxml optional. |
| Edge cases | Namespaces and prefixes; attributes and elements of the same name; repeated fields in one record; empty elements, absent elements and `xsi:nil`; mixed content; time stamps with time zones; units in attributes; very deep nesting. |
| Failure modes | Entity expansion, external entities, deep nesting and very large documents; each refused before or while parsing, never by guessing. |
| Independent verification | Synthetic files written by hand, each with its expected records and fields written down separately, never taken from the reader; adversarial files for every limit. |
| Product priority | P2. Approved as a planned extension with a minimum scope (D-92); [scope and proposed milestone](xml-json-ingestion-assessment.md#approved-scope-and-proposed-milestone). |
| Implementation complexity | L |
| Commercial relevance | Medium (hypothesis). Engineering and life sciences use XML exports; no user has asked. Compatibility with any industry standard, such as CDISC ODM, would need its own verification and is not claimed. |

## C-30 JSON ingestion

| Attribute | Entry |
|---|---|
| User problem | "Our web service or app exports JSON. Can the engine profile it?" |
| Existing functionality | None. JSON files are not read. |
| Proposed functionality | Read an array of records, or JSON Lines, with a mapping the user declares for nested records and fields. Keep numbers as written, so that IDs and long numbers lose nothing; report duplicate keys in an object, missing fields and type changes between records. |
| Required inputs | The file and, for nested data, a mapping of records and fields. |
| Expected outputs | The data quality report, with the mapping echoed under `decisions`. |
| Assumptions | A field that holds an object or a list is reported, not flattened, unless the mapping names a path inside it. |
| Applicable reference | [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259), the JSON format; [RFC 6901](https://www.rfc-editor.org/rfc/rfc6901), JSON Pointer, for paths in the mapping (both to be read before design). |
| Dependencies | Python standard library (`json`). |
| Edge cases | Duplicate keys; numbers beyond what a float holds; `NaN` and `Infinity`, which JSON does not allow; `null` against an absent field; deep nesting; a byte order mark; lone surrogates in escapes. |
| Failure modes | Deep nesting and very large documents (limits); invalid JSON (refused with the line and column). |
| Independent verification | Synthetic files with known records; each edge case as a fixture; numbers compared as text with the file. |
| Product priority | P2. Approved as a planned extension with a minimum scope (D-92); [scope and proposed milestone](xml-json-ingestion-assessment.md#approved-scope-and-proposed-milestone). |
| Implementation complexity | M |
| Commercial relevance | Medium (hypothesis). |
