# Proposal: M3X, reading JSON and JSON Lines

**Status: implementation proposal, not approved. No code exists and none is to be written without the product owner's approval** (item 10 of the M3 push approval, 2026-12-16). The scope builds on what the product owner already approved: XML and JSON as planned extensions with a minimum scope (D-92), JSON first (D-104), and the design of the [assessment](xml-json-ingestion-assessment.md#json-first-approved). This document turns that design into a plan of modules, options, tests and decisions. Where the assessment already decided something, this proposal follows it.

**Who this is for:** the product owner, who decides whether and when M3X starts, and the reviewer of its design.

**Not in scope:** XML (planned after JSON; see [the path to XML](#the-path-to-xml)), JSON Schema validation, streaming of files beyond the engine's size limit, and any industry format.

## Architecture

The engine already reads two formats into one internal representation and then profiles it. A delimited file becomes a `Table` (`delimited_table.py`) and a worksheet a `Worksheet` (`workbook_reader.py`); both give `describe_table` in `data_quality.py` a header, records as `(record number, cell texts)`, and optionally the kind of each cell that the source stores. Everything after that point, the data quality profile, exploration, inference and the reporting modes, knows nothing of the file's format.

M3X adds one reader and one shared mapping module at the edge, and nothing inside:

```text
JSON / JSON Lines bytes
  -> json_input.py      checks size, encoding, depth; parses with the standard library
  -> field_mapping.py   applies the declared mapping (shared with XML later)
  -> header, records of cell texts, kinds of value, findings
  -> describe_table     unchanged: data quality profile
  -> exploration, inference, reporting modes: unchanged
```

- **`json_input.py`** (new): reads the bytes, refuses what cannot be read safely, and yields records as objects of key-value pairs with every scalar kept as its original text and kind.
- **`field_mapping.py`** (new): turns records into columns by the mapping the user declares, or by their keys when every value is a scalar. It is written for paths in general, so that XML can add namespaces and attributes without changing it for JSON.
- **`data_quality.py`**: one more branch where the format is identified, like the branch for workbooks. `identify_format` gains JSON and JSON Lines, chosen by the file name and confirmed by the content, never guessed from content alone.
- **`interface.py` and the command line**: the options `records_path` and `mapping`, checked before the file is read, like the other options.
- Dependencies stay pointed inward: the readers depend on the common representation; the profile, exploration and inference never import a reader. No new package: the standard library's `json` module is enough.

## How each point of the scope is met

| Point | Design | Verified by |
|---|---|---|
| **JSON arrays** | A top-level array of objects, or an array at the path given by `records_path`. Record *n* is the *n*-th element, counted from 1. An element that is not an object is refused with its record number | Unit tests; a refusal test for each kind of non-object element |
| **JSON Lines** | One object per line, read line by line. The record number is the line number. A line that is not a single object, including an empty line other than a final line end, is refused with its line number, never skipped | Unit tests; refusal tests for blank, partial and two-object lines |
| **Explicit nested-field mappings** | `mapping` names each column and its path in the record, written as a JSON Pointer (RFC 6901), such as `/customer/id`. JSON Pointer is a published standard, needs no new syntax, and handles keys that contain dots or slashes. No wildcards or conditions. An object or array reached by a path, or a nested value in a record without a mapping, is refused with the path, never flattened | Unit tests per path form; a refusal test for every structure that would need flattening |
| **Duplicate-key detection** | `object_pairs_hook` sees every pair before the parser keeps one. A duplicate key is refused with its record and path, because one of the values would otherwise be lost silently | A refusal test at every depth |
| **Missing keys versus null** | An absent key, `null` and an empty string stay three different things. The cell text of the first two is empty; their kind (`absent`, `null`) is carried in the kinds of value, as a workbook's stored kinds are, and each is counted separately in the profile's missing values | Tests that a file with all three reports three counts |
| **Numeric precision** | `parse_int` and `parse_float` receive the digits as written and return them unchanged, so `0.10` stays `0.10` and a 20-digit integer stays exact. The existing reader of numbers then reads that text; it already reads exponent notation such as `1e5` (checked on 2026-12-16). `NaN`, `Infinity` and `-Infinity`, which Python's parser accepts but JSON does not allow, are refused through `parse_constant`. JSON numbers always use a decimal point, so no number-format decision is asked | Tests with long integers, trailing zeros, exponents and each refused constant |
| **Identifier preservation** | Strings are kept as written. An identifier written as a number keeps its digits; the report says which identifier columns hold numbers, and the same identifier written once as a number and once as a string is a finding, never merged. The existing checks of keys and ambiguous identifiers apply unchanged | Tests with `1`, `"1"` and `"01"` in one key column |
| **Resource limits** | Before parsing: `max_bytes` (25 MiB) and a scan of the nesting depth, so that a deeply nested file is refused before the parser could exhaust the stack. While mapping: keys per object, length of a value, records, columns and cells, the last three with the existing limits. Each limit has a proposed value set from measurement and an adversarial fixture at and beyond it | A test at and just beyond each limit; peaks and times measured with `measure_profile.py` |
| **Secure parsing** | The standard library parser builds only dictionaries, lists, strings and the original number texts; nothing is evaluated or imported. Only UTF-8 is read; a byte order mark, another encoding, lone surrogates and data after the end of the value are refused with a code and position, never repaired. JSON has no external references, and the engine still imports no networking module | Refusal tests for each case; the existing independence test |
| **Common data representation** | The mapped records become the header, records of cell texts with record numbers, and kinds of value that `describe_table` already takes | A test that the same table written as CSV and as JSON gives the same profile apart from the format facts |
| **Data quality auditing** | The existing profile runs unchanged: missing values, duplicates, keys, kinds of value, possible personal data, flagged text and formula-like cells. New findings: the same field holding values of different JSON types, keys present in the file but not mapped (counted, see privacy below), and `null` and absent values | Tests for each new finding |
| **Inference compatibility** | Exploration and inference take the profiled table as they take a CSV file or a worksheet, so every analysis of M2 and M3 works on JSON with no change. Roles are declared for the mapped column names | A test that one analysis gives the same result from CSV and from JSON |
| **Privacy compatibility** | The reporting modes apply to mapped columns unchanged, and no value is repeated. Keys can themselves be data, as in an object keyed by e-mail addresses, so unmapped keys are reported only as a count in the privacy-preserving mode; their paths are listed in the other modes, in the safe display form, after the same check for possible personal data as column names | Tests with personal data in keys, in each mode |
| **Verification and security** | See [verification and security](#verification-and-security) | |

## Verification and security

The engine's existing approach applies, with these additions for a new parser:

1. **Tests first.** Each point above has a test that fails before the code exists.
2. **Adversarial fixtures.** Generated in the tests, never downloaded: deep nesting, very long strings and numbers, many keys, duplicate keys at every depth, lone surrogates, a byte order mark, other encodings, trailing data, `NaN` and `Infinity`, and files at and just beyond each limit.
3. **Equivalence with an independent path.** Generated tables are written both as CSV and as JSON. The two reports must agree apart from the format facts. The CSV reader is the reference because it is tested and accepted since M1. The comparison shows that reading JSON loses, changes and adds nothing; it does not validate the profile itself, which both paths share and whose evidence is that of M1 and M2.
4. **Property tests** with generated tables, as in `test_data_quality_properties.py`: no value is lost, changed, reordered or invented by reading and mapping.
5. **Mutation testing** of the two new modules in the same risk-based way as M3, with every survivor explained or kept visible.
6. **Performance.** `measure_profile.py` gains JSON kinds at the cell limit. Criteria 1, 3 and 4 apply; parsing a whole array holds the whole document in memory, so its peak must be measured before the limits are set, and criterion 2 is reported as it stands.
7. **Security verification.** The [security verification](security-verification.md) gains a section for JSON: threats, controls and the tests that show them.

## The path to XML

XML reuses everything above except the parser:

- **Mapping:** `field_mapping.py` is written for paths in general. XML adds a namespace to each step and attributes as a last step, so a mapping stays a list of column names and paths. Paths stay without predicates, as the assessment decided.
- **Parser:** an `xml_input.py` would use the standard library's expat parser and refuse every document type declaration, as the workbook reader already does for workbook parts, so that no entity, external reference or inclusion is ever followed.
- **Representation and profile:** the same header, records of cell texts and kinds of value, so nothing after the reader changes.
- **Limits:** the same mechanism, with limits on elements and attributes added to those on depth and length.
- **Estimate:** 6 to 10 days for generic XML, as in the [assessment](xml-json-ingestion-assessment.md#approved-scope-and-proposed-milestone), less the shared mapping work if JSON has already done it.

## Effort

| Work | Estimate (engineering days, about ±50%) |
|---|---|
| Shared mapping module, options in the interface and command line, contract versions, documents | 1 to 2 |
| JSON and JSON Lines reader, its findings and refusals | 2 to 3 |
| Adversarial fixtures, equivalence and property tests, mutation round, performance measurement | 1 to 2 |
| Total | 4 to 7 |

These are the assessment's estimates, divided by task; they are judgements, not measurements. M3X would move the v0.3.0 release by about as much.

## Risks

- A new parser widens what an attacker can send. Every limit needs its fixture before the milestone closes, and the parser runs only on content that passed the size and depth checks.
- A mapping is a user decision that can be wrong without any sign in the data. The report repeats it in full, as it repeats every other decision, and lists unmapped keys.
- Parsing a whole JSON array may need several times the file's size in memory. If measurement shows peaks above those of CSV files at the same limits, the limits for JSON are set lower rather than the memory criterion relaxed.

## Decisions for the product owner

1. Whether to start M3X, and when: after M3 is accepted and before the v0.3.0 release, as approved in principle (D-92, D-104).
2. JSON and JSON Lines only in M3X, with XML in a later milestone (recommended), or both formats in M3X.
3. JSON Pointer as the syntax of paths (recommended), or the dotted paths of the assessment's example (`customer.id`), which cannot express a key that contains a dot.
4. Whether unmapped keys are listed only as a count in the privacy-preserving mode (recommended), or as paths in every mode.
5. Whether an empty line inside a JSON Lines file is refused (recommended, because skipping it would remove something silently) or reported and skipped.
