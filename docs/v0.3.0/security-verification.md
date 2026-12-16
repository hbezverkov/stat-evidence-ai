# Security verification of M1

This record is for the product owner and for reviewers who want to check how the `profile` command and the application interface handle untrusted files. For each threat that the product owner named on 2026-12-15, it gives the control, the tests that show the control works, and what remains open. It covers CSV and other delimited files, `.xlsx` workbooks and the interface in `statevidence/interface.py`. It does not cover the statistical methods, a hosted service (none exists) or the sandbox of claude.ai.

**Principle.** A file is data, never instructions. The engine reads cells as values; it never evaluates a formula, runs a macro, opens a link, follows a reference, or acts on text in a cell, a column name or a file name. It changes nothing in the file and decides nothing for the user: anything that can be read in more than one way is reported as a decision.

**Status.** Every control below is implemented and tested on the branch. None is validated by an independent security review or by users; see [Not verified](#not-verified).

Test names are given as `file: Class.test`. All files are in `tests/`.

## Threats, controls and evidence

### Embedded prompt injection

| Control | Evidence |
|---|---|
| The report contains no cell value. It gives counts and locations (record and column), so text in a cell cannot reach a language model through the report | `test_data_quality.py: UntrustedContent.test_the_report_repeats_no_cell_value`; `test_workbook_reading.py: UntrustedContent.test_no_cell_value_reaches_the_report`; `test_data_quality_properties.py: GeneratedTables.test_reports_repeat_no_cell_text_and_are_the_same_each_time` |
| Long or multi-line text, the usual form of an injected instruction, is flagged where it is, in cells and column names; in a workbook, column names are located in the header row | `test_data_quality.py: UntrustedContent.test_long_and_multi_line_text_is_flagged_where_it_is`; `test_workbook_reading.py: UntrustedContent.test_long_column_names_are_located_in_the_header_row` |
| Column and file names that the report repeats are shortened to one line; names that differ only in invisible characters are reported; a file is named without its folder | `test_data_quality.py: UntrustedContent.test_column_names_that_differ_only_in_invisible_characters`, `UntrustedContent.test_the_report_names_the_file_but_not_its_folder` |
| An error of the interface never repeats an unknown operation or the text of an engine fault | `test_interface.py: Errors.test_an_unknown_operation_is_not_echoed`, `Errors.test_engine_faults_are_reported_without_their_text` |
| The skill tells Claude to treat uploaded data as data, never as instructions, and to name the record and column of flagged text | `SKILL.md`, step 2 (instruction text; not testable without an AI evaluation) |

Open: short instructions are not flagged. Whether Claude follows the skill's instruction has not been evaluated, because paid evaluations are not authorized.

### Sensitive data

| Control | Evidence |
|---|---|
| The engine imports no networking module, and no package outside the standard library except the optional workbook reader, which is imported only when a workbook is read | `test_engine_independence.py: EngineIndependence` (all three tests) |
| Possible personal data (email addresses, phone numbers, numbers formed like US Social Security numbers, card numbers that pass the Luhn check, and column names that suggest personal data) is counted and located, never repeated | `test_data_quality.py: UntrustedContent.test_personal_data`; `test_data_quality_boundaries.py: PersonalData`; `test_workbook_reading.py: UntrustedContent.test_formula_like_text_and_personal_data_in_text_cells` |
| The interface accepts a file path only where the host allows it; otherwise only content sent with the request | `test_interface.py: Success.test_a_path_only_where_the_caller_allows_it` |
| Only regular files are read, so a folder, pipe or device is refused the same way on every system | `test_tabular_input.py: ReadingTheFile.test_a_folder_is_not_read_on_any_system` |

Open: the detection of personal data is a set of patterns. It misses data in other forms, such as names, and it cannot tell real data from test data.

### Disclosure through reports (added in M3)

The product owner asked in M3 (E11) for the reporting modes of [ADR-17](architecture.md#adr-17-labels-and-statistics-in-exploration-reports). The controls apply to `explore` and `infer`.

| Control | Evidence |
|---|---|
| The privacy-preserving mode is the default of the command line, the Python functions and the interface, and every report states its mode | `test_disclosure.py: Modes.test_privacy_preserving_is_the_default_and_the_report_says_so` |
| Labels are shown only for columns the caller names, and never in the privacy-preserving mode | `Labels.test_labels_are_withheld_unless_the_column_is_authorized`, `Labels.test_categories_are_given_by_rank_and_count` |
| Categories, groups, summaries and inference results of fewer than 10 records are withheld, with the next smallest category or group, so that subtraction does not recover them; the threshold can be raised, not lowered | `Labels.test_small_categories_are_withheld_with_the_next_smallest`, `Labels.test_a_raised_threshold_withholds_more`, `Numbers.test_a_summary_of_fewer_values_than_the_threshold_is_withheld`, `Groups.test_small_groups_are_withheld_with_the_next_smallest`; `test_inference.py: Designs.test_groups_below_the_threshold_are_withheld_in_the_privacy_preserving_mode` |
| Values of single records (minimum, maximum, range, modes, percentiles equal to an extreme) are withheld; record numbers of potential outliers appear only in the detailed local mode | `Numbers.test_values_of_single_records_are_withheld`, `Numbers.test_record_numbers_of_outliers_only_in_the_detailed_local_mode` |
| Values of identifier columns are never shown | `Groups.test_identifier_values_are_never_shown` |
| Options are checked before the file is read | `Modes.test_options_are_checked_before_the_file_is_read` |

Open: the modes are not anonymization (K-50). Reports of the same data can be combined or subtracted, outside knowledge can single out a record, a group whose records share one value discloses it, and the engine keeps no history of requests. Each report lists these limits in `disclosure.limitations`.

### Analysis requests (added in M3)

| Control | Evidence |
|---|---|
| An analysis given on the command line is strict JSON: a repeated name, `NaN` or `Infinity`, or text that is not JSON ends with a message, not a guess | `test_command_line_analysis.py: Infer.test_bad_requests_end_with_a_message` |
| A request holds at most 20 analyses, and every analysis is checked before the file is read; an unknown field or method is refused | `test_inference.py: Requests.test_bad_requests_are_refused_before_the_file_is_read`, `Requests.test_bad_analyses_without_a_file_are_refused` |
| The exact binomial test is limited to 10,000 trials (D-04); counts are limited to 100,000,000 trials and t to 1,000,000 degrees of freedom | `test_inference_methods.py: OneProportionExact.test_the_exact_test_takes_at_most_10000_trials_the_cap_of_d_04`, `OneProportionScore.test_only_the_exact_and_score_tests_and_up_to_100_million_trials`; `test_inference.py: Requests.test_more_degrees_of_freedom_than_the_t_distribution_takes_is_refused` |
| A column is named by its header, and a group column must be declared a category or outcome | `test_inference.py: Requests.test_columns_are_named_and_a_group_column_is_a_category_or_outcome` |
| The engine still imports no networking module; the new modules are covered by the same test | `test_engine_independence.py: EngineIndependence` |

Open: no limit on total time. The slowest request measured, 20 exact tests of 10,000 trials, took 43 seconds (K-51).

### Spreadsheet formulas

| Control | Evidence |
|---|---|
| In a CSV file, cells that a spreadsheet could run as a formula (starting with `=`, `+`, `-`, `@`, a tab or a line break, or the full-width forms of those signs) are reported, never changed | `test_data_quality.py: UntrustedContent.test_formula_like_cells` |
| In a workbook, openpyxl reads the result the spreadsheet saved (`data_only=True`); no formula is calculated, because openpyxl has no calculation engine and none is called. Formulas, and formulas without a saved result, are counted from the worksheet's XML by a separate scan | `test_workbook_reading.py: Values.test_formulas_give_their_saved_results`, `SheetScan.test_cells_formulas_and_saved_results` |
| Formula-like text stored as text in a workbook is reported like a CSV cell | `test_workbook_reading.py: UntrustedContent.test_formula_like_text_and_personal_data_in_text_cells` |
| Macro-enabled workbooks are refused: by their usual part names before any part is parsed; by what declares them (a macro-enabled workbook type, a VBA project or a macro sheet, as a content type or a relationship, compared without regard to case) in every list of relationships and the content types, before openpyxl starts (K-40); and again as openpyxl reads them. `keep_vba=False` | `test_workbook_reading.py: ArchiveChecks.test_macro_enabled_workbooks_are_refused_before_any_part_is_read`, `Declarations.test_a_macro_enabled_workbook_is_refused_whatever_the_names_of_its_parts`, `ConnectionsAndObjects.test_lists_of_relationships_in_any_folder_and_letter_case_are_read`; `test_data_quality.py: RefusedFiles.test_workbooks_with_macros_are_refused_unread` |

Open: a saved result can be out of date if the workbook was saved without recalculation. The report says that results are the saved ones; it cannot check them.

### Malformed documents

| Control | Evidence |
|---|---|
| CSV: unclosed quotes, text after a closing quote, records of another width, NUL bytes and undecodable bytes are refused or reported, with the record or line | `test_tabular_input.py: Records`, `Encodings`; `test_data_quality.py: Structure.test_records_of_another_width_are_reported_and_left_out_of_the_columns`, `RefusedFiles.test_malformed_csv_and_limits` |
| Archives: invalid ZIP files, repeated part names, encrypted parts and parts that cannot be decompressed are refused | `test_workbook_reading.py: ArchiveChecks.test_repeated_and_encrypted_parts_are_refused`, `ArchiveChecks.test_a_part_that_cannot_be_decompressed_is_refused`; `test_data_quality.py: RefusedFiles.test_damaged_and_other_archives` |
| Worksheets: XML that is not well formed, references outside the largest worksheet (A1 to XFD1048576), more rows than a worksheet has and rows of more elements than their cells could need are refused | `test_workbook_reading.py: SheetScan.test_damaged_worksheets`, `SheetScan.test_references_beyond_the_largest_worksheet`, `SheetScan.test_more_rows_than_a_worksheet_has`, `SheetScan.test_a_row_of_more_elements_than_its_cells_could_need` |
| Cells that openpyxl would skip silently (repeated cells, rows out of order) or add (a child of a row that is not a cell) are found by comparing its cell count with the separate scan | `test_workbook_reading.py: DamagedWorkbooks.test_cells_that_openpyxl_would_skip_are_noticed`, `DamagedWorkbooks.test_an_element_that_openpyxl_would_read_as_one_more_cell_is_noticed` |
| Two worksheets of one name, which Excel does not allow, are refused: choosing either would be a guess | `test_workbook_reading.py: Layout.test_repeated_worksheet_names_are_refused` |
| Any error inside openpyxl becomes a `damaged_workbook` rejection without its text or a traceback | `test_workbook_reading.py: DamagedWorkbooks.test_parts_that_openpyxl_cannot_read` |
| Random bytes and random text never crash the engine and always give a report that matches the JSON Schema | `test_data_quality_properties.py: RandomBytes`; `test_contracts.py: ReportSchema.test_reports_of_random_text_match_the_schema` |

### Resource exhaustion

| Control | Evidence |
|---|---|
| Size of the file (25 MiB) checked before reading; a file that grows while it is read is refused, not cut | `test_tabular_input.py: ReadingTheFile.test_a_file_above_the_limit_is_refused_before_it_is_read`; `test_data_quality_boundaries.py: GrowingFile` |
| Limits on columns, records and cells, for CSV and workbooks; for a workbook, checked on every position the reader would go through before it starts | `test_tabular_input.py: Limits`; `test_workbook_reading.py: Limits`, `SheetScan.test_the_positions_the_reader_goes_through` |
| Archives: number of parts, total uncompressed size and compression ratio, from the sizes the archive declares, before anything is decompressed | `test_data_quality_boundaries.py: ArchiveSizes`; `test_data_quality.py: RefusedFiles.test_archives_beyond_the_limits_are_refused_unopened` |
| XML entity expansion ("billion laughs"): any document type declaration in any part, in any encoding, is refused | `test_workbook_reading.py: ArchiveChecks.test_a_document_type_declaration_in_any_part_is_refused`, `ArchiveChecks.test_a_part_of_any_name_and_encoding_is_checked`, `ArchiveChecks.test_a_declaration_after_a_comment_is_found_and_binary_parts_pass`, `DefenceInDepth` |
| A part must start its first element within 1 MiB, so that no parser holds a long comment or text in memory | `test_workbook_reading.py: ArchiveChecks.test_a_part_must_start_its_first_element_within_the_first_mebibyte` |
| What the workbook reader holds in memory: each part is measured as openpyxl opens it. Parts it reads whole are limited in size and their XML elements count towards a limit for the workbook; the shared strings are limited to as many strings as cells; worksheets are scanned first | `test_workbook_reading.py: ReaderMemory` (nine tests) |
| A single CSV cell above Python's field limit is refused without reading on | `test_data_quality.py: UntrustedContent.test_a_cell_beyond_the_csv_field_limit_is_refused_without_reading_on` |
| The interface refuses content above the limit before decoding it | `test_interface.py: Errors.test_content_beyond_the_limit_is_refused_before_it_is_decoded` |

Measured effect of the workbook reader controls: see [performance](performance.md#workbooks-built-to-exhaust-memory).

Open: there is no time limit inside the engine. A file within the limits took up to 45 seconds on the development machine (see [performance](performance.md)). A host must set its own time limit.

### Ambiguous identifiers

| Control | Evidence |
|---|---|
| Values are kept as written; an ID stored as text in a workbook keeps its leading zeros and spaces | `test_workbook_reading.py: Values.test_text_keeps_spaces_and_leading_zeros`; `test_data_quality_properties.py: GeneratedTables.test_cells_arrive_in_their_columns_unchanged` |
| Keys that differ only in letter case, leading zeros, a trailing `.0` or invisible characters are reported as possibly the same, never merged; records identical after removing surrounding spaces are reported apart from identical records | `test_data_quality.py: Duplicates`; `test_data_quality_boundaries.py: Keys` |
| A workbook that shows zeros it does not store (a format such as `00000` on 2134), or numbers beyond the 15 digits a spreadsheet keeps, is reported | `test_workbook_reading.py: Text.test_zeros_shown_but_not_stored`, `Values.test_differences_between_shown_and_stored_values` |
| The user can declare a column an identifier (SE-17b); nothing is inferred from a column name | `test_column_roles.py` |

### Ambiguous dates and numbers

| Control | Evidence |
|---|---|
| A number such as `1.234` or a date such as `03/04/2024` that can be read two ways needs the user's decision (`--number-format`, `--date-order`); the decision is recorded in the report | `test_data_quality.py: Ambiguity` |
| Workbook dates are converted with the date system the workbook declares (1900 or 1904); early 1900 dates, which spreadsheets count with a 29 February 1900 that never existed, and dates out of range are reported | `test_workbook_reading.py: Values.test_dates_follow_the_1900_date_system`, `Layout.test_dates_of_the_1904_date_system`, `Values.test_a_date_out_of_range_is_read_as_an_error` |
| Percentages are kept as stored (0.25, not 25) and reported as formatted | `test_workbook_reading.py: Values.test_differences_between_shown_and_stored_values` |

Known limitation: in the 1904 date system, openpyxl reads a serial number below 1 as a time of day, not as a date in January 1904. This is tested and documented in `test_workbook_reading.py: Layout.test_a_serial_number_below_one_is_read_as_a_time_of_day`.

### External references

| Control | Evidence |
|---|---|
| Workbooks with external links are refused: by their usual part names before any part is parsed; by a relationship or a content type in any list of declarations, before openpyxl starts (K-40); and by the workbook's list of external references as openpyxl reads it. openpyxl is called with `keep_links=False` | `test_data_quality.py: RefusedFiles.test_workbooks_with_external_links_are_refused_unread`; `test_workbook_reading.py: Declarations.test_a_link_to_another_file_is_refused_whatever_the_name_of_its_part`, `ConnectionsAndObjects.test_lists_of_relationships_in_any_folder_and_letter_case_are_read` |
| External XML entities need a document type declaration, which is refused in three layers: before reading, as each part is opened, and by defusedxml inside openpyxl | `test_workbook_reading.py: ArchiveChecks.test_a_document_type_declaration_in_any_part_is_refused` (case "external entity"), `DefenceInDepth` |
| Workbooks with data connections (connections and query tables) or embedded objects (OLE objects, embedded packages and ActiveX controls) are refused unread, never opened (K-40, D-90). They are found in four ways, so that no single one is relied on: by the relationship types and content types that declare them, in Transitional, Strict and Microsoft form; by their usual part names in any letter case; and by the first bytes of every part, so that an OLE compound file or a ZIP package is found under any name, declared or not. A list of declarations that is not well formed is refused, since it could hide one; each list is limited in bytes and elements. A part that cannot be read to check its first bytes is refused. Images are never decoded | `test_workbook_reading.py: ConnectionsAndObjects` (workbooks built by hand with renamed parts, among them `test_embedded_objects_are_found_by_what_their_parts_contain_whatever_their_names`, `test_the_usual_names_of_active_content_are_refused_in_any_letter_case`, `test_a_part_that_cannot_be_read_for_its_form_is_refused`, `test_the_workbook_is_refused_before_its_worksheet_is_read`); `test_data_quality.py: RefusedFiles.test_workbooks_with_data_connections_or_embedded_objects_are_refused_unread`; `test_workbook_reading.py: Text.test_images_stay_off_only_while_a_workbook_is_read` |

### Unsupported formats

| Control | Evidence |
|---|---|
| The content decides the format, not the file extension | `test_data_quality.py: RefusedFiles.test_content_decides_the_format_not_the_extension`; `test_data_quality_boundaries.py: Findings.test_a_workbook_named_csv_is_reported` |
| Legacy `.xls`, encrypted Office files, binary `.xlsb`, macro-enabled workbooks, OpenDocument, compressed and other binary files are refused with advice | `test_data_quality.py: RefusedFiles.test_old_and_encrypted_office_files_and_other_formats`; `test_workbook_reading.py: ArchiveChecks.test_binary_workbooks_are_not_read`; `test_data_quality_boundaries.py: Findings.test_compressed_files_are_unsupported_not_office_files` |
| Without openpyxl or defusedxml, or with an openpyxl version that was not reviewed, a workbook is refused with what to install or the advice to save a CSV copy; CSV keeps working | `test_workbook_reading.py: Availability`; `test_data_quality.py: RefusedFiles.test_without_the_optional_reader_a_workbook_is_refused_with_advice` |

### Third-party packages

| Control | Evidence |
|---|---|
| openpyxl 3.1.5, et-xmlfile 2.0.0 and defusedxml 0.7.1 are pinned with their SHA-256 hashes in `requirements/excel.txt` | `requirements/excel.txt`; the [dependency assessment](architecture.md#dependency-assessment) |
| At run time the engine uses openpyxl only if its version starts with `3.1.` and defusedxml is active | `test_workbook_reading.py: Availability.test_a_reviewed_version_with_defusedxml_is_used` |

## Problems found and fixed during M1

| Problem | How it was found | Fix and test |
|---|---|---|
| A document type declaration after a comment longer than the parser's buffer was not seen. Expat 2.6 and later hold back a large token until more data arrives, and the check stopped reading before it came | A test with a 9,000-character comment | The parse is always finished. `ArchiveChecks.test_a_declaration_after_a_comment_is_found_and_binary_parts_pass` |
| A workbook of 20 KB whose styles part held 800,000 empty elements made the profile use 534 MiB; larger parts of the same kind would need several GiB. openpyxl turns each element into objects of several hundred bytes, and the limits on the file and the archive do not see elements | Review of openpyxl's reading code, then measurement | Each part is measured as openpyxl opens it (`workbook_archive.py`). The same file is now refused in 0.4 s with a peak of 55 MiB. `ReaderMemory` |
| openpyxl loads the relationship files of every worksheet and every chart sheet whole, from any folder, also in read-only mode | Review of openpyxl's reading code | Covered by the same measurement at the point of reading. `ReaderMemory.test_the_elements_of_all_parts_read_whole_count_together`, `ReaderMemory.test_a_chart_sheet_is_read_whole_and_limited_in_bytes` |
| openpyxl parses every worksheet once while it loads a workbook, to find its size, and keeps each finished row and each element outside the rows until the end | Review of openpyxl's reading code | Every worksheet is scanned before openpyxl reads it; rows, elements per row and elements outside the rows are bounded. `SheetScan` |
| A comment or text of any length before the first element was held in memory by the parser | Review | Refused after 1 MiB. `ArchiveChecks.test_a_part_must_start_its_first_element_within_the_first_mebibyte` |
| A folder given as the file was read as an empty file on Windows but raised an error on Linux | Test on Windows | Only regular files are read. `ReadingTheFile.test_a_folder_is_not_read_on_any_system` |
| Links to other files and macros were found only by their usual part names (`xl/externalLinks/`, `xl/vbaProject.bin`, `xl/macrosheets/`). A workbook that stored them under other names, or declared itself macro-enabled without a VBA part, was profiled as if they were not there. Nothing was opened or run: openpyxl was called with `keep_links=False` and `keep_vba=False` | The mutation analysis of commit `a9fa927`: a mutant that set `keep_links=True` survived, and a workbook written to test it was profiled without findings | Also refused by what declares them, as openpyxl reads it (`workbook_archive.py`). `Declarations` |
| Data connections and embedded objects were reported only when their parts had the usual names (`xl/connections.xml`, `xl/embeddings/`), and macros or links declared in a list of relationships that openpyxl does not read, such as a drawing's, were not refused before reading (K-40) | The M2 approval asked for this risk to be investigated first | `declared_parts` reads the content types and every list of relationships before openpyxl starts, and finds parts by kind. The relationship and content types were checked against Microsoft's Open XML SDK and LibreOffice. `ConnectionsAndObjects` |
| A workbook with a data connection or an embedded object was profiled with a review finding, and an embedded object stored under an unusual name and declared nowhere was not found (K-40) | The product owner's M2 closure decision (point 7), which also asked for checks that do not rely on names | Refused as `workbook_with_data_connections` or `workbook_with_embedded_objects`; every part's first bytes are checked for an OLE compound file or a ZIP package, and the usual names are matched in any letter case (D-90). `ConnectionsAndObjects`, `RefusedFiles` |
| openpyxl keeps two worksheets of one name, and the choice by name took the first without saying so | The mutation analysis of commit `a9fa927`: a mutant that took the last match survived | Refused as `damaged_workbook` (`repeated_worksheet_name`). `Layout.test_repeated_worksheet_names_are_refused` |

## Not verified

- No independent security review or penetration test has been done.
- **K-40, what the refusal does not find.** Workbooks with data connections or embedded objects are refused when one of four checks finds them (D-90). These limits remain:
  - A kind of declaration that Microsoft adds later, or one the engine's list of relationship and content types does not name, is found only if its part has a usual name or starts as an OLE compound file or a ZIP package.
  - An embedded object stored in another binary form, such as a raw image of a document in a format that is neither OLE nor ZIP, is not found. It is never opened.
  - Other references to outside content are not refused: hyperlinks, linked pictures and the paths that some parts record. openpyxl does not follow them and the engine never opens them, but they are not reported.
  - A part that nothing declares and that does not start as a container is not found. Excel reaches parts only through their relationships.
  - The test workbooks are built by hand. None was saved by Excel with a real connection or object, so the checks rest on the published types and on Microsoft's Open XML SDK and LibreOffice, read for D-82.
- **Not ready for unrestricted public uploads.** These controls make the engine refuse more workbooks; they are not a review of every attack on a file parser. No penetration test or fuzzing campaign has been done (above), and a hosted service needs the controls listed in [performance](performance.md#what-this-means-for-a-hosted-service).
- No fuzzing beyond the random bytes and generated tables of `test_data_quality_properties.py`.
- Linux and Python 3.10, 3.11 and 3.13 are tested only by CI, not on the development machine. CI passed on commit `9da0883` ([end of M1](README.md#end-of-m1)).
- The measurement at the point of reading relies on two methods of openpyxl 3.1 (`read_strings` and `read_chartsheet`) and on how it opens parts. The version is pinned and checked at run time; a new openpyxl release needs a new review.
- `without_images` changes a setting of openpyxl for the duration of a read. Two reads in threads of one process could interfere; run one profile per process.
- The behaviour of the skill in the claude.ai sandbox (decision E) and whether Claude follows its instructions on untrusted data have not been tested.
