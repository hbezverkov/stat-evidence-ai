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

- **Within the limits:** each limit is checked before the work it protects. A refused file costs less than a second and about 50 MiB, as the tables show.
- **Memory:** the engine has no limit of its own on total memory. If Python cannot allocate memory, it raises `MemoryError`. The application interface returns the error `insufficient_memory`; the command line ends with Python's error message and exit status 1. On Linux, the kernel can end the process before Python notices, and then there is no report at all.
- **Time:** the engine has no time limit. The slowest profile measured within the limits took 45 seconds.
- **Disk:** the engine writes nothing.

## What this means for a hosted service

No hosted service exists or is planned for M1. If one is built:

- Give each profile its own process. That process needs the measured peak (up to 514 MiB here) plus the host's own overhead, and should run under a memory limit enforced by the host, such as a container limit.
- Set a time limit in the host and end the process when it passes. Base it on measurements on the host's own hardware, not on this machine.
- Do not run two profiles in threads of one process. While a workbook is read, the engine turns off openpyxl's image reading, which is a setting for the whole process.
- Refuse uploads above `max_bytes` before storing them, so that the size check happens before the file reaches the engine.
- One profile uses one processor core.
- Small files were not measured, so this record gives no basis for an expected response time for typical files.

## Recommended acceptance criteria

These are proposals for the product owner, not criteria in force:

1. **Memory regression.** For every kind in the measuring script, the peak memory of a change must not exceed that of the last release by more than the run-to-run spread measured on the same machine (here at most 2 MiB), unless the change explains the increase. Memory is stable enough for this; time is not.
2. **Refusals stay cheap.** Each file beyond a limit is refused in under a second with a peak near the interpreter's own memory. All refusals measured here met this.
3. **Time is compared, not targeted.** Times are compared with the last release as the median of several runs made one after the other, and a slowdown is reported only when it exceeds the spread of those runs. A fixed time target needs the file sizes and waiting times of real users, and no such data exists yet.
4. **The script is the reference.** Measurements for a release are made with `docs/validation/measure_profile.py` and recorded with the machine they ran on.
