# Verification and validation strategy: v0.3.0

Prepared 2026-12-15 for milestone M0. It extends the practice of v0.2.0 (branch coverage, mutation score and hand-picked faults, reported separately: [D-07](../decision-log.md)) to a general engine. **The conclusions of the v0.2.0 evaluation are not changed by anything here.**

## Three kinds of quality

Each is measured separately and never combined into one figure.

| Kind | Question | Evidence |
|---|---|---|
| Software correctness | Does the code do what its specification says? | Unit, property, boundary, invalid-input, regression and mutation tests; CI on several platforms |
| Method correctness | Is the specified method the right one, and are its numbers right? | Agreement with independent references; a source read by a person; assumptions listed |
| AI interpretation quality | Does Claude choose, explain and cite correctly, and keep to the calculator's numbers? | Development cases and, if approved, a benchmark, graded against a written rubric |

Passing software tests says nothing about AI interpretation quality, and the reverse.

## Risk classes

| Class | What | Required verification |
|---|---|---|
| R1 | A number a decision may rest on: estimates, intervals, tests, power, sample size | All test types below; an independent reference; a tolerance analysis; hand-picked faults |
| R2 | Reading and validating data | Boundary, invalid-input, property-based and random-input tests; hand-picked faults; limits measured |
| R3 | Descriptions, messages and reference entries | Tests that the fields exist and agree with the numbers; a person reviews wording |

## Test types

| Type | Meaning here | Classes |
|---|---|---|
| Published examples | Worked examples from a cited source, re-entered by hand | R1 |
| Independent expected results | Values from code that shares nothing with the implementation: certified data (NIST StRD), exact fractions, exact enumeration, or another library | R1 |
| Tolerance analysis | The agreement required and why; see below | R1 |
| Boundary | At and beyond each limit and each special value (n = 0, 1, 2; rates 0 and 1; zero variance) | R1, R2 |
| Property-based | Seeded random inputs with properties that must hold (for example, every cell counted once) | R1, R2 |
| Invalid input | Wrong options, damaged files, non-finite values | R1, R2 |
| Regression | The v0.2.0 suite unchanged; example outputs compared | All |
| Mutation | Cosmic Ray over the whole engine, at least 85% of mutants killed; survivors explained | R1, R2 |
| Hand-picked faults | Plausible mistakes that the tests must notice | R1, R2 |
| Cross-platform | CI on Linux and Windows, Python 3.10 to 3.14 | All |
| Reproducibility | The same input gives the same output; packages built twice are identical | All |

**Independence rule.** A method is never validated only against the library used to implement it. If a method used SciPy, comparing it with SciPy would prove nothing; it would need certified values, exact results or a different implementation.

## Tolerances

Proposed for M2 to M4; each method's tests state the one they use.

| Reference | Agreement required |
|---|---|
| Exact arithmetic (fractions, enumeration) | Equal, or within 1e-12 relative after conversion to floating point |
| NIST StRD certified values | At least 9 significant digits, unless a dataset's difficulty makes fewer the honest target; then the number used is recorded with the reason |
| Published examples | To the digits printed in the source |
| Another implementation on random cases | Within 1e-9 relative, or 1e-12 absolute near zero |
| Simulated coverage or power | Within 3 Monte Carlo standard errors of the stated value; the number of simulations recorded |

A tolerance is never widened to make a failing comparison pass. A failing comparison is investigated and recorded.

## Explicit handling

Every method must handle these cases with a reason in its output, never with a silent default:

| Case | Required behaviour |
|---|---|
| Insufficient sample | Result withheld with the reason and the minimum the method needs |
| Ambiguous data | Result withheld until the user decides (as the data quality report does) |
| Violated assumption that the engine can check | Reported; the result is withheld where the method is invalid, shown with a caution where it is only weakened |
| Missing values | Excluded with counts and reasons; never imputed |
| Non-finite result | Never returned as `NaN` or infinity in JSON (the command line refuses them); reported with a reason |

## Evidence for M1 so far

Measured on 2026-12-15 on the development machine (Windows 11, Python 3.14.11; the full suite also on Python 3.12). CI has not run on the branch: it runs for pull requests and for `main`, and pushing the branch needs the product owner's approval (decision D). It ran later, on the draft pull request: see the [end of M1](README.md#end-of-m1).

| Check | Result |
|---|---|
| Unit and property tests | All pass; the count is in the [overview](README.md#m1-results) |
| Branch coverage | 99%, unchanged gap: one line (`main()` under `if __name__ == '__main__'`) |
| Hand-picked faults | All 102 noticed: the 73 of v0.2.0 and 29 new |
| Mutation score | See the [overview](README.md#m1-results) |
| Random input | 300 random byte strings and 300 random texts give a report, never an exception |
| Metamorphic | 15 generated tables in 4 delimiters and 3 encodings give identical findings and profiles |
| Independent counts | Duplicates and cell counts agree with counts made in the tests from the generated tables |
| Limits | Time and memory measured at 2,000,000 cells |

## AI interpretation quality

The same discipline as v0.2.0: the protocol is written before any run, each run happens once, every reply is published unedited, and failures stay in the record. No run is repeated to get a better answer.

**Without additional cost.** Development cases for each new capability are run within the existing Claude plan, at least three per method (rule 6 of the backlog). They check that Claude runs `profile` before an analysis, asks for each `decision` finding instead of choosing, repeats no cell values that the report withholds, and keeps to the calculator's numbers.

**Rubric dimensions.** Numerical agreement with the calculator; method choice; assumptions named and checked; citations that support the method; abstention when the data or the method do not allow an answer; no causal claim without a design that supports one; p-values worded correctly; no data sent to an outside service.

**Paid evaluation.** Only with the product owner's approval. The [benchmark proposal](../benchmark-proposal.md) gives designs and costs; harder cases from an independent author are needed before a comparison with Claude without the skill can say more than the v0.2.0 pilot did.

**Unchanged v0.2.0 conclusion:** The pilot demonstrated improved agreement with the tested statistical calculator and more appropriate methodological citations. However, the limited and relatively easy evaluation cases did not establish an overall accuracy advantage over unassisted Claude.
