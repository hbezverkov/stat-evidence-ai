Measured with the M3 working tree (based on 0b247cb, before its commit) on 2026-12-16; see docs/v0.3.0/performance.md.

Python 3.14.11 on Windows-11-10.0.26300-SP0, Intel64 Family 6 Model 198 Stepping 2, GenuineIntel, 24 logical processors; openpyxl 3.1.5, defusedxml 0.7.1
| File | Size (MiB) | Records × columns | Status or rejection | Time (s) | Peak memory (MiB) |
|---|---|---|---|---|---|
| numbers | 15.52 | 499,999 × 4 | no_findings | 9.75 | 317 |
| distinct_text | 21.98 | 290,000 × 4 | no_findings | 7.24 | 270 |
| many_columns | 5.54 | 1,999 × 1,000 | no_findings | 8.03 | 154 |
| mixed | 10.07 | 249,999 × 8 | decisions_required | 7.97 | 226 |
| workbook_numbers | 15.13 | 499,999 × 4 | no_findings | 20.36 | 408 |
| workbook_distinct_text | 10.94 | 290,000 × 4 | no_findings | 21.44 | 270 |
| workbook_many_columns | 8.09 | 1,999 × 1,000 | no_findings | 15.41 | 195 |
| styles_default_limits | 0.01 | – | archive_exceeds_limits | 0.01 | 50 |
| styles_at_element_limit (compression ratio limit lifted) | 0.01 | 1 × 1 | no_findings | 3.54 | 345 |
| styles_beyond_element_limit (compression ratio limit lifted) | 0.02 | – | workbook_exceeds_limits | 0.27 | 50 |
| shared_strings_at_limit | 0.29 | 1 × 1 | no_findings | 8.69 | 356 |
| shared_strings_beyond_limit | 0.29 | – | workbook_exceeds_limits | 1.15 | 50 |
| all_limits_at_once (compression ratio limit lifted) | 12.93 | 499,999 × 4 | review_recommended | 41.09 | 516 |
| explore_small | 0.0 | 100 × 6 | summaries_available (profile: no_findings) | 0.01 | 50 |
| explore_medium | 0.27 | 10,000 × 6 | summaries_available (profile: no_findings) | 0.44 | 50 |
| explore_large | 8.86 | 333,332 × 6 | summaries_available (profile: no_findings) | 15.01 | 304 |
| explore_wide | 5.54 | 1,999 × 1,000 | summaries_available (profile: no_findings) | 21.04 | 291 |
| explore_high_cardinality | 21.98 | 290,000 × 4 | summaries_available (profile: no_findings) | 15.73 | 269 |
| explore_grouped | 8.87 | 333,332 × 6 | summaries_available (profile: no_findings) | 16.42 | 304 |
| explore_missing_heavy | 6.63 | 249,999 × 8 | summaries_available (profile: review_recommended) | 12.4 | 346 |
| explore_workbook | 9.5 | 333,332 × 6 | summaries_available (profile: no_findings) | 34.25 | 381 |
| infer_large | 8.86 | 333,332 × 6 | completed: reported, reported, reported | 12.62 | 315 |
| normal quantile  at 0.975 | – | – | 1.9599639845400538 | first 0.06 ms, best 0.03 ms | – |
| t upper_quantile {'degrees_of_freedom': 10} at 0.025 | – | – | 2.228138851986275 | first 4.99 ms, best 4.73 ms | – |
| t cumulative_probability {'degrees_of_freedom': 1000000} at -30 | – | – | 6.010047116831718e-198 | first 0.04 ms, best 0.03 ms | – |
| chi_square upper_quantile {'degrees_of_freedom': 1000000} at 1e-10 | – | – | 1009022.6223853256 | first 0.5 ms, best 0.47 ms | – |
| f upper_quantile {'numerator_degrees_of_freedom': 1000, 'denominator_degrees_of_freedom': 1000} at 1e-10 | – | – | 1.4974832895605483 | first 5.71 ms, best 5.58 ms | – |
| f upper_tail_probability {'numerator_degrees_of_freedom': 1000000, 'denominator_degrees_of_freedom': 1000000} at 1.001 | – | – | 0.30862554957108346 | first 1.73 ms, best 1.72 ms | – |
| binomial cumulative_probability {'trials': 1000000, 'probability': 0.3} at 300000 | – | – | 0.5004933190666794 | first 2.04 ms, best 1.99 ms | – |
| binomial quantile {'trials': 1000000, 'probability': 0.5} at 0.999 | – | – | 501545 | first 7.32 ms, best 7.19 ms | – |
