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

    def test_job_named_after_a_python_version_installs_that_version(self):
        """Until v0.2.0-rc.1 the cross-checks "on Python 3.12" installed 3.14."""
        jobs = re.split(r'\n(?=  [\w-]+:\n)', WORKFLOW)
        with_versions = [job for job in jobs if re.search(r'^        python: \[', job, re.MULTILINE)]
        self.assertEqual([re.match(r'\s*([\w-]+):', job).group(1) for job in with_versions],
                         ['unit-tests', 'validation', 'inference-validation'])
        for job in with_versions:
            self.assertEqual(re.findall(r'python-version: (.+)', job), ['${{ matrix.python }}'])

    def test_token_is_read_only(self):
        self.assertEqual(WORKFLOW.count('permissions:\n  contents: read\n'), WORKFLOW.count('permissions:'))
        self.assertEqual(WORKFLOW.count('permissions:'), WORKFLOW.count('\njobs:\n'))


if __name__ == '__main__':
    unittest.main()
