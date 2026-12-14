"""F-20: percentage points, percent change and ratio are three different figures."""
import unittest
from fractions import Fraction

from support import ROOT, engine, run_cli_json


def relative_effect(a, na, b, nb):
    return engine.compare(a, na, b, nb, independent_units=True)['relative_effect']


class RelativeEffect(unittest.TestCase):
    def test_ten_to_thirty_nine_percent(self):
        """In pilot case C11 Claude read relative_lift = 2.913 as "2.9 times"."""
        report = engine.compare(10, 100, 39, 100, independent_units=True)
        self.assertAlmostEqual(report['difference_percentage_points'], 29, places=12)
        self.assertEqual(report['relative_effect']['change_percent'], 290.0)
        self.assertEqual(report['relative_effect']['rate_ratio'], 3.9)
        self.assertIsNone(report['relative_effect']['undefined_reason'])

    def test_negative_change(self):
        effect = relative_effect(40, 100, 10, 100)
        self.assertEqual((effect['change_percent'], effect['rate_ratio']), (-75.0, 0.25))

    def test_equal_rates_in_unequal_arms(self):
        effect = relative_effect(1, 3, 2, 6)
        self.assertEqual((effect['change_percent'], effect['rate_ratio']), (0.0, 1.0))

    def test_rate_falls_to_zero(self):
        effect = relative_effect(5, 100, 0, 100)
        self.assertEqual((effect['change_percent'], effect['rate_ratio']), (-100.0, 0.0))

    def test_zero_baseline_is_undefined_and_says_why(self):
        for b in (0, 2):
            effect = relative_effect(0, 10, b, 10)
            self.assertIsNone(effect['change_percent'])
            self.assertIsNone(effect['rate_ratio'])
            self.assertIn('Arm A has no successes', effect['undefined_reason'])

    def test_very_small_baseline_is_exact(self):
        effect = relative_effect(1, 50_000_000, 3, 50_000_000)
        self.assertEqual((effect['change_percent'], effect['rate_ratio']), (200.0, 3.0))

    def test_agrees_with_exact_fractions(self):
        for a, na, b, nb in ((23, 2300, 90, 2300), (7, 9999, 3, 10001), (1, 7, 6, 7), (999, 1000, 1000, 1000)):
            ratio = Fraction(b, nb) / Fraction(a, na)
            effect = relative_effect(a, na, b, nb)
            self.assertEqual(effect['rate_ratio'], float(ratio))
            self.assertEqual(effect['change_percent'], float(100*(ratio - 1)))

    def test_few_baseline_successes_are_pointed_out(self):
        self.assertIn('9 successes', relative_effect(9, 1000, 18, 1000)['caution'])
        self.assertIn('1 success in arm A', relative_effect(1, 1000, 3, 1000)['caution'])
        self.assertIsNone(relative_effect(10, 1000, 20, 1000)['caution'])

    def test_meaning_and_missing_interval_are_stated(self):
        meaning = relative_effect(20, 100, 30, 100)['meaning']
        self.assertIn('ratio 2 means +100%', meaning)
        self.assertIn('No interval', meaning)

    def test_earlier_field_is_unchanged(self):
        report = engine.compare(20, 100, 30, 100, independent_units=True)
        self.assertAlmostEqual(report['relative_lift'], 0.5)

    def test_command_line_shows_it(self):
        report = run_cli_json('ab', '--a-success', 20, '--a-total', 100, '--b-success', 30, '--b-total', 100,
                              '--independent-units')
        self.assertEqual(report['relative_effect']['rate_ratio'], 1.5)


class Instructions(unittest.TestCase):
    def test_skill_and_method_notes_explain_the_three_figures(self):
        folder = ROOT / '.claude/skills/statistical-evidence'
        for name in ('SKILL.md', 'references/methods.md'):
            text = (folder / name).read_text(encoding='utf-8')
            for phrase in ('percentage points', 'change_percent', 'rate_ratio', '3.9 times', '290%'):
                self.assertIn(phrase, text, name)

    def test_skill_explains_both_confirmation_options(self):
        text = (ROOT / '.claude/skills/statistical-evidence/SKILL.md').read_text(encoding='utf-8')
        for phrase in ('--number-format', '--distinct-ids', 'ambiguous_number_format', 'ambiguous_ids'):
            self.assertIn(phrase, text)


if __name__ == '__main__':
    unittest.main()
