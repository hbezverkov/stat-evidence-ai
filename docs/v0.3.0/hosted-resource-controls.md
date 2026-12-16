# Design: resource controls for hosted execution

**Status: proposed design, not built (SE-53, V3-R-29, D-130).** No hosted service exists, none is approved, and this design does not authorize one. The engine runs on the user's own machine. This document says what a host would have to add before the engine could serve requests from other people. It was written at the product owner's request with the M3 push approval of 2026-12-16 (item 7). Public uploads stay prohibited until the product owner approves a hosted service.

**Who this is for:** whoever designs or reviews a hosted service around the engine, and the product owner, who decides whether one is built.

**Not in scope:** the choice of hosting provider, authentication and accounts, billing, data retention and the legal basis for processing customer data. Each needs its own decision before a service is built.

## What the engine already does

The engine is a library with no network code, no state between requests and nothing written to disk. Its own controls are checked before the work they protect ([ADR-07](architecture.md#adr-07-limits-are-checked-before-work), [limits](performance.md#limits)):

| Control | Where | Value |
|---|---|---|
| Size of the content of a request | `interface.py`, checked on the base64 text before decoding | 25 MiB (`max_bytes`) |
| Columns, records and cells of a table | `delimited_table.py`, workbook reader | 1,000; 500,000; 2,000,000 |
| Workbook archives | `workbook_archive.py`, from the archive's directory | 10,000 entries, 500 MiB, ratio 200, 64 MiB a part, 500,000 elements |
| Analyses in one inference request | `inference.py` (`MAX_ANALYSES`) | 20 |
| Groups in a grouped exploration | `exploration.py` (`MAX_GROUPS`) | 50 |
| Trials of the exact binomial test | `inference_methods.py` (`EXACT_TEST_MAX_TRIALS`) | 10,000 |
| Paths | `interface.py` refuses `input.path` unless the caller allows it | `paths_not_allowed` |
| Errors | `interface.py` returns `{code, message, field}`; never raises for a bad request or file; never returns the text of an engine fault | 10 codes; messages of at most 300 characters |

**What the engine does not do** ([behaviour when resources run out](performance.md#behaviour-when-resources-run-out)):

- It has no time limit. The slowest profile measured within the limits took 45 seconds, the slowest analysis 49 seconds. A request of 20 exact tests with 10,000 trials and a null value of 17 digits took 43 seconds (K-51).
- It has no limit on total memory. The highest peak measured is 516 MiB, a workbook at every limit at once. On Linux the kernel can end the process before Python raises `MemoryError`, and then no response is returned.
- Two refusals are not cheap (criterion 2, D-114, **not met**): a CSV file just over the cell limit peaked at 190 MiB, and a workbook just over it took about 11 seconds.
- It cannot be cancelled from outside except by ending its process.
- While a workbook is read, it changes a setting of openpyxl for the whole process, so two requests must not share a process.

All of these figures were measured on the development machine ([how it was measured](performance.md#how-it-was-measured)), not on any host. A host must measure them again on its own hardware.

## Design

The host runs a **supervisor** that accepts requests and a **pool of worker processes** that each run one engine request at a time. The engine stays unchanged: every control below is in the supervisor or the operating system, so the engine remains independently executable and keeps its dependency rule (the engine knows nothing of the host).

### 1. Overall request time limit

- The supervisor starts a wall-clock timer when it accepts a request and ends the worker's process when the timer passes. Ending the process is the only reliable stop for pure Python computation.
- **Proposed value:** twice the slowest request measured on the host within the engine's limits, rounded up to a whole minute. On the development machine that would be 2 × 49 s, rounded to 2 minutes. The value must come from the host's own measurement.
- Time spent waiting in the queue counts separately and has its own limit, so that a request is not ended for work it never started.
- **Possible engine addition, not proposed now:** a cost estimate for the exact test (trials × digits of the null value) checked before the computation, so that K-51's 43-second request is refused at once instead of being ended by the timer. It would change the engine's behaviour and needs its own decision.

### 2. Memory limit

- Each worker runs under a memory limit enforced by the operating system: a container or cgroup limit on Linux, a job object on Windows. A limit set inside Python is not enough, because the interpreter's own allocations are outside it.
- **Proposed value:** the highest measured peak (516 MiB) plus the worker's own overhead, measured on the host. A worker over its limit is ended by the operating system.
- When the operating system ends a worker, the supervisor returns `insufficient_memory` itself, since the worker cannot. The same code is returned when the engine raises `MemoryError`, so a caller sees one code for one cause.

### 3. Dataset size limits

- The supervisor counts the bytes of an upload as they arrive and refuses the request with `input_too_large` as soon as the count passes the limit, before the upload is stored. A declared length is checked first but not trusted.
- The upload limit equals the engine's `max_bytes` (25 MiB) plus the size of the request's own fields, so the two checks agree.
- The engine's limits on records, columns, cells and archives stay in force inside the worker.
- Because criterion 2 is not met, a refusal can still cost up to 190 MiB or 11 seconds. The memory and time limits above must allow for that, and a refused request counts against the caller's quota like any other.

### 4. Concurrent request limits

- **One request per worker process, never threads.** The number of workers is the smaller of the number of processor cores (one request uses one core) and the host's memory divided by the memory limit of a worker.
- The supervisor keeps a bounded queue in front of the pool. When the queue is full, a new request is refused at once with `service_busy`, so that waiting requests cannot exhaust the host.
- Each caller has a limit on concurrent requests (proposed: 1) and on requests per period. A request over either limit is refused with `rate_limited`.

### 5. Cancellation

- A caller can cancel a request it sent. The supervisor then removes it from the queue, or ends its worker's process if it has started, deletes its upload, and returns `cancelled`.
- Ending a worker loses nothing: the engine keeps no state between requests and writes nothing. The supervisor starts a fresh worker in its place, so no request runs in a process that another request left in an unknown state.
- If a caller disconnects, the supervisor cancels the request in the same way.

### 6. Isolation of uploaded files

- An upload is passed to the engine as bytes (`content_base64`); the interface already refuses file paths unless the host allows them, and a host must not allow them.
- If the supervisor must hold an upload on disk, it does so in a directory created for that request alone, with a random name and permissions for the worker's user only, and deletes it when the request ends in every outcome: success, refusal, error, timeout or cancellation. A file name sent by the caller is never used as a path; it is passed only as the name the engine reports.
- Workers run as an unprivileged user, with no network access, a read-only file system apart from their own temporary directory, and nothing kept after the request. The engine's own test that it imports no networking module (`test_engine_independence.py`) stays in force; the network rule is the host's second barrier, not a replacement.
- Uploads and reports are not logged. Logs hold only the request's identifier, operation, sizes, duration, outcome and error code.

### 7. Resource-exhaustion protection

The controls above together bound what one request and one caller can use. In addition:

- The request itself, apart from the upload, is limited in size and in the nesting depth of its JSON before it is parsed.
- The engine's limits on analyses (20), groups (50) and trials (10,000) are kept; a host may lower them, never raise them without measurement.
- Requests that are refused cheaply are still counted against the caller's rate limit, so that refusals cannot be used to load the host.
- The supervisor watches the pool and the queue and refuses new work before the host runs out of memory, rather than relying on the operating system to end processes.

### 8. Structured error responses

- Every failure, from the engine or from the host, has the interface's existing form: `ok: false` and `error: {code, message, field}`. The message is at most 300 characters and never contains file content, cell values, stack traces or the text of an engine fault.
- The host adds these codes to the engine's ten:

  | Code | When |
  |---|---|
  | `request_timeout` | The request passed the time limit and its worker was ended |
  | `service_busy` | The queue is full |
  | `rate_limited` | The caller is over its concurrent or per-period limit |
  | `cancelled` | The caller cancelled the request or disconnected |

  `insufficient_memory`, `input_too_large` and `internal_error` keep their meaning and are also used by the host for the same causes.
- The host's error codes would need a new version of the interface schema; the engine's schema is not changed by this design.

## Acceptance criteria for when a service is built

These are proposals; none is in force, and none is met, because nothing is built:

1. A request over the time limit is ended and answered with `request_timeout` within a stated margin of the limit, on the host.
2. A worker over its memory limit is ended without affecting other workers, and the caller receives `insufficient_memory`.
3. An upload over the limit is refused before it is stored, at a cost that does not grow with the size of the upload.
4. With the pool full and the queue full, a new request is refused at once with `service_busy`, and no worker runs more than one request.
5. A cancelled request leaves no process, file or log entry with its content.
6. After every outcome, the request's temporary directory no longer exists.
7. Every error response matches the interface schema and contains no content of the upload.
8. Criterion 2 of the [performance criteria](performance.md#recommended-acceptance-criteria) is either met or its two exceptions are within the host's limits, and is reported as it stands, never as passing.

## Relation to the open risks

- **K-51** (exact test of several seconds) stays open: the time limit bounds its effect on a host but does not remove it.
- **Criterion 2** stays not met (D-114). This design allows for the two costly refusals; it does not fix them.
- **K-50** (combining reports to recover withheld values) is not addressed by resource controls. A hosted service would also need the repeated-query and differencing controls of V3-R-27 and V3-R-28 (SE-51, SE-52), because it would be the first place where one party could send many requests about the same data.
