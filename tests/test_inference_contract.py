"""V3-R-23 and E9 of M3: the versioned contract of the inference report and of the disclosure object.

Reports of many requests, fixed and random, are checked against the schemas with a validator that does not
come from the engine, and the schemas' lists of codes are checked against the engine's.
"""
import random
import unittest

from json_schema_subset import errors, load
from support import ROOT
from statevidence import disclosure, inference
from statevidence.inference import infer_bytes, infer_without_file

SCHEMAS = ROOT / '.claude/skills/statistical-evidence/scripts/statevidence/schemas'
INFERENCE, DISCLOSURE = load(SCHEMAS, 'inference-1.0.0.schema.json'), load(SCHEMAS, 'disclosure-1.0.0.schema.json')
ROLES = {'value': 'measurement', 'other': 'measurement', 'group': 'category'}
NUMBERS = ('1', '2', '2', '3.5', '-4', '10', '0.001', '1e3', '250', '', ' ', 'NA', '7%', '$5', 'x', '12.0', '3')
LABELS = ('a', 'b', 'b ', 'A', '', 'c')


def schema_errors(report):
    return errors(report, INFERENCE, SCHEMAS)


def random_table(generator):
    lines = ['id,value,other,group'] + [
        f'{number},{generator.choice(NUMBERS)},{generator.choice(NUMBERS)},{generator.choice(LABELS)}'
        for number in range(1, generator.randrange(0, 40))]
    return ('\n'.join(lines) + '\n').encode()


def random_analysis(generator, with_file):
    common = dict(alternative=generator.choice(inference.methods.ALTERNATIVES),
                  independence_confirmed=generator.random() < 0.8, outliers_reviewed=generator.random() < 0.5)
    if generator.random() < 0.3:
        common['smallest_important_difference'] = generator.choice((0, 0.5, 3))
    method = generator.choice(list(inference.SOURCES))
    if method == 'one_proportion':
        trials = generator.choice((0, 1, 12, 200, 20_000))
        return dict(common, method=method, successes=generator.randrange(0, trials + 1), trials=trials,
                    null_value=generator.choice((None, 0.1, 0.5, 0.999)),
                    test=generator.choice(inference.methods.TESTS))
    common['null_value'] = generator.choice((None, 0, 2.5, -1e6))
    if with_file and generator.random() < 0.7:
        data = dict(one_mean=dict(column='value'), two_means=dict(column='value', group_column='group',
                                                                  groups=generator.sample(['a', 'b', 'A', 'z'], 2)),
                    paired_means=dict(columns=['value', 'other']))[method]
    else:
        def summary():
            return dict(n=generator.choice((0, 1, 2, 9, 30)), mean=generator.uniform(-5, 5),
                        standard_deviation=generator.choice((0, 0.1, 2.0)))
        data = dict(summaries=[summary(), summary()]) if method == 'two_means' else dict(summary=summary())
    return dict(common, method=method, **data)


def random_options(generator):
    mode = generator.choice(disclosure.MODES)
    options = dict(significance_level=generator.choice((0.001, 0.05, 0.5)),
                   adjustment=generator.choice(inference.ADJUSTMENTS), disclosure_mode=mode,
                   disclosure_threshold=generator.choice((10, 12)))
    if mode != 'privacy_preserving' and generator.random() < 0.5:
        options['authorized_label_columns'] = ['group']
    return options


