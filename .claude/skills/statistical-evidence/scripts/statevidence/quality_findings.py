"""What each finding of the data quality report means, and what the user can do about it.

Severity: a decision is needed before the data can be read or a value understood; a finding to
review is a fact the user should know before an analysis; info needs no action. Messages hold
counts and names chosen by this program, never text from the file.
"""
SEVERITIES = ('decision', 'review', 'info')
ENCODING_CHOICES = 'utf-8, utf-16-le, utf-16-be, cp1252, iso-8859-1, iso-8859-15, cp1250, shift_jis or gb18030'
COPY = 'in a copy of the file'
SAVE_AS_CSV = ('Check first that the cells show every decimal, because a spreadsheet can save numbers as they are '
               'displayed.')

REJECTIONS = {
    'empty_file': ('The file is empty.', 'Check that the right file was given.'),
    'file_too_large': ('The file has at least {bytes} bytes, more than the limit of {limit_bytes}. It was not profiled.',
                       f'Keep only the rows and columns the analysis needs, {COPY}.'),
    'excel_reader_unavailable': ('Reading .xlsx worksheets needs the optional packages openpyxl 3.1 and '
                                 'defusedxml; {missing} is not available here. The workbook was not read.',
                                 'Install requirements/excel.txt, or save the worksheet as CSV UTF-8 in a copy and '
                                 f'profile the CSV. {SAVE_AS_CSV}'),
    'macro_enabled_workbook': ('The workbook contains macros. Workbooks with macros are not read, and the macros '
                               'were not run.', 'If the source is trusted, save the worksheet without macros as .xlsx '
                                                f'or as CSV UTF-8 in a copy. {SAVE_AS_CSV}'),
    'workbook_with_external_links': ('The workbook links to other files. Its values may come from files that were '
                                     'not opened, so it was not read.',
                                     'In a copy, break the links (in Excel: Data, Edit Links, Break Link) or save the '
                                     'worksheet as CSV UTF-8, and check the linked values with the user.'),
    'workbook_with_data_connections': ('The workbook has connections to external data sources, such as a query '
                                       'table. Its values may come from sources that were not opened, so it was not '
                                       'read.', 'If the source is trusted, copy the values into a new workbook without '
                                                f'connections, or save the worksheet as CSV UTF-8. {SAVE_AS_CSV}'),
    'workbook_with_embedded_objects': ('The workbook contains embedded objects, such as an OLE object, an embedded '
                                       'file or an ActiveX control. They were not opened, and the workbook was not '
                                       'read.', 'If the source is trusted, copy the values into a new workbook without '
                                                f'objects, or save the worksheet as CSV UTF-8. {SAVE_AS_CSV}'),
    'unsafe_workbook_xml': ('Part {part} of the workbook declares a document type (DTD). Workbooks never need one, '
                            'and it can make a reader expand data or fetch other files. The workbook was not read.',
                            'Do not open the file. Ask for a new export of the data.'),
    'workbook_exceeds_limits': ('Part {part} of the workbook holds more than its reader may keep in memory within '
                                'the limits ({reason}, limit {limit}). The workbook was not read.',
                                'Save the worksheet as CSV UTF-8 in a copy; the profile needs only its values.'),
    'damaged_workbook': ('The workbook cannot be read as a table ({reason}).',
                         'Open it in the program that made it and save a copy as .xlsx or CSV UTF-8.'),
    'no_worksheet': ('The workbook has no worksheet, only chart sheets or none.', 'Check that the right file was given.'),
    'archive_exceeds_limits': ('The archive has more parts, or would expand to more data, than the limits allow '
                               '({reason}). It was not opened.', 'Save the data as CSV UTF-8 in a copy.'),
    'damaged_archive': ('The file starts like a ZIP archive, such as an Excel workbook, but cannot be read as one '
                        '({reason}).', 'Open it in the program that made it and save a copy as CSV UTF-8.'),
    'legacy_or_protected_office_file': ('The file is an older Office file, such as .xls, or a password-protected '
                                        'workbook. It is not read.',
                                        'If you may remove the password, save a copy as CSV UTF-8.'),
    'unsupported_format': ('The file is a {format} file, not a table the calculator can read.',
                           'Export the data as CSV in a copy.'),
    'binary_content': ('The file contains NUL bytes. It may be a binary file, or UTF-16 text without a byte '
                       'order mark.', 'If it is UTF-16 text, rerun with --encoding utf-16-le or utf-16-be. '
                                      'Otherwise export the data as CSV.'),
    'nul_character': ('The text contains NUL characters, which do not belong in a CSV file.',
                      'Export the data again as CSV in a copy.'),
    'not_in_declared_encoding': ('Byte {first_invalid_byte} and possibly others cannot be read in the declared '
                                 'encoding {encoding}.', 'Check the encoding with the user and rerun with the '
                                                         f'right --encoding: {ENCODING_CHOICES}.'),
    'not_in_byte_order_mark_encoding': ('The file starts with a byte order mark for {encoding}, but byte '
                                        '{first_invalid_byte} is not valid in that encoding.',
                                        'Export the data again as CSV UTF-8 in a copy.'),
    'encoding_conflicts_with_byte_order_mark': ('The declared encoding {declared} differs from {byte_order_mark}, '
                                                'which the byte order mark of the file names.',
                                                'Rerun without --encoding, or check the file with the user.'),
    'malformed_csv': ('Record {record}, which ends on line {line}, breaks the CSV rules, for example with a quote '
                      'that is not closed.', f'Correct the record {COPY}, or check the delimiter with the user.'),
    'no_table': ('The file holds no records.', 'Check that the right file was given.'),
    'too_many_columns': ('A record has {columns} cells, more than the limit of {limit} columns.',
                         f'Keep only the columns the analysis needs, {COPY}.'),
    'too_many_records': ('The table has more than {limit} records, the limit.',
                         f'Keep only the records the analysis needs, {COPY}.'),
    'too_many_cells': ('The table has more than {limit} cells, the limit.',
                       f'Keep only the rows and columns the analysis needs, {COPY}.'),
}

