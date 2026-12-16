# Independent review package

This package is for the person who reviews the statistical engine independently. It lists what to review, where the evidence is, how to reproduce it, and how to record the result. It was prepared at the M2 closure verification on 2026-12-15 (D-105). **No review has been made yet.**

## The requirement

- **Before v0.3.0 is released** (D-94): the equivalence arguments of the mutation analysis, the disposition of the unexplained survivors and the high-risk statistical implementations, as listed in the [mutation records](mutation-records.md#independent-review-requirement).
- **Before any commercial release** (D-105): everything in this package, by a person with expertise in statistical computing who did not write the code. The security controls may need a second reviewer with expertise in file parsers and application security.
- **AI-assisted review** may be added with existing resources. It is recorded as "AI-assisted review", with the model, the date, the prompt and its unedited output. It never counts as independent human validation and does not meet either requirement.
- **No paid reviewer** is engaged without the product owner's approval. Who reviews is open decision 3 of the [decision log](../decision-log.md#open-decisions).

## What to review

The code to review is the proposed M2 functional baseline, commit [`50bcf705ab7d200e3ea2107a51c929a11e4f9809`](https://github.com/hbezverkov/stat-evidence-ai/commit/50bcf705ab7d200e3ea2107a51c929a11e4f9809). The commits after it change only documents and the verification tools, as listed in the [M2 closure report](../v0.3.0/m2-closure-report.md#15-closure-verification).

| # | Item | Where the evidence is | Questions for the reviewer |
|---|---|---|---|
| 1 | **The 203 equivalence arguments**: 178 `equivalent`, 18 `nonfunctional`, 7 `platform_dependent`. By file: 44 for `distributions.py`, 18 `workbook_archive.py`, 15 `descriptive.py`, 14 `exact_numbers.py`, 14 `exploration.py`, the rest 13 or fewer each | [`equivalent_mutants.json`](equivalent_mutants.json); the [records](mutation-records.md#equivalent-mutants) | Is each argument true for every input the engine accepts? Does a `platform_dependent` argument hold on the interpreters the product supports? Does a `nonfunctional` one change only time or memory? Review all platform-dependent and nonfunctional entries, all entries of `distributions.py`, `descriptive.py` and `exact_numbers.py`, and a random sample of at least a fifth of the rest, drawn with a recorded seed |
| 2 | **The 81 mutants killed by timeout**: 58 in `distributions.py`, 14 `descriptive.py`, 3 `proportions.py`, 2 `comparison.py`, 2 `workbook_reader.py`, 1 `workbook_sheet.py`, 1 `exact_numbers.py` (closure run). CI run 28 killed the same 81 and `shift += shift ** 2` as well, 82 in all ([closure verification](../v0.3.0/m2-closure-report.md#151-ci-run-28)) | [Timeout-based kills](mutation-records.md#timeout-based-kills); [memory of each](mutation-results/timeout-mutants-memory-207c4c1.json) | Is counting them as killed acceptable? Whether each would also give a wrong result if it finished was not examined. Six use 4.6 to 6.7 GiB within 30 seconds |
| 3 | **The 67 unexplained survivors** of the closure run: 66 in `distributions.py`, `shift += shift ** 2` in `exact_numbers.py`. In CI run 28 the same 66 survived and the last was killed by timeout | [Disposition by risk](mutation-records.md#unexplained-survivors-of-distributionspy) (D-96); [closure run](mutation-results/closure-full-run.json) | Is each disposition supported by its measurement? Should a test kill any of them? They count against both scores |
| 4 | **The probability distributions**: normal, t, chi-square, F and binomial; continued fractions and series of the incomplete beta and gamma functions and their switches, Stirling's series, the quantile solvers and the binomial search with its tie rule | `statevidence/distributions.py` (476 lines); [validation record](m2-statistics-validation.md); `check_special_functions.py` | Are the methods appropriate, and their switches and stopping rules sound? Is the validation grid adequate for the claims made (D-89)? |
| 5 | **The gamma correction (D-96)**: the factor 1 + (x − a) / a lost digits far below a for a ≥ 10; the defect reached a relative 2.9e3 and refused chi-square quantiles before it was corrected | `assess_gamma_defect.py`; [validation record](m2-statistics-validation.md#far-below-the-centre-of-the-gamma-function-d-96); `tests/test_distributions.py` | Is the correction right over the whole range? Is the scan's range enough to show it? |
| 6 | **The extreme tails (D-89, D-97)**: closed forms beyond the switches, down to the smallest doubles; quantiles near the limits of floating point | [The D-89 tests](../v0.3.0/m2-closure-report.md#d-89-tests) | Are the far-tail formulas correct where they are used? Is the claim limited enough: 29 points far in the tails and the tested grid? |
| 7 | **The statistical assumptions** of each implemented method: the definitions of percentiles, standard deviations and outlier fences in the exploration report; the conditions of the tests of v0.2.0 | [Method registry](../v0.3.0/method-registry.md); `.claude/skills/statistical-evidence/references/methods.md` | Are the definitions stated and conventional? Does the engine say which assumptions it checked and which only the user can confirm? |
| 8 | **The numerical tolerances**: 1e-12 relative against exact or 50-digit references; 1e-9 relative against another library, or 1e-12 absolute near zero; a third reference decides when two disagree; steps back between neighbouring doubles of at most 9.6e-14 | `validate_statistics.py`; [verification strategy](../v0.3.0/verification-strategy.md) | Are these tolerances appropriate for business and engineering use? Are any too loose for a value the product reports? |
| 9 | **The security controls**: limits checked before work, workbook inspection without opening, refusal of macros, external links, data connections and embedded objects (K-40), formula-like cells, encodings never guessed | [Security verification](../v0.3.0/security-verification.md), including what is not verified | Are the controls complete for a file uploaded by an untrusted person? What should a penetration test or fuzzing cover? |
| 10 | **The residual risks** | [Risk register](../v0.3.0/risk-register.md), K-19 to K-51 | Is any risk missing or rated too low? |

## How to reproduce the evidence

Python 3.14 from the repository root, on the commit under review. `requirements/excel.txt` adds the optional workbook packages; the reference checks need NumPy, SciPy and mpmath in a separate environment, as `validate_statistics.py` says.

| Evidence | Command | Recorded result at the baseline |
|---|---|---|
| Unit tests | `python -m unittest discover -s tests` | 744 pass; 51 workbook tests skipped without openpyxl |
| Statistics validation | `python docs/validation/validate_statistics.py` | 47,454 comparisons, no failure |
| Special functions | `python docs/validation/check_special_functions.py` | Largest relative differences: gamma 2.95e-14 on 252 points and 1.77e-13 on 51 points far below the centre; beta 1.92e-13 on 891 points. Threshold 1e-12 |
| Range of the gamma defect | `python docs/validation/assess_gamma_defect.py` | Largest relative difference 1.77e-13 for a from 10 to 500; no chi-square quantile refused |
| Hand-picked faults | `python docs/validation/check_test_strength.py` | 141 of 141 noticed, with openpyxl |
| Mutation analysis | `python docs/validation/run_mutation_tests.py --workers 16` (requirements/mutation.txt) | 9,626 mutants, raw 97.11%, adjusted 99.29%; about 40 minutes on 16 workers |

## How to record a review

- Mutation items (1 to 3): in the table of the [mutation records](mutation-records.md#independent-review-requirement).
- Other items: in the table below.
- Each entry gives the date, the reviewer's name and qualification, the kind of review (independent human review, or AI-assisted review with the model), the commit, the scope and sample, the findings, and what was done about each. A finding is handled like any defect: with a test or a correction, or with a recorded decision. The reviewer's notes are kept unchanged beside the entry.

| Date | Reviewer and qualification | Kind | Commit | Scope | Findings | What was done |
|---|---|---|---|---|---|---|
| | No review has been made yet | | | | | |

### Added for M3 (D-115)

The package is prepared as the development goes, not only before a release. The review's scope also covers the following. M3 is built; the evidence is on the branch in local commits, and CI has not run it yet:

| # | Item | Evidence |
|---|---|---|
| 11 | **Statistical method correctness** of every M3 method: the t intervals and tests for one mean, two independent means (Welch) and paired means; the exact and score methods for one proportion; the effect sizes | [M3 inference validation](m3-inference-validation.md); the methods' entries in `references/methods_index.json` and their sources; `inference_methods.py` |
| 12 | **Numerical stability**: the t quantiles at small degrees of freedom, the Welch–Satterthwaite degrees of freedom, cancellation in variances and differences | [M3 inference validation](m3-inference-validation.md): exact fractions for every mean, variance and degree of freedom, and 62 cases where SciPy lost digits and the engine did not ([run 2](m3-inference-validation.md#run-2-no-failures)) |
| 13 | **Confidence intervals**: coverage and the definition of each interval | [M3 inference validation](m3-inference-validation.md): t coverage simulations against criteria set before the run; Wilson coverage reported, not judged |
| 14 | **Hypothesis tests**: hypotheses, sidedness, p-values and the rule at the significance level | [M3 inference validation](m3-inference-validation.md): the exact test's size over every count; the score test's size, which exceeds 5% in 7 of 21 cells; the two-sided rule of the exact test, a convention of this project (D-119) |
| 15 | **Statistical interpretation**: what each report says and never says, such as treating a failure to reject as equality, significance as importance, or association as cause | The interpretation rules of the skill and the report contract: `interpretation` in `inference-1.0.0.schema.json`, `tests/test_inference.py`, the `infer` step of `SKILL.md`. Not evaluated with Claude |
| 16 | **The reporting modes of ADR-17** (added by engineering in M3, D-121): what the privacy-preserving mode withholds, the threshold of 10, complementary suppression, and the eight limits the report states | [ADR-17](../v0.3.0/architecture.md#adr-17-labels-and-statistics-in-exploration-reports), `disclosure.py`, `tests/test_disclosure.py`, risk K-50. Is any disclosure route missing from the stated limits? |
| 17 | **The 69 equivalence arguments added in M3** (D-126): 39 for `inference.py`, 21 `inference_methods.py`, 5 `disclosure.py`, 2 `interface.py`, 2 `analyze.py`, all `equivalent`. 3 earlier entries were removed as stale, 2 of `interface.py` and 1 of `analyze.py`, and the arguments of 2 other entries of `analyze.py` were corrected; the file holds 269. 34 rest on a closed set of values, such as the methods or the alternatives, of which the mutated comparison selects the same members; four rest on the rounding of the ends of the Wilson interval, and two on the zero weights of the exact test; the rest on the identity of types, lists of one element, values never read, counts of at least one, and ranges checked earlier | `equivalent_mutants.json`; the [M3 mutation records](mutation-records.md#m3-risk-based-round). Is each argument true for every input the engine accepts? Review the six arithmetic arguments in full |

### Added with the M3 push approval (D-128, D-129)

The product owner's approval of 2026-12-16 asked the review to cover these as well. Items 16 and 17 above also cover privacy controls and equivalence arguments:

| # | Item | Evidence |
|---|---|---|
| 18 | **The score test's actual significance level** (D-129): computed over every count, without simulation, for 20 to 1,000 trials, it reaches 7.8% at a nominal 5% two-sided (n = 21, null value 0.5) and 2.1% at a nominal 1% one-sided, and comes closer to the level as n p0 (1 - p0) grows. The exact test never exceeds the level. Is the computation right, is the cause (a whole-number count with a skewed distribution) the whole explanation, and is it right to call this expected behaviour rather than a defect? **Confirm the two published sources the record cites but Claude did not open**: Brown, Cai and DasGupta (2001), *Statistical Science* 16(2), and Agresti and Coull (1998), *The American Statistician* 52(2) | [Score-test record](m3-score-test-size.md); `investigate_score_test_size.py` and its [results](inference-results/m3-score-test-size.json); the limitation in `inference.py` (`METHOD_LIMITATIONS`) |
| 19 | **Method-selection safeguards**: the exact test as the default for one proportion and its limit of 10,000 trials; the score test refused below 10 expected successes or failures; independence and outlier review as the user's explicit inputs, never defaults; the paired and independent designs declared, not inferred; the Bonferroni option for several analyses; the rule in `SKILL.md` to keep the exact test unless it is refused or the user asks. Should the score test need a stricter condition, such as n p0 (1 - p0) of at least 100, or should its report give the actual size? Can the engine or the skill reach a method whose assumptions are plainly broken without saying so? | `inference.py`, `inference_methods.py`; `tests/test_inference.py`: `Designs`, `MultipleComparisons`, `Privacy`; the `infer` step of `SKILL.md`; `references/methods.md`, [statistical inference](../../.claude/skills/statistical-evidence/references/methods.md#statistical-inference) |
| 20 | **Effect sizes and assumptions of M3**: each result gives its estimate against the null value (`effect_size`), in the units of the data, with the interval shifted by the same amount; the reading against the user's smallest important difference (`important`, `negligible`, `inconclusive`, `not_assessed`); and each method's assumptions, those checked by the engine and those only the user can confirm (D-120). No standardized effect size is reported. Is the shifted interval the right interval for the effect, and is the three-way reading sound at its boundaries? | `effect_size` and `practical_reading` in `inference.py`; `tests/test_inference.py`: `ReportingFields`; the tolerances of item 8, which M3 uses unchanged ([M3 inference validation](m3-inference-validation.md)) |
| 21 | **The 70 unexplained survivors of the whole engine**, ranked by whether they could change a statistical conclusion. First, 2 in the p-value of `inference_methods.py`: `min(1.0, ...)` to `min(2.0, ...)` in the two-sided p-value, and `p_value == 0` to `p_value <= 0`, which depend on the range of the computed tails. Then 2 in the column check before the analyses (`check_columns`), which could change a refusal. Last, the 66 of `distributions.py`, none of which changed a test decision at 0.1, 0.05, 0.01 or 0.001 on 11,410 calls (D-96). Can any of them change a reported number beyond the tolerance, or a decision? | [M3 risk-based round](mutation-records.md#m3-risk-based-round); [unexplained survivors of `distributions.py`](mutation-records.md#unexplained-survivors-of-distributionspy) |

## Effort

A judgement, not a measurement, for planning: about 5 to 8 reviewer-days for items 1 to 8, and 2 to 4 more for item 9 by a security reviewer. Items 11 to 21 are not estimated yet. The cost depends on who reviews; none is approved.
