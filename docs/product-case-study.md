# Product case study | StatEvidence AI

## Product hypothesis
A business analyst or product manager using a structured statistical skill plus deterministic calculations will make fewer denominator and missing-data errors than with an unstructured AI chat alone. This is a hypothesis. The [pilot](../evaluation/pilot/results.md) did not confirm it: Claude without the skill already avoided almost all of these errors on routine questions. The measured benefit so far is that more answers agree with a tested calculator whose output can be recalculated.

## Users and job to be done
When I analyze a campaign or product experiment, I want to distinguish credible evidence from missing or inconsistent data so I can recommend an action without overstating the result.

## MVP requirements
| Requirement | Acceptance criterion | Current status |
|---|---|---|
| Data integrity | Invalid schema fails clearly; duplicate and similar IDs block customer-level rates; ambiguous amounts block the mean | Automated tests |
| Traceability | Every rate has explicit numerator and denominator | Local tests |
| Missing outcome handling | Unknown and invalid outcomes remain visible; Y/N and 1/0 codes never change a rate silently | Local tests |
| Experiment calculation | Known-answer comparisons match; invalid counts rejected; interval for the difference at any sample size | Local tests; checked against SciPy and Statsmodels, up to 100 million units |
| Academic grounding | Methods have links to primary academic sources | Section-level links for each implemented method; no retrieval system |
| Reliable agent behavior | Correct method, citations, and communication across evaluation cases | Pilot with 20 cases and a targeted check with 10 development cases, one run each; no accuracy claim |

## Demo interpretation
In the synthetic campaign, 5 of 10 known outcomes are positive, with two additional unresolved outcomes. The 12-row base gives worst/best-case bounds of 5/12 and 7/12. Comparing channels without accounting for sample size, selection effects and missing responses would be premature. First resolve the unknown outcomes, verify purchase-data semantics and confirm whether campaign assignments were randomized.

## Metrics and evaluation design
Primary: exact numeric correctness and correct denominators. Secondary: method selection, correct uncertainty, factual citation accuracy, valid abstention and practical interpretation. Compare a fixed baseline assistant against the same model with the skill using identical prompts and data; track model/version, date, tool availability and repetitions. Use independently checked expected answers and blinded reviewer scoring. Report per-category counts and confidence intervals where appropriate, not just an aggregate score. Target 95% numeric correctness on a future 100+ case benchmark; no achieved agent score is claimed.

## Risks and mitigations
- Incorrect input semantics: explicit schema and assumptions; request a data dictionary when necessary.
- Model overconfidence: deterministic outputs, warnings, human review and an abstention policy.
- Textbook copyright: link to authoritative sources; review license before reuse. OpenStax books are links for human readers only, because their terms restrict use with generative AI.
- Privacy: synthetic public examples, local calculation, no credential or network dependency in the calculator.
- Deployment gap: the evaluations ran in Claude Code only. The first [installation test in claude.ai](../evaluation/acceptance-v0.2.0/results.md) showed why that matters: Claude asked with a clickable question and left out a result, which had not happened in Claude Code. Test other routes before claiming compatibility.

## Portfolio ownership
Record actual contributions, AI assistance, design decisions and validation activities in the project history. Do not represent generated implementation as independently authored or claim usage, revenue or performance without evidence.
