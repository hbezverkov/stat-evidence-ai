"""Does the test suite notice when the engine is broken?

Applies one deliberate fault at a time to a temporary copy of the repository and
runs the unit tests. A fault the tests do not notice marks behaviour that could
regress silently. The faults were hand-picked as plausible mistakes, so the
result is a list of gaps, not a general mutation score.

It exits with status 1 if a fault goes unnoticed. It also stops if a code fragment no
longer exists in the engine; update FAULTS then.

Usage, from the repository root (standard library only):
    python docs/validation/check_test_strength.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
ENGINE_FOLDER = '.claude/skills/statistical-evidence/scripts'

# (description, original fragment, faulty replacement)
FAULTS = [
    ('wilson: 90% interval instead of 95%', 'Z_95 = 1.959963984540054', 'Z_95 = 1.6448536269514722'),
    ('wilson: variance correction dropped', 'rate*(1-rate)/total + Z_95*Z_95/(4*total*total)',
     'rate*(1-rate)/total'),
    ('wilson: lower endpoint forced to 0 for low rates', 'return [max(0.0, center-half_width)',
     'return [0.0 if successes*4 <= total else max(0.0, center-half_width)'),
    ('fisher: ties excluded', 'if weight <= observed_weight:', 'if weight < observed_weight:'),
    ('fisher: one-sided', 'for x in range(drawn + 1):', 'for x in range(observed + 1):'),
    ('fisher: table read by the wrong margin', '(nb, successes, b))', '(nb, successes, a))'),
    ('fisher: cap raised to 11,000', 'EXACT_TEST_MAX_UNITS = 10_000', 'EXACT_TEST_MAX_UNITS = 11_000'),
    ('compare: totals above the tested range accepted', 'if na + nb > MAX_TESTED_UNITS:', 'if False:'),
    ('compare: p-value ignores arm A', 'test = significance_test(a, na, b, nb)',
     'test = significance_test(b, nb, b, nb)'),
    ('compare: relative lift divided by the wrong arm', '(rate_b-rate_a)/rate_a if rate_a else None',
     '(rate_b-rate_a)/rate_b if rate_a else None'),
    ('compare: difference has the wrong sign', '100*(rate_b-rate_a)', '100*(rate_a-rate_b)'),
    ('compare: arm B shows arm A', 'b=describe_arm(b, nb)', 'b=describe_arm(a, na)'),
    ('compare: independence limitation removed', "('Independence asserted, not verified.',", '('),
    ('validate_counts: successes may exceed total', 'not 0 <= successes <= total', 'not 0 <= successes'),
    ('validate_counts: non-integers accepted', 'type(successes) is not int or type(total) is not int',
     'False'),
    ('audit: duplicate rows miscounted', 'sum(len(copies) - 1 for copies in records.values())',
     'sum(len(copies) for copies in records.values() if len(copies) > 1)'),
    ('audit: duplicate headers accepted', 'len(columns) != len(set(columns)) or ', ''),
    ('audit: missing required headers accepted', ' or not set(REQUIRED).issubset(columns)', ''),
    ('audit: short rows accepted', 'None in record or None in record.values()', 'None in record'),
    ('audit: infinite amounts accepted', 'return value if math.isfinite(value) else None', 'return value'),
    ('audit: median reports the mean', 'statistics.median(values)', 'statistics.mean(values)'),
    ('audit: bounds leave out invalid outcomes', '(yes + unknown + invalid) / total',
     '(yes + unknown) / total'),
    ('audit: missing-amount warning dropped', "(quality['missing']['purchase_amount'], 'Missing",
     "(False, 'Missing"),
    ('audit: duplicate-ID warning dropped', "problems.append('Resolve duplicate/missing IDs",
     "str('Resolve duplicate/missing IDs"),
    ('audit: unknown-outcome warning dropped', "(outcome_counts['unknown'] or outcome_counts['invalid'],", '(False,'),
    ('audit: group rates shown despite duplicate IDs', 'groups = {} if reasons else', 'groups = {} if False else'),
    ('audit: byte-order mark not stripped', "encoding='utf-8-sig'", "encoding='utf-8'"),
    ('audit: amounts summarised despite duplicate IDs', '[*id_reasons, *reasons_to_withhold_amounts(',
     '[*reasons_to_withhold_amounts('),
    ('cli: arms swapped', 'compare(options.a_success, options.a_total, options.b_success, options.b_total,',
     'compare(options.b_success, options.b_total, options.a_success, options.a_total,'),
    ('cli: errors exit with status 0', "parser.exit(2, f'Error", "parser.exit(0, f'Error"),
    ('outcome codes: Y/N and 1/0 no longer withhold rates', "['unmapped_outcome_codes'] if codes else []", "[]"),
    ('outcome codes: upper-case codes missed', 'if value.lower() in YES_NO_CODES', 'if value in YES_NO_CODES'),
    ('outcome codes: map ignored', 'if outcome_map and value in outcome_map:', 'if False:'),
    ('outcome codes: the word unknown treated as blank', "return value if value in ('yes', 'no') else",
     "return value if value in ('yes', 'no', 'unknown') else"),
    ('outcome codes: map not recorded', 'outcome_map=outcome_map or {}', 'outcome_map={}'),
    ('outcome codes: blank can be mapped to no', 'if not code:', 'if False:'),
    ('outcome codes: yes can be mapped to no', "if code in ('yes', 'no'):", 'if False:'),
    ('outcome codes: long values not shortened', 'dict(value=display(value)', 'dict(value=value'),
    ('groups: interval counts unknown outcomes', 'wilson(yes, known) if known', 'wilson(yes, total) if known'),
    ('groups: small groups not marked', '< SMALL_GROUP_KNOWN_OUTCOMES)', '< 0)'),
    ('groups: no warning about many comparisons', 'if any(len(groups) > 1', 'if any(len(groups) > 9'),
    ('untrusted text: long labels shown in full', 'group=label and display(label)', 'group=label'),
    ('untrusted text: line breaks not flagged', 'if len(text.splitlines()) > 1:', 'if False:'),
    ('untrusted text: wrong row number', 'for number, row in enumerate(rows, 2) for', 'for number, row in enumerate(rows) for'),
    ('newcombe: arm endpoints paired wrongly', 'math.hypot(rate_b - low_b, high_a - rate_a)',
     'math.hypot(high_b - rate_b, rate_a - low_a)'),
    ('newcombe: interval not in percentage points', '[100*endpoint for endpoint', '[endpoint for endpoint'),
    ('z-test: unequal arms ignored', '(1/na + 1/nb)', '(2/na)'),
    ('z-test: one-sided p-value', 'return math.erfc(abs(z)/math.sqrt(2))',
     'return math.erfc(abs(z)/math.sqrt(2))/2'),
    ('test choice: condition checks the larger arm', 'min(na, nb)*rarer_outcome', 'max(na, nb)*rarer_outcome'),
    ('test choice: failures not checked', 'rarer_outcome = min(a + b, na + nb - a - b)', 'rarer_outcome = a + b'),
    ('test choice: threshold lowered to 5', 'LARGE_SAMPLE_MIN_EXPECTED = 10', 'LARGE_SAMPLE_MIN_EXPECTED = 5'),
    ('borderline evidence: negative differences missed', 'low > 0 or high < 0', 'low > 0'),
    ('relative effect: ratio reports the change (F-20)', 'rate_ratio=b*na/(a*nb)', 'rate_ratio=(b*na - a*nb)/(a*nb)'),
    ('relative effect: percent given as a fraction', 'change_percent=100*(b*na', 'change_percent=(b*na'),
    ('relative effect: few baseline successes not mentioned', 'if a < FEW_BASELINE_SUCCESSES:', 'if False:'),
    ('amounts: one reading of 1.234 chosen silently (F-19)', "'ambiguous_number_format') if len(values) > 1",
     "'ambiguous_number_format') if False"),
    ('amounts: declared format ignored', 'if number_format in DECIMAL_MARKS:', 'if False:'),
    ('amounts: declared format not recorded', "number_format=number_format or 'not_declared'",
     "number_format='not_declared'"),
    ('amounts: unreadable numbers left out of the mean (K-12)', "'other_number_format', 'unreadable_number')\n",
     "'other_number_format')\n"),
    ('amounts: groups of two digits accepted', r'\d{{3}}(?:', r'\d{{2,3}}(?:'),
    ('amounts: two kinds of thousands separator accepted', r'(?:\1\d{{3}})', r'(?:\D\d{{3}})'),
    ('amounts: accounting negatives read as positive', "'()': -1", "'()': 1"),
    ('amounts: point and comma mixed without notice', 'all(count_evidence(amounts).values())', 'False'),
    ('amounts: different currencies averaged', 'if len(count_currencies(amounts)) > 1:', 'if False:'),
    ('amounts: ambiguous amounts counted twice', 'excluded - missing - ambiguous', 'excluded - missing'),
    ('amounts: effect of exclusions hidden', "return 'possible' if excluded else 'none'", "return 'none'"),
    ('ids: letter case ignored (F-13)', "'letter_case': str.casefold", "'letter_case': str"),
    ('ids: zeros inside a number removed', r'(?<!\d)0+(?=\d)', r'0+(?=\d)'),
    ('ids: similar IDs do not block', "reasons.append('ambiguous_ids')", 'pass'),
    ('ids: confirmation ignored', 'if difference not in skipped:', 'if True:'),
    ('ids: confirmation not recorded', 'confirmed_distinct=confirmed,', 'confirmed_distinct=[],'),
    ('ids: wrong record numbers', 'in enumerate(raw_ids, 2):', 'in enumerate(raw_ids):'),
    ('ids: copies with spaces counted as identical', 'in Counter(raw_ids).items()',
     'in Counter(map(str.strip, raw_ids)).items()'),
    # Data quality report (v0.3.0 M1): reading the file.
    ('file: a file of exactly the size limit refused', 'if size > max_bytes:', 'if size >= max_bytes:'),
    ('file: invalid UTF-8 decoded with replacement characters', "data.decode('utf-8')",
     "data.decode('utf-8', 'replace')"),
    ('file: a declared encoding overrides the byte order mark', 'if declared is not None and declared not in agreeing:',
     'if False:'),
    ('file: NUL bytes read as text', "if b'\\x00' in data:", 'if False:'),
    ('table: the first delimiter that splits the header is chosen',
     'chosen = list(splitting) if len(splitting) == 1 else regular', 'chosen = list(splitting)[:1]'),
    ('table: a record with exactly the column limit refused', 'if len(cells) > max_columns:',
     'if len(cells) >= max_columns:'),
    ('table: the record limit counts the header', 'if len(rows) > max_records:', 'if len(rows) >= max_records:'),
    ('table: records numbered from 1', 'list(enumerate(rows[1:], 2))', 'list(enumerate(rows[1:], 1))'),
    ('table: blank lines dropped silently', 'blank_lines.append(lines.line_num)', 'pass'),
    # Data quality report: what a cell holds.
    ('cell: a declared date order ignored', "Cell('date', only) if date_order in orders else Cell('other_date_order')",
     "Cell('date', only)"),
    ('cell: same day and month reported as ambiguous', 'if only is None and first != second:', 'if only is None:'),
    ('cell: hour 24 accepted', 'hour < 24 and', 'hour <= 24 and'),
    ('cell: two-digit years read as dates', 'if len(year) == 2:', 'if len(year) == 0:'),
    ('cell: NA not reported as a possible missing code', "frozenset({'na', 'n/a',", "frozenset({'n/a',"),
    ('cell: negative numbers reported as formulas', "return kind == 'text' and cell.startswith(FORMULA_STARTS)",
     'return cell.startswith(FORMULA_STARTS)'),
    ('cell: tabs reported as hidden characters', 'and character not in VISIBLE_CONTROLS for', 'for'),
    ('cell: 1e999 read as text', "return Cell('non_finite_number') if too_large(body) else None", 'return None'),
    ('personal data: card numbers found without the check digit', 'return total % 10 == 0', 'return True'),
    # Data quality report: columns, duplicates, archives and the status.
    ('column: surrounding spaces not noticed', 'if raw != text:', 'if False:'),
    ('duplicates: trimmed records compared untrimmed',
     'trimmed = repeated_groups(records, lambda cells: tuple(cell.strip() for cell in cells))',
     'trimmed = repeated_groups(records, tuple)'),
    ('duplicates: records of another width given a key', 'continue  # it is not known which cell', 'pass  #'),
    ('duplicates: blank keys counted as keys', 'if all(key):', 'if True:'),
    ('workbook: macros not reported', "'xl/vbaproject.bin' in usual", "'xl/vbaproject.bin' == usual"),
    ('workbook: compression ratio not checked', 'max_ratio * max(part.compress_size, 1)',
     'max_ratio * max(part.file_size, 1)'),
    ('report: a declared mixed format still asks for a decision',
     "lambda column: decided['number_format'] is None\n", 'lambda column: True\n'),
    ('report: ragged records profiled', 'for number, cells in records if len(cells) == width)',
     'for number, cells in records if len(cells) >= width)'),
    ('report: findings to review leave the status no_findings',
     "else 'review_recommended' if severities['review'] else 'no_findings')", "else 'no_findings')"),
    ('report: what a profile does not establish left out',
     'scope=SCOPE,\n                  not_established=list(NOT_ESTABLISHED),',
     'scope=SCOPE,\n                  not_established=[],'),
    ('report: invisible characters in column names ignored', 'return remove_hidden_characters(name).casefold()',
     'return name.strip().casefold()'),
    # Data quality report (v0.3.0 M1): workbooks, roles and the application interface.
    ('workbook: macro-enabled workbooks read', '        if workbook[kind]:\n',
     "        if workbook[kind] and kind != 'macros':\n"),
    ('workbook: workbooks with external links read', '        if workbook[kind]:\n',
     "        if workbook[kind] and kind != 'external_links':\n"),
    ('workbook: document type declarations not refused first', '    refuse_document_types(data)\n', '\n'),
    ('workbook: any openpyxl release accepted', 'if not openpyxl.__version__.startswith(SUPPORTED_VERSION):',
     'if False:'),
    ('workbook: openpyxl used without defusedxml', 'if not openpyxl.DEFUSEDXML:', 'if False:'),
    ('workbook: the first of several worksheets chosen',
     "raise FileProblem('worksheet_choice_required', sheets=sheets)", 'return book.worksheets[0], sheets'),
    ('workbook: cells that the reader skipped not noticed', 'if table.cells_seen != scan.cells:', 'if False:'),
    ('workbook: the column limit checked only after reading', 'if scan.widest_row > limits.max_columns:',
     'if False:'),
    ('workbook: formulas without saved results not counted', '            self.without_result += 1\n',
     '            pass\n'),
    ('workbook: zeros added by a number format not reported', 'if zeros_added(value, code):', 'if False:'),
    ('workbook: numbers beyond 15 digits not reported', 'abs(value) >= LONGEST_EXACT_NUMBER:',
     'abs(value) > 10 ** 300:'),
    ('roles: an unknown role accepted', 'if role not in ROLES:', 'if False:'),
    ('roles: values that do not fit a role not counted',
     'return sum(count for kind, count in column.value_kinds().items() if PROBLEM_KINDS.get(kind, kind) not in fitting)',
     'return 0'),
    ('interface: files read by path without permission', 'if not allow_paths:', 'if False:'),
    ('workbook: links and macros under other part names read', '        refuse_declared(found, attributes)\n', '\n'),
    ('workbook: macros declared by a content type read', "'application/vnd.ms-excel.macrosheet+xml': 'macros'",
     "'application/vnd.ms-excel.macrosheet+xml': None"),
    ('workbook: the first of two worksheets of one name chosen', 'if len(set(titles)) < len(titles):',
     'if False:'),
    # K-40 (D-90): connections and embedded objects refused, found by name in any case and by the form of a part
    ('workbook: data connections reported instead of refused', "    for kind in KINDS:\n        if workbook[kind]:",
     "    for kind in KINDS[:2]:\n        if workbook[kind]:"),
    ('workbook: an embedded object under another name read',
     'return stream.read(SIGNATURE_BYTES).startswith(CONTAINERS)', 'return False'),
    ('workbook: an OLE compound file not recognised as a container',
     "CONTAINERS = (b'\\xd0\\xcf\\x11\\xe0\\xa1\\xb1\\x1a\\xe1', ", "CONTAINERS = ("),
    ('workbook: usual names of active content in capitals read',
     'usual = [name.lower() for name in names]', 'usual = names'),
    # K-40 (D-82): parts found by what declares them
    ('workbook: lists of declarations in capitals not read',
     "            name = part.filename.lower()\n            if name.endswith('.rels')",
     "            name = part.filename\n            if name.endswith('.rels')"),
    ('workbook: relationship types of Strict documents not recognised',
     "RELATIONSHIP_KINDS.get(declared.rstrip('/').rpartition('/')[2])",
     "RELATIONSHIP_KINDS.get(declared.rstrip('/').rpartition('/')[2]) if 'purl.oclc.org' not in declared else None"),
    ('workbook: a malformed list of declarations ignored',
     "        raise FileProblem('damaged_workbook', reason='declarations_not_well_formed',\n"
     "                          part=display(part.filename)) from None", '        return elements'),
    ('workbook: lists declared by a content type not read', " or name in names or name.rpartition('.')[2] in extensions - {''}",
     ''),
    ('workbook: parts found by their declarations or their form ignored',
     '    add_found_parts(workbook, declared_parts(data, limits), holds_containers(data))\n', ''),
    # At the M2 closure the fault 'a part found by name and by declaration reported twice' was removed with the
    # findings it changed: such parts are refused now (D-90). This one takes its place.
    ('workbook: kinds found only by their declarations not refused before reading',
     '        workbook[feature] = workbook[feature] or found\n', '        workbook[feature] = workbook[feature]\n'),
    # M2: summaries, exploration and distributions
    ('summary: sample variance divided by n', 'variance = squares / (n - 1) * scale * scale',
     'variance = squares / n * scale * scale'),
    ('percentiles: definition 7 used when 6 is asked',
     "position = proportion * (n + 1) if self.method == 'hyndman_fan_6' else",
     "position = proportion * (n + 1) if self.method == 'hyndman_fan_7' else"),
    ('outliers: inner fences at 2 interquartile ranges', "'inner': Fraction(3, 2)", "'inner': Fraction(2)"),
    ('outliers: modified z-score cut-off at 3', "'cut_off': Fraction('3.5')", "'cut_off': Fraction('3')"),
    ('labels: letter case merged', 'counts = Counter(labels)', 'counts = Counter(label.casefold() for label in labels)'),
    ('labels: a category of exactly the rare count called rare', 'rare=count < rare_count)', 'rare=count <= rare_count)'),
    ('explore: identifiers summarized as categories',
     "        elif role == 'identifier':\n            column.update(self.describe_identifiers(position))",
     "        elif role == 'identifier':\n            column.update(self.describe_labels(position))"),
    ('explore: groups of a measurement accepted',
     'and self.roles.get(self.group_position) not in GROUPING_ROLES:', 'and False:'),
    ('explore: what an analysis does not establish left out', 'scope=SCOPE, not_established=list(NOT_ESTABLISHED),',
     'scope=SCOPE, not_established=[],'),
    ('distributions: the centre at p = 0.5 not exact', "elif value == 0.5 and name in ('normal', 't'):", 'elif False:'),
    ('distributions: degrees of freedom above the checked range accepted',
     'if not MIN_DEGREES_OF_FREEDOM <= parameters[parameter] <= MAX_DEGREES_OF_FREEDOM:',
     'if not MIN_DEGREES_OF_FREEDOM <= parameters[parameter]:'),
    # M3: inference (E1-E10) and the reporting modes (E11)
    ('one mean: n degrees of freedom instead of n - 1', 'sample.variance / sample.n, sample.n - 1, null',
     'sample.variance / sample.n, sample.n, null'),
    ('one mean: variance divided by n', 'return self.squares / (self.n - 1)', 'return self.squares / self.n'),
    ('one mean: a single value accepted', '    if sample.n < 2:', '    if sample.n < 1:'),
    ('welch: degrees of freedom the smaller n - 1',
     'degrees = as_float((v1 + v2) ** 2 / (v1 ** 2 / (first.n - 1) + v2 ** 2 / (second.n - 1)))',
     'degrees = min(first.n, second.n) - 1'),
    ('welch: second group minus first', 't_result(first.mean - second.mean,', 't_result(second.mean - first.mean,'),
    ('t: two-sided interval at the one-sided quantile', "return level / 2 if alternative == 'two_sided' else level",
     'return level'),
    ('t: two-sided p-value not doubled', 'p_value = min(1.0, 2 * min(lower, upper))', 'p_value = min(lower, upper)'),
    ('t: one-sided tails swapped', "upper if alternative == 'greater' else lower",
     "lower if alternative == 'greater' else upper"),
    ('interval: a one-sided test given two limits',
     "lower = as_float(estimate - margin) if alternative != 'less' else None",
     'lower = as_float(estimate - margin)'),
    ('p-value: below the smallest double reported as 0', '    if p_value == 0:', '    if False:'),
    ('null value read as a binary double', 'return Fraction(repr(value)) if type(value) is float else Fraction(value)',
     'return Fraction(value)'),
    ('significance level above 0.5 accepted', 'HIGHEST_SIGNIFICANCE_LEVEL = Fraction(1, 2)',
     'HIGHEST_SIGNIFICANCE_LEVEL = Fraction(1, 1)'),
    ('score test: observed proportion in the standard error', 'variance = expected * (1 - null)',
     'variance = Fraction(successes * (trials - successes), trials) or 1'),
    ('score test: 5 expected successes and failures enough', 'MIN_EXPECTED_COUNT = 10', 'MIN_EXPECTED_COUNT = 5'),
    ('exact test: ties left out of the two-sided p-value', 'else weight <= observed)', 'else weight < observed)'),
    ('exact test: greater leaves out the count observed', "count >= successes if alternative == 'greater'",
     "count > successes if alternative == 'greater'"),
    ('exact test: cap raised to 11,000 trials', 'EXACT_TEST_MAX_TRIALS = 10_000', 'EXACT_TEST_MAX_TRIALS = 11_000'),
    ('wilson: centre divided by n + z', 'centre = (successes + square / 2) / (trials + square)',
     'centre = (successes + square / 2) / (trials + z)'),
    ('bonferroni: level not divided',
     "self.level = self.family_level / len(self.analyses) if adjustment == 'bonferroni' else self.family_level",
     'self.level = self.family_level'),
    ('bonferroni: adjusted p-value above 1', 'adjusted_p_value=min(1.0, len(plan.analyses) * p_value)',
     'adjusted_p_value=len(plan.analyses) * p_value'),
    ('report: a p-value below the smallest double read as no evidence',
     'rejected = p_value is None or p_value < plan.level', 'rejected = p_value is not None and p_value < plan.level'),
    ('report: result given without confirmed independence',
     "pending=not confirmed, id_reason='independence_not_confirmed'),",
     "pending=False, id_reason='independence_not_confirmed'),"),
    ('report: result given with unreviewed potential outliers',
     "    if flagged and not reviewed:\n        check.update(pending=True",
     "    if False:\n        check.update(pending=True"),
    ('report: 3 interquartile ranges below 30 values', 'LARGE_SAMPLE = 30', 'LARGE_SAMPLE = 2'),
    ('report: paired columns in different units accepted', 'if unit(first) != unit(second):', 'if False:'),
    ('report: failure to reject read as equality', "'not show that the null hypothesis is true; the interval",
     "'show that the null hypothesis is true; the interval"),
    ('report: significance read as importance', "'practical importance.',\n    'important':",
     "'practical importance, unless it is large.',\n    'important':"),
    ('report: a difference between groups read as a cause',
     "'two_means': 'A difference between groups shows an association, not a cause:",
     "'two_means': 'A difference between groups shows a cause:"),
    ('practical: an important decrease not recognised',
     'if (lower is not None and lower >= smallest) or (upper is not None and upper <= -smallest):',
     'if lower is not None and lower >= smallest:'),
    ('disclosure: an inference from fewer than k values shown',
     "if requested.source == 'file' and any(plan.disclosure.below_threshold(item.sample.n) for item in parts):",
     'if False:'),
    ('disclosure: threshold may be lowered', 'disclosure_threshold < DEFAULT_THRESHOLD', 'disclosure_threshold < 1'),
    ('disclosure: no complementary suppression', 'if len(reasons) == 1 and others:', 'if False:'),
    ('disclosure: extremes shown in the privacy mode', '            self.withhold_single_values(summary, column)',
     '            pass'),
    ('disclosure: outlier records shown outside the detailed mode',
     '        if not self.detailed:', '        if False:'),
    ('disclosure: labels shown without authorization', "if not shown and summary['frequencies']:", 'if False:'),
    ('disclosure: labels authorized in the privacy mode',
     "if authorized_label_columns and disclosure_mode == 'privacy_preserving':", 'if False:'),
    ('disclosure: a percentile equal to an extreme shown', "(item['at_extreme_value'] or item['value'] in ends)",
     "item['at_extreme_value']"),
    ('disclosure: detailed mode by default', "disclosure_mode='privacy_preserving', authorized_label_columns=()",
     "disclosure_mode='detailed_local', authorized_label_columns=()"),
    ('explore: identifier values shown as group labels',
     "labels_shown = self.roles[position] != 'identifier' and shown.labels_shown(position)",
     "labels_shown = self.roles[position] == 'identifier' or shown.labels_shown(position)"),
    ('interface: inference without a file refused',
     "if operation in OPTIONAL_FILE_OPERATIONS and 'input' not in request:",
     'if False:'),
    ('interface: reporting modes of explore not accepted', 'max_groups=int, **DISCLOSURE_OPTIONS)', 'max_groups=int)'),
    ('command line: a JSON key written twice accepted', '        if repeated:', '        if False:'),
    ('infer: a decision about the file ignored', '    if table is None or table.needs_decision:',
     '    if table is None:'),
    ('infer: a blank column name accepted',
     'if not all(isinstance(name, str) and name.strip() for name in names):', 'if False:'),
    ('infer: the role of the group column not checked',
     "if requested.method == 'two_means' and declared.get(requested.given['group_column'].strip()) \\",
     "if False and declared.get(requested.given['group_column'].strip()) \\"),
    ('infer: no causal caution for paired means', "    'paired_means': 'A difference within pairs shows a change",
     "    'paired_mean': 'A difference within pairs shows a change"),
    ('t: no limit on the degrees of freedom', '    if degrees > MAX_DEGREES_OF_FREEDOM:', '    if False:'),
    ('one proportion: an unknown test accepted', '    if test not in TESTS:', '    if False:'),
    ('one proportion: no limit on the trials', '    if trials > MAX_TRIALS:', '    if False:'),
    ('disclosure: authorized columns of any type',
     'if not isinstance(authorized_label_columns, (list, tuple)) or not all(', 'if not all('),
    ('engine: a module imports a networking library', 'from pathlib import Path, PurePath\n',
     'from pathlib import Path, PurePath\nimport urllib.request\n'),
]


def tests_pass_with(changed_file=None, changed_source=None):
    with tempfile.TemporaryDirectory() as workspace:
        copy = Path(workspace) / 'repository'
        shutil.copytree(REPOSITORY_ROOT, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
        if changed_file:
            (copy / changed_file).write_text(changed_source, encoding='utf-8')
        run = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-f'],
                             cwd=copy, capture_output=True)
    return run.returncode == 0


def read_engine():
    return {path.relative_to(REPOSITORY_ROOT): path.read_text(encoding='utf-8')
            for path in (REPOSITORY_ROOT / ENGINE_FOLDER).rglob('*.py')}


def introduce(fault, sources):
    """Return (file, faulty source). The original fragment must occur exactly once in the engine."""
    description, original, replacement = fault
    matches = [path for path, source in sources.items() if original in source]
    if len(matches) != 1 or sources[matches[0]].count(original) != 1:
        raise SystemExit(f'Engine source has changed; cannot apply: {description}')
    return matches[0], sources[matches[0]].replace(original, replacement)


def main():
    sources = read_engine()
    if not tests_pass_with():
        raise SystemExit('The unmodified engine fails its tests; fix that first.')
    unnoticed = [fault[0] for fault in FAULTS if tests_pass_with(*introduce(fault, sources))]
    print(f'{len(FAULTS) - len(unnoticed)} of {len(FAULTS)} faults noticed. Unnoticed:')
    for description in unnoticed:
        print(f'  - {description}')
    if unnoticed:
        sys.exit(1)


if __name__ == '__main__':
    main()
