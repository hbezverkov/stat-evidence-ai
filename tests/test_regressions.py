"""Behaviour that the v0.1.0 suite did not protect.

Expected statistics come from SciPy 1.17.0 and Statsmodels 0.14.6, not from this
engine. docs/validation/check_test_strength.py measures what the suite catches.
"""
import json
import unittest

from support import DEMO_CSV, HEADER, ROOT, audit_rows, audit_text, customer, engine, run_cli, run_cli_json


class WilsonInterval(unittest.TestCase):
    def test_both_endpoints_match_statsmodels(self):
        low, high = engine.wilson(20, 100)
        self.assertAlmostEqual(low, 0.1333669333310325, places=12)
        self.assertAlmostEqual(high, 0.2888291655931589, places=12)

    def test_low_rate_keeps_a_positive_lower_endpoint(self):
        self.assertAlmostEqual(engine.wilson(1, 10)[0], 0.0178762131, places=9)


class CountValidation(unittest.TestCase):
    def test_successes_above_total_are_rejected_with_an_explanation(self):
        with self.assertRaisesRegex(ValueError, 'successes <= total'):
            engine.validate_counts(4, 3)

    def test_fractional_counts_are_rejected(self):
        with self.assertRaises(ValueError):
            engine.validate_counts(1.5, 3)

    def test_boolean_counts_are_rejected(self):
        with self.assertRaises(ValueError):
            engine.validate_counts(True, 3)


class FisherExactTest(unittest.TestCase):
    def test_cap_allows_10000_units_and_rejects_10001(self):
        self.assertAlmostEqual(engine.fisher(0, 5000, 1, 5000), 1.0)
        with self.assertRaisesRegex(ValueError, '10,000'):
            engine.fisher(0, 5000, 1, 5001)


class Comparison(unittest.TestCase):
    def setUp(self):
        self.result = engine.compare(20, 100, 30, 100, independent_units=True)

    def test_p_value_uses_both_arms(self):
        self.assertAlmostEqual(self.result['fisher_two_sided_p'], 0.1412067463, places=9)

    def test_relative_lift_is_measured_against_arm_a(self):
        self.assertAlmostEqual(self.result['relative_lift'], 0.5)

    def test_each_arm_reports_its_own_interval(self):
        self.assertAlmostEqual(self.result['a']['wilson_95'][0], 0.1333669333, places=9)
        self.assertAlmostEqual(self.result['b']['wilson_95'][0], 0.2189488530, places=9)

    def test_limitations_say_independence_was_not_verified(self):
        self.assertIn('Independence asserted, not verified.', self.result['limitations'])


class CsvStructure(unittest.TestCase):
    def test_duplicate_headers_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate CSV headers'):
            audit_rows(customer('C1') + ',extra', header=HEADER + ',channel')

    def test_missing_required_header_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Missing required'):
            audit_rows('C1,email,discount,January,10,20', header=HEADER.removesuffix(',responded'))

    def test_row_with_too_few_cells_is_rejected_with_its_position(self):
        with self.assertRaisesRegex(ValueError, 'record 3'):
            audit_rows(customer('C1'), 'C2,email')

    def test_byte_order_mark_from_excel_is_ignored(self):
        report = audit_text(f'{HEADER}\n{customer("C1")}\n', encoding='utf-8-sig')
        self.assertEqual(report['rows'], 1)


class AuditSummary(unittest.TestCase):
    def test_infinite_amount_is_invalid(self):
        report = audit_rows(customer('C1', amount='inf'), customer('C2', amount='20'))
        self.assertEqual(report['invalid_amounts'], 1)
        self.assertEqual(report['observed_amounts']['mean'], 20)

    def test_median_differs_from_mean_for_skewed_amounts(self):
        report = audit_rows(customer('C1', amount='10'), customer('C2', amount='20'),
                            customer('C3', amount='90'))
        self.assertEqual(report['observed_amounts']['median'], 20)
        self.assertEqual(report['observed_amounts']['mean'], 40)

    def test_duplicate_ids_withhold_group_rates(self):
        report = audit_rows(customer('C1'), customer('C1'))
        self.assertEqual(report['groups'], {})

    def test_clean_data_has_no_warnings(self):
        self.assertEqual(audit_rows(customer('C1'), customer('C2', 'no'))['warnings'], [])


class AuditWarnings(unittest.TestCase):
    def assert_warns(self, phrase, *rows):
        warnings = ' '.join(audit_rows(*rows)['warnings'])
        self.assertIn(phrase, warnings)

    def test_duplicate_ids(self):
        self.assert_warns('Resolve duplicate/missing IDs', customer('C1'), customer('C1'))

    def test_missing_amounts(self):
        self.assert_warns('Missing amounts were not imputed', customer('C1', amount=''))

    def test_unknown_outcomes(self):
        self.assert_warns('Unknown/invalid outcomes excluded', customer('C1'), customer('C2', ''))

    def test_invalid_numbers(self):
        self.assert_warns('Invalid numeric cells', customer('C1', days='soon'))

    def test_negative_amounts(self):
        self.assert_warns('Negative purchase amounts', customer('C1', amount='-3'))

    def test_file_without_rows(self):
        self.assert_warns('No data rows')


def read_json(relative_path):
    return json.loads((ROOT / relative_path).read_text(encoding='utf-8'))


class CommandLine(unittest.TestCase):
    AB_EXAMPLE = ('ab', '--a-success', 20, '--a-total', 100, '--b-success', 30, '--b-total', 100,
                  '--independent-units')

    def test_audit_reproduces_the_published_example(self):
        self.assertEqual(run_cli_json('audit', DEMO_CSV), read_json('examples/campaign_report.json'))

    def test_ab_reproduces_the_published_example(self):
        self.assertEqual(run_cli_json(*self.AB_EXAMPLE), read_json('examples/ab_report.json'))

    def assert_keeps_fields(self, current, earlier, where='report'):
        """New fields are allowed at any depth; every earlier field keeps its value."""
        if isinstance(earlier, dict):
            for name, value in earlier.items():
                self.assertIn(name, current, where)
                self.assert_keeps_fields(current[name], value, f'{where}.{name}')
        elif isinstance(earlier, list):
            self.assertEqual(len(current), len(earlier), where)
            for number, value in enumerate(earlier):
                self.assert_keeps_fields(current[number], value, f'{where}[{number}]')
        else:
            self.assertEqual(current, earlier, where)

    def test_audit_keeps_every_v0_1_0_field_and_value(self):
        self.assert_keeps_fields(run_cli_json('audit', DEMO_CSV),
                                 read_json('tests/fixtures/campaign_report_v0.1.0.json'))

    def test_ab_keeps_every_v0_1_0_field_and_value(self):
        self.assert_keeps_fields(run_cli_json(*self.AB_EXAMPLE),
                                 read_json('tests/fixtures/ab_report_v0.1.0.json'))

    def test_unconfirmed_independence_exits_with_an_error(self):
        status, stdout, stderr = run_cli('ab', '--a-success', 1, '--a-total', 10,
                                         '--b-success', 2, '--b-total', 10)
        self.assertEqual((status, stdout), (2, ''))
        self.assertIn('Confirm independent units', stderr)

    def test_missing_file_exits_with_an_error(self):
        status, stdout, stderr = run_cli('audit', ROOT / 'examples/no-such-file.csv')
        self.assertEqual((status, stdout), (2, ''))
        self.assertIn('Error:', stderr)


if __name__ == '__main__':
    unittest.main()
