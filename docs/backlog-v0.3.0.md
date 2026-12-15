# Product backlog: v0.3.0

Prepared 2026-12-14, reordered the same day after the product owner named ten priority topics. **Status: proposal. Nothing here is implemented, and no package has been added.** v0.2.0 made two analyses reliable. v0.3.0 adds statistical methods.

## Goal

**A graduate student or analyst in business can bring a CSV or Excel file, see what is in it, and answer the common questions about averages, groups and relationships with numbers from the calculator.**

No users have been interviewed, and no course syllabus was used. The topics come from the product owner. The order within them follows two questions: do other methods need it first, and can it be checked against an independent reference?

## Priorities

P0 makes v0.3.0. P1 belongs in v0.3.0 and can move to a later version without blocking it. P2 comes later. Size: S is under half a day, M about a day, L several days. The sizes are estimates and assume that decision 1 is "yes".

| Order | ID | Item | A question it answers | Priority | Size | Needs |
|---|---|---|---|---|---|---|
| 1 | SE-34 | Trial of the proposed packages | None directly. Shows whether decision 1 works in claude.ai | P0 | S | Decision 1 |
| 2 | SE-17 | Read any CSV table, not only campaign files | "Analyse column `revenue` by `region`" | P0 | L | – |
| 3 | SE-35 | Read Excel files | "Here is the workbook from finance" | P0 | M | SE-17, SE-34 |
| 4 | SE-19 | Describe a numeric column | "What does order value look like? Are there outliers?" | P0 | S | SE-17 |
| 5 | SE-36 | Explore a whole table | "What is in this file, and what should I look at?" | P0 | M | SE-19 |
| 6 | SE-18 | Probability distributions | "How likely are 8 or more orders in an hour?" | P0 | S | SE-34 |
| 7 | SE-37 | Estimate an average or a share from a sample | "What is the average order value, and how certain is it?" | P0 | M | SE-17, SE-18 |
| 8 | SE-16 | Interval for the percent change and the ratio | "How certain is the +12% lift?" | P0 | S | – |
| 9 | SE-20 | Test a difference between averages | "Did average order value change?" | P0 | M | SE-37 |
| 10 | SE-21 | Sample size and power | "How many customers does the test need?" | P0 | M | SE-18 |
| 11 | SE-38 | Correlation | "Do price and sales move together?" | P1 | S | SE-17, SE-18 |
| 12 | SE-25 | Linear regression | "How does price relate to sales if season is held constant?" | P1 | M | SE-38 |
| 13 | SE-26 | Explanations with textbook references | "Explain this test with an example and check my reasoning" | P1 | M | SE-20 |
| 14 | SE-22 | Test a two-way table | "Does the plan type depend on the region?" | P1 | M | SE-17, SE-18 |
| 15 | SE-27 | Guide from the question to the method | "Which test do I need?" | P1 | M | SE-20, SE-22 |
| – | SE-24 | Correct for many comparisons | "We compared 10 segments. Which differences hold?" | P2 | S | – |
| – | SE-23 | Compare more than two averages | "Do the four stores differ?" | P2 | M | SE-20, SE-24 |
| – | SE-28 | Logistic regression | "What predicts churn?" | P2 | L | SE-25 |
| – | SE-30 | Evaluate a classifier | "Is this churn model good enough to use?" | P2 | M | SE-17 |
| – | SE-29 | Rank-based tests | "The data are very skewed. What now?" | P2 | M | SE-17 |
| – | SE-31 | Bayesian A/B comparison | "How probable is it that B is better?" | P2 | M | – |
| – | SE-32 | Difference in differences | "What did the price change cause, without a random test?" | P2 | L | SE-25 |
| – | SE-33 | Forecasting | "What sales do we expect next quarter?" | P2 | L | SE-17 |
| – | SE-14 | Rest from v0.2.0: monthly files, other encodings, rounding noise | – | P2 | M | SE-17 covers part of it |
| – | SE-15 | Rest from v0.2.0: personas, strategy, competitive analysis | – | P2 | L | User interviews |

