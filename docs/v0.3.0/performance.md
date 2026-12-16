# Performance of the data quality profile

This record is for the product owner and for anyone who would host the engine. It gives the time and memory of the `profile` command at and beyond its limits, what changed in M1, how the engine behaves when resources run out, and what that means for a hosted service. **Status:** measured on one machine on 2026-12-15. The numbers describe that machine; they are not acceptance criteria. [Recommended acceptance criteria](#recommended-acceptance-criteria) proposes some for approval.

## How it was measured

- **Machine:** Intel Core Ultra 7 270K Plus (24 cores), 31.5 GiB of memory, Windows 11 Pro, Python 3.14.11; openpyxl 3.1.5 and defusedxml 0.7.1 for workbooks.
- **Files:** synthetic, written with a fixed random seed by [`docs/validation/measure_profile.py`](../validation/measure_profile.py). Each file is written in one process and profiled in a fresh one.
- **Time:** wall-clock time of `profile_file`, without starting Python.
- **Peak memory:** the peak working set of the profiling process, which includes the interpreter (22 MiB before profiling).

To measure again, run from the repository root:

```
python docs/validation/measure_profile.py
```

The workbook kinds need the packages in `requirements/excel.txt`. To measure some kinds only, name them, for example `python docs/validation/measure_profile.py numbers mixed`.

**Variance.** Peak memory varied by at most 2 MiB between runs of the same file. Time varied much more: the same workbook took 20.2, 20.7 and 27.9 seconds in three runs on the same day. Compare times only between runs made one after the other on the same machine, and repeat them.

## CSV files before and after M1

M1 lowered the peak memory of CSV files by 7 to 29 percent at the same speed. The engine now frees the file's bytes and decoded text as soon as the table is read, and each column reads the records one at a time instead of from a second list of all records. The reports of a 250,000-record file with mixed values and of a file with ragged records were compared before and after the change: the columns, duplicates, table, input and findings were identical.

Both engines were measured twice, one after the other, in the same session. The committed engine is commit `5917974`, the last commit before these changes; "now" is the engine as committed in `03961ca`.

| File | Size | Records × columns | Committed: time | Committed: peak | Now: time | Now: peak |
|---|---|---|---|---|---|---|
| numbers | 15.5 MiB | 499,999 × 4 | 10.4 s, 10.3 s | 444 MiB | 10.0 s, 10.0 s | 314 MiB |
| distinct_text | 22.0 MiB | 290,000 × 4 | 7.6 s, 7.6 s | 304 MiB | 7.2 s, 7.3 s | 265–267 MiB |
| many_columns | 5.5 MiB | 1,999 × 1,000 | 8.3 s, 8.2 s | 162–163 MiB | 8.2 s, 8.3 s | 151 MiB |
| mixed | 10.1 MiB | 249,999 × 8 | 8.0 s, 8.1 s | 277 MiB | 7.9 s, 8.0 s | 223–224 MiB |

Each file holds about 2,000,000 cells, the default limit. A third run with the measuring script gave 9.9 s and 315 MiB for numbers, 7.4 s and 267 MiB for distinct_text, 8.3 s and 152 MiB for many_columns, and 8.1 s and 225 MiB for mixed.

**Where the memory goes.** Python's `tracemalloc` traced the objects of the committed engine for the numbers file, phase by phase (the interpreter is not counted, and tracing makes it slower):

| After | Memory held | Peak so far |
|---|---|---|
| Reading the bytes | 15.5 MiB | 15.5 MiB |
| Decoding the text | 31.0 MiB | 31.0 MiB |
| Parsing the records | 214.1 MiB | 284.0 MiB |
| Profiling the columns | 312.6 MiB | 355.1 MiB |
| Checking duplicates | 312.6 MiB | 412.7 MiB |
| Freeing bytes and text | 281.6 MiB | 412.7 MiB |

The parsed table, about 100 bytes per cell as Python objects, is the largest part, and it stays in memory because the duplicate check compares whole records. A lower peak would need a different duplicate check, such as keeping a digest of each record and confirming matches in a second pass. That was not done in M1, because it changes a verified part of the report for a gain that no user has asked for.

## Workbooks

A workbook takes two to three times as long as a CSV file with the same cells. Its peak memory is the same or up to 30 percent higher.

| File | Size (uncompressed) | Records × columns | Time, three runs | Peak |
|---|---|---|---|---|
| workbook_numbers | 15.1 MiB (86 MiB) | 499,999 × 4 | 27.9 s, 20.7 s, 20.2 s | 407 MiB |
| workbook_distinct_text | 10.9 MiB (80 MiB) | 290,000 × 4 | 21.9 s, 21.5 s, 21.3 s | 267–268 MiB |
| workbook_many_columns | 8.1 MiB (62 MiB) | 1,999 × 1,000 | 15.7 s, 15.7 s, 15.5 s | 193–194 MiB |

Measured earlier the same day, before the limits on the reader's memory were added, the same files took 20.1, 21.3 and 15.5 seconds at the same peaks. The cost of those limits is within the variance; the extra counting in the worksheet scan took about 0.15 seconds per file.

**Where the time goes.** A Python profile of the distinct_text workbook spent about 24 percent of the time in openpyxl's search for the size of the worksheet, about 35 percent in openpyxl reading the rows, and the rest in the engine's scan and the column profiles. openpyxl parses a worksheet without a `<dimension>` element once to find its size; the files written by openpyxl for this measurement have none. Two ways to save time were not taken:

- Skipping openpyxl's size search would mean replacing another of its internal methods, which adds to the risk described in [security verification](security-verification.md#not-verified).
- Reading worksheets with the engine's own XML scan instead of openpyxl would be the custom parser that decision A rules out without an assessment showing that openpyxl cannot meet the requirements. Its speed does not show that.

## Workbooks built to exhaust memory

openpyxl turns every XML element of the parts it reads whole into Python objects of several hundred bytes. Before M1 added limits for this, a 20 KB workbook whose styles part held 800,000 empty elements made the profile use 534 MiB, and 4,000,000 shared strings used 679 MiB; memory grew with the size of the part, about 650 bytes per style element, 800 bytes per relationship and 170 bytes per shared string. The limits now refuse such parts as they are opened, before openpyxl parses them.

| File | Size | Records × columns | Status or rejection | Time | Peak |
|---|---|---|---|---|---|
| styles part of 499,900 elements, default limits | 0.01 MiB | – | `archive_exceeds_limits` | 0.0 s | 49 MiB |
| the same, compression ratio limit lifted | 0.01 MiB | 1 × 1 | no_findings | 3.6 s | 345 MiB |
| styles part of 800,000 elements, compression ratio limit lifted | 0.02 MiB | – | `workbook_exceeds_limits` | 0.3 s | 48 MiB |
| 2,000,000 shared strings | 0.29 MiB | 1 × 1 | no_findings | 8.3 s | 356 MiB |
| 2,000,001 shared strings | 0.29 MiB | – | `workbook_exceeds_limits` | 0.9 s | 49 MiB |
| all limits at once, compression ratio limit lifted | 12.9 MiB | 499,999 × 4 | review_recommended | 45.1 s | 514 MiB |

A part of identical elements compresses so well that the compression ratio limit refuses it before anything is read, so three rows lift that limit to measure the others alone. The last row combines a styles part at the element limit with 2,000,000 distinct shared strings in 500,000 rows of 4 cells. It is the largest combination built for M1, not a proven worst case.

## Exploratory analysis and distributions (M2)

The M2 approval asked for baselines of eight kinds of file, and for an evaluation of concurrency, streaming and memory-efficient algorithms. The `explore_` kinds of the measuring script run `explore_file` with declared roles: the data quality profile, then the summaries. Each file is synthetic, written with a fixed seed.

Measured on 2026-12-15 on the machine described in [how it was measured](#how-it-was-measured), with the same Python and packages. Each kind was measured three times one after the other; the five kinds that were unchanged between two sessions of three runs show all six. Peak memory includes the interpreter.

| Kind | File | Records × columns | Time, runs | Peak |
|---|---|---|---|---|
| Small | CSV, 6 columns of the sales table: an identifier, two categories, two measurements, an outcome | 100 × 6 | 0.01 s in all six runs | 50–51 MiB |
| Medium | The same | 10,000 × 6 | 0.44, 0.44, 0.67, 0.66, 0.67, 0.68 s | 50–51 MiB |
| Large | The same, 8.9 MiB | 333,332 × 6 | 18.4, 22.7, 22.7 s | 304 MiB |
| Wide | CSV of whole numbers, every column a measurement | 1,999 × 1,000 | 21.2, 21.1, 32.7, 24.8, 32.5, 32.4 s | 291 MiB |
| High cardinality | CSV of distinct texts, every column a category | 290,000 × 4 | 21.1, 16.1, 23.1, 21.5, 23.2, 22.7 s | 268–270 MiB |
| Grouped | The large table grouped by a category of 50 values | 333,332 × 6 | 16.6, 24.3, 22.2 s | 304 MiB |
| Missing-heavy | CSV of 8 measurements, about 30% empty and 30% the declared codes `NA` and `-99` | 249,999 × 8 | 18.7, 19.1, 18.9, 18.3, 18.9, 13.6 s | 345–347 MiB |
| Excel, then analysis | The large table as a workbook, 9.5 MiB | 333,332 × 6 | 42.8, 48.8, 34.1 s | 379–381 MiB |

Each table except the small and medium ones holds about 2,000,000 cells, the default limit. Memory varied by at most 2 MiB between runs, as in M1. Time varied by up to 55% for the same file, more than in M1. Other work ran on the machine during some of the runs, so these times are an upper range, not a benchmark.

**Compared with the profile alone.** An analysis takes about twice as long as the profile of a table of the same size, at a similar peak. The 499,999 × 4 numbers file took 10 s and 315 MiB to profile in M1. The 333,332 × 6 analysis took 18 to 23 s and 304 MiB.

**The profile after M2.** M2 changed the profile only for workbooks, by reading their lists of declarations (K-40). The M1 engine (`aaafd48`) and the M2 engine were measured in the same session with the same script and files:

| File | M1 engine: peak | M2 engine: peak |
|---|---|---|
| numbers | 316 MiB | 317 MiB |
| distinct_text | 269 MiB | 269 MiB |
| many_columns | 153 MiB | 154 MiB |
| mixed | 225 MiB | 226 MiB |
| workbook_distinct_text | 269 MiB | 270 MiB |
| styles part of 800,000 elements, refused | 49 MiB | 49 MiB |
| styles part of 499,900 elements, three runs | 344, 345, 347 MiB | 346, 348, 348 MiB |
| 2,000,000 shared strings, two runs | 356, 356 MiB | 356, 356 MiB |

The differences are within the run-to-run spread. For the styles part that spread is 3 MiB, more than the 2 MiB that M1 observed for other files. All peaks were 0 to 4 MiB above the values recorded in M1, for both engines alike. Times are not compared: the mutation analysis ran on the same machine during this comparison.

**Distributions.** One value takes at most 9.3 ms, first call included, even for the slowest cases of the validation grid. Measured three times on the code of the M2 completion report (`4892324`), after the change of the far tails (D-89); the table gives the largest first call of the three. A measurement before that change gave the same results and first calls of at most 7.44 ms. Whether the difference comes from the change or from the state of the machine, which was not controlled, was not measured:

| Value | Result | Time, first call |
|---|---|---|
| Normal quantile at 0.975 | 1.9599639845400538 | 0.08 ms |
| t upper quantile, 10 degrees of freedom, at 0.025 | 2.228138851986275 | 6.2 ms |
| t cumulative probability, 1,000,000 degrees of freedom, at −30 | 6.010047116831718e-198 | 0.06 ms |
| Chi-square upper quantile, 1,000,000 degrees of freedom, at 1e-10 | 1009022.6223853256 | 0.62 ms |
| F upper quantile, 1,000 and 1,000 degrees of freedom, at 1e-10 | 1.4974832895605483 | 7.1 ms |
| F upper tail probability, 1,000,000 and 1,000,000 degrees of freedom, at 1.001 | 0.30862554957108346 | 2.2 ms |
| Binomial cumulative probability, 1,000,000 trials, p = 0.3, at 300,000 | 0.5004933190666794 | 2.6 ms |
| Binomial quantile, 1,000,000 trials, p = 0.5, at 0.999 | 501545 | 9.3 ms |

**Files just over the cell limit.** A first version of the measuring script made three of the kinds one record too large (333,333 × 6 cells and a header). They were refused with `too_many_cells`:

| File | Time | Peak |
|---|---|---|
| CSV, 8.9 MiB | 0.27 to 0.32 s | 190–192 MiB |
| Workbook, 9.5 MiB | 10.7 to 11.5 s | 79 MiB |

A CSV file is parsed record by record, and the cells are counted as they are read. The file is refused when the limit is passed, near its end, with the parsed records still in memory. Neither refusal meets the second proposed [acceptance criterion](#recommended-acceptance-criteria) in full; the refusals measured in M1 were of other limits. The [investigation of the workbook refusal](#why-the-workbook-refusal-takes-about-11-seconds) follows.

### Why the workbook refusal takes about 11 seconds

Investigated at the M2 closure on 2026-12-15, on the machine described in [how it was measured](#how-it-was-measured), with the same file rewritten by the measuring script's code: 333,333 records of the sales table and a header, 2,000,004 cells, 9.5 MiB. Its worksheet part is 100.4 MB of XML when decompressed and holds 5,666,690 elements. The engine refused it with `too_many_cells` in 11.3, 9.2 and 8.9 seconds in three runs.

| Step | Time, measured alone |
|---|---|
| Decompressing the worksheet part | 0.08 s |
| The engine's scan of the worksheet, which counts its cells | 4.7 s |
| openpyxl's search for the size of the worksheet | 4.1 to 6.5 s: the rest of each of the three refusals, by subtraction, not measured alone |
| expat alone, with no handler, for comparison | 0.5 s; 1.3 s with one empty handler per element |

**Root cause.** The cell limit is checked only after openpyxl has loaded the workbook, and loading takes two full passes over the 100 MB of XML:

1. When openpyxl's read-only reader loads a workbook, it builds an object for every worksheet. Each object looks for the worksheet's size by parsing the XML until it finds a `<dimension>` element. A file without one, such as those written by openpyxl's write-only mode, is parsed to the end of its data.
2. The engine's archive scans each worksheet the first time openpyxl opens it, during that same loading, to count its cells (ADR-12). The scan runs a Python handler for every element, which is most of its time.

The engine applies the cell and column limits (`check_work`) to the chosen worksheet only after loading, because the worksheet is chosen from the names that openpyxl has read.

**An experiment, not a change.** With the limits applied as soon as the scan ends, inside the archive's first opening of the worksheet, the same file was refused in 4.44, 4.47 and 4.46 seconds, because openpyxl's size search never ran. That change was not made:

- It would apply the limits to every worksheet as it is opened, so a workbook whose other worksheet is over the limit would be refused even when the user chose a small one.
- 4.5 seconds still does not meet the criterion's "under a second". The rest is the scan itself, which must count every cell to know that there are too many. Stopping the scan as soon as the limit is passed saves time only for files far over the limit; this file passes it at its last record.

**What could meet the criterion, for the product owner's decision.** None was made; each changes the reader or the criterion:

| Option | Effect | Cost or risk |
|---|---|---|
| Apply the limits to every worksheet as it is scanned | Refusal in 4.44 to 4.47 s for this file (the experiment) | Refuses workbooks with any worksheet over the limit, even when another is chosen |
| Find the chosen worksheet's part from the workbook's own lists before openpyxl loads, scan only that one, and apply the limits | About 4.5 s for this file, estimated from the experiment; other worksheets are no longer scanned twice | New code that reads the workbook's list of sheets, which openpyxl already does; must agree with openpyxl's choice |
| A faster scan: fewer Python calls per element | Perhaps 2 times faster, not measured | Changes the verified scan (ADR-12) |
| Trust the `<dimension>` element | Instant | Rejected: it is written by whoever made the file and can be wrong |
| A smaller limit on a worksheet part's decompressed size | Instant refusal of very large parts | A size in bytes is not a count of cells, so it would refuse some workbooks within the cell limit |

**The CSV refusal** reaches 190 MiB because the records parsed before the limit is passed stay in memory until the refusal. A first pass that only counts records and cells would refuse with little memory, at the cost of parsing every accepted file twice. Not measured; not made. (Measured later, in the [experiments of the closure verification](#experiments-on-the-two-refusals).)

### Experiments on the two refusals

Made on 2026-12-15 for point 7 of the closure verification (D-107), on the machine described in [how it was measured](#how-it-was-measured), with Python 3.14.11, openpyxl 3.1.5 and defusedxml 0.7.1. The files come from the measuring script's own generator with seed 1: the sales table of `explore_large` with 333,333 records, one too many, as CSV (8.9 MiB) and as a workbook (9.5 MiB); and with 333,332 records as CSV, for the cost on a file that is accepted. Each variant ran three times, each time in a fresh process. A scratch script patched the engine in memory. **The engine was not changed**: these are experiments, not results of the product.

| File | Variant | Time, three runs | Peak, three runs |
|---|---|---|---|
| CSV just over the cell limit | The engine as it is | 0.30, 0.31, 0.30 s | 188, 189, 188 MiB |
| | A counting pass first: the same reader and the same checks, counting only; then the engine's own pass | 0.19 s in all three | 68 MiB in all three |
| | Records kept as tuples instead of lists | 0.27, 0.26, 0.27 s | 179, 177, 179 MiB |
| | The counting pass only when an upper bound on the cells is over the limit | 0.20, 0.21, 0.21 s | 68 MiB in all three |
| CSV within the limit, profiled | The engine as it is | 11.49, 11.57, 11.43 s | 246, 246, 245 MiB |
| | A counting pass first | 11.68, 11.69, 11.65 s | 262, 261, 262 MiB |
| | The counting pass only when the bound is over the limit | 11.49, 11.61, 11.60 s | 245 MiB in all three |
| Workbook just over the cell limit | The engine as it is | 11.52, 11.48, 11.48 s | 78, 79, 78 MiB |

**The upper bound** adds the delimiters and the line breaks of the text: every cell ends at one or the other, so a file cannot hold more cells than that. Computing it took 0.016 s. It was 2,000,005 for the refused file of 2,000,004 cells, and 1,999,999 for the accepted file of 1,999,998 cells, which therefore needed no counting pass. Delimiters and line breaks inside quotes, and blank lines, only raise the bound: a file with many of them pays the counting pass although it is within the limit.

**Where the 68 MiB come from**, measured step by step in a separate process: the interpreter and the engine's modules, 21 MiB; the file's bytes, 9 MiB more; its decoded text, 8 MiB more; and the `io.StringIO` through which the reader reads the text, 36 MiB more, because it holds the text at four bytes per character.

**One pass over the workbook's worksheet**, a part of 100.4 MB, decompression (0.06 s) included, three runs each:

| Pass | Time | Count |
|---|---|---|
| The engine's scan (ADR-12), which collects every fact of the worksheet | 5.72 to 5.74 s | 2,000,004 positions |
| A handler that only counts positions | 2.39 to 2.48 s | 2,000,004 positions |
| expat with no handler | 0.63 to 0.66 s | – |
| Counting `<c ` and `<c>` in the bytes, without parsing | 0.12 s | 2,000,004 cell elements |

The engine's scan took 4.7 s alone at the M2 closure and 5.7 s here; the state of the machine was not controlled.

**What the approaches would give:**

| Approach | CSV refusal | Workbook refusal | Cost and risk |
|---|---|---|---|
| Early rejection: count before keeping records | 0.19 to 0.21 s and 68 MiB, measured. Under a second, but not "near the interpreter's own memory" | – | With the bound, no measurable cost on the accepted file. A file with many quoted delimiters pays the counting pass: 0.1 to 0.2 s and 16 MiB more at this size. Changes a verified path: refusals must keep their codes and record numbers |
| Reduced allocation: tuples instead of lists | 0.26 to 0.27 s and 177 to 179 MiB, measured | – | Saves about 10 MiB. Not worth a change |
| A reader that does not copy the text | Up to 36 MiB less, from the step measurement; not measured end to end | – | Would also lower the peak of every accepted CSV file. Changes how the text is read: line numbers must stay identical |
| Streaming the file from disk | Would save the file's bytes and text, 17 MiB here | – | The engine checks the encoding of the whole file before parsing, because encodings are never guessed. Streaming would read the file twice or check the encoding while parsing. Not evaluated further |
| A counting pass before the engine's scan and before openpyxl | – | About 2.4 s, estimated from the pass alone | Every accepted workbook would pay the pass too: about 2.4 s per 100 MB of worksheet XML. Its count must agree with the engine's scan, which was checked for this file only |
| Counting cell elements in the bytes | – | About 0.1 s, estimated from the pass alone | Not sound alone. Comments, CDATA sections and elements of another namespace can hold the same bytes, which would refuse a file within the limit; a namespace prefix would hide cells. Usable only to refuse, behind checks for those cases. Not designed or reviewed |

**Conclusion.** For CSV, early rejection gated by the upper bound meets the time of criterion 2, lowers the peak from 188 to 68 MiB, and costs the accepted file nothing measurable. With a reader that does not copy the text, the peak might come close to the refusals of M1, about 48 to 50 MiB; that is not measured. For workbooks, no sound approach measured here refuses this file in under a second with the standard library; the closest sound one is estimated at about 2.4 s. **Criterion 2 is unchanged, and both refusals still do not meet it.** None of these changes was made: the engine stays the M2 functional baseline, and a change belongs to an authorized milestone, with these measurements repeated on the changed engine.


### Concurrency

- **Processes.** Separate processes share nothing, so several analyses can run side by side as long as the host has a core and the peak memory for each. Measured with the large file on this machine of 24 logical processors: one process took 15.4 s; four processes at once took 18.6 to 18.8 s each, 19.2 s in all; eight took 23.4 to 24.1 s each, 24.6 s in all. Each process peaked at 304 MiB, as alone. Eight analyses at once finished in about a fifth of the time of eight one after the other.
- **Threads.** Not recommended. The engine is pure Python: in the standard build of CPython, threads do not run Python code in parallel, so they would not shorten an analysis. While a workbook is read, the engine also turns off openpyxl's image reading, a setting for the whole process. The free-threaded build of Python 3.14 was not tested.
- **Within one analysis.** Summarising columns in several processes would need a copy of the table in each, multiplying the peak memory for a gain of seconds. Not recommended at the current limits.

### Streaming

Reading a CSV file record by record would lower the memory of the reading phase only. The rest of the analysis needs every value at once:

- Exact medians, percentiles, the median absolute deviation and the modified z-score need all the values of a column, sorted.
- The duplicate check compares whole records with every other record.
- Potential outliers are reported by record number, which needs the position of each value.

Sums and the sum of squared deviations could be computed in one pass without losing exactness: the engine works with whole numbers scaled by a power of 10, and n times the sum of squares minus the square of the sum is exact for whole numbers. That saves time, not memory, while the percentiles keep the values.

Quantile sketches, such as t-digest or KLL, give percentiles within a stated error in bounded memory. **Not adopted:** the report promises the percentile of a named definition (D-73), exactly, and the verification compares it with exact arithmetic. A sketch would break both.

### Memory-efficient algorithms

| Option | Effect | Recommendation |
|---|---|---|
| A digest of each record for the duplicate check, with a second pass to confirm matches | Lower peak: the whole table would not need to stay in memory for the check | Possible later, with its own verification that the counts stay identical; not needed at the current limits |
| Values kept as scaled whole numbers instead of text after reading | Lower memory per value | Possible; changes a verified path |
| Selection (quickselect) instead of sorting for medians | Faster for large columns; same memory | Not evaluated further: the time spent sorting was not measured separately |

Any change of this kind must keep the report identical: the same reports for the measured files and the validation datasets before and after, the limits still checked before the work, and record numbers unchanged. None was made in M2.

## Inference and the reporting modes (M3)

Measured on 2026-12-16 on the machine described in [how it was measured](#how-it-was-measured), with Python 3.14.11, openpyxl 3.1.5 and defusedxml 0.7.1, and the measuring script of M3. That script adds one kind, `infer_large`: three analyses (one mean, two means of two segments, paired means) on the large sales table of 333,332 records, with independence confirmed and outliers reviewed. The existing kinds are unchanged.

**Against the accepted M2 engine.** v0.2.0, the last release, has no `profile`, `explore` or `infer`, so its peaks cannot be measured for these kinds. The comparison is with the engine accepted in M2: commit `0b247cb`, whose skill and engine are identical to the functional baseline `50bcf70` (D-117). The M2 engine and the M3 working tree were measured in turn, M2, M3, M2, M3. Only light work ran on the machine meanwhile, such as test runs of a few seconds. In M3 the exploration runs in the privacy-preserving mode, its new default. The script's four outputs are kept unchanged below a one-line heading: [M2 engine, run 1](../validation/inference-results/m3-performance-head-1.md), [M3, run 1](../validation/inference-results/m3-performance-now-1.md), [M2 engine, run 2](../validation/inference-results/m3-performance-head-2.md) and [M3, run 2](../validation/inference-results/m3-performance-now-2.md).

| Kind | M2 engine: peaks | M3: peaks | M2 engine: times | M3: times |
|---|---|---|---|---|
| numbers | 317, 317 MiB | 317, 317 MiB | 9.87, 9.65 s | 9.75, 9.77 s |
| distinct_text | 270, 269 MiB | 270, 268 MiB | 7.22, 7.31 s | 7.24, 7.30 s |
| many_columns | 153, 153 MiB | 154, 153 MiB | 8.09, 8.16 s | 8.03, 8.25 s |
| mixed | 226, 226 MiB | 226, 226 MiB | 8.02, 8.01 s | 7.97, 8.03 s |
| workbook_numbers | 410, 408 MiB | 408, 408 MiB | 20.15, 20.21 s | 20.36, 20.43 s |
| workbook_distinct_text | 270, 269 MiB | 270, 269 MiB | 21.47, 23.32 s | 21.44, 21.38 s |
| workbook_many_columns | 195, 195 MiB | 195, 195 MiB | 15.94, 15.48 s | 15.41, 15.48 s |
| styles part, default limits (refused) | 50, 50 MiB | 50, 50 MiB | 0.01, 0.01 s | 0.01, 0.01 s |
| styles part at the element limit | 345, 345 MiB | 345, 345 MiB | 3.56, 3.58 s | 3.54, 3.58 s |
| styles part beyond the element limit (refused) | 50, 50 MiB | 50, 50 MiB | 0.27, 0.28 s | 0.27, 0.28 s |
| shared strings at the limit | 356, 357 MiB | 356, 357 MiB | 8.61, 8.67 s | 8.69, 8.91 s |
| shared strings beyond the limit (refused) | 50, 50 MiB | 50, 50 MiB | 1.15, 1.17 s | 1.15, 1.15 s |
| all limits at once | 516, 516 MiB | 516, 516 MiB | 40.57, 40.85 s | 41.09, 40.79 s |
| explore_small | 51, 50 MiB | 50, 51 MiB | 0.01, 0.01 s | 0.01, 0.01 s |
| explore_medium | 50, 50 MiB | 50, 50 MiB | 0.44, 0.45 s | 0.44, 0.44 s |
| explore_large | 304, 304 MiB | 304, 304 MiB | 14.99, 15.11 s | 15.01, 17.70 s |
| explore_wide | 291, 291 MiB | 291, 291 MiB | 20.97, 20.87 s | 21.04, 20.96 s |
| explore_high_cardinality | 269, 269 MiB | 269, 268 MiB | 15.58, 15.77 s | 15.73, 15.68 s |
| explore_grouped | 304, 304 MiB | 304, 304 MiB | 16.46, 16.44 s | 16.42, 16.39 s |
| explore_missing_heavy | 346, 347 MiB | 346, 347 MiB | 12.47, 12.46 s | 12.40, 12.34 s |
| explore_workbook | 381, 380 MiB | 381, 381 MiB | 34.09, 34.19 s | 34.25, 33.95 s |
| infer_large (new) | – | 315, 314 MiB | – | 12.62, 12.49 s |

- **Criterion 1, memory regression: met** against the M2 engine. No peak of M3 exceeds the M2 engine's by more than 1 MiB, within the spread of 2 MiB.
- **Criterion 3, time compared: no slowdown beyond the spread.** With two runs each, the median is their mean. The largest difference, explore_large, is 1.3 s, less than the 2.7 s between M3's own two runs of that file. Two runs are few; this comparison would not detect a small slowdown.
- **Criterion 2** is still not met, by the two refusals that M3 did not change (D-114).
- **Inference.** Three analyses of a table of 2,000,000 cells take 12.5 s at a peak of 315 MiB, about 10 MiB above the exploration of the same table. Most of the time is reading and profiling the file. Without a file, an analysis of summaries or counts takes milliseconds. The exception is the exact binomial test, whose exact sums grow with the number of trials and the digits of the null value: 2.16 s for 10,000 trials and a null value of 17 digits, and 43 s for a request of 20 such analyses (K-51). With a null value of 0.5 or 0.3, the same test took 0.015 s and 0.056 s.

## Limits

| Limit | Default | Why this value |
|---|---|---|
| `max_bytes` | 25 MiB | Set in the first part of M1 ([ADR-07](architecture.md#adr-07-limits-are-checked-before-work)) |
| `max_columns`, `max_records`, `max_cells` | 1,000; 500,000; 2,000,000 | ADR-07. At 2,000,000 cells, CSV files peak at 152 to 315 MiB and workbooks at 194 to 407 MiB |
| `max_archive_entries`, `max_archive_bytes`, `max_compression_ratio` | 10,000; 500 MiB; 200 | ADR-07; checked from the archive's directory before anything is decompressed |
| `max_part_bytes` | 64 MiB | Above the 49.6 MiB shared strings part of 2,000,000 strings of 10 characters, so that for ordinary workbooks the cell limit decides. 1,000,000 strings of 50 characters (a 62.9 MiB part) were read with a peak of 225 MiB |
| `max_workbook_elements` | 500,000 | Keeps the memory of the parts read whole at about 345 MiB, close to the peak of a CSV file at the cell limit |
| Largest worksheet | 1,048,576 rows × 16,384 columns | The worksheet size that Microsoft's "Excel specifications and limits" gives for current versions of Excel |

`max_workbook_elements` can refuse a real workbook. Excel allows up to 65,490 cell formats in a workbook and 65,530 hyperlinks in a worksheet, and openpyxl reads the relationships of every worksheet whole, one for each link to a web page or file. A workbook with as many such links as Excel allows in eight worksheets would exceed the limit. Such a workbook is refused with `workbook_exceeds_limits`, which names the part; an application can pass a higher limit if its host has the memory.

## Behaviour when resources run out

- **Within the limits:** each limit is checked before the work it protects. The refusals measured in M1 cost less than a second and about 50 MiB. Two measured in M2 cost more: a CSV file just over the cell limit peaked at 190 MiB, and a workbook just over it took about 11 seconds ([files just over the cell limit](#exploratory-analysis-and-distributions-m2)).
- **Memory:** the engine has no limit of its own on total memory. If Python cannot allocate memory, it raises `MemoryError`. The application interface returns the error `insufficient_memory`; the command line ends with Python's error message and exit status 1. On Linux, the kernel can end the process before Python notices, and then there is no report at all.
- **Time:** the engine has no time limit. The slowest profile measured within the limits took 45 seconds, and the slowest analysis 49 seconds.
- **Disk:** the engine writes nothing.

## What this means for a hosted service

No hosted service exists or is planned for M1 or M2. If one is built:

- Give each profile its own process. That process needs the measured peak (up to 514 MiB here) plus the host's own overhead, and should run under a memory limit enforced by the host, such as a container limit.
- Set a time limit in the host and end the process when it passes. Base it on measurements on the host's own hardware, not on this machine.
- Do not run two profiles in threads of one process. While a workbook is read, the engine turns off openpyxl's image reading, which is a setting for the whole process.
- Refuse uploads above `max_bytes` before storing them, so that the size check happens before the file reaches the engine.
- One profile uses one processor core.
- Small and medium files were measured for the analysis only: 100 records took 0.01 s and 10,000 records under 0.7 s on this machine. Real users' file sizes are unknown, so this is no basis for an expected response time.

## Recommended acceptance criteria

These are proposals for the product owner, not criteria in force:

1. **Memory regression.** For every kind in the measuring script, the peak memory of a change must not exceed that of the last release by more than the run-to-run spread measured on the same machine (here at most 2 MiB), unless the change explains the increase. Memory is stable enough for this; time is not.
2. **Refusals stay cheap.** Each file beyond a limit is refused in under a second with a peak near the interpreter's own memory. All refusals measured here met this.

   *Correction at the M2 closure:* the last sentence above was true of the refusals measured in M1, where it was written. Two refusals measured in M2 do not meet the criterion: a CSV file just over the cell limit (190 MiB) and a workbook just over it (about 11 seconds). The criterion's wording is kept as proposed; see [why the workbook refusal takes about 11 seconds](#why-the-workbook-refusal-takes-about-11-seconds).
3. **Time is compared, not targeted.** Times are compared with the last release as the median of several runs made one after the other, and a slowdown is reported only when it exceeds the spread of those runs. A fixed time target needs the file sizes and waiting times of real users, and no such data exists yet.
4. **The script is the reference.** Measurements for a release are made with `docs/validation/measure_profile.py` and recorded with the machine they ran on.

**Decision of 2026-12-16 (D-114).** Criteria 1, 3 and 4 are adopted, with each justified exception to criterion 1 documented. Criterion 2 stays a proposed target that is **not met**, by the two refusals above, and is never reported as passing. The wording of all four is unchanged.

Prioritized in the development backlog, none of them scheduled yet:

- Early rejection of oversized CSV files.
- Memory-efficient input validation.
- Streaming processing where appropriate.
- Earlier detection of workbook limits.
- Protection from resource exhaustion.
- Explicit execution limits for any future hosted service.

The known limitations do not block M3 while they stay documented and no public file upload is enabled. They are reassessed before any commercial deployment.
