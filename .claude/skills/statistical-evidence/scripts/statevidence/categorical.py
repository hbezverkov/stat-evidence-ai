"""Frequencies of a categorical column. Labels are text from the data file: they are counted exactly as
written, never converted to numbers or merged, and shown only on one line and shortened (untrusted_text).

Labels that would be equal without differences in letter case, invisible characters, leading zeros or a
trailing .0 are reported as similar labels, as IDs are in v0.2.0. Only the user can say whether they are
one category.
"""
from collections import Counter

from .customer_ids import find_differences, group_similar_ids
from .untrusted_text import display, reason_to_flag

RARE_COUNT = 5
MAX_CATEGORIES = 20
LISTED_GROUPS = 10
LISTED_MOST_FREQUENT = 10

CONVENTIONS = dict(
    labels='Counted as written. Labels are never converted to numbers, trimmed, merged or corrected.',
    share='count / number of labels in the summary, which excludes missing values',
    rare='a category with fewer records than the rare count, 5 unless the user chooses another; a convention '
         'of this project, not a statistical rule',
    similar_labels='labels that are equal without differences in letter case, invisible characters, leading '
                   'zeros or a trailing .0; reported, never merged',
    display='labels are shown on one line and shortened to 60 characters; flag says why')


def check_whole_number(name, value):
    if type(value) is not int or value < 1:
        raise ValueError(f'{name} must be a whole number of at least 1, not {value!r}')


def summarize_labels(labels, rare_count=RARE_COUNT, max_categories=MAX_CATEGORIES):
    """labels: the text of each cell that holds a value, in record order."""
    check_whole_number('The rare count', rare_count)
    check_whole_number('The number of listed categories', max_categories)
    counts = Counter(labels)
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    n = len(labels)
    rare = [count for _, count in ordered if count < rare_count]
    result = dict(n=n, categories=len(counts), frequencies=[describe(label, count, n, rare_count)
                                                            for label, count in ordered[:max_categories]],
                  unlisted=dict(categories=max(len(ordered) - max_categories, 0),
                                records=sum(count for _, count in ordered[max_categories:])),
                  most_frequent=None, not_available={},
                  rare_categories=dict(rule=f'fewer than {rare_count} records', categories=len(rare),
                                       records=sum(rare)),
                  similar_labels=similar_labels([label for label, _ in ordered]),
                  flagged_labels=sum(bool(reason_to_flag(label)) for label in counts))
    if ordered:
        top = ordered[0][1]
        modal = [display(label) for label, count in ordered if count == top]
        result['most_frequent'] = dict(labels=modal[:LISTED_MOST_FREQUENT], count=top)
    else:
        result['not_available']['most_frequent'] = 'no_values'
    return result


def describe(label, count, n, rare_count):
    item = dict(label=display(label), count=count, share=count / n, rare=count < rare_count)
    if reason := reason_to_flag(label):
        item['flag'] = reason
    return item


def similar_labels(labels):
    groups = group_similar_ids(labels, ())
    return dict(groups=len(groups),
                examples=[dict(labels=[display(label) for label in group], differ_in=find_differences(group, ()))
                          for group in groups[:LISTED_GROUPS]])
