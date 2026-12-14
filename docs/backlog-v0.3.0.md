# Product backlog: v0.3.0

Prepared 2026-12-14. **Status: proposal. Nothing here is implemented.** v0.2.0 made two analyses reliable. v0.3.0 adds statistical methods.

## Goal

**A graduate student or analyst in business can answer the common questions about averages, groups and relationships with numbers from the calculator, and can see whether the method fits the data.**

The order below is a judgement. No users have been interviewed, and no course syllabus was used. It follows three questions: does the method come up often in business analytics, do other methods need it first, and can it be checked against an independent reference?

## Priorities

P0 makes v0.3.0. P1 belongs in v0.3.0 and can move to a later version without blocking it. P2 comes later. Size: S is under half a day, M about a day, L several days.

| Order | ID | Item | A question it answers | Priority | Size | Needs |
|---|---|---|---|---|---|---|
| 1 | SE-17 | Read any table, not only campaign files | "Analyse column `revenue` by `region`" | P0 | L | – |
| 2 | SE-18 | t, F and chi-square distributions | None directly. Most methods below need them | P0 | M | – |
| 3 | SE-19 | Describe a numeric column | "What does order value look like? Are there outliers?" | P0 | S | SE-17 |
| 4 | SE-20 | Compare averages: one mean, two groups, before and after | "Did average order value change?" | P0 | M | SE-17, SE-18 |
| 5 | SE-21 | Sample size and power | "How many customers does the test need?" | P0 | M | SE-18 |
| 6 | SE-16 | Interval for the percent change and the ratio | "How certain is the +12% lift?" | P0 | S | – |
| 7 | SE-22 | Test a two-way table | "Does the plan type depend on the region?" | P1 | M | SE-17, SE-18 |
| 8 | SE-24 | Correct for many comparisons | "We compared 10 segments. Which differences hold?" | P1 | S | – |
| 9 | SE-23 | Compare more than two averages | "Do the four stores differ?" | P1 | M | SE-18, SE-20, SE-24 |
| 10 | SE-25 | Linear regression | "How does price relate to sales if season is held constant?" | P1 | L | SE-17, SE-18, decision 1 |
| 11 | SE-27 | Guide from the question to the method | "Which test do I need?" | P1 | M | SE-20, SE-22 |
| 12 | SE-26 | Tutor mode | "Explain this test with an example and check my reasoning" | P1 | M | SE-27 |
| – | SE-28 | Logistic regression | "What predicts churn?" | P2 | L | SE-25 |
| – | SE-30 | Evaluate a classifier | "Is this churn model good enough to use?" | P2 | M | SE-17 |
| – | SE-29 | Rank-based tests | "The data are very skewed. What now?" | P2 | M | SE-17 |
| – | SE-31 | Bayesian A/B comparison | "How probable is it that B is better?" | P2 | M | – |
| – | SE-32 | Difference in differences | "What did the price change cause, without a random test?" | P2 | L | SE-25 |
| – | SE-33 | Forecasting | "What sales do we expect next quarter?" | P2 | L | SE-17 |
| – | SE-14 | Rest from v0.2.0: monthly files, other encodings, rounding noise | – | P2 | M | SE-17 covers part of it |
| – | SE-15 | Rest from v0.2.0: personas, strategy, competitive analysis | – | P2 | L | User interviews |

If time is short, stop after order 6. Averages, planning and the interval for the lift are useful together.

## Done means, for every method

