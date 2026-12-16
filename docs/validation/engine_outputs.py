"""Records what the engine returns during a validation run, and compares the records of several platforms.

The inference validation runs the same calls, with the same seed, on Linux and Windows and on two versions of
Python. Each run checks the engine against its references on that platform. This tool shows whether the
platforms also agree with each other: every value the engine returned, in the order it returned them.

    python docs/validation/engine_outputs.py compare RECORD RECORD [RECORD ...]

The first record is the reference. The comparison fails if the records hold different calls, or if any value
other than a number differs: a status, a reason, a method, a missing value where another platform has a number.
Numbers that differ are counted and listed with their size, never hidden; they do not fail the comparison,
because each platform's own validation already holds its numbers to the tolerances of the verification
strategy, and a difference between two platforms is documented, not judged (D-131).
"""
import gzip
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

FORMAT = 1
LISTED = 20  # differences of each kind listed in full


class Recording:
    """Wraps functions of modules so that every value they return is kept, in the order of the calls."""

    def __init__(self):
        self.calls, self.originals = [], []

    def watch(self, module, *names):
        for name in names:
            original = getattr(module, name)
            self.originals.append((module, name, original))
            setattr(module, name, self.recorded(f'{module.__name__}.{name}', original))
        return self

    def recorded(self, label, function):
        def call(*arguments, **options):
            result = function(*arguments, **options)
            self.calls.append([label, flatten(result)])
            return result
        return call

    def restore(self):
        for module, name, original in reversed(self.originals):
            setattr(module, name, original)
        self.originals = []

    def write(self, path):
        with gzip.open(path, 'wt', encoding='utf-8') as file:
            json.dump(dict(format=FORMAT, calls=self.calls), file)


def record_inference(inference, methods):
    """Watches what the inference validation calls: the reports, and the methods, whether the validation calls
    them itself or the report does."""
    return Recording().watch(inference, 'infer_bytes', 'infer_without_file').watch(
        methods, 'one_mean', 'welch', 'one_proportion')


def flatten(value, path=''):
    """[[path, value], ...] for every leaf, in the order of the result. Numbers stay numbers; an exact fraction
    is written as a/b; a container's length is a leaf too, so that a missing element is noticed."""
    if isinstance(value, dict):
        leaves = [[f'{path}{{}}', len(value)]]
        for key, item in value.items():
            leaves.extend(flatten(item, f'{path}/{key}'))
        return leaves
    if isinstance(value, (list, tuple)):
        leaves = [[f'{path}[]', len(value)]]
        for index, item in enumerate(value):
            leaves.extend(flatten(item, f'{path}/{index}'))
        return leaves
    if value is None or isinstance(value, (bool, int, float, str)):
        return [[path, value]]
    if isinstance(value, Fraction):
        return [[path, f'{value.numerator}/{value.denominator}']]
    return [[path, repr(value)]]


def read(path):
    with gzip.open(path, 'rt', encoding='utf-8') as file:
        record = json.load(file)
    if record.get('format') != FORMAT:
        raise ValueError(f'{path}: not a record of format {FORMAT}')
    return record['calls']


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def numeric_difference(first, second):
    """(absolute, relative) for two numbers that differ; inf and nan compare as values, not as numbers."""
    if not (math.isfinite(first) and math.isfinite(second)):
        return None
    absolute = abs(first - second)
    return absolute, absolute / max(abs(first), abs(second))


class Comparison:
    def __init__(self, reference_name):
        self.reference_name = reference_name
        self.problems, self.values, self.numbers = [], [], []
        self.leaves = self.numbers_compared = 0

    def compare(self, name, reference, other):
        if len(reference) != len(other):
            self.problems.append(f'{name}: {len(other)} calls, the reference {len(reference)}')
            return
        for index, ((label, leaves), (other_label, other_leaves)) in enumerate(zip(reference, other)):
            if label != other_label or [path for path, _ in leaves] != [path for path, _ in other_leaves]:
                self.problems.append(f'{name}: call {index} ({label}) does not match the reference')
                return
            for (path, first), (_, second) in zip(leaves, other_leaves):
                self.leaf(name, index, label, path, first, second)

    def leaf(self, name, index, label, path, first, second):
        self.leaves += 1
        both_numbers = is_number(first) and is_number(second)
        self.numbers_compared += both_numbers
        if first == second or (both_numbers and math.isnan(first) and math.isnan(second)):
            return
        where = dict(record=name, call=index, function=label, path=path, reference=first, value=second)
        difference = numeric_difference(first, second) if both_numbers else None
        if difference is None:
            self.values.append(where)
        else:
            self.numbers.append(dict(where, absolute=difference[0], relative=difference[1]))

    def report(self, names):
        largest = max(self.numbers, key=lambda item: item['relative'], default=None)
        return dict(
            reference=self.reference_name, compared=names, leaves_compared=self.leaves,
            numbers_compared=self.numbers_compared, problems=self.problems,
            values_differing=len(self.values), first_values_differing=self.values[:LISTED],
            numbers_differing=len(self.numbers), largest_relative_difference=largest,
            largest_absolute_difference=max(self.numbers, key=lambda item: item['absolute'], default=None),
            first_numbers_differing=self.numbers[:LISTED],
            passed=not self.problems and not self.values)


def compare(paths):
    names = [Path(path).name for path in paths]
    reference = read(paths[0])
    comparison = Comparison(names[0])
    for name, path in zip(names[1:], paths[1:]):
        comparison.compare(name, reference, read(path))
    return comparison.report(names)


def main(arguments):
    if len(arguments) < 3 or arguments[0] != 'compare':
        print(__doc__.split('\n\n')[2].strip(), file=sys.stderr)
        return 2
    report = compare(arguments[1:])
    print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
