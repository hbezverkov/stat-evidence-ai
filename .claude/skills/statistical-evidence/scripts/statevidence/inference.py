"""Estimation and tests for one or two samples, with every condition stated: the inference report.

An analysis names its method and its data: a measurement column of a file, read as explore reads it; that
column with a grouping column and the two groups to compare; two columns that hold the two values of each
pair; summary statistics; or counts. The user states the null value, the direction and the significance
level, and confirms that the observations are independent; the engine infers none of them. A difference is
the first minus the second, in the order the user lists groups or columns.

Every result states its question, hypotheses, data, exclusions, assumptions, method, level, statistic,
degrees of freedom, p-value, interval, effect, interpretation, limitations and references. A result that
the data or the request cannot support is replaced by a reason and what to do about it, never by a number.
"""
from collections import Counter
from fractions import Fraction
from pathlib import Path

from . import __version__
from . import exploration, inference_methods as methods
from .data_quality import LIMITS, decisions, profile
from .descriptive import summarize_numbers
from .disclosure import DEFAULT_THRESHOLD, Disclosure
from .distributions import NotComputable
from .duplicate_records import key_position
from .exact_numbers import in_supported_range, sqrt_to_float
from .input_file import checked, read_file
from .untrusted_text import display

CONTRACT_VERSION = '1.0.0'
MAX_ANALYSES = 20
ADJUSTMENTS = ('none', 'bonferroni')
FILE_OPTIONS = (*exploration.PROFILE_OPTIONS, 'missing_codes', 'missing_codes_all_columns')
OPTIONS = ('analyses', 'significance_level', 'adjustment', 'disclosure_mode', 'authorized_label_columns',
           'disclosure_threshold')
COMMON_FIELDS = ('method', 'null_value', 'alternative', 'independence_confirmed', 'outliers_reviewed',
                 'smallest_important_difference')
SOURCES = {  # the fields of each form in which an analysis can take its data
    'one_mean': {'file': ('column',), 'summary': ('summary',)},
    'two_means': {'file': ('column', 'group_column', 'groups'), 'summary': ('summaries',)},
    'paired_means': {'file': ('columns',), 'summary': ('summary',)},
    'one_proportion': {'counts': ('successes', 'trials')},
}
OPTIONAL_FIELDS = {'one_proportion': ('test',)}
SUMMARY_FIELDS = ('n', 'mean', 'standard_deviation')
GROUP_ROLES = ('category', 'outcome')
LARGE_SAMPLE = 30  # IMS 2e 19.2.2: below it no clear outliers, from it no particularly extreme ones
TABLE_DECISION = 'table_needs_decision'
COLUMN_REASONS = tuple(sorted(set(exploration.RESOLUTIONS) - {'too_many_groups', TABLE_DECISION}))
DECISION_REASONS = ('independence_not_confirmed', 'outliers_need_review', 'units_differ', TABLE_DECISION,
                    *COLUMN_REASONS)
ASSUMPTION_STATUSES = ('confirmed_by_user', 'not_confirmed', 'user_to_confirm', 'checked_met', 'checked_not_met',
                       'reviewed_by_user')
EFFECT_MEASURES = {'one_mean': 'difference_from_null_value', 'one_proportion': 'difference_from_null_proportion',
                   'two_means': 'difference_in_means', 'paired_means': 'mean_paired_difference'}

SCOPE = ('This report estimates population parameters and tests the hypotheses the user stated, under the '
         'assumptions listed with each result. It does not show causes, and a test that does not reject a '
         'hypothesis does not show that the hypothesis is true.')
STATUS_MEANINGS = {
    'rejected': 'The file was not read; the data quality report says why. Analyses of summaries and counts are '
                'still given.',
    'decisions_required': 'Some results wait for the user\'s decisions; required_decisions lists what and how.',
    'completed': 'Every analysis was either reported or refused with a reason. Check the status of each result.',
}
LIMITATIONS = (
    'Each result rests on its assumptions. The engine checks what the data can show and lists what only the user '
    'can confirm.',
    'Records are taken as given: duplicates count in every statistic unless the user removes them in a copy of the '
    'file.',
    'Each number is read as the decimal it shows, and each result is rounded once to the nearest double-precision '
    'number. Accuracy is claimed only within the tested conditions.',
    'Analyses run in separate requests are not counted for multiple comparisons.')
CONVENTIONS = dict(
    difference='first minus second, in the order the user lists the groups or the columns',
    interval='two-sided for a two-sided test; for a one-sided test, the one bound that matches it (lower for '
             'greater, upper for less); null marks the side without a bound',
    welch_degrees_of_freedom='Welch-Satterthwaite, computed exactly and rounded once; they can be fractional',
    exact_binomial_two_sided='the sum of the probabilities of every count no more likely than the one observed, '
                             'compared exactly, the rule of the released Fisher test',
    null_value='read as the shortest decimal that rounds to the number given, so 0.1 is one tenth',
    rejection='a p-value below the significance level',
    outliers='potential outliers by the quartile fences of the exploration report; never removed')
