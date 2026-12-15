"""SE-10: each implemented method has a permitted source and a worked example that the engine reproduces."""
import json
import re
import unittest
from urllib.parse import urlparse

from support import ROOT, engine
from statevidence import comparison, proportions

SKILL = ROOT / '.claude/skills/statistical-evidence'
INDEX = json.loads((SKILL / 'references/methods_index.json').read_text(encoding='utf-8'))
PERMITTED_HOSTS = {'www.itl.nist.gov', 'openintrostat.github.io', 'www.openintro.org', 'doi.org',
                   'api.crossref.org'}
CALCULATIONS = {
    'wilson_interval': lambda k, n: proportions.wilson(k, n),
    'newcombe_interval': lambda a, na, b, nb: proportions.newcombe(a, na, b, nb),
    'fisher_exact_test': lambda a, na, b, nb: [engine.fisher(a, na, b, nb)],
    'pooled_two_proportion_z_test': lambda a, na, b, nb: [
        proportions.pooled_z(a, na, b, nb), comparison.significance_test(a, na, b, nb)['two_sided_p']],
}


class MethodsIndex(unittest.TestCase):
    def test_covers_exactly_the_implemented_methods(self):
        self.assertEqual({method['id'] for method in INDEX['methods']}, set(CALCULATIONS))

    def test_engine_reproduces_every_worked_example(self):
        """The expected values come from SciPy 1.17.0 and Statsmodels 0.14.6."""
        for method in INDEX['methods']:
            example = method['worked_example']
            actual = CALCULATIONS[method['id']](*example['counts'])
            self.assertEqual(len(actual), len(example['expected']), method['id'])
            for value, expected in zip(actual, example['expected']):
                self.assertAlmostEqual(value, expected, places=12, msg=method['id'])

    def test_every_method_states_what_a_reader_needs(self):
        for method in INDEX['methods']:
            for field in ('name', 'use_when', 'do_not_use_when', 'assumptions', 'report_fields', 'sources'):
                self.assertTrue(method[field], f"{method['id']}: {field}")

    def test_every_source_has_terms_and_a_date(self):
        for method in INDEX['methods']:
            for source in method['sources']:
                self.assertRegex(source['checked'], r'^\d{4}-\d\d-\d\d$')
                self.assertTrue(source['licence'] and source['expected_text'])

    def test_only_permitted_hosts_are_indexed(self):
        for method in INDEX['methods']:
            for source in method['sources']:
                for link in (source['url'], source.get('check_url', source['url'])):
                    self.assertIn(urlparse(link).hostname, PERMITTED_HOSTS)


class AcademicSourcePolicy(unittest.TestCase):
    def test_openstax_links_appear_only_in_the_list_for_human_readers(self):
        for path in sorted(SKILL.rglob('*')):
            if path.suffix not in ('.md', '.json', '.py'):
                continue
            text = path.read_text(encoding='utf-8')
            if path.name == 'sources.md':
                text = text.split('## Sources for human readers only')[0]
            self.assertIsNone(re.search(r'openstax\.org', text, re.IGNORECASE), path.name)

    def test_skill_forbids_opening_openstax_books(self):
        self.assertIn('Never open or load the OpenStax books', (SKILL / 'SKILL.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
