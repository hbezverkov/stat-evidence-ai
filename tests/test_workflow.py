"""The CI files keep the properties the release criteria rely on (standard library only)."""
import re
import unittest

from support import ROOT

WORKFLOW = '\n'.join(path.read_text(encoding='utf-8')
                     for path in sorted((ROOT / '.github/workflows').glob('*.yml')))


class WorkflowFile(unittest.TestCase):
    def test_one_line_commands_contain_no_yaml_mapping(self):
        """'run: pip --only-binary=:all: -r x' is invalid YAML; such a command needs 'run: |'."""
        for command in re.findall(r'run: (?!\|)(.+)', WORKFLOW):
            self.assertNotRegex(command, r':(\s|$)')

    def test_actions_are_pinned_by_commit(self):
        actions = re.findall(r'uses: (\S+)', WORKFLOW)
        self.assertTrue(actions)
        for action in actions:
            self.assertRegex(action, r'^[\w-]+/[\w-]+@[0-9a-f]{40}$')

    def test_token_is_read_only(self):
        self.assertEqual(WORKFLOW.count('permissions:\n  contents: read\n'), WORKFLOW.count('permissions:'))
        self.assertEqual(WORKFLOW.count('permissions:'), WORKFLOW.count('\njobs:\n'))


if __name__ == '__main__':
    unittest.main()
