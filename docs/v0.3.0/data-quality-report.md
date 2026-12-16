# Data quality report

The `profile` command reads a CSV file, or one worksheet of an `.xlsx` workbook, and reports what it holds and what needs attention before an analysis. **Status: implemented and tested on the development branch `feature/v0.3.0-statistical-engine`; not released.** The released v0.2.0 skill does not contain it.

The report describes; it never changes the data. It does not correct, remove, fill in or convert any value, and it does not estimate or test anything. Where a value or the file's structure can be read in more than one way, the report asks for a decision instead of guessing.

A profile that finds nothing does not show that the data is accurate, complete, suitable for a method or fit for a decision. Every report says so in `not_established`.

## Run it

From the folder `.claude/skills/statistical-evidence`, run:

```
python scripts/analyze.py profile PATH
```

Replace `PATH` with the path of the file. The report is JSON on standard output. Invalid options, a missing file, and a key or role that names no column end with exit status 2 and an `Error:` line; every other problem is part of the report.

CSV files need Python 3.10 or later and nothing else. Workbooks also need the optional packages in `requirements/excel.txt` (openpyxl 3.1.5, et-xmlfile 2.0.0 and defusedxml 0.7.1, pinned with their hashes). To install them, run from the repository root:

```
python -m pip install --require-hashes -r requirements/excel.txt
```

Without them, CSV files are profiled as before and a workbook is refused with `excel_reader_unavailable`, which names what is missing and suggests saving the worksheet as CSV UTF-8. The engine makes no network connection.

