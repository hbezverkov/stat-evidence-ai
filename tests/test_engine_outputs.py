"""The comparison of the engine's outputs between platforms (D-131).

docs/validation/engine_outputs.py records every value that watched engine functions return during the
inference validation, and compares the records of the four CI platforms. These tests need no validation run:
they record small calls and compare hand-made records.
"""
import gzip
import json
import math
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
from pathlib import Path

from support import ROOT

sys.path.insert(0, str(ROOT / 'docs/validation'))
import engine_outputs as outputs  # noqa: E402

WORKFLOW = (ROOT / '.github/workflows/tests.yml').read_text(encoding='utf-8')


def a_module():
    module = types.ModuleType('engine')
    module.estimate = lambda value: dict(value=value, interval=[value - 1, value + 1], status='computed')
    return module


def write(folder, name, calls):
    path = Path(folder) / name
    with gzip.open(path, 'wt', encoding='utf-8') as file:
        json.dump(dict(format=outputs.FORMAT, calls=calls), file)
    return str(path)


def one_call(value, status='computed'):
    return [['engine.estimate', outputs.flatten(dict(value=value, status=status))]]


class Recording(unittest.TestCase):
    def test_every_return_value_is_kept_in_the_order_of_the_calls(self):
        module = a_module()
        recording = outputs.Recording().watch(module, 'estimate')
        self.assertEqual(module.estimate(2.5)['value'], 2.5)
        module.estimate(7)
        self.assertEqual([label for label, _ in recording.calls], ['engine.estimate', 'engine.estimate'])
        self.assertEqual(recording.calls[1][1], [['{}', 3], ['/value', 7], ['/interval[]', 2], ['/interval/0', 6],
                                                 ['/interval/1', 8], ['/status', 'computed']])

    def test_the_functions_are_given_back(self):
        module = a_module()
        original = module.estimate
        outputs.Recording().watch(module, 'estimate').restore()
        self.assertIs(module.estimate, original)

    def test_a_record_is_read_back_unchanged(self):
        module = a_module()
        recording = outputs.Recording().watch(module, 'estimate')
        module.estimate(0.1 + 0.2)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'record.json.gz'
            recording.write(path)
            self.assertEqual(outputs.read(path), recording.calls)
        self.assertEqual(recording.calls[0][1][1], ['/value', 0.30000000000000004])

    def test_the_inference_validation_records_every_entry_point_of_the_methods(self):
        from statevidence import inference, inference_methods
        originals = {name: getattr(inference_methods, name) for name in ('one_mean', 'welch', 'one_proportion')}
        recording = outputs.record_inference(inference, inference_methods)
        try:
            inference.infer_without_file(analyses=[dict(method='one_proportion', successes=30, trials=60,
                                                         null_value=0.5)])
        finally:
            recording.restore()
        self.assertEqual([label for label, _ in recording.calls], ['statevidence.inference_methods.one_proportion',
                                                                   'statevidence.inference.infer_without_file'])
        self.assertEqual({name: getattr(inference_methods, name) for name in originals}, originals)

    def test_a_fraction_is_kept_exactly_and_a_boolean_is_not_a_number(self):
        self.assertEqual(outputs.flatten(Fraction(1, 3)), [['', '1/3']])
        self.assertFalse(outputs.is_number(True))
        self.assertTrue(outputs.is_number(3) and outputs.is_number(0.5))


class Comparing(unittest.TestCase):
    def compare(self, *records):
        with tempfile.TemporaryDirectory() as folder:
            paths = [write(folder, f'record-{index}.json.gz', calls) for index, calls in enumerate(records)]
            return outputs.compare(paths)

    def test_identical_records_pass(self):
        report = self.compare(one_call(0.25), one_call(0.25), one_call(0.25))
        self.assertTrue(report['passed'])
        self.assertEqual((report['numbers_differing'], report['values_differing']), (0, 0))
        self.assertEqual(report['leaves_compared'], 6)

    def test_a_number_that_differs_is_listed_with_its_size_and_does_not_fail(self):
        report = self.compare(one_call(1.0), one_call(1.0 + 2 ** -52))
        self.assertTrue(report['passed'])
        self.assertEqual(report['numbers_differing'], 1)
        largest = report['largest_relative_difference']
        self.assertEqual((largest['record'], largest['path']), ('record-1.json.gz', '/value'))
        self.assertAlmostEqual(largest['relative'], 2 ** -52 / (1 + 2 ** -52))

    def test_a_value_other_than_a_number_that_differs_fails(self):
        for reference, other in (('computed', 'not_computable'), (None, 0.5)):
            with self.subTest(reference=reference, other=other):
                report = self.compare([['engine.estimate', [['/status', reference]]]],
                                      [['engine.estimate', [['/status', other]]]])
                self.assertFalse(report['passed'])
                self.assertEqual(report['values_differing'], 1)

    def test_an_infinite_number_that_differs_counts_as_a_value(self):
        report = self.compare(one_call(math.inf), one_call(1e308))
        self.assertFalse(report['passed'])

    def test_nan_on_both_sides_is_equal(self):
        self.assertTrue(self.compare(one_call(math.nan), one_call(math.nan))['passed'])

    def test_records_with_other_calls_fail(self):
        shorter = self.compare(one_call(1.0) * 2, one_call(1.0))
        self.assertIn('record-1.json.gz: 1 calls, the reference 2', shorter['problems'])
        other_function = self.compare(one_call(1.0), [['engine.other', one_call(1.0)[0][1]]])
        self.assertIn('call 0 (engine.estimate) does not match the reference', other_function['problems'][0])
        other_fields = self.compare(one_call(1.0), [['engine.estimate', [['{}', 2], ['/value', 1.0]]]])
        self.assertFalse(other_fields['passed'])

    def test_a_record_of_another_format_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'old.json.gz'
            with gzip.open(path, 'wt', encoding='utf-8') as file:
                json.dump(dict(format=0, calls=[]), file)
            with self.assertRaisesRegex(ValueError, 'not a record of format 1'):
                outputs.read(path)

    def test_the_command_exits_1_when_the_comparison_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = [write(folder, 'a.json.gz', one_call(1.0, 'computed')),
                     write(folder, 'b.json.gz', one_call(1.0, 'withheld'))]
            with redirect_stdout(StringIO()) as printed:
                self.assertEqual(outputs.main(['compare', *paths]), 1)
            self.assertFalse(json.loads(printed.getvalue())['passed'])


class InWorkflow(unittest.TestCase):
    def job(self, name):
        return WORKFLOW.split(f'\n  {name}:\n')[1].split('\n\n  ')[0]

    def test_each_validation_run_records_the_engine_outputs(self):
        validation = self.job('inference-validation')
        command = 'python docs/validation/validate_inference.py --engine-outputs engine-outputs.json.gz'
        self.assertIn(command, validation)
        self.assertIn('name: engine-outputs-${{ matrix.os }}-${{ matrix.python }}', validation)

    def test_the_comparison_job_compares_all_four_records(self):
        comparison = self.job('inference-platforms')
        self.assertIn('    needs: inference-validation\n', comparison)
        self.assertIn('pattern: engine-outputs-*', comparison)
        self.assertIn('python docs/validation/engine_outputs.py compare', comparison)
        for record in ('engine-outputs-ubuntu-latest-3.14', 'engine-outputs-ubuntu-latest-3.12',
                       'engine-outputs-windows-latest-3.14', 'engine-outputs-windows-latest-3.12'):
            self.assertIn(record, comparison)


if __name__ == '__main__':
    unittest.main()
