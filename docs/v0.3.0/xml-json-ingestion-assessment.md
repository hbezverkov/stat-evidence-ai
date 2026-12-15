# Assessment: reading XML and JSON files

This assessment is for the product owner, who asked on 2026-12-15 whether the engine could read XML and JSON files and what that would cost. It covers feasibility, dependencies, security risks, effort and priority, and looks ahead to instrument exports and CDISC ODM-XML. **Status: assessment only.** No code was written, and none will be until the product owner approves. The capabilities are listed as C-29 and C-30 in the [capability matrix](capability-matrix.md#c-29-xml-ingestion), as optional extensions of M1. The M2 approval of 2026-12-15 asked for every point below to be covered; the [checklist](#coverage-of-the-points-of-the-m2-approval) shows where each one is answered.

## Summary

| Question | XML (C-29) | JSON (C-30) |
|---|---|---|
| Feasible? | Yes, with the standard library and the document type refusal the engine already uses for workbooks | Yes, with the standard library |
| New packages | None needed; defusedxml optional as a further layer | None |
| Hardest part | A mapping of records and fields that the user can declare and check, with namespaces and repeated elements | Keeping numbers as written, and duplicate keys |
| Main security risks | Entity expansion, external entities, deep nesting, size | Deep nesting, size, duplicate keys, number precision |
| Estimated effort | 6 to 10 engineering days | 3 to 5 engineering days |
| Recommended priority | After the minimum viable scope of v0.3.0; v0.4.0 at the earliest | After the minimum viable scope; earlier than XML if a user needs it |

Both also need 1 to 2 days of shared work: the mapping option on the command line and in the interface, a minor version of the report contract, and documentation. The estimates are Claude-assisted engineering days with about ±50% uncertainty, the same basis as the [milestone estimates](product-requirements.md#estimated-development-costs).

## How the requirements would be met

The product owner set ten requirements. Each would reuse a rule that the engine already follows for CSV files and workbooks.

| Requirement | Design |
|---|---|
| Secure XML parsing | Parse with the standard library's expat parser after refusing any document type declaration, as the engine does for every workbook part. defusedxml can be added as a further layer, as openpyxl uses it |
| Protection against XXE, entity expansion and resource exhaustion | Without a document type declaration, XML has no entities except the five predefined ones, so no entity can expand or point to a file or address. Limits on size, depth, elements, attributes per element and the length of names and text, checked while parsing |
| Nested structures, namespaces, attributes and repeated elements | The user's mapping names elements by namespace and local name. Attributes and child elements are separate fields. A field that occurs more than once in a record is a finding, never joined or cut to its first value |
| Explicit mapping of records and fields | The user declares the record element and each field's path. Without a mapping, the report lists the repeated elements and how often each occurs, and asks; it never picks one |
| Identifiers, leading zeros, time stamps and units | Every value is kept as the text in the file. JSON numbers are kept as written. Time zones and units are reported, never converted |
| No silent flattening, conversion or loss | A field that holds a structure is reported, not flattened, unless the mapping names a path inside it. Elements, attributes and keys that the mapping does not use are counted and reported |
| Missing values, duplicates and quality auditing | The mapped table goes through the existing profile. Absent field, empty field, `xsi:nil` and JSON `null` are reported as different kinds of missing |
| Integration with the versioned schema | `input.format` gains `xml` and `json`, `decisions` gains the mapping, and new finding and rejection codes are added: a minor version of the contract (1.1.0), since nothing is removed or renamed |
| Independent verification with synthetic and adversarial fixtures | Fixtures written by hand, each with its expected records written down separately; one adversarial file per limit and per attack |
| No external retrieval or transmission | The engine opens no network connection, which a test already enforces. Schema locations, XInclude and processing instructions are never followed: the standard library processes XInclude only when it is called, and expat does not validate against schemas |

## JSON

The standard library's `json` module can do what is needed, with options that its defaults leave off:

- **Numbers as written.** The `parse_int` and `parse_float` hooks receive the text of each number, so IDs such as `00123` stored as strings and long numbers stored as numbers can both be kept exactly.
- **Duplicate keys.** By default the last value wins without a sign. RFC 8259 says names within an object should be unique but does not require it. The `object_pairs_hook` sees every pair, so duplicates can be reported.
- **Values JSON does not allow.** Python accepts `NaN` and `Infinity` by default; the `parse_constant` hook can refuse them.
- **Deep nesting** can exhaust Python's recursion limit; it must be bounded and caught.
- **Escaped lone surrogates**, such as `\ud800`, decode to text that cannot be written as UTF-8 later; they must be reported.
- **Size.** `json.loads` holds the whole document and its objects in memory, several times the file size. JSON Lines files can be read one record at a time.

## XML

- **The parser.** The standard library's expat parser reads XML as a stream, so memory depends on the mapped records, not the document. Python's documentation says that expat versions lower than 2.7.2 may be vulnerable to entity expansion; refusing every document type declaration removes that attack whatever the version, as for workbooks.
- **The mapping.** This is most of the work. A useful subset of paths (a record element, then child elements and attributes, with namespace prefixes declared in the mapping) is enough for most exports, without a full XPath engine.
- **Mixed content and whitespace.** Text is kept as written; spaces around a value are reported, as in CSV files.
- **lxml** is not recommended. It is faster but depends on the C libraries libxml2 and libxslt, a larger attack surface, and the engine does not need its features.

## Dependencies

| Package | Needed? | Note |
|---|---|---|
| Python standard library (`json`, `xml.parsers.expat`) | Yes | Already used; no installation |
| defusedxml 0.7.1 | No; optional further layer | Already assessed and pinned for workbooks ([architecture](architecture.md#workbook-packages)) |
| lxml | No | Not recommended; see above |
| A JSON Schema or XML Schema validator | No | The engine profiles data; it does not validate files against a schema the user supplies. That would be a separate capability |

## Security risks

| Risk | Format | Control | Test |
|---|---|---|---|
| External entities (XXE): reading local files or addresses | XML | Refuse every document type declaration | A fixture per form: system identifier, public identifier, parameter entity |
| Entity expansion ("billion laughs", quadratic blowup) | XML | Same refusal | Fixtures of both kinds |
| Deep nesting | Both | Depth limit while parsing | A fixture just above the limit |
| Very large documents, many elements or attributes, long names or text | Both | Size limit before reading; counts while parsing | A fixture per limit |
| Schema locations, XInclude, processing instructions | XML | Never followed; counted and reported | Fixtures with each |
| Duplicate keys read differently by different programs | JSON | Reported as a finding | Fixture |
| Precision lost in large or long numbers | JSON | Numbers kept as written | Fixtures beyond float precision |
| `NaN`, `Infinity`, lone surrogates | JSON | Refused or reported | Fixtures |
| Instructions planted in values or names | Both | No value is repeated in the report, as for CSV files | Existing tests extended |
| Personal data | Both | Same checks as for CSV files | Existing tests extended |

## Supported subsets

What a first version would read, and what it would refuse or report. Anything outside the subset is refused with a reason, never read in part.

| | XML (C-29) | JSON (C-30) |
|---|---|---|
| Encodings | UTF-8 and UTF-16, as declared in the XML declaration or by a byte order mark; any other declared encoding is refused | UTF-8, as RFC 8259 requires for JSON exchanged between systems; a byte order mark is reported and removed only if the user confirms |
| Structure | One record element per mapping, named by namespace and local name; fields are child elements or attributes, at paths relative to the record | A top-level array of objects, an array at a key path the user declares, or JSON Lines (one object per line) |
| Field values | Text content of an element without child elements, or an attribute value, as written | Strings, numbers (kept as written), `true`, `false` and `null`, each with its kind |
| Nested structures | A field path may go down several levels; an element with children used as a field is reported as a structure, not flattened | A key path may go into nested objects; an array or object used as a field is reported as a structure, not flattened or joined |
| Not supported | Document type declarations (refused), XInclude, XSLT, schema validation, XPath predicates, mixed content as a field, several record elements in one mapping | Comments, trailing commas, single quotes, `NaN` and `Infinity` (all refused, since they are not JSON); several arrays of records in one mapping |

## Malformed files

- **XML that is not well formed** is refused with the line and column where expat stopped, as the engine already refuses a damaged worksheet. No partial table is profiled: records before the error could be read, but the user could not tell which part of the file is missing.
- **JSON with a syntax error** is refused with the line and column that Python's `json` module reports. Python's defaults accept some text that is not JSON, such as `NaN`, and the reader would refuse it.
- **JSON Lines** with one malformed line is refused, naming the line, as a malformed CSV record is refused today (`malformed_csv`). Skipping the line would remove a record without the user's decision.
- **Empty files, a top-level value that is not an array or object, and an empty array** are reported as no table, as for an empty CSV file.

## Integration with the engine

**The internal representation.** Every reader of the engine produces the same table: column names, records of cell texts with their record numbers, and for workbooks the kind of value each cell stores. A mapped XML or JSON file would produce the same table, so the profile, the column roles and the exploratory analysis work on it unchanged:

- **Columns** are the field names of the mapping.
- **Record numbers** count records in the order of the file. Each location also gives the line of the record (XML and JSON Lines) or its index in the array (JSON).
- **Values** stay text as written. JSON values also keep their kind, as workbook cells do: the string `"00123"` stays text, and the number `123.40` stays a number written `123.40`. XML has only text, as CSV does.
- **Missing kinds** stay apart: an absent element or key, an empty element or string, `xsi:nil="true"` and JSON `null` are four different findings. None is turned into another.

**The data quality schema.** In version 1.1.0 of the data quality contract, a minor version, nothing is removed or renamed:

- `input.format` gains `xml`, `json` and `json_lines`.
- `decisions` gains `mapping`.
- New findings cover unmapped elements and keys, repeated fields, structured values, duplicate keys, nil values and units in attributes.
- New rejections cover a document type declaration, a malformed file and a mapping that matches nothing.

The exploration contract would not change, since it reads the table the profile produced.

## Verification strategy

Following the [verification strategy](verification-strategy.md) of v0.3.0, the library that reads a file is never the source of the values it is checked against:

1. **Hand-written fixtures**, each with its expected table written down separately: namespaces with and without prefixes, attributes, repeated elements, nesting, arrays at a key path, JSON Lines, every kind of missing value.
2. **One adversarial fixture per attack and per limit:** external entities in each form, both kinds of entity expansion, depth just above the limit, many attributes, long names, long text, duplicate keys, numbers beyond the precision of a double, lone surrogates, planted instructions in values and names.
3. **Round trip against the CSV reader:** random tables are written as XML and JSON by a separate writer in the tests, read back with a mapping, and compared with the report of the same table read as CSV. Any difference other than the format fields is a failure.
4. **Random bytes and truncated files,** as `test_data_quality_properties.py` does for CSV files: every input gives a report or a rejection, never an exception.
5. **Mutation analysis** of the new modules, and hand-picked faults in `check_test_strength.py`.
6. **Contract tests** of every report against the 1.1.0 schema.

## Commercial relevance

These are hypotheses; no customer has been asked:

- **JSON** is a common export format of web APIs, analytics tools and business software. Reading it would remove a conversion step before profiling. Whether users need this more than other capabilities is unknown.
- **XML** appears in exports of older business systems, in laboratory instruments and in clinical data (ODM). These users have strict requirements for data provenance, which the engine's "report, never transform" rule fits, but they also expect validated systems, which the engine is not.
- No interviews, adoption data or willingness-to-pay data exist. The [product requirements](product-requirements.md) list how such evidence would be collected.

## Instrument XML and CDISC ODM-XML

Both are possible later applications in engineering and life sciences. **No compatibility with any industry format is claimed, and none would be without dedicated verification.**

**Instrument exports.** There is no single format: each manufacturer and software version writes its own XML. A generic, user-declared mapping could read many of them. Supporting a named instrument format would need its public documentation, sample files licensed for testing, and a user with that instrument to confirm the mapping.

**CDISC ODM.** CDISC's [ODM page](https://www.cdisc.org/standards/data-exchange/odm), read on 2026-12-15, describes ODM as "a vendor-neutral, platform-independent format for exchanging and archiving clinical and translational research data". It lists ODM v2.0 (23 August 2023), ODM-XML v1.3.2 (1 December 2013) and ODM v1.3.1 (11 February 2010). The page does not state the terms for downloading or using the specification and its XML schemas; they must be checked before any work. The specification itself was not read. Before an estimate for ODM is possible:

1. Read the licence terms of the specification and schemas.
2. Read the specification's structure: how clinical data refer to the study's metadata, and how audit records are kept.
3. Find sample files that may be used for testing, or write synthetic ones from the specification.
4. Talk to potential users in clinical data management, to learn whether a data quality profile of ODM files meets a need.

That discovery would take an estimated 2 to 3 days. Clinical data are regulated; the engine is not a validated system for regulated use, and no compliance with any regulation would be claimed.

## Recommendation

1. **Approve neither for v0.3.0.** Neither is in the minimum viable scope of decision F, and both would delay exploratory analysis and descriptive statistics (M2).
2. **JSON first, when a user needs it.** It is smaller and needs no new parser; it could be a minor addition after v0.3.0.
3. **Generic XML after JSON,** with the mapping designed for both.
4. **ODM and instrument formats only after discovery** with potential users, and never with a claim of compatibility before dedicated verification.

**Recommended milestone.** JSON reading in v0.4.0, as the first milestone after the release of v0.3.0, and generic XML in the next one, with the mapping designed for both from the start. The ODM discovery can happen at any time, since it needs no code.

## Coverage of the points of the M2 approval

| Point | Where it is answered |
|---|---|
| XML namespaces, attributes, nesting, repeated elements | [How the requirements would be met](#how-the-requirements-would-be-met); [supported subsets](#supported-subsets) |
| Explicit mapping | The same two sections |
| Units and instrument data | [How the requirements would be met](#how-the-requirements-would-be-met) (units reported, never converted); [instrument XML](#instrument-xml-and-cdisc-odm-xml) |
| Malformed XML | [Malformed files](#malformed-files) |
| XXE, entity expansion, excessive nesting, resource exhaustion | [Security risks](#security-risks); [XML](#xml) |
| Embedded instructions | [Security risks](#security-risks) (instructions planted in values or names) |
| JSON arrays of records, nested objects, JSON Lines | [Supported subsets](#supported-subsets); [JSON](#json) |
| JSON missing keys and null | [Integration with the engine](#integration-with-the-engine) (four kinds of missing value) |
| Duplicate keys, large numbers, nesting, malformed data, resource exhaustion | [JSON](#json); [security risks](#security-risks); [malformed files](#malformed-files) |
| Integration with the internal representation and the data quality schemas | [Integration with the engine](#integration-with-the-engine) |
| Supported subsets | [Supported subsets](#supported-subsets) |
| Dependencies | [Dependencies](#dependencies) |
| Security controls | [Security risks](#security-risks) |
| Verification strategy | [Verification strategy](#verification-strategy) |
| Effort | [Summary](#summary) |
| Commercial relevance | [Commercial relevance](#commercial-relevance) |
| Recommended milestone | [Recommendation](#recommendation) |

## Decisions for the product owner

- Approve, change or reject this assessment.
- If approved: in which release to build JSON reading, and whether generic XML follows it.
- Whether to plan the ODM discovery, which needs no code and no expense.
