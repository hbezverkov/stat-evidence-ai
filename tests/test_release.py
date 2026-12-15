"""SE-13: one version everywhere, and a skill folder that works on its own."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import DEMO_CSV, ROOT, run_cli
from statevidence import __version__

SKILL = ROOT / '.claude/skills/statistical-evidence'


class VersionIdentifiers(unittest.TestCase):
    def test_version_follows_semantic_versioning(self):
        self.assertRegex(__version__, r'^\d+\.\d+\.\d+(-rc\.\d+)?$')

    def test_skill_shows_the_engine_version(self):
        self.assertIn(f'version: "{__version__}"', (SKILL / 'SKILL.md').read_text(encoding='utf-8'))

    def test_newest_changelog_entry_is_this_version(self):
        changelog = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'^## \[([^\]]+)\]', changelog, re.MULTILINE), [__version__, '0.2.0-rc.2', '0.2.0-rc.1', '0.1.0'])

    def test_command_line_prints_the_version(self):
        status, output, _ = run_cli('--version')
        self.assertEqual((status, output.strip()), (0, f'StatEvidence AI {__version__}'))


class StandaloneSkillFolder(unittest.TestCase):
    def test_skill_folder_works_outside_the_repository(self):
        """-I also ignores the script's own folder, as some sandboxes do."""
        with tempfile.TemporaryDirectory() as elsewhere:
            copy = Path(elsewhere) / 'statistical-evidence'
            shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns('__pycache__'))
            run = subprocess.run([sys.executable, '-I', '-B', str(copy / 'scripts/analyze.py'), 'audit',
                                  str(DEMO_CSV)], cwd=elsewhere, capture_output=True, text=True,
                                 encoding='utf-8')
        self.assertEqual((run.returncode, run.stderr), (0, ''))
        self.assertEqual(json.loads(run.stdout)['rows'], 12)


if __name__ == '__main__':
    unittest.main()
