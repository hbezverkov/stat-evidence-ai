"""The v0.3.0 planning records stay in step with the code they describe."""
import re
import unittest

from support import ROOT
from statevidence.amounts import NUMBER_FORMATS
from statevidence.cell_values import DATE_ORDERS
from statevidence.data_quality import LIMITS
from statevidence.delimited_table import DELIMITERS
from statevidence.input_file import DECLARABLE_ENCODINGS
from statevidence.quality_findings import FINDINGS, REJECTIONS

PLANNING = ROOT / 'docs' / 'v0.3.0'
ATTRIBUTES = ['User problem', 'Existing functionality', 'Proposed functionality', 'Required inputs',
              'Expected outputs', 'Assumptions', 'Applicable reference', 'Dependencies', 'Edge cases',
              'Failure modes', 'Independent verification', 'Product priority', 'Implementation complexity',
              'Commercial relevance']


def table_rows(text, heading):
    """Return the cells of each body row of the first table after a heading."""
    section = text.split(f'\n{heading}\n', 1)[1].split('\n## ', 1)[0]
    rows = [line for line in section.splitlines() if line.startswith('|')]
    return [[cell.strip() for cell in row.strip('|').split('|')] for row in rows[2:]]


class CapabilityMatrix(unittest.TestCase):
    def setUp(self):
        self.text = (PLANNING / 'capability-matrix.md').read_text(encoding='utf-8')

    def test_each_of_the_30_capabilities_has_the_14_attributes_in_order(self):
        sections = re.split(r'\n## (C-\d\d) ', self.text)[1:]
        self.assertEqual(sections[::2], [f'C-{number:02d}' for number in range(1, 31)])
        for name, body in zip(sections[::2], sections[1::2]):
            with self.subTest(capability=name):
                rows = [line.split('|')[1].strip() for line in body.splitlines() if line.startswith('| ')]
                self.assertEqual(rows[1:], ATTRIBUTES)

    def test_the_summary_lists_every_capability_once(self):
        listed = [row[0] for row in table_rows(self.text, '## Summary and recommended scope')]
        self.assertEqual(listed, [f'C-{number:02d}' for number in range(1, 31)])


class DataQualityReport(unittest.TestCase):
    def setUp(self):
        self.text = (PLANNING / 'data-quality-report.md').read_text(encoding='utf-8')

    def test_every_finding_is_documented_with_its_severity(self):
        documented = {row[0].strip('`'): row[1] for row in table_rows(self.text, '## Findings')}
        self.assertEqual(documented, {code: severity for code, (severity, *_) in FINDINGS.items()})

    def test_every_rejection_is_documented(self):
        documented = [code for row in table_rows(self.text, '## Rejections')
                      for code in re.findall(r'`(\w+)`', row[0])]
        self.assertEqual(sorted(documented), sorted(REJECTIONS))

    def test_the_documented_options_are_the_accepted_ones(self):
        options = {row[0]: row[1] for row in table_rows(self.text, '## Record the user\'s decisions')}
        for option, accepted in (('--encoding', DECLARABLE_ENCODINGS), ('--delimiter', tuple(DELIMITERS)),
                                 ('--number-format', NUMBER_FORMATS), ('--date-order', DATE_ORDERS)):
            with self.subTest(option=option):
                self.assertEqual(re.findall(r'`([^`]+)`', options[f'`{option}`']), list(accepted))

    def test_the_documented_limits_are_the_defaults(self):
        limits = {row[0].strip('`'): row[1] for row in table_rows(self.text, '## Limits')}
        for name, value in LIMITS._asdict().items():
            with self.subTest(limit=name):
                number, *unit = limits[name].replace(',', '').split()
                self.assertEqual(int(number) * (1024 * 1024 if unit == ['MiB'] else 1), value)


if __name__ == '__main__':
    unittest.main()