NAMES = {
    'one_mean_t_interval': 'Mean with a t confidence interval',
    'one_sample_t_test': 'One-sample t test',
    'welch_two_sample_t': 'Welch two-sample t test and interval for the difference in means',
    'paired_t': 'Paired t test and interval for the mean difference',
    'one_proportion_exact_test': 'Exact binomial test for one proportion, with the Wilson interval',
    'one_proportion_score_test': 'Score test for one proportion, with the Wilson interval',
    'wilson_interval': 'Wilson score interval for one proportion',
}
RATIONALES = {
    'one_mean_t_interval': 'The t interval estimates a mean when the population standard deviation is unknown; it '
                           'uses n - 1 degrees of freedom.',
    'one_sample_t_test': 'The one-sample t test compares a mean with a stated value when the population standard '
                         'deviation is unknown.',
    'welch_two_sample_t': 'Welch\'s t test compares the means of two independent groups without assuming that '
                          'their variances are equal.',
    'paired_t': 'The paired t test analyses the difference within each pair, which removes the variation between '
                'units; it is the one-sample t test of the differences.',
    'one_proportion_exact_test': 'The exact binomial test uses the binomial distribution itself and needs no '
                                 'large-sample condition.',
    'one_proportion_score_test': 'The score test uses the normal approximation with the standard error under the '
                                 'null value; it agrees with the Wilson interval at the same level.',
    'wilson_interval': 'The Wilson interval stays between 0 and 1 and keeps its coverage in small samples better '
                       'than the simple normal interval.',
}
T_LIMITATIONS = (
    'The t methods are exact only for a normal population; with few values their accuracy depends on the shape of '
    'the population, which the engine cannot check.',
    'The interval covers the parameter in the stated share of samples drawn the same way only if the assumptions '
    'hold; a single interval either covers it or does not.')
