"""SE-10: each implemented method has a permitted source and a worked example that the engine reproduces."""
import json
import re
import unittest
from urllib.parse import urlparse

from support import ROOT, engine
from statevidence import categorical, comparison, descriptive, distributions, inference_methods, proportions
from statevidence.exact_numbers import read_decimal
from statevidence.inference import infer_bytes, infer_without_file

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
    'numeric_summary': lambda values: [summary(values)['statistics'][name] for name in (
        'mean', 'median', 'sample_standard_deviation', 'population_standard_deviation')],
    'category_summary': lambda labels: [item['share'] for item in categorical.summarize_labels(labels)['frequencies']],
    'outlier_rule': lambda values: outlier_numbers(summary(values, records=range(2, len(values) + 2))['outliers']),
    'probability_distribution': lambda *arguments: [distributions.evaluate(*arguments)['result']],
    'one_sample_t_test': lambda values, null: t_numbers(
        inference_methods.one_mean(sample(values), null, 'two_sided', 0.05)),
    'welch_two_sample_t': lambda first, second, null: t_numbers(
        inference_methods.welch(sample(first), sample(second), null, 'two_sided', 0.05), degrees=True),
    'paired_t': lambda before, after: paired_report(before, after),
    'one_proportion_exact_test': lambda k, n, null: [
        inference_methods.one_proportion(k, n, null, 'greater', 0.05, 'exact')['p_value']],
    'one_proportion_score_test': lambda k, n, null: [
        inference_methods.one_proportion(k, n, null, 'two_sided', 0.05, 'score')[name]
        for name in ('statistic', 'p_value')],
    'bonferroni_adjustment': lambda *counts: [result['test']['adjusted_p_value'] for result in infer_without_file(
        analyses=[dict(method='one_proportion', successes=k, trials=n, null_value=null, test='exact',
                       independence_confirmed=True) for k, n, null in counts], adjustment='bonferroni')['results']],
}


def sample(values):
    return inference_methods.Sample.from_readings([read_decimal(str(value), 'decimal_point') for value in values])


def t_numbers(result, degrees=False):
    return [result['statistic'], *([result['degrees_of_freedom']] if degrees else []), result['p_value'],
            result['interval']['lower'], result['interval']['upper']]


def paired_report(before, after):
    """Through the whole report, so that the differences are taken record by record as in a file."""
    data = ('before,after\n' + ''.join(f'{x},{y}\n' for x, y in zip(before, after))).encode()
    result = infer_bytes(data, 'pairs.csv', roles={'before': 'measurement', 'after': 'measurement'},
                         disclosure_mode='standard_analytical',
                         analyses=[dict(method='paired_means', columns=['before', 'after'], null_value=0,
                                        independence_confirmed=True)])['results'][0]
    return [result['test']['statistic'], result['test']['p_value'], result['confidence_interval']['lower'],
            result['confidence_interval']['upper']]


def summary(values, records=None):
    return descriptive.summarize_numbers([read_decimal(str(value), 'decimal_point') for value in values], records)


def outlier_numbers(outliers):
    fences = outliers['fences']
    return [fences['lower_inner'], fences['upper_inner'], fences['lower_outer'], fences['upper_outer'],
            outliers['mild']['count'], outliers['extreme']['count'], *outliers['extreme']['records']]


class MethodsIndex(unittest.TestCase):
    def test_covers_exactly_the_implemented_methods(self):
        self.assertEqual({method['id'] for method in INDEX['methods']}, set(CALCULATIONS))

    def test_every_method_an_inference_result_names_has_its_entry(self):
        """A result's method id leads to its entry; an interval-only mean is described under the t test."""
        from statevidence.inference import REFERENCES
        self.assertEqual(set(REFERENCES) - {method['id'] for method in INDEX['methods']}, {'one_mean_t_interval'})

    def test_an_inference_result_cites_the_sections_of_its_entry(self):
        """The section and link a report gives are one of the sources its method's entry was checked against."""
        from statevidence.inference import BONFERRONI_REFERENCE, REFERENCES
        entries = {method['id']: method for method in INDEX['methods']}
        for method, references in [*REFERENCES.items(), ('bonferroni_adjustment', (BONFERRONI_REFERENCE,))]:
            sources = entries['one_sample_t_test' if method == 'one_mean_t_interval' else method]['sources']
            for _, section, url in references:
                with self.subTest(method=method, section=section):
                    self.assertIn((section, url), {(source['section'], source['url']) for source in sources})

    def test_engine_reproduces_every_worked_example(self):
        """The expected values come from exact arithmetic, NumPy 2.5.5, SciPy 1.17.0 and Statsmodels 0.14.6."""
        for method in INDEX['methods']:
            example = method['worked_example']
            actual = CALCULATIONS[method['id']](*example.get('counts', example.get('inputs')))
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