1. The result agrees with an independent reference. SciPy or Statsmodels is compared on at least 1,000 random cases, and the [NIST reference datasets](https://www.itl.nist.gov/div898/strd/) with certified values are used where they fit: averages, analysis of variance and linear regression.
2. Every estimate of an effect has an interval.
3. The calculator checks what it can, such as sample size and group sizes. It lists the assumptions that only the user can confirm.
4. If the data can be read in two ways, or the method does not fit, the result is withheld with a reason.
5. The reference index has an entry with source, section, assumptions and an original worked example.
6. The skill text covers the method, and at least three development cases were tried with Claude. All replies are published.
7. Branch coverage stays at 95% or more, and the mutation score at 85% or more.
8. Every field of a v0.2.0 report keeps its name and meaning.

## Acceptance criteria

### SE-17 Read any table
- The user or Claude names the columns and their role: number, category, yes/no or ID. The calculator does not guess the role.
- The rules of v0.2.0 for number formats, currencies, IDs and yes/no codes apply to every column.
- Campaign files work as before, with the same output.

### SE-18 Distributions
- Probabilities and critical values of the t, F and chi-square distributions differ from SciPy by less than 1e-10, also for very small probabilities and for 1 to 1,000,000 degrees of freedom.

### SE-19 Describe a numeric column
- Number of values, missing values, mean, median, standard deviation, quartiles, smallest and largest value. The quartile rule is named.
- Unusual values are listed with their record number and never removed.

### SE-20 Compare averages
- A 95% interval for one mean. Welch's test for two independent groups. A paired test for two measurements of the same unit.
- The user must state whether the data are paired. The two designs give different results for the same numbers.
- Strong skew in a small sample gives a caution.

### SE-21 Sample size and power
- For two proportions and for two means: the sample size for a given difference, level and power, and the power for a given sample size.
- The result for proportions agrees with a simulation of the test that the calculator really uses.
- Power calculated from the observed effect after the test is refused, with a reason.

### SE-16 Interval for the percent change and the ratio
- The method is chosen by a comparison of the real coverage of at least two published methods, and the comparison is published.
- Without successes in group A the interval is undefined, with a reason.

### SE-22 Two-way table
- Chi-square test with the expected counts, and Cramér's V as the size of the relationship.
- Small expected counts give a caution. For 2 × 2 tables Fisher's exact test from v0.2.0 is used.

### SE-24 Many comparisons
- Holm and Benjamini-Hochberg, with a sentence on what each one controls.
- The number of comparisons made is entered, not only the ones that look interesting.

### SE-23 More than two averages
- Welch's analysis of variance, then pairwise Welch tests with Holm's correction. Tukey's method needs another distribution and can follow.

### SE-25 Linear regression
- Coefficients with intervals, standard errors that allow for unequal variance, R² and adjusted R².
- Checks for strongly related predictors, influential records and patterns in the residuals.
- The text never turns a coefficient into a cause without a design that supports it.

### SE-27 Guide to the method
- Given the question, the type of the outcome, the number of groups and the design, the guide names one method with its reason, or says that none of the implemented methods fits.

### SE-26 Tutor mode
- Explains the formula, uses an original example and asks the learner to interpret the result before showing the answer.
- Asks about course rules first if the question looks like graded work.

## Sources

The titles were checked online on 2026-12-14. The pages must be read before a method is built on them. The OpenStax books stay links for human readers, because their terms restrict use with generative AI.

| Items | NIST/SEMATECH e-Handbook | Introduction to Modern Statistics, 2e |
|---|---|---|
| SE-19 | – | [5 Exploring numerical data](https://openintrostat.github.io/ims/explore-numerical.html) |
| SE-20 | [1.3.5.2](https://www.itl.nist.gov/div898/handbook/eda/section3/eda352.htm), [1.3.5.3](https://www.itl.nist.gov/div898/handbook/eda/section3/eda353.htm), [7.3.1.1](https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm) | [19](https://openintrostat.github.io/ims/inference-one-mean.html), [20](https://openintrostat.github.io/ims/inference-two-means.html) and [21](https://openintrostat.github.io/ims/inference-paired-means.html) Inference for means |
| SE-21 | [7.2.2.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc222.htm) and [7.2.4.2](https://www.itl.nist.gov/div898/handbook/prc/section2/prc242.htm) Sample sizes required | – |
| SE-22 | [7.4.5 Comparing the results of classifying](https://www.itl.nist.gov/div898/handbook/prc/section4/prc45.htm) | [18 Inference for two-way tables](https://openintrostat.github.io/ims/inference-tables.html) |
| SE-23 | [7.4.3 Are the means equal?](https://www.itl.nist.gov/div898/handbook/prc/section4/prc43.htm), [7.4.7.1 Tukey's method](https://www.itl.nist.gov/div898/handbook/prc/section4/prc471.htm) | [22 Inference for comparing many means](https://openintrostat.github.io/ims/inference-many-means.html) |
| SE-25 | [4.1.4.1 Linear Least Squares Regression](https://www.itl.nist.gov/div898/handbook/pmd/section1/pmd141.htm), [4.4.4 Model fit](https://www.itl.nist.gov/div898/handbook/pmd/section4/pmd44.htm) | [24](https://openintrostat.github.io/ims/inf-model-slr.html) and [25](https://openintrostat.github.io/ims/inf-model-mlr.html) Inference for linear regression |
| SE-28 | – | [9](https://openintrostat.github.io/ims/model-logistic.html) and [26](https://openintrostat.github.io/ims/inf-model-logistic.html) Logistic regression |

SE-16, SE-24 and SE-29 to SE-33 still need a source.

## Evaluation without additional cost

- Each method gets its own development cases, run inside the existing Claude plan.
- The [smaller benchmark](benchmark-proposal.md#lower-cost-design) is worth more after v0.3.0, because harder questions can show whether the skill helps. It needs cases from other authors and the approval of the product owner.

## Decisions for the product owner

1. **May the calculator use other packages?** Recommendation: no for orders 1 to 9. The distributions can be written with the standard library and checked against SciPy. Decide for regression after a one-day trial, because numerical stability is harder there. NumPy would make it easier, but the skill would then depend on what is installed where Claude runs it.
2. **Which topics come first?** If your courses need regression earlier, SE-25 can move ahead of SE-21. A list of topics is enough. Please do not add course material to this public repository.
3. **Is P0 alone enough for v0.3.0?** Recommendation: yes. Release after order 6, and add the P1 items one by one in later versions.