METHOD_LIMITATIONS = {
    'one_mean_t_interval': T_LIMITATIONS, 'one_sample_t_test': T_LIMITATIONS,
    'welch_two_sample_t': (*T_LIMITATIONS, 'Welch\'s degrees of freedom are estimated from the data and can be '
                                           'fractional.'),
    'paired_t': (*T_LIMITATIONS, 'Only complete pairs are used.'),
    'one_proportion_exact_test': (
        'The exact test is conservative: it never rejects a true null value more often than the significance '
        'level, and often less often, so a result that is not significant can miss a real difference.',
        'The interval is the Wilson score interval, not an exact interval, so near the significance level the test '
        'and the interval can disagree.'),
    'one_proportion_score_test': (
        'The score test and the Wilson interval are approximations that need enough expected successes and '
        'failures.',
        'The significance level is nominal. The count is a whole number, with a skewed distribution unless the null '
        'value is 0.5, so the actual chance that the score test rejects a true null value differs from the level '
        'and can be above it: computed over every count without simulation, up to 7.8% at a nominal 5% for 20 '
        'to 1,000 trials. The exact test never rejects a true null value more often than the level; it is '
        f'computed for up to {methods.EXACT_TEST_MAX_TRIALS:,} trials.'),
    'wilson_interval': ('The Wilson interval is an approximation; its coverage can fall below the stated level for '
                        'some proportions.',),
}
DISAGREEMENT = 'Here the test and the interval disagree at the significance level; treat the evidence as borderline.'
NIST = 'NIST/SEMATECH e-Handbook of Statistical Methods'
IMS = 'Introduction to Modern Statistics, 2nd edition (OpenIntro)'
NIST_URL = 'https://www.itl.nist.gov/div898/handbook/'
IMS_URL = 'https://openintrostat.github.io/ims/'
REFERENCES = {
    'one_mean_t_interval': ((NIST, '1.3.5.2. Confidence Limits for the Mean', NIST_URL + 'eda/section3/eda352.htm'),
                            (IMS, '19.2 Mathematical model for a mean', IMS_URL + 'inference-one-mean.html')),
    'one_sample_t_test': ((NIST, '7.2.2. Are the data consistent with the assumed process mean?',
                           NIST_URL + 'prc/section2/prc22.htm'),
                          (IMS, '19.2 Mathematical model for a mean', IMS_URL + 'inference-one-mean.html')),
    'welch_two_sample_t': ((NIST, '1.3.5.3. Two-Sample t-Test for Equal Means', NIST_URL + 'eda/section3/eda353.htm'),
                           (IMS, '20.3 Mathematical model for testing the difference in means; 20.4 Mathematical '
                                 'model for estimating the difference in means', IMS_URL + 'inference-two-means.html')),
    'paired_t': ((IMS, '21.3 Mathematical model for the mean paired difference',
                  IMS_URL + 'inference-paired-means.html'),
                 (NIST, '7.2.2. Are the data consistent with the assumed process mean?',
                  NIST_URL + 'prc/section2/prc22.htm')),
    'one_proportion_exact_test': ((NIST, '7.2.4.1. Confidence intervals', NIST_URL + 'prc/section2/prc241.htm'),
                                  (IMS, '16.2 Mathematical model for a proportion',
                                   IMS_URL + 'inference-one-prop.html')),
    'one_proportion_score_test': ((NIST, '7.2.4. Does the proportion of defectives meet requirements?',
                                   NIST_URL + 'prc/section2/prc24.htm'),
                                  (IMS, '16.2 Mathematical model for a proportion',
                                   IMS_URL + 'inference-one-prop.html')),
    'wilson_interval': ((NIST, '7.2.4.1. Confidence intervals', NIST_URL + 'prc/section2/prc241.htm'),),
}
BONFERRONI_REFERENCE = (NIST, '7.4.7.3. Bonferroni\'s method', NIST_URL + 'prc/section4/prc473.htm')
RESOLUTIONS = {
    'independence_not_confirmed': 'Ask the user whether the observations are independent: different units, none '
                                  'counted twice and none influencing another. If they are, rerun with '
                                  'independence_confirmed. If the same units were measured twice, use paired_means.',
    'outliers_need_review': 'Show the user the potential outliers; run explore in the detailed_local mode on the '
                            'user\'s machine to locate them. If they are genuine values and the user accepts the '
                            'method, rerun with outliers_reviewed. Never remove them.',
    'units_differ': 'The two columns are written with different units, percentages or currencies, and a difference '
                    'needs one unit. Make them one unit in a copy of the file.',
    'needs_two_values': 'A standard deviation needs at least two values in each sample.',
    'no_variation': 'All values are equal, so the standard error is zero and no t statistic or interval exists. '
                    'Report the values themselves.',
    'empty_group': 'No record has this group label as written. Check the label with the user; labels are compared '
                   'exactly, including letter case and spaces.',
    'no_trials': 'With no trials there is no proportion.',
    'too_many_trials_for_exact_test': f'The exact test is computed for up to {methods.EXACT_TEST_MAX_TRIALS:,} '
                                      'trials. Use the score test.',
    'success_failure_condition_not_met': 'Fewer than 10 successes or failures are expected under the null value, so '
                                         'the normal approximation is not supported. Use the exact test.',
    'degrees_of_freedom_above_limit': 'The t distribution is computed for up to 1,000,000 degrees of freedom.',
    'outside_double_range': 'A result is too large or too small to be written as a double-precision number.',
    'outside_supported_range': 'A difference lies outside the supported range of numbers.',
    'not_computable': 'A quantile or probability could not be computed reliably.',
    'file_rejected': 'The file was not read; see the data quality report.',
    'below_disclosure_threshold': 'A sample of fewer values than the disclosure threshold is withheld in the '
                                  'privacy_preserving mode. The user may choose the standard_analytical mode for a '
                                  'report that stays with them.',
    TABLE_DECISION: exploration.RESOLUTIONS[TABLE_DECISION],
    'column_needs_decision': 'Some cells of the column are not numbers, or its numbers mix units or formats; '
                             'required_decisions lists them. Resolve them as the exploration report describes, then '
                             'rerun.',
}
STATISTICAL = {
    'evidence_against_null': 'The p-value is below the significance level: the data are inconsistent with the null '
                             'hypothesis at this level. This is evidence of an effect, not of its size or its '
                             'importance; the estimate and its interval show the size.',
    'insufficient_evidence_against_null': 'The p-value is not below the significance level: the data do not give '
                                          'sufficient evidence against the null hypothesis at this level. This does '
                                          'not show that the null hypothesis is true; the interval shows the values '
                                          'that are consistent with the data.',
    'estimation_only': 'No hypothesis was tested. The interval shows the values of the parameter that are '
                       'consistent with the data at the stated confidence level.',
}
PRACTICAL = {
    'not_assessed': 'Whether the effect matters in practice is for the user to judge, from the estimate, its '
                    'interval and the smallest difference that would matter. Statistical significance does not show '
                    'practical importance.',
    'important': 'The whole interval lies at or beyond the smallest important difference the user stated: by that '
                 'threshold the effect is large enough to matter. The reading rests on the user\'s threshold.',
    'negligible': 'The whole interval lies within the smallest important difference the user stated: by that '
                  'threshold any effect is too small to matter. This does not show that there is no effect.',
    'inconclusive': 'The interval holds values that would matter and values that would not, by the smallest '
                    'important difference the user stated: the data cannot settle whether the effect is important.',
}
CAUSAL = {
    'two_means': 'A difference between groups shows an association, not a cause: only random assignment of the units '
                 'to the groups supports a causal reading.',
    'paired_means': 'A difference within pairs shows a change, not its cause: without random assignment or order of '
                    'the conditions, anything else that differs between the two measurements can explain it.',
}
INDEPENDENCE = {
    'one_mean': 'The values are independent of each other: no unit is counted twice and none influences another.',
    'two_means': 'The values are independent within each group, and the two groups are independent of each other.',
    'paired_means': 'The pairs are independent of each other.',
    'one_proportion': 'The trials are independent of each other.',
}
RANDOM_SAMPLE = ('The data are a random sample of the population of interest, or come from a randomized '
                 'experiment.')
NORMAL_MEAN = ('The sample mean is approximately normal in repeated samples. Checked as IMS 2e 19.2.2 describes, '
               'made precise by this project: with fewer than 30 values no value beyond 1.5 interquartile ranges '
               'from the quartiles, with 30 or more none beyond 3.')
PAIRS = 'The two values in each record belong to the same unit; the user chose the paired design.'
EXPECTED_COUNTS = 'At least 10 successes and 10 failures are expected under the null value (IMS 2e 16.2.1).'
RELATIONS = {'two_sided': ('differ from', 'differs from'), 'greater': ('exceed', 'is greater than'),
             'less': ('fall below', 'is less than')}


class Pending(Exception):
    """The result waits for the user: decisions lists what to decide."""

    def __init__(self, reason, items=()):
        super().__init__(reason)
        self.reason, self.items = reason, list(items) or [dict(column=None, reason=reason, count=None, records=[])]


