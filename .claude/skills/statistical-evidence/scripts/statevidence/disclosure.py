"""Reporting modes: what a report may show of the data it describes (ADR-17, requirement E11 of M3).

privacy_preserving, the default, withholds labels, groups and categories of fewer than the threshold of records
(and the next smallest, when only one would be), summaries of fewer values than the threshold, and values of
single records: the minimum, the maximum, the range, modes, percentiles equal to them and the record numbers of
potential outliers. standard_analytical shows the labels of the columns the caller authorizes and all the rest
but those record numbers. detailed_local shows them too and marks the report for the user's machine only.

Withholding changes nothing that is shown: a shown count or statistic keeps its exact value, and nothing is
rounded, perturbed or recomputed without the withheld records. Withholding small groups is not anonymization;
LIMITATIONS says what it does not protect against.
"""
from .duplicate_records import key_position
from .untrusted_text import display

MODES = ('privacy_preserving', 'standard_analytical', 'detailed_local')
OPTIONS = ('disclosure_mode', 'authorized_label_columns', 'disclosure_threshold')
DEFAULT_THRESHOLD = 10
LABEL_ROLES = ('category', 'outcome')
REASONS = ('label_not_authorized', 'below_disclosure_threshold', 'complementary', 'individual_value')
ITEMS = ('labels', 'group_labels', 'summary', 'group_summaries', 'category_counts', 'category_totals', 'groups',
         'extreme_values', 'modes', 'outlier_records', 'result')  # what a withheld entry names; values stay unnamed
WITHHELD = 'withheld_for_disclosure'
EXTREMES = ('minimum', 'maximum', 'range')
OUTLIER_RULES = ('mild', 'extreme', 'modified_z_score')
LIMITATIONS = (
    'Withholding small groups is not anonymization and gives no formal privacy guarantee.',
    'Reports of the same data grouped, filtered or thresholded differently can be combined or subtracted to '
    'recover withheld values; the engine keeps no record of earlier reports.',
    'Combinations of shown values with outside data can single out a record; combinations of columns are not '
    'checked.',
    'A group of at least the threshold in which every record has the same value discloses that value for each '
    'member.',
    'A sum or mean in which one record dominates reveals that record approximately; no dominance rule is applied.',
    'Percentiles and quartiles lie on or between values of single records; only those equal to the minimum or '
    'the maximum are withheld.',
    'The engine cannot tell whether a label is personal or sensitive; authorizing a column is the user\'s decision.',
    'local_only is a label, not a control: the engine sends nothing anywhere, and whoever handles the report '
    'must respect it.',
)