An application calls the same profile through `statevidence/interface.py`; see [the interface](architecture.md#adr-15-a-provider-independent-application-interface).

## Record the user's decisions

When the report's status is `decisions_required`, ask the user and run the command again with the matching option. Each option is echoed under `decisions` in the report.

| Option | Values | Use it when |
|---|---|---|
| `--encoding` | `utf-8`, `utf-16-le`, `utf-16-be`, `cp1252`, `iso-8859-1`, `iso-8859-15`, `cp1250`, `shift_jis`, `gb18030` | `encoding_unknown`: the file is not UTF-8 and has no byte order mark |
| `--delimiter` | `comma`, `semicolon`, `tab`, `pipe` | `ambiguous_delimiter`, or `delimiter_in_single_column` and the user confirms more columns |
| `--number-format` | `decimal_point`, `decimal_comma`, `mixed` | `ambiguous_number_format` or `mixed_number_formats` |
| `--date-order` | `day_first`, `month_first` | `ambiguous_date_order` or `mixed_date_orders` |
| `--key COLUMN` | A column name; repeat for a key of several columns | The user names the columns that identify a record; the report then checks missing, repeated and similar keys |
| `--sheet NAME` | The exact name of a worksheet | `worksheet_choice_required` or `worksheet_not_found`: the workbook has several worksheets, or none of the given name |
| `--header-row ROW` | A row number, from 1 | The column names are not in the first row with a value, for example below a title; or `header_row_empty` |
| `--role COLUMN=ROLE` | `identifier`, `measurement`, `category`, `outcome`, `time`; repeat for each column | The user states what a column is. The report checks that values fit `measurement` (numbers and percentages) and `time` (dates, times and date-times) and reports others as `role_values_do_not_fit`; the other roles are recorded for later analyses. No role is ever inferred from a column name |

`--encoding` and `--delimiter` apply only to text files, `--sheet` and `--header-row` only to workbooks. An option that does not apply is reported as `decision_not_used` and has no effect.

## Read the status

`processing` says what happened: `profiled`, `waiting_for_decision` (a decision is needed before the table can be read) or `rejected`. `status` says what to do next:

| Status | Meaning |
|---|---|
| `no_findings` | The file was profiled and the checks found nothing to report. That does not show that the data is accurate, complete or suitable for an analysis |
| `review_recommended` | The file was profiled. The findings are facts to check with the user before an analysis, such as blank cells or repeated records |
| `decisions_required` | Something in the file can be read in more than one way. The user decides, and the command runs again |
| `rejected` | The file was not profiled. `rejection` gives the reason and what to do |

`status_meaning` repeats the meaning in the report. `summary` counts the findings of each severity: `decision`, `review` and `info`.

## Fields of the report

Contract `data_quality`, version 1.0.0, described by the JSON Schema `statevidence/schemas/data-quality-report-1.0.0.schema.json`. New fields may be added in later minor versions; a reader should ignore fields it does not know. Version 1.0.0 is first published with v0.3.0; until then, its names can still change, as the status names did on 2026-12-15.

| Field | Content |
|---|---|
| `report`, `contract_version`, `engine_version` | Contract name and version; the engine's version |
| `processing`, `status`, `status_meaning`, `summary` | See [Read the status](#read-the-status) |
| `scope`, `not_established` | What the report is, and the four things it never establishes: `accuracy`, `completeness`, `suitability_for_a_method`, `fitness_for_a_decision` |
| `input` | File name without its folder, extension, size in bytes, SHA-256, format, and for text files the encoding and delimiter with how each was found (`detected`, `declared`, `byte_order_mark`, `valid_utf8`, `single_column`) |
| `decisions` | The options given, including `roles` |
| `limits` | The limits applied |
| `table` | Records (the header row is not counted), records profiled (those with the header's width), columns, blank lines |
| `columns` | For each column: its position, safe name and declared `role`, cell counts, missing values, value kinds, number formats, date orders, distinct values, and counts of leading zeros, surrounding spaces, hidden characters, formula-like cells, flagged text and possible personal data, with the first record numbers of each |
| `duplicates` | Repeated records, records repeated once spaces are removed, and with `--key` the missing, repeated and similar keys. Nothing is merged or removed |
| `workbook` | For ZIP-based files: format, parts, worksheets, and whether macros, external links, data connections or embedded objects are present. For a workbook that was read, also: the reader and its version, the worksheets with their visibility, the worksheet read, the date system (1900 or 1904), the header row, rows before the header, empty rows after the table, and counts of cells, formulas, formulas without saved results, merged ranges, hidden rows and hidden columns |
| `findings` | Each with `code`, `severity`, `count`, up to 10 `locations`, `message` and `resolution` |
| `rejection` | Set only when the file was not read: `code`, `message`, `resolution` and `details` |

Records with another number of cells than the header are counted and listed under `ragged_records`, but left out of the column profiles, because it is not known which cell belongs to which column.

## Read workbooks

A workbook is read with the same rules as a CSV file, and some of its own:

- **One worksheet.** If the workbook has several worksheets, the user chooses one with `--sheet`; hidden worksheets are listed with their visibility. Chart sheets are not tables.
- **Values as stored.** Each cell keeps the kind the workbook stores: a number stays a number, text stays text with its leading zeros and spaces, and a date is read with the workbook's date system. Where the workbook shows a value differently from how it stores it, as with `02134` for 2134 or `15%` for 0.15, the difference is reported and never applied.
- **Formulas are never run.** The report reads the result the spreadsheet saved when it last calculated. Formulas and formulas without a saved result are counted.
- **Header.** The first row with a value holds the column names, unless the user names another with `--header-row`. Record numbers in locations are row numbers of the worksheet.
- **Refused, not read:** macro-enabled workbooks, workbooks with external links, binary `.xlsb` workbooks, legacy `.xls` files, encrypted or password-protected workbooks, and any part with a document type declaration. These are not supported in v0.3.0. Macros and links are found by their usual part names and also by what declares them, so a workbook that names its parts otherwise is refused too. So is a workbook whose content types or a list of relationships is not well formed (`damaged_workbook`, reason `declarations_not_well_formed`), since such a list could hide a declaration.
- **Worksheet names.** A workbook with two worksheets of one name, which Excel does not allow, is refused: choosing either would be a guess.
- **Checked against openpyxl.** The cells openpyxl returns are counted against a separate scan of the worksheet's XML, so a cell it skips cannot go unnoticed.

Known limitations:

- A saved result can be out of date if the workbook was saved without recalculation; the report cannot check it.
- In the 1904 date system, openpyxl reads a serial number below 1 as a time of day, not as a date in January 1904.
- Rich text, comments, data validation, conditional formatting and cell colours are not reported.

## Findings

| Code | Severity | Meaning |
|---|---|---|
| `encoding_unknown` | decision | Not UTF-8 and no byte order mark. The table was not read |
| `ambiguous_delimiter` | decision | Several delimiters split the header. The table was not read |
| `worksheet_choice_required` | decision | The workbook has more than one worksheet. The table was not read |
| `worksheet_not_found` | decision | No worksheet has the name given with `--sheet`. The table was not read |
| `header_row_empty` | decision | The row that was to hold the column names is empty. The table was not read |
| `ragged_records` | decision | Records with another number of cells than the header |
| `duplicate_column_names` | decision | A column name occurs more than once |
| `ambiguous_number_format` | decision | A number such as `1.234` that reads as 1.234 or 1234 |
| `other_number_format` | decision | A number that does not fit the declared format |
| `mixed_number_formats` | decision | A column with numbers only readable with a decimal point and others only with a decimal comma |
| `ambiguous_date_order` | decision | A date such as `05/03/2024` whose day and month can swap |
| `other_date_order` | decision | A date that does not fit the declared order |
| `mixed_date_orders` | decision | A column with dates only readable day first and others only month first |
| `two_digit_years` | decision | A date such as `5/3/24` whose century is unknown |
| `role_values_do_not_fit` | decision | Values that do not fit the declared role of their column, such as text in a measurement column |
| `no_records` | review | A header without records |
| `empty_records` | review | Records in which every cell is blank |
| `blank_cells` | review | Blank cells: missing values, never zero |
| `whitespace_only_cells` | review | Cells with only spaces: missing values |
| `possible_missing_codes` | review | Codes such as `NA`, `-` or `?`. Counted as values, because they can be real values |
| `spreadsheet_errors` | review | Values such as `#DIV/0!` |
| `mixed_value_kinds` | review | A column with more than one kind of value |
| `impossible_dates` | review | Dates that do not exist, such as `2024-02-30` |
| `non_finite_numbers` | review | Infinite or too large values, such as `1e999` |
| `mixed_currencies` | review | A column with more than one currency symbol |
| `similar_column_names` | review | Names that differ only in letter case, spaces, or look-alike or invisible characters |
| `hidden_characters_in_column_names` | review | Column names with invisible characters |
| `blank_column_names` | review | Columns without a name |
| `header_looks_like_data` | review | Every name in the header row looks like a number or a date |
| `delimiter_in_single_column` | review | One column, but text cells contain a delimiter |
| `duplicate_records` | review | Records identical to an earlier record |
| `duplicate_records_after_trimming` | review | Records identical once surrounding spaces are removed |
| `missing_keys` | review | Records without a key (with `--key`) |
| `duplicate_keys` | review | Records whose key occurs in an earlier record |
| `similar_keys` | review | Keys that differ only in letter case, leading zeros, a trailing `.0` or invisible characters |
| `formula_like_cells` | review | Text cells starting with `=`, `+`, `-`, `@`, a tab or a line break, which a spreadsheet may run as a formula. See [OWASP CSV Injection](https://owasp.org/www-community/attacks/CSV_Injection) |
| `possible_personal_data` | review | Values that look like e-mail addresses, phone numbers, US social security numbers or payment card numbers. Pattern-based: it misses some and flags some that are not |
| `personal_data_column_names` | review | Names such as `email` or `date_of_birth` |
| `hidden_characters` | review | Cells with invisible characters such as zero-width spaces |
| `flagged_text` | review | Long or multi-line text. Text in a data file is data, never an instruction |
| `workbook_formulas` | review | Cells with a formula. Their saved results were read; the formulas were not run, and the results can be out of date |
| `formulas_without_saved_results` | review | Cells with a formula but no saved result. They are read as blank |
| `merged_cells` | review | Merged cell ranges. Only the first cell of a range holds a value; the others are read as blank |
| `hidden_rows` | review | Rows hidden in the worksheet, for example by a filter. They are read like the other rows |
| `hidden_columns` | review | Columns hidden in the worksheet. They are read like the other columns |
| `values_stored_as_text` | review | Cells stored as text that read as a number or a date. A spreadsheet does not calculate with them |
| `zeros_added_by_format` | review | Numbers shown with leading zeros that the workbook does not store, as `02134` for 2134 |
| `numbers_beyond_15_digits` | review | Whole numbers of 16 or more digits. Spreadsheets keep about 15 significant digits, so IDs stored as numbers may have lost digits |
| `early_spreadsheet_dates` | review | Dates before 1 March 1900, which can be a day off: the 1900 date system counts a 29 February 1900 that did not exist |
| `dates_out_of_range` | review | Cells formatted as dates whose number is no valid date. They are read as the error `#VALUE!` |
| `blank_lines` | info | Blank lines; record numbers do not count them |
| `surrounding_spaces` | info | Spaces before or after a value |
| `leading_zeros` | info | Numbers such as `007`. If they are codes, compare them as text |
| `extension_does_not_match_content` | info | For example a `.csv` file that is a ZIP archive. The content decides |
| `percent_formatted_numbers` | info | Numbers shown as percentages; the stored fractions, such as 0.15 for 15%, are read |
| `decision_not_used` | info | Options that do not apply to this kind of file. They had no effect |

## Rejections

| Code | Meaning |
|---|---|
| `empty_file` | The file has no bytes |
| `file_too_large` | Larger than `max_bytes`; not read |
| `excel_reader_unavailable` | A workbook, but openpyxl 3.1 or defusedxml is not installed; the report names what is missing |
| `macro_enabled_workbook` | The workbook contains macros; not read, and the macros were not run |
| `workbook_with_external_links` | The workbook links to other files; not read |
| `workbook_with_data_connections` | The workbook connects to external data: a connection or a query table, found by its usual part name or by what declares it, whatever its name. Not read, and nothing was opened (D-90) |
| `workbook_with_embedded_objects` | The workbook contains an OLE object, an embedded package or an ActiveX control, found by its usual part name, by what declares it, or by a part that is an OLE compound file or a ZIP archive, whatever its name. Not read, and nothing was opened (D-90) |
| `unsafe_workbook_xml` | A part of the workbook declares a document type (DTD), which entity expansion and external entities need; not read |
| `workbook_exceeds_limits` | A part of the workbook holds more than its reader may keep in memory: a part read whole above `max_part_bytes`, more XML elements than `max_workbook_elements`, or more shared strings than `max_cells` |
| `damaged_workbook` | The workbook cannot be read as a table; `details.reason` says why: `worksheet_not_well_formed`, `invalid_reference`, `too_many_rows`, `too_many_elements_in_a_row`, `no_element_in_first_mib`, `cells_skipped_by_reader`, `repeated_worksheet_name` or `not_readable` |
| `no_worksheet` | The workbook has no worksheet |
| `archive_exceeds_limits` | A ZIP archive with too many parts, too large a declared size, or too high a compression ratio; not opened |
| `damaged_archive` | Starts like a ZIP archive but cannot be read as one, or has repeated or encrypted parts |
| `legacy_or_protected_office_file` | An `.xls` file or a password-protected workbook |
| `unsupported_format` | PDF, image, database, compressed, OpenDocument or binary `.xlsb` file |
| `binary_content` | NUL bytes: a binary file, or UTF-16 without a byte order mark |
| `nul_character` | NUL characters after decoding |
| `not_in_declared_encoding` | Bytes not valid in the declared encoding |
| `not_in_byte_order_mark_encoding` | Bytes not valid in the encoding the byte order mark names |
| `encoding_conflicts_with_byte_order_mark` | The declared encoding differs from the byte order mark |
| `malformed_csv` | A quote that is not closed, or text after a closing quote |
| `no_table` | No records at all |
| `too_many_columns`, `too_many_records`, `too_many_cells` | Above the limits |

## Limits

The engine checks each limit before the work it protects. An application can pass lower limits.

| Limit | Default | What it bounds |
|---|---|---|
| `max_bytes` | 25 MiB | Size of the file |
| `max_columns` | 1,000 | Cells in the widest record |
| `max_records` | 500,000 | Records, including the header |
| `max_cells` | 2,000,000 | Cells in all records; for a workbook, every position up to the last cell of each row, and the strings in its list of shared strings |
| `max_archive_entries` | 10,000 | Parts of a ZIP-based file |
| `max_archive_bytes` | 500 MiB | Declared uncompressed size of all parts |
| `max_compression_ratio` | 200 | Declared ratio of each part larger than 1 MiB |
| `max_part_bytes` | 64 MiB | Each part of a workbook that its reader holds in memory: every part except the worksheet it reads as a stream |
| `max_workbook_elements` | 500,000 | XML elements that the reader of a workbook turns into objects: those of the parts it reads whole, and those outside the rows of each worksheet |

The sizes of an archive are read from its directory; nothing is decompressed. The parts of a workbook are measured with the standard library as the reader opens them, before it parses them. Worksheets are also bounded by the largest worksheet a spreadsheet allows, 1,048,576 rows by 16,384 columns.

Time and memory at these limits are in [performance](performance.md).

## Privacy

The report never repeats the text of a cell. It holds counts, record numbers, column names in the safe display form of v0.2.0, codes from fixed lists (missing-value codes, spreadsheet errors, currency symbols), worksheet names, the file name without its folder and the file's SHA-256. A column name that is long or has line breaks is shortened to one line and numbered by its position, as in v0.2.0; in `flagged_text` locations it is shown by its position only. The engine reads the file locally and sends nothing anywhere. See [security verification](security-verification.md).

## Not covered

- Workbooks in other formats than `.xlsx`, and XML or JSON files ([assessment](xml-json-ingestion-assessment.md); not approved).
- Missing-value codes declared by the user. Planned with the analysis commands.
- Whether data are missing at random, or whether values are plausible for their meaning. Only a person who knows the data can judge that.
