# Mutation records

This document keeps the records of the mutation analysis that the product owner asked for at the M2 closure (D-94): what each kind of result means, where the raw results are, and what an independent reviewer must still check. It is for that reviewer and for anyone who wants to know what the mutation score does and does not show. How the analysis runs is described in the [verification strategy](../v0.3.0/verification-strategy.md) and in `run_mutation_tests.py`.

A mutation run changes one operator or constant of the engine at a time, runs the tests and counts the change as killed when a test fails. The raw score counts every surviving mutant against the engine. The adjusted score leaves out the survivors listed in `equivalent_mutants.json`, each with an argument. These arguments were written by the developer, Claude, and have not been reviewed by anyone else.

## Raw results

All files are kept unchanged. Per-mutant outcomes of killed mutants are not kept; each report lists every survivor and every kill by timeout.

| File | What it is |
|---|---|
| [`m2-final-local.json`](mutation-results/m2-final-local.json) | The final M2 run on the development machine, 16 workers, finished at 19:47 UTC on 2026-12-15, three minutes before commits `b7628b2` and `4892324`. Its counts are those of the [M2 completion report](../v0.3.0/m2-completion-report.md#10-raw-and-adjusted-mutation-results) |
| [`k40-closure-three-modules.json`](mutation-results/k40-closure-three-modules.json) | A run of the three modules changed for the K-40 refusal at the M2 closure (`workbook_archive.py`, `workbook_check.py`, `data_quality.py`). Its 174 stale explanations belong to the modules this run skipped |
| [`distributions-survivors-before-the-gamma-fix.json`](mutation-results/distributions-survivors-before-the-gamma-fix.json) | What each of the 73 unexplained survivors of `distributions.py` changes on 11,346 calls, measured by `assess_surviving_mutants.py` against the engine of commit `207c4c1` |
| [`distributions-survivors-after-the-gamma-fix.json`](mutation-results/distributions-survivors-after-the-gamma-fix.json) | The same for 72 of them, on 11,410 calls, after the correction of D-96. Mutant 46 was timed separately (below) |
| [`switch-thresholds-after-the-gamma-fix.txt`](mutation-results/switch-thresholds-after-the-gamma-fix.txt) | Output of `assess_switch_thresholds.py`: six mutants evaluated exactly at their thresholds |
| [`closure-full-run.json`](mutation-results/closure-full-run.json) | The full run at the M2 closure on the development machine, 16 workers, finished at 21:30 UTC on 2026-12-15. Its engine is that of the M2 baseline proposed in the [closure report](../v0.3.0/m2-closure-report.md#2-m2-baseline-commit); its tests are those of the baseline except two tests of `test_distributions.py` for D-96, extended and added after the run started |
| [`timeout-mutants-memory-207c4c1.json`](mutation-results/timeout-mutants-memory-207c4c1.json) | The memory of the 81 mutants killed by timeout in the final M2 run, each run again for 30 seconds on the files of `207c4c1` by `measure_timeout_memory.py` on the development machine, after CI run 27's mutation job was stopped by its time limit ([timeout-based kills](#timeout-based-kills)) |
| [`closure-survivors-against-the-extended-tests.json`](mutation-results/closure-survivors-against-the-extended-tests.json) | The 67 unexplained survivors of that run, each applied to the engine again and run against the extended `test_distributions.py` by `rerun_survivors.py`: none is killed. No other test file changed, so the survivors of the full run are those of the baseline |

The CI job "Mutation score" runs the whole engine again on every pull request commit; its log holds the summary of that run and, since D-101, its progress. In CI run 27 the job was stopped by its limit of 240 minutes before it printed a result ([closure report](../v0.3.0/m2-closure-report.md#1-ci-run-27)). In run 28, on the baseline's files, it finished in 140 minutes ([closure verification](../v0.3.0/m2-closure-report.md#151-ci-run-28)). In run 29, with the same code, it was stopped by the limit again, with 8,974 of the 9,626 mutants finished at 230 minutes, so it printed no score ([run 29](../v0.3.0/m2-closure-report.md#1512-ci-run-29)). Since D-112 the analysis runs as four shards and one score job. In run 30, the first sharded run, the shards took 36.0 to 67.3 minutes and the score job accounted for all 9,626 mutants, with the same 82 kills by timeout and 66 unexplained survivors as run 28 ([run 30](../v0.3.0/m2-closure-report.md#1514-ci-run-30-and-the-acceptance-conditions)). The full run at the closure is reported in the [M2 closure report](../v0.3.0/m2-closure-report.md#4-mutation-results).

## The six records

The product owner asked for six kinds of result to be kept apart (M2 closure, point 5). Each mutant belongs to exactly one.

| Record | Counted as | Where it is listed | Count at the M2 closure |
|---|---|---|---|
| [Equivalent mutants](#equivalent-mutants) | Left out of the adjusted score | `equivalent_mutants.json`, `category: equivalent` | 178 entries; they explain 186 survivors of the closure run |
| [Tolerance-level numerical differences](#tolerance-level-numerical-differences) | Survivors: against both scores | This document | 32 of the 73; all 32 survive the closure run |
| [Timeout-based kills](#timeout-based-kills) | Killed | `killed_by_timeout_mutants` of each report | 81 in the final M2 run; 81 in the closure run, two of them different |
| [Unexplained survivors](#unexplained-survivors-of-distributionspy) | Survivors: against both scores | `unexplained_survivors` of each report | 73 in the final M2 run, all in `distributions.py`; 67 in the closure run, 66 in `distributions.py` and 1 in `exact_numbers.py` |
| [Nonfunctional differences](#nonfunctional-differences) | Left out of the adjusted score when documented; otherwise survivors | `category: nonfunctional`, and this document | 18 documented; 2 more, each killed by timeout in one of the two full runs and a survivor of the other |
| [Platform-dependent equivalence arguments](#platform-dependent-equivalence-arguments) | Left out of the adjusted score | `category: platform_dependent` | 7 entries |

Each entry of `equivalent_mutants.json` now has a `category`, and `run_mutation_tests.py` refuses an entry without one and counts the documented survivors by category in its report (`documented_by_category`). An entry matches by its file and the text of the original and mutated line, so one entry can explain several survivors with the same text: the 203 entries explained 211 survivors in the final M2 run, and 211 again in the closure run: 186 equivalent, 7 platform-dependent and 18 nonfunctional.

## Equivalent mutants

178 entries argue that no input can tell the mutant from the original. They are spread over 24 modules; the largest numbers are in `distributions.py` (44), `descriptive.py` (15), `exact_numbers.py` (14), `exploration.py` (13), `delimited_table.py` (12) and `workbook_reader.py` (12).

Some arguments rest on how IEEE 754 doubles round: a constant such as `1e150 + 1` is the same double as `1e150`, or a sum such as `1 - lower` with `lower` below 1e-73 is exactly 1.0. These are exact statements about doubles, not tolerances: the mutant gives the identical double. They hold wherever Python's `float` is an IEEE 754 binary64 number, which is the case on every platform that CPython supports.

**Limitation.** An argument can be wrong. Each was checked by the developer against the code and, where a number is involved, by evaluating it; none has been reviewed independently. A wrong argument raises the adjusted score without a test.

## Tolerance-level numerical differences

32 of the 73 unexplained survivors change some results by less than 1e-12 in relative terms, the tolerance of `validate_statistics.py` against exact and 50-digit references:

- 27 change results on the 11,410 calls of the assessment, by at most 4.5e-13.
- 5 change results only exactly at their thresholds, by at most 3.2e-14 (group G below).

None changed a test decision at 0.1, 0.05, 0.01 or 0.001.

They are not documented as equivalent, because a difference can be observed, and they count against both scores. 1e-12 is a tolerance for comparing the engine with a reference; it is not a claim that a difference below it can never matter. A test that asserted one of these values to the last digit would kill the mutant, and would also fail on a correct change of method, so no such test was written.

## Timeout-based kills

A mutant is killed by timeout when the tests do not finish within 30 seconds (D-86). This shows that the mutant makes the tests much slower, usually by an endless or very long loop, not that a test detected a wrong result. The final M2 run had 81:

| Module | Kills by timeout | Operators |
|---|---|---|
| `distributions.py` | 57 | Arithmetic operators 43, comparisons 7, constants 6, a negation 1 |
| `descriptive.py` | 14 | Arithmetic operators |
| `proportions.py` | 3 | Arithmetic operators |
| `exact_numbers.py` | 2 | Arithmetic operators, among them `shift += shift ** 2` (D-86, K-41) |
| `comparison.py` | 2 | Arithmetic operators |
| `workbook_reader.py` | 2 | A constant, `and` replaced by `or` |
| `workbook_sheet.py` | 1 | A constant |

Each is listed with its line in `killed_by_timeout_mutants` of [the report](mutation-results/m2-final-local.json). Whether each would also give a wrong result if it finished was not examined.

The [closure run](mutation-results/closure-full-run.json) also had 81, but two differ. `shift += shift ** 2` in `exact_numbers.py` finished within the limit and survived, and mutant 46 of `distributions.py`, the bisection's midpoint `(low + high) // 1`, was killed by timeout: `distributions.py` 58, `exact_numbers.py` 1, the others as above. Both mutants change only the time the tests take, close to the limit, so which of them is killed depends on the load of the machine ([nonfunctional differences](#nonfunctional-differences)). CI run 28 and the sharded run of the closure verification on the development machine (D-102) killed both by timeout: 82 kills by timeout and 66 unexplained survivors, the same mutants in both runs, and otherwise the same results as the closure run ([closure verification](../v0.3.0/m2-closure-report.md#151-ci-run-28)).

**Memory of these mutants.** After the mutation job of CI run 27 was stopped by its time limit, each of the 81 of the final M2 run was run again for 30 seconds on the development machine, on the files of `207c4c1`, and the memory of its processes was sampled every 0.2 s by `measure_timeout_memory.py` ([result](mutation-results/timeout-mutants-memory-207c4c1.json)). 80 reached the limit again; `shift += shift ** 2` finished in 28 s. Six reached 4.6 to 6.7 GiB in one process: the `**` mutants of `descriptive.py` lines 110, 178, 195, 207 and 231 and of `exact_numbers.py` line 77, which compute ever larger integers. The other 75 used at most 864 MiB in one process; the unmutated suite peaks at 807 MiB in its test process and 1.5 GiB in all its processes together. A CI runner has 16 GB for four workers and a slower processor, which computes less in 30 seconds; whether it ran short of memory in run 27 is not known ([closure report](../v0.3.0/m2-closure-report.md#1-ci-run-27)).

## Unexplained survivors of `distributions.py`

The final M2 run left 73 survivors without an explanation, all in `distributions.py` (C-08). The product owner asked for each to be classified by risk, without accepting or dismissing it automatically and without inventing equivalence arguments (M2 closure, point 10). The disposition is D-96.

### How they were measured

`assess_surviving_mutants.py` runs each mutant in its own copy of the scripts and compares its results with the unchanged engine on a fixed list of calls:

- every point of the validated grid of `validate_statistics.py`: cumulative and upper tail probabilities, binomial probabilities, continuous and binomial quantiles;
- the incomplete beta and gamma functions directly, on and around each switch of method that a mutant moves, and with parameters on both sides of the switch to Stirling's series at 10.

The list had 11,346 calls before the correction and 11,410 after it, when the grid gained the points of D-96. For each mutant it records the number of changed results, the largest relative difference, any error raised, and the test decisions at 0.1, 0.05, 0.01 and 0.001 that changed. `assess_switch_thresholds.py` evaluates six mutants exactly at their thresholds. Mutant 46 was timed separately on three binomial quantiles with 1,000,000 trials.

### What was found

- **No mutant changed a test decision** at 0.1, 0.05, 0.01 or 0.001, before or after the correction.
- **A defect in the engine.** The mutants of `STIRLING_FROM` (group C) changed results by up to 8.2e-10, far above the tolerance. The cause was in the unchanged engine: for a shape parameter of 10 or more, the gamma function's factor was formed from 1 + (x − a) / a, which loses digits when x is far below a. The validated grid did not reach these points. The code now uses x / a itself there (`log_gamma_factor`) (D-96, K-45). This record first gave the size of the defect as up to 2e-9 where the lower tail is below about 1e-30: that was the largest difference on the points measured then, not the largest there is. The [survivor new at the closure](#a-survivor-new-at-the-closure) showed that it was far larger, and `assess_gamma_defect.py` measured it on the engine of `207c4c1`. The relative difference exceeded 1e-12 from x / a = 1e-4, reached 2.9e3, and from x / a = 1e-17 the engine raised `ValueError`, which the interface returns as an `invalid_option` refusal. The search for a chi-square quantile passes there, so every quantile of a probability of 1e-9 or less was refused with 20 degrees of freedom (1e-72 or less with 100). The [validation record](m2-statistics-validation.md#far-below-the-centre-of-the-gamma-function-d-96) gives the details and the checks that now cover the range.
- **Seven mutants refuse a result instead of giving a wrong one.** They loosen or break the stopping test of the beta continued fraction, which then does not converge for t quantiles with half a degree of freedom: the engine raises `ConvergenceError` on 54 calls. A new test of those quantiles kills all seven.

### By group

| Group | What the mutants change | Mutants | Risk class if wrong | Risk | Measured | Disposition |
|---|---|---|---|---|---|---|
| A | The iteration limit `MAX_ITERATIONS` and the decimal digits `FRACTION_DIGITS` of the continued fractions, by one | 4 | Convergence failure | Lower | No observed difference | When a limit is reached the engine raises `ConvergenceError`, tested for both functions; it never returns an unconverged value. Residual risk: a computation that converges in exactly the limit. Review required |
| B | When a series stops: `EPSILON`, and the stopping tests of `log1pmx` and of the gamma series | 6 | Negligible difference within tolerance | Lower | 2 within 1e-12 (up to 4.5e-13); 4 none | Tolerance-level. Residual risk: an input where the series converges slowly. Review required |
| C | The switch to Stirling's series at a = 10 | 3 | Extreme-tail behaviour | High | Up to 8.2e-10 before the correction; up to 1.7e-13 after | **Corrected** in the engine; 32 grid points and a reference check added. The mutants still survive: on the corrected engine both sides of the switch agree within 1.7e-13 |
| D | Which method runs on each side of a switch: series or continued fraction, a function or its mirror, the tail that a quantile solves, a logarithm or its series | 24 | Incorrect boundary behaviour | Medium | 22 within 1e-12 (up to 1.9e-13); 2 none | Tolerance-level: both methods are valid on both sides near the switch, and they agree within 1.9e-13 there. **Restriction:** accuracy is claimed only on the tested grid (D-89); `check_special_functions.py` now tests both sides of the switches in CI. Review required |
| E | The tolerance and stopping test of the beta continued fraction | 14 | Convergence failure | High | 7 raise `ConvergenceError` on 54 calls; 7 none | **7 killed** by `test_quantiles_with_half_a_degree_of_freedom_are_found`; the failure is a refusal, never a wrong number. The other 7 change the tolerance or the stopping test in ways that made no difference on any call. Review required |
| F | The guards of the continued fractions that replace a denominator near zero with 1e-300 (Lentz's method) | 15 | Numerical instability | Lower | No observed difference | The guards act only when an intermediate value falls below 1e-300, which none of the 11,410 calls reached. What such an input would do under these mutants was not measured. Review required |
| G | The far-tail switches of D-89, `>` replaced by `>=` or `<` by `<=` | 5 | Extreme-tail behaviour | Medium | None on the grid; up to 3.2e-14 exactly at the thresholds | Tolerance-level: at the threshold the series term and the computed tail agree within 3.2e-14. Review required |
| H | The tie tolerance of the binomial quantile, `>` replaced by `>=` | 1 | Incorrect boundary behaviour | Medium | No observed difference, also at exact ties | The mutant acts only when a tail differs from the probability by exactly the tie tolerance times it. Review required |
| I | The midpoint of the binomial quantile's bisection: `// 2` replaced by `// 1` | 1 | Performance-only impact | Lower | Same quantiles, 14 to 17 s instead of 0.01 to 0.02 s for 1,000,000 trials | Nonfunctional; see [below](#nonfunctional-differences). It survives because the tests of large binomial quantiles still finish within the 30-second limit |

**In the eight classes the product owner named:**

| Class | Mutants | Of which high risk |
|---|---|---|
| Potentially incorrect probability, p-value or confidence interval | None beyond 1e-12 after the correction; before it, the 3 of group C exposed the engine's own error | 3, corrected |
| Incorrect hypothesis-test decision | None observed | None |
| Numerical instability | 15 (F) | None |
| Extreme-tail behaviour | 8 (C, G) | 3 (C), corrected |
| Convergence failure | 18 (A, E) | 14 (E): 7 killed, 7 without observed difference |
| Incorrect boundary behaviour | 25 (D, H) | None |
| Performance-only impact | 1 (I) | None |
| Negligible difference within a justified tolerance | 6 (B) | None |

Nothing was added to `equivalent_mutants.json` for these mutants. After the correction 66 of the 73 remain unexplained survivors and count against both scores. The [full run at the closure](mutation-results/closure-full-run.json) confirms 65 of them: the 7 are killed, and mutant 46 is killed by timeout. It also has one survivor that the final M2 run did not have.

### A survivor new at the closure

`low_key = float_key(-LARGEST if name in ('normal', 't') else 0.0)` → `else -1.0` (line 327) starts the search for a chi-square or F quantile at −1 instead of 0. Every argument up to 0 has the tails (0, 1), so the search ends at the same double. On the way it passes through very small arguments that the original search never reaches: for the upper 0.05 quantile with 20 degrees of freedom, the smallest argument evaluated is 1.49e-154 instead of 1.5.

In the final M2 run the mutant was killed, but only because the engine of `207c4c1` raised `ValueError` at those arguments. That is the defect of D-96, and it was larger than this record had measured ([what was found](#what-was-found)). On the corrected engine no result changes. It is classed as incorrect boundary behaviour, lower risk. **Rationale:** the tails are the same at −1 and at 0. **Residual risk:** none observed. **Review requirement:** part of the independent review of D-94. It is not documented as equivalent, and counts against both scores.

### Mutant by mutant

The index is the position in `unexplained_survivors` of [the report](mutation-results/m2-final-local.json); the line is that of commit `207c4c1`; from line 226 on, the corrected file has each line one further down. "Before" and "after" refer to the correction of D-96.

| Index | Line | Group | Change | Before the correction | After the correction | Outcome |
|---|---|---|---|---|---|---|
| 50 | 39 | A | `= 100_000` → `= 100001` | none | none | No observed difference |
| 55 | 39 | A | `= 100_000` → `= 99999` | none | none | No observed difference |
| 6 | 42 | B | `** -53` → `** - 52` | 89 calls, up to 1.0e-14 | 89 calls, up to 1.0e-14 | Within 1e-12 |
| 28 | 44 | A | `= 40` → `= 41` | none | none | No observed difference |
| 37 | 44 | A | `= 40` → `= 39` | none | none | No observed difference |
| 51 | 46 | C | `= 10.0` → `= 11.0` | 858 calls, up to 8.2e-10 | 866 calls, up to 1.7e-13 | Within 1e-12 |
| 56 | 46 | C | `= 10.0` → `= 9.0` | 849 calls, up to 4.1e-10 | 850 calls, up to 1.7e-13 | Within 1e-12 |
| 72 | 115 | D | `abs(u) > 0.2:` → `abs(u) >= 0.2:` | 6 calls, up to 1.1e-13 | 6 calls, up to 1.1e-13 | Within 1e-12 |
| 8 | 121 | B | `abs(total) * 0.01:` → `abs(total) / 0.01:` | 160 calls, up to 4.5e-13 | 160 calls, up to 4.5e-13 | Within 1e-12 |
| 31 | 121 | B | `abs(total) * 0.01:` → `abs(total) // 0.01:` | none | none | No observed difference |
| 62 | 121 | B | `abs(total) * 0.01:` → `abs(total) % 0.01:` | none | none | No observed difference |
| 66 | 121 | B | `* 0.01:` → `* 1.01:` | none | none | No observed difference |
| 1 | 130 | D | `ratio < 0.5` → `ratio <= 0.5` | none | none | No observed difference |
| 9 | 141 | D | `b >= STIRLING_FROM:` → `b > STIRLING_FROM:` | none | none | No observed difference |
| 17 | 154 | D | `a >= STIRLING_FROM` → `a > STIRLING_FROM` | 97 calls, up to 2.5e-14 | 97 calls, up to 2.5e-14 | Within 1e-12 |
| 24 | 154 | D | `b >= STIRLING_FROM:` → `b > STIRLING_FROM:` | 116 calls, up to 1.7e-13 | 116 calls, up to 1.7e-13 | Within 1e-12 |
| 33 | 160 | D | `a >= STIRLING_FROM` → `a > STIRLING_FROM` | 126 calls, up to 1.4e-14 | 126 calls, up to 1.4e-14 | Within 1e-12 |
| 39 | 160 | D | `b >= STIRLING_FROM:` → `b > STIRLING_FROM:` | 111 calls, up to 7.8e-14 | 111 calls, up to 7.8e-14 | Within 1e-12 |
| 0 | 170 | D | `x > 0.5` → `x >= 0.5` | 1 calls, up to 2.2e-16 | 1 calls, up to 2.2e-16 | Within 1e-12 |
| 3 | 182 | D | `x > 0.5` → `x >= 0.5` | 1 calls, up to 2.2e-16 | 1 calls, up to 2.2e-16 | Within 1e-12 |
| 14 | 184 | E | `Decimal(TINY), Decimal(10) **` → `Decimal(TINY), Decimal( 11) **` | none | none | No observed difference |
| 16 | 184 | E | `-(FRACTION_DIGITS - 15)` → `-(FRACTION_DIGITS \| 15)` | ConvergenceError on 54 calls | ConvergenceError on 54 calls | Killed by a new test |
| 21 | 184 | E | `Decimal(TINY), Decimal(10) **` → `Decimal(TINY), Decimal( 9) **` | none | none | No observed difference |
| 23 | 184 | E | `-(FRACTION_DIGITS - 15)` → `-(FRACTION_DIGITS ** 15)` | ConvergenceError on 54 calls | ConvergenceError on 54 calls | Killed by a new test |
| 29 | 184 | E | `- 15)` → `- 16)` | none | none | No observed difference |
| 32 | 184 | E | `-(FRACTION_DIGITS - 15)` → `-(FRACTION_DIGITS + 15)` | ConvergenceError on 54 calls | ConvergenceError on 54 calls | Killed by a new test |
| 38 | 184 | E | `- 15)` → `- 14)` | none | none | No observed difference |
| 57 | 184 | E | `-(FRACTION_DIGITS - 15)` → `-(FRACTION_DIGITS ^ 15)` | none | none | No observed difference |
| 61 | 184 | E | `** -(FRACTION_DIGITS -` → `** ~(FRACTION_DIGITS -` | none | none | No observed difference |
| 65 | 184 | E | `Decimal(10) ** -(FRACTION_DIGITS` → `Decimal(10) // -(FRACTION_DIGITS` | ConvergenceError on 54 calls | ConvergenceError on 54 calls | Killed by a new test |
| 69 | 184 | E | `-(FRACTION_DIGITS - 15)` → `-(FRACTION_DIGITS * 15)` | ConvergenceError on 54 calls | ConvergenceError on 54 calls | Killed by a new test |
| 71 | 184 | E | `-(FRACTION_DIGITS - 15)` → `-(FRACTION_DIGITS << 15)` | ConvergenceError on 54 calls | ConvergenceError on 54 calls | Killed by a new test |
| 4 | 186 | F | `abs(d) > tiny` → `abs(d) != tiny` | none | none | No observed difference |
| 10 | 186 | F | `abs(d) > tiny` → `abs(d) >= tiny` | none | none | No observed difference |
| 45 | 186 | F | `abs(d) > tiny` → `abs(d) is not tiny` | none | none | No observed difference |
| 11 | 192 | F | `abs(d) > tiny` → `abs(d) != tiny` | none | none | No observed difference |
| 18 | 192 | F | `abs(d) > tiny` → `abs(d) >= tiny` | none | none | No observed difference |
| 49 | 192 | F | `abs(d) > tiny` → `abs(d) is not tiny` | none | none | No observed difference |
| 19 | 194 | F | `abs(c) > tiny` → `abs(c) != tiny` | none | none | No observed difference |
| 25 | 194 | F | `abs(c) > tiny` → `abs(c) >= tiny` | none | none | No observed difference |
| 54 | 194 | F | `abs(c) > tiny` → `abs(c) is not tiny` | none | none | No observed difference |
| 12 | 196 | E | `1) <= tolerance:` → `1) < tolerance:` | none | none | No observed difference |
| 58 | 196 | E | `d - 1)` → `d % 1)` | ConvergenceError on 54 calls | ConvergenceError on 54 calls | Killed by a new test |
| 2 | 208 | D | `+ 1) /` → `+ 2) /` | 1,305 calls, up to 1.8e-13 | 1,305 calls, up to 1.8e-13 | Within 1e-12 |
| 5 | 208 | D | `x < (a` → `x <= (a` | 175 calls, up to 5.5e-14 | 175 calls, up to 5.5e-14 | Within 1e-12 |
| 7 | 208 | D | `+ 1) /` → `+ 0) /` | 1,261 calls, up to 1.9e-13 | 1,261 calls, up to 1.9e-13 | Within 1e-12 |
| 15 | 208 | D | `+ 2):` → `+ 3):` | 524 calls, up to 1.4e-13 | 524 calls, up to 1.4e-13 | Within 1e-12 |
| 22 | 208 | D | `+ 2):` → `+ 1):` | 765 calls, up to 6.3e-14 | 765 calls, up to 6.3e-14 | Within 1e-12 |
| 30 | 208 | D | `(a + 1)` → `(a * 1)` | 1,261 calls, up to 1.9e-13 | 1,261 calls, up to 1.9e-13 | Within 1e-12 |
| 47 | 208 | D | `(a + 1)` → `(a ** 1)` | 1,261 calls, up to 1.9e-13 | 1,261 calls, up to 1.9e-13 | Within 1e-12 |
| 52 | 208 | D | `(a + 1)` → `(a / 1)` | 1,261 calls, up to 1.9e-13 | 1,261 calls, up to 1.9e-13 | Within 1e-12 |
| 43 | 217 | C | `a >= STIRLING_FROM:` → `a > STIRLING_FROM:` | 25 calls, up to 8.2e-10 | 29 calls, up to 1.4e-14 | Within 1e-12 |
| 13 | 226 | D | `x < a` → `x <= a` | 38 calls, up to 1.6e-14 | 38 calls, up to 1.6e-14 | Within 1e-12 |
| 53 | 226 | D | `a + 1:` → `a * 1:` | 96 calls, up to 8.8e-15 | 96 calls, up to 8.8e-15 | Within 1e-12 |
| 64 | 226 | D | `a + 1:` → `a ** 1:` | 96 calls, up to 8.8e-15 | 96 calls, up to 8.8e-15 | Within 1e-12 |
| 67 | 226 | D | `+ 1:` → `+ 2:` | 86 calls, up to 1.7e-14 | 86 calls, up to 1.7e-14 | Within 1e-12 |
| 68 | 226 | D | `a + 1:` → `a / 1:` | 96 calls, up to 8.8e-15 | 96 calls, up to 8.8e-15 | Within 1e-12 |
| 70 | 226 | D | `+ 1:` → `+ 0:` | 96 calls, up to 8.8e-15 | 96 calls, up to 8.8e-15 | Within 1e-12 |
| 36 | 231 | B | `term <= total` → `term < total` | none | none | No observed difference |
| 26 | 242 | F | `abs(d) > TINY` → `abs(d) != TINY` | none | none | No observed difference |
| 34 | 242 | F | `abs(d) > TINY` → `abs(d) >= TINY` | none | none | No observed difference |
| 60 | 242 | F | `abs(d) > TINY` → `abs(d) is not TINY` | none | none | No observed difference |
| 35 | 244 | F | `abs(c) > TINY` → `abs(c) != TINY` | none | none | No observed difference |
| 40 | 244 | F | `abs(c) > TINY` → `abs(c) >= TINY` | none | none | No observed difference |
| 63 | 244 | F | `abs(c) > TINY` → `abs(c) is not TINY` | none | none | No observed difference |
| 44 | 259 | G | `abs(x) > FAR_T:` → `abs(x) >= FAR_T:` | none | none on the grid; 4 calls at the threshold, up to 2.3e-15 | Within 1e-12 at the threshold |
| 20 | 270 | G | `x < NEAR_ZERO:` → `x <= NEAR_ZERO:` | none | none on the grid; 2 calls at the threshold, up to 2.5e-14 | Within 1e-12 at the threshold |
| 48 | 277 | G | `ratio > FAR_RATIO:` → `ratio >= FAR_RATIO:` | none | none on the grid; 4 calls at the threshold, up to 3.2e-14 | Within 1e-12 at the threshold |
| 27 | 280 | G | `ratio < 1` → `ratio <= 1` | none | none on the grid; 3 calls at the threshold, up to 3.2e-14 | Within 1e-12 at the threshold |
| 42 | 280 | G | `< 1 /` → `< 2 /` | none | none on the grid; 3 calls at the threshold, up to 3.2e-14 | Within 1e-12 at the threshold |
| 41 | 319 | D | `probability < 0.5` → `probability <= 0.5` | 81 calls, up to 1.1e-15 | 81 calls, up to 1.1e-15 | Within 1e-12 |
| 59 | 351 | H | `probability) > TIE_TOLERANCE` → `probability) >= TIE_TOLERANCE` | none | none | No observed difference |
| 46 | 363 | I | `// 2` → `// 1` | none; 14 to 17 s instead of 0.01 to 0.02 s for 1,000,000 trials | none; 14 to 17 s instead of 0.01 to 0.02 s for 1,000,000 trials | Nonfunctional |

## Nonfunctional differences

These mutants change how much memory or time the engine uses, not its results (K-41).

| Mutants | Where | Record | Effect |
|---|---|---|---|
| 18 | `workbook_archive.py` (9), `workbook_sheet.py` (9) | Documented, `category: nonfunctional` (D-70) | They change the size of each read from a workbook part. Memory use per read changes; the limits of ADR-13 still bound the whole |
| 1 | `exact_numbers.py`: `shift += shift ** 2` | Killed by timeout in the final M2 run (D-86); an unexplained survivor of the closure run, against both scores | The same square roots on 3,006 values, but 1.2 s instead of 0.009 s for all of them, and 0.57 s for one value near 2^-1993. The whole test suite took 26.9 s instead of 6.4 s on a copy of the repository at the closure, close to the limit of 30 s |
| 1 | `distributions.py`, mutant 46: the bisection's midpoint `(low + high) // 1` | Unexplained survivor of the final M2 run, against both scores; killed by timeout in the closure run | The same three quantiles with 1,000,000 trials (501,545, 500,000 and 498,455) took 13.9, 15.4 and 17.1 s instead of 0.01 to 0.02 s on the development machine at the closure |

No test measures the memory of one read or the time of one calculation; a time limit in a test would depend on the machine. A host must set a time limit per analysis (K-36).

## Platform-dependent equivalence arguments

16 documented mutants replace a comparison with `is` or `is not`, or the reverse: 12 from M1 and 4 from M2. Python promises nothing about whether two equal numbers or strings are one object, except for types, `True`, `False` and `None`.

- **9 hold in any Python implementation.** They compare types (5 entries), Boolean results (1), constants that the code assigns by reference (2), or a comparison that is false either way where it is reached (1). These are `category: equivalent`.
- **7 rely on CPython**, which keeps one object for each integer from -5 to 256 and for each name written in the program, and returns the same string when there is nothing to strip. 6 are from M1 and 1 from M2 (`exploration.py`). These are `category: platform_dependent` (K-42).

The engine's own code uses the ordinary comparisons in all 7 places, so the engine does not depend on CPython here. The limitation is in the tests: on CPython they cannot notice if such a comparison is ever changed to `is`. CI runs CPython 3.10 to 3.14 on Linux and Windows; no test runs on another implementation, such as PyPy.

Five kills of M2 mutants also rely on CPython: they are detected because CPython makes a new object for each integer above 256 (`exploration.py` 2, `descriptive.py` 2, `distributions.py` 1). On another implementation those mutants might survive.

## Independent review requirement

Established at the M2 closure (D-94). Before v0.3.0 is released, a reviewer who did not write the code reviews:

1. **The equivalence arguments**: every platform-dependent and nonfunctional entry, every entry for `distributions.py`, `descriptive.py` and `exact_numbers.py`, and a random sample of the rest, with the sample and how it was drawn recorded.
2. **The disposition of the unexplained survivors** in this document, with the raw results above.
3. **The high-risk statistical implementations**: the continued fractions and series of the incomplete beta and gamma functions and their switches, Stirling's series and its switch at 10, the far-tail formulas of D-89, the quantile solvers including the binomial search and its tie rule, and the exact arithmetic of `exact_numbers.py`.

Each review is recorded here with the reviewer's name and qualification, the date, the commit reviewed, the scope, the findings and what was done about them. A finding is handled like any other defect: with a test or a correction, or with a recorded decision.

**What counts.** The requirement is for a person with expertise in statistical computing. A review by another AI agent can add evidence and may be recorded here, marked as an AI review with the model and the prompt; it is never presented as independent human expert validation. No paid external review is commissioned without the product owner's approval. Who carries out the review is an open decision of the [decision log](../decision-log.md#open-decisions). Before any commercial release, a wider review by a human expert is also required (D-105); the [review package](independent-review-package.md) lists what both reviews cover and how to record them.

| Date | Reviewer | Kind | Commit | Scope | Findings |
|---|---|---|---|---|---|
| | No review has been made yet | | | | |

## Corrections

- **K-42 and D-70 counts** (corrected at the M2 closure). D-70 spoke of 14 mutants from M1 that rely on CPython, and K-42 of 15 with M2. On inspection, `equivalent_mutants.json` at the end of M1 (`aaafd48`) had 12 entries that replace a comparison with `is` or `is not` or the reverse, of which 6 rely on CPython; at `207c4c1` it had 16, of which 7 rely on CPython. D-70 stays as it was written; K-42 and this document give the corrected counts.
- **The size of the defect of D-96** (corrected at the M2 closure). This record, D-96, K-45 and the validation record first gave it as a loss of up to 2e-9 of relative accuracy where the lower tail is below about 1e-30. That was the largest difference on the points measured then. Measured over the whole range with `assess_gamma_defect.py`, the difference reached 2.9e3, the engine raised `ValueError` from x / a = 1e-17, and chi-square quantiles of probabilities of 1e-9 or less were refused with 20 to 100 degrees of freedom. The documents now give the measured size and say what they first said.
