# Statistical method registry: v0.3.0

Prepared 2026-12-15 for milestone M0. One row per method that the engine has or may get. **Only the first four methods exist; they were released in v0.2.0.** Everything else is planned and may change when its source is read.

A method enters the engine only with: an ID that its results carry, a source that a person has read, the assumptions it needs, a reference for verification that does not share code with the implementation, a stated tolerance and an entry in `references/methods_index.json`. The verification approach is in the [verification strategy](verification-strategy.md).

"Source" lists pages whose titles were checked online on 2026-12-14 or 2026-12-15. A checked title is not a read section: each must be read before the method is built. "None found" means that a source is still needed.

## Released in v0.2.0

| ID | Method | Capability | Source | Independent verification | Status |
|---|---|---|---|---|---|
| `wilson_interval` | Wilson 95% interval for one proportion | C-11, C-15 | See `methods_index.json` | statsmodels on random cases | Released |
| `newcombe_interval` | Newcombe 95% interval for a difference of two independent proportions | C-11, C-15 | See `methods_index.json` | statsmodels on random cases | Released |
| `fisher_exact_test` | Fisher's exact test, two-sided | C-13, C-15 | See `methods_index.json` | SciPy; exact sums | Released |
| `pooled_two_proportion_z_test` | Pooled two-proportion z-test, two-sided | C-13, C-15 | See `methods_index.json` | statsmodels | Released |

## Planned

| ID (proposed) | Method | Capability | Source | Independent verification | Milestone |
|---|---|---|---|---|---|
| `data_quality_profile` | Data quality report (not a statistical method) | C-01 to C-05 | [RFC 4180](https://www.rfc-editor.org/rfc/rfc4180); [OWASP CSV Injection](https://owasp.org/www-community/attacks/CSV_Injection) | Generated tables, independent counts, random input | M1: implemented and tested |
| `numeric_summary` | Count, mean, median, standard deviation, quartiles (definition named), range | C-07 | NIST [1.3.5.1](https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm), [1.3.5.6](https://www.itl.nist.gov/div898/handbook/eda/section3/eda356.htm) | NIST StRD univariate certified values; exact fractions | M2 |
| `category_summary` | Counts and shares of categories | C-07 | IMS 2e [chapter 4](https://openintrostat.github.io/ims/explore-categorical.html) | Exact counts | M2 |
| `outlier_rule` | Values outside a stated fence, reported not removed | C-06 | NIST [1.3.5.17](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h.htm) | Constructed data | M2 |
| `distribution` | Normal, t, chi-square, F, binomial, Poisson: probability, cumulative probability, quantile | C-08 | NIST [1.3.6](https://www.itl.nist.gov/div898/handbook/eda/section3/eda36.htm) | Published table values; exact sums for discrete distributions | M2 |
| `one_mean_t_interval` | t interval for one mean | C-10, C-11 | NIST [1.3.5.2](https://www.itl.nist.gov/div898/handbook/eda/section3/eda352.htm); IMS 2e [chapter 19](https://openintrostat.github.io/ims/inference-one-mean.html) | Published examples; coverage simulation | M3 |
| `one_sample_t_test` | One-sample t test | C-12 | NIST [7.2.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc22.htm) | Published examples | M3 |
| `one_proportion_test` | Exact binomial test and score test for one proportion | C-12, C-15 | NIST [7.2.4](https://www.itl.nist.gov/div898/handbook/prc/section2/prc24.htm); IMS 2e [chapter 16](https://openintrostat.github.io/ims/inference-one-prop.html) | Exact binomial sums | M3 |
| `welch_two_sample_t` | Welch t test and interval for two independent means | C-13 | NIST [1.3.5.3](https://www.itl.nist.gov/div898/handbook/eda/section3/eda353.htm); IMS 2e [chapter 20](https://openintrostat.github.io/ims/inference-two-means.html) | Published examples; another implementation on random cases | M3 |
| `paired_t` | Paired t test and interval | C-14 | IMS 2e [chapter 21](https://openintrostat.github.io/ims/inference-paired-means.html) | Equals `one_sample_t_test` on the differences; published example | M3 |
| `ratio_and_percent_change_interval` | Interval for the ratio and percent change of two proportions (SE-16) | C-11, C-15 | None found | – | M3, once a source is read |
| `sample_size_proportions` | Sample size for one and two proportions | C-22 | NIST [7.2.4.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc242.htm) | Published examples; simulation | M4 |
| `sample_size_means` | Sample size for one and two means | C-22 | NIST [7.2.2.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc222.htm) | Published examples; simulation | M4 |
| `power` | Power and smallest detectable effect for the tests above | C-23 | NIST pages as above; IMS 2e [chapter 14](https://openintrostat.github.io/ims/foundations-errors.html) | Simulation; agreement with the sample-size methods | M4 |
| `chi_square_independence` | Test of independence for a two-way table | C-16 | NIST [7.4.5](https://www.itl.nist.gov/div898/handbook/prc/section4/prc45.htm); IMS 2e [chapter 18](https://openintrostat.github.io/ims/inference-tables.html) | Published examples; exact tests on small tables | M5 or v0.3.x |
| `pearson_correlation` | Pearson coefficient with interval and test | C-19 | IMS 2e [chapter 7](https://openintrostat.github.io/ims/model-slr.html) | NIST StRD regression data; published examples | M5 or v0.3.x |
| `spearman_correlation` | Spearman rank coefficient | C-19 | None found | – | v0.3.x, once a source is read |
| `simple_linear_regression` | Least squares with one predictor | C-20 | NIST [4.1.4.1](https://www.itl.nist.gov/div898/handbook/pmd/section1/pmd141.htm); IMS 2e chapters [7](https://openintrostat.github.io/ims/model-slr.html) and [24](https://openintrostat.github.io/ims/inf-model-slr.html) | NIST StRD certified values | M5 or v0.3.x |
| `welch_anova` | Welch's one-way analysis of variance | C-17 | NIST [7.4.3](https://www.itl.nist.gov/div898/handbook/prc/section4/prc43.htm); IMS 2e [chapter 22](https://openintrostat.github.io/ims/inference-many-means.html) | NIST StRD analysis-of-variance data | v0.4.0 |
| `holm_correction` | Holm's correction for several comparisons (SE-24) | C-17 | None found | Exact by construction; published example | v0.4.0 |
| `rank_tests` | Mann-Whitney, Wilcoxon signed-rank, Kruskal-Wallis | C-18 | None found; no NIST page in the check of 2026-12-15 | Exact enumeration on small samples | v0.4.0 |
| `multiple_linear_regression` | Least squares with several predictors | C-21 | IMS 2e chapters [8](https://openintrostat.github.io/ims/model-mlr.html) and [25](https://openintrostat.github.io/ims/inf-model-mlr.html) | NIST StRD certified values | v0.4.0 |

## Method selection rules

C-25 will add a rules table here: question type (describe, estimate, compare, relate, plan), outcome kind (number, yes/no, category), design (one group, two independent groups, paired, several groups) and conditions (sample size, expected counts) mapped to a method ID. The table of designs and expected methods will be written before the rules are coded, so that the rules are checked against it rather than the other way round. The engine will never choose a method by its p-value.