| Topic named by the product owner | Items |
|---|---|
| General CSV and Excel analysis | SE-17, SE-35 |
| Exploratory data analysis | SE-36 |
| Descriptive statistics | SE-19 |
| Probability distributions | SE-18 |
| Sampling and estimation; confidence intervals | SE-37, SE-16, and an interval for every effect (rule 2 below) |
| Hypothesis testing | SE-20, SE-22 |
| Statistical power and sample size | SE-21 |
| Correlation and regression | SE-38, SE-25 |
| Textbook-referenced explanations | A reference entry for every method (rule 5 below), then SE-26 |

## Packages

The calculator of v0.2.0 uses only the Python standard library. Writing distributions and regression by hand would cost the most time and carry the most risk. Established packages remove both.

| Package | Use | Licence | Proposal |
|---|---|---|---|
| [SciPy](https://pypi.org/project/scipy/), with [NumPy](https://pypi.org/project/numpy/) | Distributions, tests of averages, correlation | BSD-3-Clause; NumPy also contains parts under 0BSD, MIT, Zlib and CC0 | Use |
| [statsmodels](https://pypi.org/project/statsmodels/) | Regression, power | BSD-3-Clause | Use from SE-21 on |
| [openpyxl](https://pypi.org/project/openpyxl/) | Reading `.xlsx` files | MIT | Use, with the protection in SE-35 |
| [pandas](https://pypi.org/project/pandas/) | Reading tables | BSD-3-Clause | Do not use for reading. It guesses column types by default, so the ID `0204` becomes the number 204. That breaks a rule of v0.2.0. statsmodels installs it anyway |

Checked on 2026-12-14: licences, dependencies and reported vulnerabilities on PyPI (none open for the newest versions). The code was not reviewed.

- **Available where the skill runs:** Anthropic's documentation lists [all four as installed](https://platform.claude.com/docs/en/agents-and-tools/tool-use/code-execution-tool#pre-installed-libraries) in the sandbox of the API, with Python 3.11 and without downloads. Whether claude.ai has the same list is not documented there. SE-34 checks it.
- **Versions:** the newest SciPy and NumPy need Python 3.12, so the skill must work with the older versions found in the sandbox. Each report states the versions used.
- **Nothing breaks:** campaign audits and A/B tests keep working without any package.
- **Cost:** none. The packages are free, and no paid service is needed.

## Done means, for every method

1. The result agrees with a reference that does not use the same package. If SciPy calculates a result, comparing it with SciPy proves nothing. References are the [NIST reference datasets](https://www.itl.nist.gov/div898/strd/) with certified values (averages, analysis of variance, linear regression), exact fractions, simulation, and published examples. Our own formulas from v0.2.0 are compared with SciPy or statsmodels on at least 1,000 random cases, as before.
2. Every estimate of an effect has an interval.
3. The calculator checks what it can, such as sample size and group sizes. It lists the assumptions that only the user can confirm.
4. If the data can be read in two ways, or the method does not fit, the result is withheld with a reason.
5. The reference index has an entry with source, section, assumptions and an original worked example.
6. The skill text covers the method, and at least three development cases were tried with Claude. All replies are published.
7. Branch coverage stays at 95% or more, and the mutation score at 85% or more.
8. Every field of a v0.2.0 report keeps its name and meaning.

## Acceptance criteria

### SE-34 Trial of the packages
- The product owner runs one prompt in claude.ai that lists the installed versions. No skill is replaced for this.
- The result is written down with the lowest versions the skill must support. CI tests these and the newest ones.
- If a package is missing, the calculator names it and stops that analysis. It never installs anything by itself.

### SE-17 Read any CSV table
- The user or Claude names the columns and their role: number, category, yes/no or ID. The calculator does not guess the role.
- The rules of v0.2.0 for number formats, currencies, IDs and yes/no codes apply to every column.
- Campaign files work as before, with the same output.

### SE-35 Read Excel files
- `.xlsx` only. If the workbook has several sheets, the user names one. Hidden sheets, rows and columns are reported, not skipped silently.
- Formulas are not calculated. If the file holds no stored result for a formula, the cell counts as unreadable and is reported with its address.
- Numbers stored as text follow the rules for number formats. Dates are not turned into numbers.
- Macros and external links are never opened. openpyxl does [not protect](https://openpyxl.readthedocs.io/en/stable/index.html) against files that are built to exhaust memory, so such a file is refused before it is read.
- The same table saved as CSV and as Excel gives the same result.

### SE-19 Describe a numeric column
- Number of values, missing values, mean, median, standard deviation, quartiles, smallest and largest value. The quartile rule is named.
- Unusual values are listed with their record number and never removed.

### SE-36 Explore a whole table
- Per column: role, missing values, number of different values, and the description of SE-19 or the most frequent values.
- Comparisons by group, and the numbers for a histogram, box plot or scatter plot, so that Claude can draw them.
- The report says that a pattern found by exploring is an idea, not a result. Testing it on the same data is marked as not conclusive.

### SE-18 Probability distributions
- Normal, t, chi-square, F, binomial and Poisson: probability, upper and lower tail, interval, and the value for a given probability.
- Agrees with exact fractions for the two discrete distributions and with published tables for the others. "At least 8" and "more than 8" give different answers where they should.

### SE-37 Estimate from a sample
- A 95% interval for a mean, and for a share with the Wilson interval of v0.2.0. The level can be changed.
- The report asks how the sample was drawn. An interval does not cover errors from a sample that was not random, and the report says so.
- Strong skew in a small sample gives a caution.
- In a simulation with known data, the interval contains the true value about as often as it claims.

### SE-16 Interval for the percent change and the ratio
- The method is chosen by a comparison of the real coverage of at least two published methods, and the comparison is published.
- Without successes in group A the interval is undefined, with a reason.

### SE-20 Test a difference between averages
- Welch's test for two independent groups and a paired test for two measurements of the same unit, each with an interval for the difference.
- The user must state whether the data are paired. The two designs give different results for the same numbers.

### SE-21 Sample size and power
- For two proportions and for two means: the sample size for a given difference, level and power, and the power for a given sample size.
- The result for proportions agrees with a simulation of the test that the calculator really uses.
- Power calculated from the observed effect after the test is refused, with a reason.
- Claude names a sample size only if it was calculated, and gives the difference, level and power behind it. *Origin: in the [retest](../evaluation/acceptance-v0.2.0/retest.md#earlier-run-with-the-old-package) of v0.2.0, Claude said that a few hundred customers per channel would show a real difference, without calculating it.*

### SE-38 Correlation
- Pearson's correlation with an interval, and Spearman's rank correlation.
- The number of pairs left out because a value is missing is reported.
- The report says that a correlation shows no cause, and that Pearson's value describes straight-line relationships only.

### SE-25 Linear regression
- Coefficients with intervals, standard errors that allow for unequal variance, R² and adjusted R².
- Checks for strongly related predictors, influential records and patterns in the residuals.
- The text never turns a coefficient into a cause without a design that supports it.

### SE-26 Explanations with textbook references
- Explains the formula, uses an original example and asks the learner to interpret the result before showing the answer.
- Every explanation names a source with section and link from the reference index, and says whether Claude opened it.
- Asks about course rules first if the question looks like graded work.

### SE-22 Two-way table
- Chi-square test with the expected counts, and Cramér's V as the size of the relationship.
- Small expected counts give a caution. For 2 × 2 tables Fisher's exact test from v0.2.0 is used.

### SE-27 Guide to the method
- Given the question, the type of the outcome, the number of groups and the design, the guide names one method with its reason, or says that none of the implemented methods fits.

### SE-24 Many comparisons
- Holm and Benjamini-Hochberg, with a sentence on what each one controls.
- The number of comparisons made is entered, not only the ones that look interesting.

### SE-23 More than two averages
- Welch's analysis of variance, then pairwise Welch tests with Holm's correction. Tukey's method needs another distribution and can follow.

## Sources

The titles were checked online on 2026-12-14. The pages must be read before a method is built on them. The OpenStax books stay links for human readers, because their terms restrict use with generative AI.

| Items | NIST/SEMATECH e-Handbook | Introduction to Modern Statistics, 2e |
|---|---|---|
| SE-18 | [1.3.6 Probability Distributions](https://www.itl.nist.gov/div898/handbook/eda/section3/eda36.htm) | – |
| SE-19, SE-36 | [1.1.1 What is EDA?](https://www.itl.nist.gov/div898/handbook/eda/section1/eda11.htm), [1.3.5 Quantitative Techniques](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35.htm) | [4 Exploring categorical data](https://openintrostat.github.io/ims/explore-categorical.html), [5 Exploring numerical data](https://openintrostat.github.io/ims/explore-numerical.html) |
| SE-37 | [7.1.4 What are confidence intervals?](https://www.itl.nist.gov/div898/handbook/prc/section1/prc14.htm), [1.3.5.2](https://www.itl.nist.gov/div898/handbook/eda/section3/eda352.htm) | [2 Study design](https://openintrostat.github.io/ims/data-design.html), [16](https://openintrostat.github.io/ims/inference-one-prop.html) and [19](https://openintrostat.github.io/ims/inference-one-mean.html) Inference for one proportion and one mean |
| SE-20 | [1.3.5.3](https://www.itl.nist.gov/div898/handbook/eda/section3/eda353.htm), [7.3.1.1](https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm) | [20](https://openintrostat.github.io/ims/inference-two-means.html) and [21](https://openintrostat.github.io/ims/inference-paired-means.html) Inference for two means and paired means |
| SE-21 | [7.2.2.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc222.htm) and [7.2.4.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc242.htm) Sample sizes required | – |
| SE-22 | [7.4.5 Comparing the results of classifying](https://www.itl.nist.gov/div898/handbook/prc/section4/prc45.htm) | [18 Inference for two-way tables](https://openintrostat.github.io/ims/inference-tables.html) |
| SE-23 | [7.4.3 Are the means equal?](https://www.itl.nist.gov/div898/handbook/prc/section4/prc43.htm), [7.4.7.1 Tukey's method](https://www.itl.nist.gov/div898/handbook/prc/section4/prc471.htm) | [22 Inference for comparing many means](https://openintrostat.github.io/ims/inference-many-means.html) |
| SE-38 | – | [7 Linear regression with a single predictor](https://openintrostat.github.io/ims/model-slr.html) |
| SE-25 | [4.1.4.1 Linear Least Squares Regression](https://www.itl.nist.gov/div898/handbook/pmd/section1/pmd141.htm), [4.4.4 Model fit](https://www.itl.nist.gov/div898/handbook/pmd/section4/pmd44.htm) | [24](https://openintrostat.github.io/ims/inf-model-slr.html) and [25](https://openintrostat.github.io/ims/inf-model-mlr.html) Inference for linear regression |
| SE-28 | – | [9](https://openintrostat.github.io/ims/model-logistic.html) and [26](https://openintrostat.github.io/ims/inf-model-logistic.html) Logistic regression |

SE-16, SE-24 and SE-29 to SE-33 still need a source.

## Evaluation without additional cost

- Each method gets its own development cases, run inside the existing Claude plan.
- The [smaller benchmark](benchmark-proposal.md#lower-cost-design) is worth more after v0.3.0, because harder questions can show whether the skill helps. It needs cases from other authors and the approval of the product owner.

## Decisions for the product owner

1. **May the calculator use SciPy, statsmodels and openpyxl?** Recommendation: yes, after the trial in SE-34, and only for the new methods. If claude.ai does not have them, the alternative is our own code for SE-18 (then size M) and no regression in v0.3.0.
2. **Is P0 alone enough for v0.3.0?** Recommendation: yes. Release after order 10, and add correlation, regression and the other P1 items in the versions that follow.
3. **Which topics do your courses need first?** If regression comes earlier, SE-38 and SE-25 can move ahead of SE-21. A list of topics is enough. Please do not add course material to this public repository.
