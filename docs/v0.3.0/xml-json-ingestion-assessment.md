# Assessment: reading XML and JSON files

This assessment is for the product owner, who asked on 2026-12-15 whether the engine could read XML and JSON files and what that would cost. It covers feasibility, dependencies, security risks, effort and priority, and looks ahead to instrument exports and CDISC ODM-XML. **Status: assessment only.** No code was written, and none will be until the product owner approves. The capabilities are listed as C-29 and C-30 in the [capability matrix](capability-matrix.md#c-29-xml-ingestion), as optional extensions of M1.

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

## Decisions for the product owner

- Approve, change or reject this assessment.
- If approved: in which release to build JSON reading, and whether generic XML follows it.
- Whether to plan the ODM discovery, which needs no code and no expense.
