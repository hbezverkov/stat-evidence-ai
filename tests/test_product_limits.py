"""The accepted limits of v0.2.0 are stated where a user or Claude reads them."""
import re
import unittest

from support import ROOT

SKILL_TEXT = (ROOT / '.claude/skills/statistical-evidence/SKILL.md').read_text(encoding='utf-8')
README = (ROOT / 'README.md').read_text(encoding='utf-8')
ACCEPTED_LIMITS = {
    'one currency': r'amounts[^.]*\bone currency',
    'same customer under different IDs': r'different IDs[^.]*same customer',
    'interpretation can be wrong': r'correct (calculation|number)s?[^.]*not[^.]*interpretation',
    'no substitute for a statistician': r'not a substitute for[^.]*professional statistical review[^.]*high-stakes',
    'implemented methods only': r'only[^.]*implemented and verified methods',
}
# claude.ai accepts at most 200 characters (support article 12512198, read on 2026-12-14).
LONGEST_DESCRIPTION = 200


class AcceptedLimits(unittest.TestCase):
    def assert_states_every_limit(self, text):
        for limit, pattern in ACCEPTED_LIMITS.items():
            with self.subTest(limit=limit):
                self.assertRegex(re.sub(r'[\s*]+', ' ', text), re.compile(pattern, re.IGNORECASE))

    def test_skill_tells_claude_every_limit(self):
        self.assert_states_every_limit(SKILL_TEXT)

    def test_readme_tells_the_user_every_limit(self):
        self.assert_states_every_limit(README)


class MeaningOfThePValue(unittest.TestCase):
    def test_skill_rules_out_the_common_misreading(self):
        """Claude wrote 'very unlikely to be chance' in every rehearsal that had a p-value."""
        self.assertIn('A p-value is not the probability that the result is due to chance', SKILL_TEXT)


class SkillDescription(unittest.TestCase):
    def test_description_is_short_enough_for_the_upload(self):
        description = re.search(r'^description: (.+)$', SKILL_TEXT, re.MULTILINE).group(1)
        self.assertLessEqual(len(description), LONGEST_DESCRIPTION)


if __name__ == '__main__':
    unittest.main()