class Vocabulary(unittest.TestCase):
    def test_the_inference_schema_lists_the_codes_the_engine_uses(self):
        fields, definitions = INFERENCE['properties'], INFERENCE['$defs']
        self.assertEqual(fields['contract_version']['const'], inference.CONTRACT_VERSION)
        self.assertEqual(INFERENCE['$id'].rsplit(':', 1)[1], inference.CONTRACT_VERSION)
        self.assertEqual(fields['status']['enum'], list(inference.STATUS_MEANINGS))
        self.assertEqual((fields['scope']['const'], fields['limitations']['const'], fields['conventions']['const']),
                         (inference.SCOPE, list(inference.LIMITATIONS), inference.CONVENTIONS))
        result = definitions['result']['properties']
        self.assertEqual(result['method']['enum'], list(inference.NAMES))
        self.assertEqual(sorted(inference.NAMES), sorted(inference.RATIONALES))
        self.assertEqual(sorted(inference.NAMES), sorted(inference.REFERENCES))
        self.assertEqual(sorted(inference.NAMES), sorted(inference.METHOD_LIMITATIONS))
        self.assertEqual(result['reason']['anyOf'][1]['enum'], sorted(inference.RESOLUTIONS))
        decision = fields['required_decisions']['items']['properties']['reason']['enum']
        self.assertEqual(decision, sorted(inference.DECISION_REASONS))
        self.assertTrue(set(inference.DECISION_REASONS) <= set(inference.RESOLUTIONS) | set(
            inference.exploration.RESOLUTIONS))
        self.assertEqual(definitions['assumption']['properties']['status']['enum'], list(inference.ASSUMPTION_STATUSES))
        self.assertEqual(definitions['interpretation']['properties']['conclusion']['enum'], list(inference.STATISTICAL))

    def test_the_disclosure_schema_lists_the_codes_the_engine_uses(self):
        fields = DISCLOSURE['properties']
        self.assertEqual(fields['mode']['enum'], list(disclosure.MODES))
        self.assertEqual(fields['threshold']['minimum'], disclosure.DEFAULT_THRESHOLD)
        self.assertEqual(fields['limitations']['const'], list(disclosure.LIMITATIONS))
        withheld = fields['withheld']['items']['properties']
        self.assertEqual((withheld['reason']['enum'], withheld['item']['enum']),
                         (list(disclosure.REASONS), list(disclosure.ITEMS)))

    def test_every_reference_is_a_page_of_a_permitted_source(self):
        for sources in (*inference.REFERENCES.values(), (inference.BONFERRONI_REFERENCE,)):
            for title, _, url in sources:
                self.assertIn(title, (inference.NIST, inference.IMS))
                self.assertTrue(url.startswith(('https://www.itl.nist.gov/div898/handbook/',
                                                'https://openintrostat.github.io/ims/')), url)


class Reports(unittest.TestCase):
    def test_reports_of_fixed_requests_match_the_schema(self):
        table = random_table(random.Random(0))
        cases = [
            infer_without_file(analyses=[dict(method='one_proportion', successes=26, trials=200, null_value=0.1,
                                              test='score', independence_confirmed=True)]),
            infer_bytes(b'\x00\x01', 'x.csv', analyses=[dict(method='one_mean', column='value')], roles=ROLES),
            infer_bytes(table, 'x.csv', analyses=[dict(method='one_mean', column='value', null_value=1)], roles=ROLES,
                        missing_codes={'value': ['NA']}, disclosure_mode='detailed_local'),
        ]
        for report in cases:
            with self.subTest(status=report['status']):
                self.assertEqual(schema_errors(report), [])

    def test_reports_of_random_requests_match_the_schema(self):
        generator = random.Random(20261216)
        statuses = set()
        for _ in range(250):
            with_file = generator.random() < 0.6
            analyses = [random_analysis(generator, with_file) for _ in range(generator.randrange(1, 4))]
            options = random_options(generator)
            try:
                if with_file and any(inference.Requested(1, given).source == 'file' for given in analyses):
                    report = infer_bytes(random_table(generator), 'r.csv', analyses=analyses, roles=ROLES,
                                         missing_codes={'value': ['NA']} if generator.random() < 0.5 else None,
                                         **options)
                else:
                    report = infer_without_file(analyses=analyses, **options)
            except ValueError:
                continue  # a request the engine refuses, such as a null proportion of 0.999 with 1 trial
            statuses |= {result['status'] for result in report['results']}
            self.assertEqual(schema_errors(report), [], analyses)
        self.assertEqual(statuses, {'reported', 'decision_required', 'not_computable', 'withheld'})


if __name__ == '__main__':
    unittest.main()
