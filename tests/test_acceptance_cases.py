"""The expected figures of the installation test are the ones the calculator gives."""
import json
import re
import unittest

from support import ROOT, run_cli

FOLDER = ROOT / 'evaluation/acceptance-v0.2.0'
DOCUMENT = (FOLDER / 'README.md').read_text(encoding='utf-8')


def report(*arguments):
    status, output, _ = run_cli(*arguments)
    assert status == 0, output
    return json.loads(output)


def audit(name, *options):
    return report('audit', str(FOLDER / name), *options)


def ab(a_success, b_success, units):
    return report('ab', '--a-success', str(a_success), '--a-total', str(units), '--b-success', str(b_success),
                  '--b-total', str(units), '--independent-units')


def percent(interval):
    return [round(100 * bound, 1) for bound in interval]


class ExpectedFigures(unittest.TestCase):
    def assert_documented(self, *texts):
        for text in texts:
            self.assertIn(text, DOCUMENT)

    def test_1_campaign(self):
        result = audit('1-campaign.csv')
        overall = result['overall']
        self.assertEqual((overall['yes'], overall['no'], overall['unknown'], overall['known_denominator']), (8, 10, 2, 18))
        self.assertEqual(percent(overall['observed_rate_wilson_95']), [24.6, 66.3])
        self.assertEqual(overall['all_row_rate_bounds'], [0.4, 0.5])
        amounts = result['observed_amounts']
        self.assertEqual((amounts['n'], round(amounts['mean'], 2), amounts['median']), (13, 69.23, 64.25))
        self.assert_documented('8/18 = 44.4%', '24.6% to 66.3%', '40% to 50%', '69.23 and 64.25, from 13 amounts')

    def test_2_amounts(self):
        first, answered = audit('2-amounts.csv'), audit('2-amounts.csv', '--number-format', 'decimal_comma')
        self.assertIsNone(first['observed_amounts']['mean'])
        self.assertEqual(first['amount_parsing']['ambiguous_records'], 5)
        self.assertEqual(first['overall']['observed_rate'], 3 / 8)
        self.assertEqual(answered['observed_amounts'], {'n': 8, 'mean': 1553.75, 'median': 1187.5})
        wrong = audit('2-amounts.csv', '--number-format', 'decimal_point')
        self.assertEqual(round(wrong['observed_amounts']['mean'] + 1e-9, 2), 329.98)
        self.assert_documented('3/8 = 37.5%', '5 of 8 amounts', '1,553.75', '1,187.50', '329.98')

    def test_3_customers(self):
        first = audit('3-customers.csv')
        answered = audit('3-customers.csv', '--distinct-ids', 'letter_case,leading_zeros')
        self.assertIsNone(first['overall'])
        self.assertEqual([group['records'] for group in first['customer_ids']['examples']], [[2, 3], [6, 7]])
        self.assertEqual((answered['overall']['yes'], answered['overall']['known_denominator']), (4, 10))
        self.assertEqual(percent(answered['overall']['observed_rate_wilson_95']), [16.8, 68.7])
        self.assert_documented('4/10 = 40%', '(records 2 and 3)', '(records 6 and 7)', '16.8% to 68.7%')

    def test_4_large_ab_test(self):
        result = ab(2400, 2610, 50000)
        self.assertEqual([round(bound, 2) for bound in result['difference_ci_95_percentage_points']], [0.15, 0.69])
        self.assertEqual(result['significance_test']['method'], 'pooled_two_proportion_z')
        self.assertEqual(round(result['significance_test']['two_sided_p'], 4), 0.0023)
        self.assert_documented('A 4.80%, B 5.22%', '+0.42 percentage points', '+0.15 to +0.69', 'p = 0.0023')

    def test_5_relative_lift(self):
        result = ab(20, 62, 400)
        effect = result['relative_effect']
        self.assertEqual((result['difference_percentage_points'], effect['change_percent'], effect['rate_ratio']),
                         (10.5, 210.0, 3.1))
        self.assertEqual([round(bound, 1) for bound in result['difference_ci_95_percentage_points']], [6.4, 14.7])
        self.assertEqual(round(result['fisher_two_sided_p'], 7), 1.1e-06)
        self.assert_documented('+10.5 percentage points', '+6.4 to +14.7', '+210%', '3.1 times', 'p = 0.0000011')


class RetestAndResults(unittest.TestCase):
    """The figures in results.md and retest.md, and the criteria of the repeated tests."""

    def setUp(self):
        self.retest = (FOLDER / 'retest.md').read_text(encoding='utf-8')
        self.results = (FOLDER / 'results.md').read_text(encoding='utf-8')

    def both_readings(self, name):
        point, comma = (audit(name, '--number-format', mark)['observed_amounts'] for mark in ('decimal_point', 'decimal_comma'))
        return point, comma

    def test_original_criteria_are_repeated_unchanged(self):
        for number in (2, 3):
            section = DOCUMENT.split(f'## Test {number}: ')[1].split('\n## ')[0]
            criteria = re.findall(r'^- \[ \] (.+)$', section, re.MULTILINE)
            self.assertGreaterEqual(len(criteria), 3)
            for criterion in criteria:
                with self.subTest(test=number, criterion=criterion):
                    self.assertIn(f'- [ ] {criterion}', self.retest)

    def test_change_of_the_summary_in_test_2(self):
        point, comma = self.both_readings('2-amounts.csv')
        self.assertEqual(round(comma['mean'] / point['mean'], 2), 4.71)
        self.assertEqual((point['median'], round(comma['median'] / point['median'])), (2.775, 428))
        self.assertIn('a factor of about 4.71', self.retest)
        self.assertIn('2.775, a factor of about 428', self.retest)

    def test_files_of_the_developer_check(self):
        for name, text in (('d', '741.44 and 325.19, a factor of 2.28'), ('e', '4,007.14 and 139.59, a factor of 28.7')):
            means = sorted((reading['mean'] for reading in self.both_readings(f'developer-check/{name}.csv')), reverse=True)
            self.assertIsNone(audit(f'developer-check/{name}.csv')['observed_amounts']['mean'])
            digits = len(text.rsplit('.', 1)[1])
            self.assertEqual(f'{means[0]:,.2f} and {means[1]:,.2f}, a factor of {means[0] / means[1]:.{digits}f}', text)
            self.assertIn(text, self.results)

    def test_unknown_outcomes_in_the_developer_check(self):
        overall = audit('developer-check/f.csv')['overall']
        self.assertEqual((overall['yes'], overall['known_denominator'], overall['all_row_rate_bounds'][1]), (5, 9, 8 / 12))
        self.assertIn('5/9 = 55.6%, then 8/12 = 66.7%: +11.1 percentage points', self.results)


if __name__ == '__main__':
    unittest.main()