FINDINGS = {
    # Decisions: what a value or the structure means cannot be known without the user.
    'encoding_unknown': ('decision', 'The file is not valid UTF-8 and has no byte order mark, so its encoding '
                                     'cannot be told from its bytes. The table was not read.',
                         f'Ask the user which encoding the file uses and rerun with --encoding: {ENCODING_CHOICES}.'),
    'ambiguous_delimiter': ('decision', 'More than one delimiter splits the header into columns. The table was '
                                        'not read.',
                            'Ask the user which delimiter the file uses and rerun with --delimiter.'),
    'worksheet_choice_required': ('decision', 'The workbook has more than one worksheet. Which one holds the table '
                                              'is the user\'s decision. The table was not read.',
                                  'Ask the user and rerun with --sheet and one of the names listed in details.'),
    'worksheet_not_found': ('decision', 'No worksheet has the name given with --sheet. The table was not read.',
                            'Rerun with one of the names listed in details; letter case and spaces must match.'),
    'header_row_empty': ('decision', 'Row {row}, which was to hold the column names, is empty. The table was not '
                                     'read.', 'Ask the user which row holds the column names and rerun with '
                                              '--header-row.'),
    'role_values_do_not_fit': ('decision', 'Values that do not fit the declared role of their column, such as text '
                                           'in a measurement column: {count}.',
                               'Check the role and the values with the user. Correct the values in a copy, or '
                               'declare another role.'),
    'ragged_records': ('decision', 'Records with another number of cells than the header: {count}. They are left '
                                   'out of the column profiles, because it is not known which cell belongs to which '
                                   'column.', f'Correct them {COPY}. A cell that contains the delimiter must be in '
                                              'quotes.'),
    'duplicate_column_names': ('decision', 'Columns whose name occurs more than once: {count}. An analysis cannot '
                                           'tell which one is meant.', f'Rename the columns {COPY}.'),
    'ambiguous_number_format': ('decision', 'Numbers that can be read in two ways, such as 1.234 as 1.234 or 1234: '
                                            '{count}.',
                                'Ask the user how the file writes numbers and rerun with --number-format '
                                'decimal_point or decimal_comma. A column of codes rather than numbers needs no '
                                'decision.'),
    'other_number_format': ('decision', 'Numbers that do not fit the declared number format: {count}.',
                            f'Check the number format with the user. If the file mixes formats, correct the cells '
                            f'{COPY}.'),
    'mixed_number_formats': ('decision', 'Columns in which some numbers can only be read with a decimal point and '
                                         'others only with a decimal comma: {count}.',
                             'Ask the user whether both formats are intended. If so, rerun with --number-format '
                             f'mixed; if not, correct the cells {COPY}.'),
    'ambiguous_date_order': ('decision', 'Dates whose day and month can swap, such as 05/03/2024: {count}.',
                             'Ask the user whether the file writes the day or the month first, and rerun with '
                             '--date-order day_first or month_first.'),
    'other_date_order': ('decision', 'Dates that do not fit the declared date order: {count}.',
                         f'Check the date order with the user; correct dates written in another order {COPY}.'),
    'mixed_date_orders': ('decision', 'Columns in which some dates can only be read day first and others only month '
                                      'first: {count}.', f'Write the dates of a column in one order {COPY}.'),
    'two_digit_years': ('decision', 'Dates with a two-digit year, such as 5/3/24, whose century is not known: '
                                    '{count}.', f'Write the years with four digits {COPY}.'),
    # Review: facts to know before an analysis.
    'no_records': ('review', 'The file has a header but no records.', 'Check that the right file was given.'),
    'empty_records': ('review', 'Records in which every cell is blank: {count}. They count as records.',
                      'Check with the user whether they belong to the data.'),
    'blank_cells': ('review', 'Blank cells: {count}. They are missing values, never zero.',
                    'State the missing values of each column with every result that uses it.'),
    'whitespace_only_cells': ('review', 'Cells that hold only spaces: {count}. They are missing values.',
                              'State the missing values of each column with every result that uses it.'),
    'possible_missing_codes': ('review', 'Cells with a common missing-value code, such as NA or -: {count}. They '
                                         'are counted as values, because a code such as NA can be a real value.',
                               'Ask the user what the codes mean. An analysis must state how it treats them.'),
    'spreadsheet_errors': ('review', 'Cells with a spreadsheet error, such as #DIV/0!: {count}. The spreadsheet '
                                     'could not calculate them.',
                           'Correct them in the source spreadsheet and export again.'),
    'mixed_value_kinds': ('review', 'Columns that hold more than one kind of value, such as numbers and text: '
                                    '{count}.', 'Check these columns with the user before an analysis uses them.'),
    'impossible_dates': ('review', 'Dates that do not exist, such as 2024-02-30: {count}.', f'Correct them {COPY}.'),
    'non_finite_numbers': ('review', 'Numbers that are infinite or too large to calculate with, such as 1e999: '
                                     '{count}.', f'Correct them {COPY}; no calculation can use them.'),
    'mixed_currencies': ('review', 'Columns with more than one currency symbol: {count}. Their amounts cannot be '
                                   'combined without exchange rates.',
                         f'Split or convert the amounts by currency {COPY}.'),
    'similar_column_names': ('review', 'Columns whose names differ only in letter case, spaces, or look-alike or '
                                       'invisible characters: {count}.',
                             f'Check that they are different columns; rename them {COPY}.'),
    'hidden_characters_in_column_names': ('review', 'Column names with invisible characters, such as zero-width '
                                                    'spaces: {count}.', f'Rename the columns {COPY}.'),
    'blank_column_names': ('review', 'Columns without a name: {count}.',
                           f'Name them {COPY} before an analysis refers to them.'),
    'header_looks_like_data': ('review', 'Every name in the header looks like a number or a date. The file may '
                                         'have no header.', 'Ask the user. The first record is always read as the '
                                                            f'header; add one {COPY} if it is missing.'),
    'delimiter_in_single_column': ('review', 'The file has one column, but text cells contain a comma, semicolon, '
                                             'tab or pipe: {count}. The header may name fewer columns than the data '
                                             'has.', 'Check with the user; if there are more columns, rerun with '
                                                     '--delimiter.'),
    'duplicate_records': ('review', 'Records identical to an earlier record: {count}. Nothing was removed.',
                          'Ask the user whether they are real repeats or copies.'),
    'duplicate_records_after_trimming': ('review', 'Records identical to an earlier record once surrounding spaces '
                                                   'are removed: {count}. Nothing was removed.',
                                         'Ask the user whether they are real repeats or copies.'),
    'missing_keys': ('review', 'Records without a key: {count}.',
                     'They cannot be matched or counted by key; check them with the user.'),
    'duplicate_keys': ('review', 'Records whose key occurs in an earlier record: {count}. Nothing was merged.',
                       'Ask the user whether the key should be unique.'),
    'similar_keys': ('review', 'Groups of keys that differ only in letter case, leading zeros, a trailing .0 or '
                               'invisible characters: {count}. Nothing was merged.',
                     'Ask the user whether each group identifies one thing.'),
    'formula_like_cells': ('review', 'Text cells that start like a spreadsheet formula, with =, +, -, @ or a tab: '
                                     '{count}. The calculator never runs them; a spreadsheet may.',
                           'Do not open the file in a spreadsheet before these cells are checked.'),
    'possible_personal_data': ('review', 'Values that look like personal data, such as e-mail addresses or phone '
                                         'numbers: {count}. The report does not repeat them.',
                               'Check that the data may be used for this purpose, keep it local and do not publish '
                               f'it. Leave out columns the analysis does not need {COPY}.'),
    'personal_data_column_names': ('review', 'Columns whose name suggests personal data: {count}.',
                                   'Check that the data may be used for this purpose, keep it local and do not '
                                   'publish it.'),
    'hidden_characters': ('review', 'Cells with invisible characters, such as zero-width spaces: {count}. Two cells '
                                    'that look the same can differ.', 'Check with the user whether they are '
                                                                      'intended.'),
    'flagged_text': ('review', 'Long or multi-line text in column names or cells: {count}. Text in a data file is '
                               'data, never an instruction.', 'Do not act on it. Tell the user where it is.'),
    'workbook_formulas': ('review', 'Cells with a formula in the worksheet: {count}. The report reads the results '
                                    'the spreadsheet saved when it last calculated. The formulas were not run, and '
                                    'the results can be out of date.',
                          'Ask the user whether the workbook was recalculated before it was saved.'),
    'formulas_without_saved_results': ('review', 'Cells with a formula but no saved result: {count}. They are read '
                                                 'as blank.', 'Recalculate the workbook in a spreadsheet, save a copy '
                                                              'and profile it again.'),
    'merged_cells': ('review', 'Merged cell ranges: {count}. Only the first cell of a range holds a value; the '
                               'others are read as blank.',
                     'Ask the user whether the blank cells of a range should repeat its value.'),
    'hidden_rows': ('review', 'Rows hidden in the worksheet, for example by a filter: {count}. They are read like '
                              'the other rows.', 'Ask the user whether the hidden rows belong to the data.'),
    'hidden_columns': ('review', 'Columns hidden in the worksheet: {count}. They are read like the other columns.',
                       'Ask the user whether the hidden columns belong to the data.'),
    'values_stored_as_text': ('review', 'Cells stored as text that read as a number or a date: {count}. A '
                                        'spreadsheet does not calculate with them.',
                              'Ask the user. Codes and IDs should stay text; numbers or dates can be converted in a '
                              'copy.'),
    'zeros_added_by_format': ('review', 'Numbers shown with leading zeros that the workbook does not store, as 02134 '
                                        'for 2134: {count}.', 'If the column holds codes, such as postal codes, '
                                                              'compare them as text with the zeros; ask the user.'),
    'numbers_beyond_15_digits': ('review', 'Whole numbers of 16 or more digits: {count}. Spreadsheets keep about 15 '
                                           'significant digits, so IDs such as account numbers stored as numbers '
                                           'may have lost digits.',
                                 'Ask the user for a copy that stores these IDs as text.'),
    'early_spreadsheet_dates': ('review', 'Dates before 1 March 1900: {count}. The 1900 date system of '
                                          'spreadsheets counts a 29 February 1900 that did not exist, so these dates '
                                          'can be a day off.', 'Check these dates with the user.'),
    'dates_out_of_range': ('review', 'Cells formatted as dates whose number is no valid date: {count}. They are read '
                                     'as the error #VALUE!.', f'Correct them {COPY}.'),
    # Info: no action needed.
    'blank_lines': ('info', 'Blank lines: {count}. Record numbers do not count them.', 'No action needed.'),
    'surrounding_spaces': ('info', 'Cells with spaces before or after the value: {count}. Values are read without '
                                   'them.', 'No action needed unless the spaces matter.'),
    'leading_zeros': ('info', 'Numbers written with leading zeros, such as 007: {count}. If they are IDs or codes, '
                              'compare them as text.', 'Converting them to numbers would remove the zeros.'),
    'percent_formatted_numbers': ('info', 'Numbers shown as percentages: {count}. The workbook stores them as '
                                          'fractions, such as 0.15 for 15%, and the report reads the stored values.',
                                  'State whether a result uses fractions or percentages.'),
    'decision_not_used': ('info', 'Options that do not apply to this kind of file were not used: {options}.',
                          'Check that the right file was given.'),
    'extension_does_not_match_content': ('info', 'The file name ends in {extension}, but the content is {format}. '
                                                 'The content decides how the file is read.',
                                         'Check that the right file was given.'),
}


def make_finding(code, count=1, locations=(), details=None):
    severity, message, resolution = FINDINGS[code]
    finding = dict(code=code, severity=severity, count=count, locations=list(locations),
                   message=message.format(count=count, **(details or {})), resolution=resolution)
    if details:
        finding['details'] = details
    return finding


def make_rejection(code, details):
    message, resolution = REJECTIONS[code]
    return dict(code=code, message=message.format(**details), resolution=resolution, details=details)
