"""The skill text keeps the corrections from the installation test in claude.ai (UAT-01, UAT-02).

These tests read the instructions. Whether Claude follows them shows only in a chat.
"""
import re
import unittest

from support import ROOT

SKILL = ROOT / '.claude/skills/statistical-evidence'
STEPS = dict(re.findall(r'^(\d)\. (.+?)(?=^\d\. |^## )', (SKILL / 'SKILL.md').read_text(encoding='utf-8'),
                        re.MULTILINE | re.DOTALL))
# Answers and derived figures of installation test 2, the test in which both findings occurred.
ANSWERS_OF_TEST_2 = r'1[,.]?553|329[.,]9|1[,.]?187|4[.,]71'


class AskingTheUser(unittest.TestCase):
    def test_available_results_come_before_the_question(self):
        """UAT-01: the first reply was only a question and left out a rate that was available."""
        rule, reasons = STEPS['3'].split('- `duplicate_or_missing_ids`', 1)
        self.assertRegex(rule, r'[Ff]irst write every result that is not withheld')
        self.assertIn('Only then ask, in the same reply', rule)

    def test_rule_covers_clickable_questions(self):
        self.assertRegex(STEPS['3'], r'question form[^.]*never replaces')


class ClaimsAboutSummaries(unittest.TestCase):
    def test_change_of_a_summary_is_calculated(self):
        """UAT-02: a mean was said to change by the factor by which single values change."""
        self.assertRegex(STEPS['7'], r'how a total, mean, median, rate or difference[^.]*changes[^.]*calculate')
        self.assertIn('Never infer it from how single values change', STEPS['7'])

    def test_rule_stands_where_claude_explains_a_withheld_result(self):
        """With the rule in step 7 only, a reply still said that the average could be off by a factor of 1,000."""
        self.assertRegex(STEPS['3'], r'Do not say how much the withheld result could change[^.]*unless you have calculated')

    def test_method_notes_do_not_invite_the_error(self):
        notes = (SKILL / 'references/methods.md').read_text(encoding='utf-8')
        self.assertNotIn('a wrong reading is off by a factor of 1,000', notes)
        self.assertIn('How far the mean or median moves depends on the other amounts', notes)


class NoTestAnswers(unittest.TestCase):
    def test_skill_does_not_contain_the_answers_of_the_failed_test(self):
        for path in sorted(SKILL.rglob('*')):
            if path.suffix in {'.md', '.json', '.py'}:
                with self.subTest(file=path.name):
                    self.assertNotRegex(path.read_text(encoding='utf-8'), ANSWERS_OF_TEST_2)


if __name__ == '__main__':
    unittest.main()