class Disclosure:
    """The caller's reporting mode, and every item withheld under it."""

    def __init__(self, disclosure_mode='privacy_preserving', authorized_label_columns=(),
                 disclosure_threshold=DEFAULT_THRESHOLD):
        if disclosure_mode not in MODES:
            raise ValueError(f'The disclosure mode must be one of {", ".join(MODES)}, not {disclosure_mode!r}')
        if not isinstance(authorized_label_columns, (list, tuple)) or not all(
                isinstance(column, str) and column.strip() for column in authorized_label_columns):
            raise ValueError('Authorized label columns are a list of column names')
        if authorized_label_columns and disclosure_mode == 'privacy_preserving':
            raise ValueError('Labels can be authorized only in the standard_analytical or detailed_local mode')
        if type(disclosure_threshold) is not int or disclosure_threshold < DEFAULT_THRESHOLD:
            raise ValueError(f'The disclosure threshold must be a whole number of at least {DEFAULT_THRESHOLD}, '
                             f'not {disclosure_threshold!r}')
        self.mode, self.threshold = disclosure_mode, disclosure_threshold
        self.authorized_names, self.authorized, self.header = tuple(authorized_label_columns), set(), None
        self.withheld = []
        self.small_groups_shown = False

    @property
    def privacy(self):
        return self.mode == 'privacy_preserving'

    @property
    def detailed(self):
        return self.mode == 'detailed_local'

    def resolve(self, header, roles):
        """Finds the authorized columns in the header; roles is {position: role}. Only the labels of a category
        or outcome column can be authorized: values of identifier columns are never shown."""
        self.header, self.authorized = header, set()
        for column in self.authorized_names:
            position = key_position(header, column, 'authorized label column')
            if roles.get(position) not in LABEL_ROLES:
                raise ValueError(f'Only the labels of a category or outcome column can be authorized, not those of '
                                 f'{column!r}')
            self.authorized.add(position)
        return self

    def labels_shown(self, position):
        return position in self.authorized

    def below_threshold(self, count):
        """Whether this mode withholds an item of count records. A smaller item that the mode shows is noted for
        the report."""
        if not self.privacy:
            self.note_shown([count])
        return self.privacy and count < self.threshold

    def note_shown(self, counts):
        self.small_groups_shown = self.small_groups_shown or any(count < self.threshold for count in counts)

    def withhold(self, item, reason, column=None, analysis=None):
        for entry in self.withheld:
            if (entry['analysis'], entry['column'], entry['item'], entry['reason']) == (analysis, column, item, reason):
                entry['count'] += 1
                return
        self.withheld.append(dict(analysis=analysis, column=column, item=item, reason=reason, count=1))

    def suppressed(self, counts):
        """{index: reason} of the counts to withhold in the privacy_preserving mode: those below the threshold,
        and the next smallest when only one would be, so that it cannot be found by subtraction from a total.
        The other modes withhold none, and a count below the threshold is noted for the report."""
        if not self.privacy:
            self.note_shown(counts)
            return {}
        reasons = {index: 'below_disclosure_threshold' for index, count in enumerate(counts)
                   if count < self.threshold}
        others = [index for index in range(len(counts)) if index not in reasons]
        if len(reasons) == 1 and others:
            reasons[min(others, key=lambda index: (counts[index], -index))] = 'complementary'
        return reasons

    def numbers(self, summary, column, item='summary'):
        """A numeric summary as this mode may show it, or None. Changes the summary in place."""
        if self.below_threshold(summary['n']):
            self.withhold(item, 'below_disclosure_threshold', column)
            return None
        if self.privacy:
            self.withhold_single_values(summary, column)
        if not self.detailed:
            outliers = summary['outliers'] or {}
            located = [outliers[rule] for rule in OUTLIER_RULES if outliers.get(rule) and outliers[rule]['records']]
            for found in located:
                found['records'] = []
            if located:
                self.withhold('outlier_records', 'individual_value', column)
        return summary

    def withhold_single_values(self, summary, column):
        statistics, reasons = summary['statistics'], summary['not_available']
        ends = {statistics['minimum'], statistics['maximum']} - {None}
        extremes = [name for name in EXTREMES if statistics[name] is not None]
        percentiles = [item for item in summary['percentiles'] if item['value'] is not None and
                       (item['at_extreme_value'] or item['value'] in ends)]
        for name in extremes:
            statistics[name], reasons[name] = None, WITHHELD
        for percentile in percentiles:
            percentile.update(value=None, not_available=WITHHELD)
        if extremes or percentiles:
            self.withhold('extreme_values', 'individual_value', column)
        if summary['modes'] is not None:
            summary['modes'], reasons['mode'] = None, WITHHELD
            self.withhold('modes', 'individual_value', column)

    def labels(self, summary, column, shown, item='summary'):
        """A label summary as this mode may show it, or None. Changes the summary in place."""
        if self.below_threshold(summary['n']):
            self.withhold(item, 'below_disclosure_threshold', column)
            return None
        if not shown and summary['frequencies']:
            for entry in summary['frequencies']:
                entry['label'] = None
                entry.pop('flag', None)
            if summary['most_frequent']:
                summary['most_frequent']['labels'] = []
            for example in summary['similar_labels']['examples']:
                example['labels'] = []
            self.withhold('labels', 'label_not_authorized', column)
        self.withhold_small_categories(summary, column)
        return summary

    def withhold_small_categories(self, summary, column):
        listed = summary['frequencies']
        reasons = self.suppressed([entry['count'] for entry in listed])
        for index, reason in sorted(reasons.items()):
            listed[index].update(count=None, share=None)
            self.withhold('category_counts', reason, column)
        if not reasons:
            return
        totals = [(summary[name], 'records') for name in ('rare_categories', 'unlisted') if summary[name]['records']]
        if 0 in reasons and summary['most_frequent']:
            totals.append((summary['most_frequent'], 'count'))
        for total, field in totals:
            total[field] = None
            self.withhold('category_totals', 'complementary', column)

    def describe(self):
        names = [display(self.header[position]) for position in sorted(self.authorized)] if self.header else \
            [display(name) for name in self.authorized_names]
        return dict(mode=self.mode, authorized_label_columns=names, threshold=self.threshold,
                    local_only=self.detailed, withheld=list(self.withheld), small_groups_shown=self.small_groups_shown,
                    limitations=list(LIMITATIONS))
