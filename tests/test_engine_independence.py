"""The engine runs without an AI service, a network connection or any package beyond the standard library.

Architecture principle 2 and ADR-01 of v0.3.0. Imports are read from the source, so a module that
is not imported by any test is checked too.
"""
import ast
import sys
import unittest

from support import ROOT

SCRIPTS = ROOT / '.claude/skills/statistical-evidence/scripts'
NETWORK_MODULES = {'socket', 'ssl', 'http', 'urllib', 'ftplib', 'smtplib', 'imaplib', 'poplib', 'xmlrpc',
                   'asyncio', 'telnetlib', 'webbrowser', 'socketserver', 'wsgiref', 'mailbox'}


def imported_modules(path):
    """The top-level names of absolute imports. Relative imports stay inside the package."""
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.Import):
            yield from (alias.name.partition('.')[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            yield node.module.partition('.')[0]


class EngineIndependence(unittest.TestCase):
    def setUp(self):
        self.modules = sorted(SCRIPTS.rglob('*.py'))
        self.assertGreater(len(self.modules), 15)

    def test_only_the_standard_library_and_the_engine_are_imported(self):
        for path in self.modules:
            outside = set(imported_modules(path)) - set(sys.stdlib_module_names) - {'statevidence'}
            self.assertEqual(outside, set(), path.name)

    def test_no_networking_module_is_imported(self):
        for path in self.modules:
            self.assertEqual(set(imported_modules(path)) & NETWORK_MODULES, set(), path.name)


if __name__ == '__main__':
    unittest.main()
