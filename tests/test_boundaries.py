"""Boundary values that generated mutants showed to be unprotected."""
import subprocess
import sys
import unittest

from support import DEMO_CSV, ENGINE_PATH, HEADER, ROOT, audit_rows, customer, engine, run_cli
from statevidence.comparison import disagree_at_5_percent, significance_test

BORDERLINE = 'borderline'


def mentions_borderline(report):
    return any(BORDERLINE in limitation for limitation in report['limitations'])


class CountBoundaries(unittest.TestCase):
    def test_zero_units_are_rejected_even_without_successes(self):
        for total in (0, -1):
            with self.assertRaises(ValueError):
                engine.wilson(0, total)

    def test_minus_one_success_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Require integer counts'):
            engine.wilson(-1, 10)

    def test_one_unit_is_enough(self):
        low, high = engine.wilson(1, 1)
        self.assertAlmostEqual(low, 0.20654931437723214, places=12)
        self.assertEqual(high, 1.0)

    def test_each_count_must_be_an_integer(self):
        for successes, total in ((1.0, 2), (1, 2.0), (True, 2)):
            with self.assertRaises(ValueError):
                engine.wilson(successes, total)

    def test_intervals_never_leave_zero_to_one(self):
        for total in range(1, 400):
            self.assertGreaterEqual(engine.wilson(0, total)[0], 0.0)
            self.assertLessEqual(engine.wilson(total, total)[1], 1.0)


class EffectDirection(unittest.TestCase):
    def test_relative_lift_is_negative_when_b_is_worse(self):
        report = engine.compare(30, 100, 20, 100, independent_units=True)
        self.assertAlmostEqual(report['relative_lift'], -1/3, places=12)

    def test_relative_lift_above_one_hundred_percent(self):
        report = engine.compare(10, 100, 35, 100, independent_units=True)
        self.assertAlmostEqual(report['relative_lift'], 2.5, places=12)


class BorderlineEvidence(unittest.TestCase):
    def test_tiny_difference_around_zero_is_not_borderline(self):
        report = engine.compare(1200, 24000, 1210, 24000, independent_units=True)
        low, high = report['difference_ci_95_percentage_points']
        self.assertTrue(-1 < low < 0 < high < 1)
        self.assertFalse(mentions_borderline(report))

    def test_disagreement_is_reported_in_both_directions(self):
        self.assertTrue(disagree_at_5_percent([0.1, 2.0], 0.20))
        self.assertTrue(disagree_at_5_percent([-0.1, 2.0], 0.01))
        self.assertFalse(disagree_at_5_percent([0.1, 2.0], 0.01))
        self.assertFalse(disagree_at_5_percent([-0.1, 2.0], 0.20))

    def test_values_exactly_on_the_limit_are_not_significant(self):
        self.assertFalse(disagree_at_5_percent([0.0, 2.0], 0.05))
        self.assertFalse(disagree_at_5_percent([-2.0, 0.0], 0.05))


class LargeSampleCondition(unittest.TestCase):
    def test_few_failures_in_unequal_arms(self):
        """40 failures among 6,000 + 18,000 units give exactly 10 expected in the smaller arm."""
        at_limit = significance_test(5990, 6000, 17970, 18000)
        below_limit = significance_test(5990, 6000, 17971, 18000)
        self.assertEqual(at_limit['method'], 'pooled_two_proportion_z')
        self.assertEqual(below_limit['method'], 'fisher_exact')


class AuditBoundaries(unittest.TestCase):
    def test_every_extra_copy_of_an_id_is_counted(self):
        self.assertEqual(audit_rows(*[customer('C1')]*4)['duplicate_id_extra_rows'], 3)

    def test_zero_days_is_valid_and_minus_one_is_not(self):
        report = audit_rows(customer('C1', days='0'), customer('C2', days='-1'))
        self.assertEqual(report['invalid_days'], 1)

    def test_only_amounts_below_zero_are_negative(self):
        report = audit_rows(*(customer(f'C{i}', amount=amount)
                              for i, amount in enumerate(('-0.5', '0', '0.5'))))
        self.assertEqual(report['negative_amounts'], 1)

    def test_listed_outcomes_keep_sixty_characters(self):
        for length, shown in ((60, "x"*60), (61, "x"*60 + "…")):
            listed = audit_rows(customer('C1', 'x'*length))['unrecognized_outcomes']['most_common']
            self.assertEqual(listed, [{'value': shown, 'count': 1}])

    def test_many_extra_columns_are_accepted(self):
        extra = [f'extra{i}' for i in range(300)]
        report = audit_rows(','.join([customer('C1'), *extra]), header=','.join([HEADER, *extra]))
        self.assertEqual(report['columns'], 307)


class CommandLine(unittest.TestCase):
    def run_script(self, *arguments):
        return subprocess.run([sys.executable, '-B', str(ENGINE_PATH), *map(str, arguments)],
                              capture_output=True, text=True, encoding='utf-8')

    def test_published_examples_are_reproduced_exactly(self):
        runs = {'campaign_report.json': ('audit', DEMO_CSV),
                'ab_report.json': ('ab', '--a-success', 20, '--a-total', 100, '--b-success', 30,
                                   '--b-total', 100, '--independent-units')}
        for name, arguments in runs.items():
            run = self.run_script(*arguments)
            self.assertEqual((run.returncode, run.stderr), (0, ''))
            self.assertEqual(run.stdout, (ROOT / 'examples' / name).read_text(encoding='utf-8'))

    def test_command_is_required(self):
        status, _, message = run_cli()
        self.assertEqual(status, 2)
        self.assertIn('command', message)

    def test_every_count_is_required(self):
        counts = {'--a-success': 1, '--a-total': 2, '--b-success': 1, '--b-total': 2}
        for left_out in counts:
            given = [part for name, value in counts.items() if name != left_out for part in (name, value)]
            status, _, message = run_cli('ab', *given, '--independent-units')
            self.assertEqual(status, 2)
            self.assertIn(f'required: {left_out}', message)


if __name__ == '__main__':
    unittest.main()