class Withheld(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def infer_file(path, limits=LIMITS, **options):
    """Options: analyses (a list), significance_level, adjustment, disclosure_mode, authorized_label_columns,
    disclosure_threshold, and those of explore_file that read the table: encoding, delimiter, number_format,
    date_order, key, sheet, header_row, roles, missing_codes and missing_codes_all_columns."""
    path = Path(path)
    return infer(path.name, lambda: read_file(path, limits.max_bytes), limits, options)


def infer_bytes(data, file_name, limits=LIMITS, **options):
    return infer(file_name, lambda: checked(data, limits.max_bytes), limits, options)


def infer_without_file(**options):
    """For analyses of summary statistics and counts only."""
    return infer(None, None, LIMITS, options)


def infer(file_name, load, limits, options):
    unknown = sorted(set(options) - set(OPTIONS) - set(FILE_OPTIONS))
    if unknown:
        raise TypeError(f'Unknown option {unknown[0]!r}')
    plan = Plan(**{name: options[name] for name in OPTIONS if name in options})
    file_options = {name: options[name] for name in FILE_OPTIONS if name in options}
    if load is None:
        if plan.needs_file or file_options:
            raise ValueError('An analysis of a column, and the options that read a table, need a file')
        return assemble(plan, None, None)
    if not plan.needs_file:
        raise ValueError('No analysis uses a column of the file; leave the file out')
    plan.check_roles(file_options.get('roles') or {})
    decided = decisions(**{name: file_options.get(name) for name in exploration.PROFILE_OPTIONS if name != 'key'},
                        key=file_options.get('key', ()))
    choices = exploration.Choices(missing_codes=file_options.get('missing_codes'),
                                  missing_codes_all_columns=file_options.get('missing_codes_all_columns', ()))
    read = {}

    def analyse(header, records, kinds):
        read['table'] = Table(exploration.Analysis(header, records, kinds, decided, choices))

    quality = profile(file_name, load, limits, decided, analyse)
    table = read.get('table')
    if table is not None:
        plan.disclosure.resolve(table.header, table.analysis.roles)
        plan.check_columns(table)
        if any(finding['severity'] == 'decision' and finding['code'] not in exploration.COLUMN_DECISIONS
               for finding in quality['findings']):
            table.needs_decision = True
    return assemble(plan, quality, table)


class Requested:
    """One analysis as the user asked for it, checked before any file is read."""

    def __init__(self, index, given):
        if not isinstance(given, dict):
            raise ValueError(f'Analysis {index} must be an object')
        self.index, self.given, self.method = index, given, given.get('method')
        if self.method not in SOURCES:
            raise ValueError(f'Analysis {index}: unknown method {self.method!r}; use {", ".join(SOURCES)}')
        forms = SOURCES[self.method]
        allowed = {*COMMON_FIELDS, *OPTIONAL_FIELDS.get(self.method, ()),
                   *(key for keys in forms.values() for key in keys)}
        unknown = sorted(set(given) - allowed)
        if unknown:
            raise ValueError(f'Analysis {index}: unknown field {unknown[0]!r}')
        used = [form for form, keys in forms.items() if any(key in given for key in keys)]
        if len(used) != 1 or any(key not in given for key in forms[used[0]]):
            raise ValueError(f'Analysis {index}: give the data as ' + ', or as '.join(' and '.join(keys) for keys
                                                                                       in forms.values()))
        self.source = used[0]
        self.alternative = given.get('alternative', 'two_sided')
        methods.check_alternative(self.alternative)
        self.null = None if given.get('null_value') is None else methods.given_number(given['null_value'],
                                                                                      'The null value')
        for flag in ('independence_confirmed', 'outliers_reviewed'):
            if type(given.get(flag, False)) is not bool:
                raise ValueError(f'Analysis {index}: {flag} is true or false')
        self.smallest = None if given.get('smallest_important_difference') is None else methods.given_number(
            given['smallest_important_difference'], 'The smallest important difference')
        if self.smallest is not None and self.smallest < 0:
            raise ValueError(f'Analysis {index}: the smallest important difference must be 0 or more')
        self.test = given.get('test', 'exact')
        self.check_data()

    def check_data(self):
        given, where = self.given, f'Analysis {self.index}'
        if self.source == 'file':
            names = [given['column']] if 'column' in given else given['columns']
            if self.method == 'two_means':
                names = [*names, given['group_column']]
                if not two_different(given['groups'], strip=False):
                    raise ValueError(f'{where}: groups names two different labels, first and second')
            if self.method == 'paired_means' and not two_different(names, strip=True):
                raise ValueError(f'{where}: columns names two different columns, first and second')
            if not all(isinstance(name, str) and name.strip() for name in names):
                raise ValueError(f'{where}: name each column by its header')
        elif self.source == 'summary':
            for summary in self.summaries():
                if not isinstance(summary, dict) or set(summary) != set(SUMMARY_FIELDS):
                    raise ValueError(f'{where}: a summary holds exactly n, mean and standard_deviation')
                methods.Sample.from_summary(**summary)
        else:
            methods.check_counts(given['successes'], given['trials'])
            if self.test not in methods.TESTS:
                raise ValueError(f'{where}: the test must be one of {", ".join(methods.TESTS)}')
            if self.null is not None and not 0 < self.null < 1:
                raise ValueError(f'{where}: the null proportion must be above 0 and below 1')

    def summaries(self):
        if self.method == 'two_means':
            summaries = self.given['summaries']
            if not isinstance(summaries, list) or len(summaries) != 2:
                raise ValueError(f'Analysis {self.index}: summaries holds two summaries, first and second')
            return summaries
        return [self.given['summary']]

    @property
    def method_id(self):
        if self.method == 'one_proportion':
            return 'wilson_interval' if self.null is None else f'one_proportion_{self.test}_test'
        return {'two_means': 'welch_two_sample_t', 'paired_means': 'paired_t'}.get(self.method) or \
            ('one_mean_t_interval' if self.null is None else 'one_sample_t_test')

    def measurement_columns(self):
        given = self.given
        return [given['column']] if 'column' in given else list(given['columns'])

    def reference(self):
        """The value the effect is measured from: the null value, or 0 for a difference."""
        if self.null is not None:
            return self.null
        return Fraction(0) if self.method in ('two_means', 'paired_means') else None


def two_different(names, strip):
    """True for a list of two texts that are not empty and differ; column names are compared without surrounding
    spaces, as the header is, and group labels exactly as written."""
    if not (isinstance(names, list) and len(names) == 2 and all(isinstance(name, str) and name.strip()
                                                               for name in names)):
        return False
    first, second = (name.strip() for name in names) if strip else names
    return first != second


class Plan:
    def __init__(self, analyses=None, significance_level=0.05, adjustment='none', disclosure_mode='privacy_preserving',
                 authorized_label_columns=(), disclosure_threshold=DEFAULT_THRESHOLD):
        if not isinstance(analyses, (list, tuple)) or not analyses:
            raise ValueError('Give at least one analysis')
        if len(analyses) > MAX_ANALYSES:
            raise ValueError(f'A request holds at most {MAX_ANALYSES} analyses')
        self.family_level = methods.check_significance_level(significance_level)
        if adjustment not in ADJUSTMENTS:
            raise ValueError(f'The adjustment must be one of {", ".join(ADJUSTMENTS)}, not {adjustment!r}')
        self.adjustment = adjustment
        self.analyses = [Requested(index, given) for index, given in enumerate(analyses, start=1)]
        self.level = self.family_level / len(self.analyses) if adjustment == 'bonferroni' else self.family_level
        self.disclosure = Disclosure(disclosure_mode, authorized_label_columns or (), disclosure_threshold)

    @property
    def needs_file(self):
        return any(requested.source == 'file' for requested in self.analyses)

    def check_roles(self, roles):
        declared = {name.strip(): role for name, role in roles.items()} if isinstance(roles, dict) else {}
        for requested in self.analyses:
            if requested.source != 'file':
                continue
            for column in requested.measurement_columns():
                if declared.get(column.strip()) != 'measurement':
                    raise ValueError(f'Analysis {requested.index}: declare the role of column {column!r} as '
                                     'measurement')
            if requested.method == 'two_means' and declared.get(requested.given['group_column'].strip()) \
                    not in GROUP_ROLES:
                raise ValueError(f'Analysis {requested.index}: declare the role of the group column as category or '
                                 'outcome')

    def check_columns(self, table):
        for requested in self.analyses:
            if requested.source == 'file':
                for column in (*requested.measurement_columns(), requested.given.get('group_column')):
                    if column is not None:
                        table.position(column)


class Table:
    """The table as the exploration reads it."""

    def __init__(self, analysis):
        self.analysis, self.header, self.needs_decision, self.numbers = analysis, analysis.header, False, {}

    def position(self, column):
        return key_position(self.header, column, 'column of an analysis')

    def number_column(self, position):
        if position not in self.numbers:
            self.numbers[position] = exploration.NumberColumn(self.analysis, position)
        return self.numbers[position]

    def labels(self, position):
        """{record: label as written} for the records whose label is not missing."""
        return {row[0]: row[1][position] for row in self.analysis.rows
                if not self.analysis.missing(row[1][position], position)}

    def usable_numbers(self, position):
        numbers = self.number_column(position)
        reasons = [*numbers.problems.counts, *numbers.mixed]
        if reasons:
            name = display(self.header[position])
            raise Pending('column_needs_decision', [
                dict(column=name, reason=reason, count=numbers.problems.counts.get(reason),
                     records=numbers.problems.records.get(reason, [])) for reason in reasons])
        return numbers


class Part:
    """One sample of an analysis: its role, its label as written, and its values or summary."""

    def __init__(self, role, sample, label=None, readings=None, records=None, successes=None):
        self.role, self.sample, self.label = role, sample, label
        self.readings, self.records, self.successes = readings, records, successes


def prepare(requested, table):
    """(parts, excluded counts, positions of the columns used) of an analysis."""
    if requested.source == 'summary':
        names = ('first_group', 'second_group') if requested.method == 'two_means' else \
            ('differences',) if requested.method == 'paired_means' else ('sample',)
        return [Part(name, methods.Sample.from_summary(**summary)) for name, summary
                in zip(names, requested.summaries())], {}, []
    if requested.source == 'counts':
        trials = requested.given['trials']
        counted = Part('sample', methods.Sample(trials, None, Fraction(0)), successes=requested.given['successes'])
        return [counted], {}, []
    if table is None or table.needs_decision:
        raise Pending(TABLE_DECISION)
    if requested.method == 'one_mean':
        position = table.position(requested.given['column'])
        numbers = table.usable_numbers(position)
        return [part('sample', numbers.readings, numbers.records)], dict(numbers.missing), [position]
    if requested.method == 'two_means':
        return two_groups(requested, table)
    return pairs(requested, table)


def part(role, readings, records, label=None):
    return Part(role, methods.Sample.from_readings(readings), label, readings, records)


def two_groups(requested, table):
    position, group_position = (table.position(requested.given[name]) for name in ('column', 'group_column'))
    numbers, labels = table.usable_numbers(position), table.labels(group_position)
    present = Counter(labels.values())
    if not all(present[label] for label in requested.given['groups']):
        raise methods.Refusal('empty_group')
    parts = []
    for role, label in zip(('first_group', 'second_group'), requested.given['groups']):
        chosen = [(record, reading) for record, reading in zip(numbers.records, numbers.readings)
                  if labels.get(record) == label]
        parts.append(part(role, [reading for _, reading in chosen], [record for record, _ in chosen], label))
    in_groups = {record for record, label in labels.items() if label in requested.given['groups']}
    missing = Counter(reason for record, reason in numbers.left_out if record in in_groups)
    excluded = dict(empty=missing['empty'], declared_missing_code=missing['declared_missing_code'],
                    outside_the_groups=len(table.analysis.rows) - len(in_groups))
    return parts, excluded, [position, group_position]


def pairs(requested, table):
    positions = [table.position(column) for column in requested.given['columns']]
    first, second = (table.usable_numbers(position) for position in positions)
    if unit(first) != unit(second):
        raise Pending('units_differ', [dict(column=None, reason='units_differ', count=None, records=[])])
    second_by_record = dict(zip(second.records, second.readings))
    readings, records = [], []
    for record, reading in zip(first.records, first.readings):
        if record in second_by_record:
            readings.append(difference(reading, second_by_record[record]))
            records.append(record)
    return ([part('differences', readings, records)], dict(pair_incomplete=len(table.analysis.rows) - len(records)),
            positions)


def unit(numbers):
    return frozenset(numbers.kinds), frozenset(numbers.currencies)


def difference(first, second):
    """first minus second, both (digits, exponent), as an exact reading."""
    exponent = min(first[1], second[1])
    reading = (first[0] * 10 ** (first[1] - exponent) - second[0] * 10 ** (second[1] - exponent), exponent)
    if not in_supported_range(reading):
        raise methods.Refusal('outside_supported_range')
    return reading


def assemble(plan, quality, table):
    report = dict(report='inference', contract_version=CONTRACT_VERSION, engine_version=__version__, status=None,
                  status_meaning=None, scope=SCOPE, decisions=None, multiple_comparisons=multiple_comparisons(plan),
                  results=[], required_decisions=[], conventions=CONVENTIONS, limitations=list(LIMITATIONS),
                  disclosure=None, data_quality=quality)
    rejected = quality is not None and quality['status'] == 'rejected'
    for requested in plan.analyses:
        result = analyse(requested, plan, None if rejected else table, quality, rejected)
        report['results'].append(result)
        report['required_decisions'] += result.pop('decisions')
    report['decisions'] = dict(**(quality['decisions'] if quality else {}),
                               significance_level=float(plan.family_level), adjustment=plan.adjustment,
                               analyses=[echo(requested, plan, table) for requested in plan.analyses])
    report['disclosure'] = plan.disclosure.describe()
    status = 'rejected' if rejected else 'decisions_required' if report['required_decisions'] else 'completed'
    return report | dict(status=status, status_meaning=STATUS_MEANINGS[status])


def multiple_comparisons(plan):
    count, tests = len(plan.analyses), sum(requested.null is not None for requested in plan.analyses)
    if plan.adjustment == 'bonferroni':
        note = (f'Bonferroni: each of the {count} analyses uses the significance level divided by {count}, so the '
                'chance of any false positive among the tests is at most the family significance level, and the '
                'intervals hold together with at least the family confidence level. The adjustment is conservative.')
    elif count > 1:
        note = (f'This request holds {count} analyses, each at the full significance level. The chance of at least '
                f'one false positive among the tests can be up to {count} times that level. The user can choose the '
                'Bonferroni adjustment.')
    else:
        note = None
    return dict(analyses=count, tests=tests, adjustment=plan.adjustment,
                family_significance_level=float(plan.family_level),
                per_analysis_significance_level=float(plan.level), note=note,
                reference=reference(BONFERRONI_REFERENCE) if plan.adjustment == 'bonferroni' else None)


def reference(source):
    title, section, url = source
    return dict(title=title, section=section, url=url)


def echo(requested, plan, table):
    given = dict(requested.given)
    if 'groups' in given and not labels_shown(requested, plan, table):
        given['groups'] = [None, None]
    return given


def labels_shown(requested, plan, table):
    """Whether the group labels of a two-group analysis of the file may be shown."""
    if requested.method != 'two_means' or requested.source != 'file' or table is None or plan.disclosure.privacy:
        return False
    return plan.disclosure.labels_shown(table.position(requested.given['group_column']))


def analyse(requested, plan, table, quality, rejected):
    result = skeleton(requested, plan)
    try:
        if rejected and requested.source == 'file':
            raise methods.Refusal('file_rejected')
        parts, excluded, positions = prepare(requested, table)
        result['excluded'] = excluded
        result['data_quality'] = column_findings(quality, table, positions)
        describe_data(result, requested, plan, table, parts)
        check_disclosure(requested, plan, parts)
        outcome = compute(requested, parts, plan.level)
        checks = assumptions(requested, plan, parts)
        result['assumptions'] = checks
        pending = [item for item in checks if item.pop('pending', None)]
        if pending:
            raise Pending(pending[0]['id_reason'], [dict(column=None, reason=item['id_reason'],
                                                         count=item['details'].get('potential_outliers'),
                                                         records=item['details'].get('records', []))
                                                    for item in pending])
        report_outcome(result, requested, plan, parts, outcome)
    except Pending as pending:
        result.update(status='decision_required', reason=pending.reason, resolution=resolution(pending.reason),
                      decisions=[dict(analysis=requested.index, **item,
                                      resolution=resolution(item['reason'])) for item in pending.items])
    except Withheld as withheld:
        blank_samples(result)
        result.update(status='withheld', reason=withheld.reason, resolution=resolution(withheld.reason))
    except methods.Refusal as refusal:
        result.update(status='not_computable', reason=refusal.reason, resolution=resolution(refusal.reason))
    for item in result['assumptions']:
        item.pop('id_reason', None)
    return result


def resolution(reason):
    return RESOLUTIONS.get(reason) or exploration.RESOLUTIONS[reason]


def skeleton(requested, plan):
    method = requested.method_id
    return dict(analysis=requested.index, method=method, method_name=NAMES[method], status='reported', reason=None,
                resolution=None, question=question(requested), hypotheses=hypotheses(requested),
                data=dict(source=requested.source, columns=[], group_column=None, samples=[]), excluded={},
                assumptions=[], method_rationale=RATIONALES[method], significance_level=float(plan.level),
                confidence_level=float(1 - plan.level), estimate=None, test=None, confidence_interval=None,
                effect_size=None, interpretation=None, limitations=list(METHOD_LIMITATIONS[method]),
                references=[reference(source) for source in REFERENCES[method]], data_quality=[], decisions=[])


def subject(requested):
    given = requested.given
    if requested.method == 'one_proportion':
        return 'the proportion of successes'
    if requested.method == 'paired_means':
        what = ' minus '.join(map(display, given['columns'])) if 'columns' in given else 'the two values'
        return f'the mean difference, {what}'
    what = display(given['column']) if 'column' in given else 'the values'
    if requested.method == 'two_means':
        return f'the difference between the means of {what}, first group minus second'
    return f'the mean of {what}'


def number_text(value):
    return repr(value) if isinstance(value, float) else str(value)


def question(requested):
    what = subject(requested)
    if requested.null is None:
        return f'What is {what}, and how precisely do the data estimate it?'
    return f'Does {what} {RELATIONS[requested.alternative][0]} {number_text(requested.given["null_value"])}?'


def hypotheses(requested):
    if requested.null is None:
        return None
    what = 'the population ' + subject(requested).removeprefix('the ')
    value = number_text(requested.given['null_value'])
    return dict(null=f'{what[0].upper()}{what[1:]} equals {value}.',
                alternative=f'{what[0].upper()}{what[1:]} {RELATIONS[requested.alternative][1]} {value}.')


def column_findings(quality, table, positions):
    if not quality or table is None:
        return []
    names = {display(table.header[position]) for position in positions}
    return [dict(code=finding['code'], severity=finding['severity'], count=finding['count'],
                 message=finding['message']) for finding in quality['findings']
            if any(location.get('column') in names for location in finding['locations'])]


def describe_data(result, requested, plan, table, parts):
    data = result['data']
    if requested.source == 'file':
        data['columns'] = [display(column) for column in requested.measurement_columns()]
        if requested.method == 'two_means':
            data['group_column'] = display(requested.given['group_column'])
    shown = labels_shown(requested, plan, table)
    if requested.method == 'two_means' and requested.source == 'file' and not shown:
        plan.disclosure.withhold('group_labels', 'label_not_authorized', data['group_column'], requested.index)
    data['samples'] = [describe_part(item, shown) for item in parts]


def describe_part(item, label_shown):
    sample = item.sample
    deviation = sqrt_to_float(sample.variance)[0] if sample.n >= 2 and item.successes is None else None
    return dict(role=item.role, label=display(item.label) if item.label is not None and label_shown else None,
                n=sample.n, successes=item.successes,
                mean=float(sample.mean) if sample.mean is not None and sample.n else None,
                standard_deviation=deviation)


def blank_samples(result):
    for sample in result['data']['samples']:
        sample.update(n=None, mean=None, standard_deviation=None)
    result['excluded'] = {}


def check_disclosure(requested, plan, parts):
    if requested.source == 'file' and any(plan.disclosure.below_threshold(item.sample.n) for item in parts):
        column = display(requested.measurement_columns()[0])
        plan.disclosure.withhold('result', 'below_disclosure_threshold', column, requested.index)
        raise Withheld('below_disclosure_threshold')


def compute(requested, parts, level):
    try:
        if requested.method == 'two_means':
            return methods.welch(parts[0].sample, parts[1].sample, requested.given.get('null_value'),
                                 requested.alternative, level)
        if requested.method == 'one_proportion':
            return methods.one_proportion(parts[0].successes, parts[0].sample.n, requested.given.get('null_value'),
                                          requested.alternative, level, requested.test)
        return methods.one_mean(parts[0].sample, requested.given.get('null_value'), requested.alternative, level)
    except NotComputable:
        raise methods.Refusal('not_computable') from None


def assumptions(requested, plan, parts):
    confirmed = requested.given.get('independence_confirmed', False)
    checks = [dict(id='independent_observations', statement=INDEPENDENCE[requested.method],
                   status='confirmed_by_user' if confirmed else 'not_confirmed', details={},
                   pending=not confirmed, id_reason='independence_not_confirmed'),
              dict(id='random_sample', statement=RANDOM_SAMPLE, status='user_to_confirm', details={})]
    if requested.method == 'paired_means':
        checks.append(dict(id='pairs_belong_together', statement=PAIRS, status='confirmed_by_user', details={}))
    if requested.method == 'one_proportion':
        if requested.test == 'score' and requested.null is not None:
            checks.append(dict(id='enough_expected_counts', statement=EXPECTED_COUNTS, status='checked_met',
                               details={}))
        return checks
    checks.append(normality(requested, plan, parts))
    return checks


def normality(requested, plan, parts):
    check = dict(id='approximately_normal_mean', statement=NORMAL_MEAN, status='user_to_confirm', details={})
    if requested.source != 'file':
        return check
    flagged, records, skewness = 0, [], []
    for item in parts:
        summary = summarize_numbers(item.readings, item.records)
        outliers = summary['outliers']
        beyond = [outliers['extreme']] if item.sample.n >= LARGE_SAMPLE else [outliers['mild'], outliers['extreme']]
        flagged += sum(found['count'] for found in beyond)
        records += sorted(record for found in beyond for record in found['records'])
        skewness.append(summary['statistics']['skewness'])
    shown = plan.disclosure.detailed
    if flagged and not shown:
        plan.disclosure.withhold('outlier_records', 'individual_value', display(requested.measurement_columns()[0]),
                                 requested.index)
    reviewed = requested.given.get('outliers_reviewed', False)
    check.update(status='checked_met' if not flagged else 'reviewed_by_user' if reviewed else 'checked_not_met',
                 details=dict(potential_outliers=flagged, records=records if shown else [], skewness=skewness))
    if flagged and not reviewed:
        check.update(pending=True, id_reason='outliers_need_review')
    return check


def report_outcome(result, requested, plan, parts, outcome):
    result['estimate'] = dict(value=outcome['estimate'], standard_error=outcome['standard_error'],
                              critical_value=outcome['critical_value'])
    result['confidence_interval'] = outcome['interval']
    conclusion = 'estimation_only'
    if requested.null is not None:
        p_value = outcome['p_value']
        rejected = p_value is None or p_value < plan.level
        conclusion = 'evidence_against_null' if rejected else 'insufficient_evidence_against_null'
        result['test'] = dict(
            statistic_name='number_of_successes' if requested.method_id == 'one_proportion_exact_test' else
            'z' if requested.method == 'one_proportion' else 't',
            statistic=outcome['statistic'], statistic_not_available=outcome['statistic_not_available'],
            degrees_of_freedom=outcome['degrees_of_freedom'], null_value=requested.given['null_value'],
            alternative=requested.alternative, p_value=p_value, p_value_not_available=outcome['p_value_not_available'],
            adjusted_p_value=min(1.0, len(plan.analyses) * p_value) if plan.adjustment == 'bonferroni' and
            p_value is not None else None)
        if interval_disagrees(outcome['interval'], requested.null, rejected):
            result['limitations'].append(DISAGREEMENT)
    result['effect_size'] = effect_size(requested, parts, outcome['interval'])
    reading = practical_reading(result['effect_size'], requested.smallest)
    result['interpretation'] = dict(conclusion=conclusion, statistical=STATISTICAL[conclusion],
                                    practical_reading=reading, practical=PRACTICAL[reading],
                                    causal=CAUSAL.get(requested.method))


def interval_disagrees(interval, null, rejected):
    lower = interval['lower'] is not None and Fraction(interval['lower']) > null
    upper = interval['upper'] is not None and Fraction(interval['upper']) < null
    return (lower or upper) != rejected


def effect_size(requested, parts, interval):
    origin = requested.reference()
    if origin is None:
        return None
    if requested.method == 'one_proportion':
        estimate = Fraction(parts[0].successes, parts[0].sample.n)
    elif requested.method == 'two_means':
        estimate = parts[0].sample.mean - parts[1].sample.mean
    else:
        estimate = parts[0].sample.mean
    measure = EFFECT_MEASURES[requested.method]
    shift = (lambda value: None if value is None else float(Fraction(value) - origin))
    return dict(measure=measure, reference=float(origin), estimate=float(estimate - origin),
                interval=dict(interval, lower=shift(interval['lower']), upper=shift(interval['upper'])))


def practical_reading(effect, smallest):
    if effect is None or smallest is None:
        return 'not_assessed'
    lower, upper = effect['interval']['lower'], effect['interval']['upper']
    lower = None if lower is None else Fraction(lower)
    upper = None if upper is None else Fraction(upper)
    if (lower is not None and lower >= smallest) or (upper is not None and upper <= -smallest):
        return 'important'
    if lower is not None and upper is not None and -smallest < lower and upper < smallest:
        return 'negligible'
    return 'inconclusive'
