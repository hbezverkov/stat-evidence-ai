"""The sharded mutation run counts every mutant exactly once, or refuses to count (D-102).

docs/validation/mutation_shards.py lists the mutants, splits them into shards that run on
separate CI runners, and aggregates the shards' results. These tests need neither Cosmic Ray
nor a mutation run: they check the partition and every refusal of the aggregation on small
inventories, and that the aggregation counts exactly as run_mutation_tests.py does.
"""
import copy
import io
import json
import re
import sys
import tempfile
import unittest
from unittest import mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from support import ROOT

sys.path.insert(0, str(ROOT / 'docs/validation'))
import mutation_shards as shards  # noqa: E402
import run_mutation_tests as runner  # noqa: E402

ENGINE = '.claude/skills/statistical-evidence/scripts/statevidence/'
WORKFLOW = (ROOT / '.github/workflows/tests.yml').read_text(encoding='utf-8')


def identifiers(files=('alpha.py', 'beta.py', 'gamma.py'), per_file=5):
    return [runner.mutant_id(ENGINE + name, 'core/NumberReplacer', occurrence)
            for name in files for occurrence in range(per_file)]


def inventory_of(names):
    return shards.build_inventory(names, commit='c' * 40, files='f' * 64)


def result(identifier, outcome='killed', timed_out=False):
    module, operator, occurrence = identifier.split('|')
    return {'id': identifier, 'file': Path(module).name, 'line': int(occurrence) + 1,
            'operator': operator.removeprefix('core/'), 'occurrence': int(occurrence), 'outcome': outcome,
            'timed_out': timed_out, 'original': f'x = {occurrence}', 'mutant': f'x = {int(occurrence) + 1}'}


def shard_records(inventory, count, outcome_of=lambda identifier: 'killed'):
    return [{'format': shards.SHARD_FORMAT, 'commit': inventory['commit'],
             'source_digest': inventory['source_digest'], 'inventory_digest': inventory['inventory_digest'],
             'shard': index, 'shards': count, 'workers': 4, 'started_utc': '2026-12-16T00:00:00+00:00',
             'seconds': 60.0 + index, 'memory': {'largest_process_gib': 0.8},
             'results': [result(i, outcome_of(i)) for i in shards.partition(inventory['identifiers'], index, count)]}
            for index in range(count)]


# What a run measures, apart from how and where its shards ran.
COUNTED = ('mutants', 'killed', 'survived', 'documented_equivalent', 'killed_by_timeout', 'raw_score_percent',
           'score_without_equivalents_percent', 'by_file', 'stale_explanations')
EXPLAINED = [{'file': 'alpha.py', 'original': 'x = 1', 'mutant': 'x = 2', 'reason': 'Unused.',
              'category': 'equivalent'}]


def survives_alpha_1(identifier):
    return 'survived' if identifier.endswith('alpha.py|core/NumberReplacer|1') else 'killed'


class Partition(unittest.TestCase):
    def test_shards_are_disjoint_and_together_hold_every_mutant(self):
        names = identifiers(per_file=37)
        for count in range(1, 8):
            with self.subTest(count=count):
                parts = [shards.partition(names, index, count) for index in range(count)]
                flat = [name for part in parts for name in part]
                self.assertEqual(sorted(flat), sorted(names))
                self.assertEqual(len(flat), len(set(flat)))
                self.assertLessEqual(max(map(len, parts)) - min(map(len, parts)), 1)

    def test_every_shard_has_mutants_of_every_module(self):
        names = identifiers(per_file=20)
        for index in range(4):
            files = {name.split('|')[0] for name in shards.partition(names, index, 4)}
            self.assertEqual(len(files), 3)

    def test_the_same_inventory_always_gives_the_same_shards(self):
        names = identifiers()
        self.assertEqual(shards.partition(names, 2, 4), shards.partition(list(names), 2, 4))

    def test_a_shard_that_does_not_exist_is_refused(self):
        for index, count in ((0, 0), (4, 4), (-1, 4), (0, -1), (True, 4), (0, 4.0)):
            with self.subTest(index=index, count=count), self.assertRaises(ValueError):
                shards.partition(identifiers(), index, count)


class Inventory(unittest.TestCase):
    def test_is_in_canonical_order_with_occurrences_as_numbers(self):
        names = [runner.mutant_id(ENGINE + 'a.py', 'core/X', n) for n in (10, 2, 1)]
        self.assertEqual([n.rsplit('|', 1)[1] for n in inventory_of(names)['identifiers']], ['1', '2', '10'])

    def test_a_mutant_named_twice_is_refused(self):
        with self.assertRaises(shards.AggregationError):
            inventory_of(identifiers() + identifiers()[:1])

    def test_a_changed_list_no_longer_matches_its_digest(self):
        inventory = inventory_of(identifiers())
        inventory['identifiers'] = inventory['identifiers'][1:]
        self.assertTrue(shards.inventory_problems(inventory))

    def test_another_time_limit_or_test_command_is_refused(self):
        for name, value in (('timeout_seconds', 60), ('test_command', '-m unittest tests.test_cli')):
            with self.subTest(name=name):
                inventory = inventory_of(identifiers())
                inventory[name] = value
                self.assertTrue(shards.inventory_problems(inventory))

    def test_the_digest_covers_the_measured_files_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in (runner.SCRIPTS + '/statevidence/a.py', 'tests/test_a.py', 'README.md'):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text('x = 1\n', encoding='utf-8')
            before = shards.source_digest(root)
            (root / 'README.md').write_text('changed\n', encoding='utf-8')
            (root / 'tests/__pycache__').mkdir()
            (root / 'tests/__pycache__/test_a.pyc').write_bytes(b'cache')
            self.assertEqual(shards.source_digest(root), before)
            (root / 'tests/test_a.py').write_text('x = 2\n', encoding='utf-8')
            self.assertNotEqual(shards.source_digest(root), before)


class Aggregation(unittest.TestCase):
    def setUp(self):
        self.inventory = inventory_of(identifiers())
        self.records = shard_records(self.inventory, 4, survives_alpha_1)

    def refused(self, records, count=4, explained=EXPLAINED, inventory=None):
        with self.assertRaises(shards.AggregationError) as caught:
            shards.aggregate(inventory or self.inventory, records, count, explained)
        return '\n'.join(caught.exception.problems)

    def test_counts_exactly_as_one_run_on_one_machine(self):
        summary = shards.aggregate(self.inventory, self.records, 4, EXPLAINED)
        union = [r for record in self.records for r in record['results']]
        expected = runner.summarize(sorted(union, key=lambda r: r['id']), EXPLAINED)
        for name in COUNTED:
            self.assertEqual(summary[name], expected[name], name)
        self.assertEqual((summary['mutants'], summary['survived'], summary['documented_equivalent']), (15, 1, 1))

    def test_six_shards_count_exactly_as_four_and_as_one(self):
        """D-127 changes how the inventory is divided, never what is counted."""
        def counted(count):
            records = shard_records(self.inventory, count, survives_alpha_1)
            summary = shards.aggregate(self.inventory, records, count, EXPLAINED)
            return {name: summary[name] for name in COUNTED}
        self.assertEqual(counted(6), counted(4))
        self.assertEqual(counted(6), counted(1))

    def test_the_results_of_a_four_shard_run_are_refused_as_a_six_shard_run(self):
        self.assertIn('shard 0 was run as one of 4 shards, not 6', self.refused(self.records, count=6))

    def test_a_six_shard_run_without_its_last_two_shards_is_refused(self):
        problems = self.refused(shard_records(self.inventory, 6, survives_alpha_1)[:4], count=6)
        self.assertIn('shard 4 is missing', problems)
        self.assertIn('shard 5 is missing', problems)

    def test_the_order_of_the_shard_files_does_not_matter(self):
        self.assertEqual(shards.aggregate(self.inventory, self.records[::-1], 4, EXPLAINED),
                         shards.aggregate(self.inventory, self.records, 4, EXPLAINED))

    def test_reports_each_shard_with_its_run_time_and_memory(self):
        run = shards.aggregate(self.inventory, self.records, 4, EXPLAINED)['run']
        self.assertEqual([(s['shard'], s['mutants'], s['seconds']) for s in run['shards']],
                         [(0, 4, 60.0), (1, 4, 61.0), (2, 4, 62.0), (3, 3, 63.0)])
        self.assertEqual(run['shards'][0]['memory'], {'largest_process_gib': 0.8})

    def test_timeouts_are_counted_as_kills_and_apart(self):
        self.records[0]['results'][0]['timed_out'] = True
        self.assertEqual(shards.aggregate(self.inventory, self.records, 4, EXPLAINED)['killed_by_timeout'], 1)

    def test_a_missing_shard_is_refused(self):
        self.assertIn('shard 2 is missing', self.refused(self.records[:2] + self.records[3:]))

    def test_a_shard_present_twice_is_refused(self):
        self.assertIn('shard 1 is present twice', self.refused(self.records + [copy.deepcopy(self.records[1])]))

    def test_an_incomplete_shard_is_refused(self):
        del self.records[3]['results'][-1]
        problems = self.refused(self.records)
        self.assertIn('shard 3 is incomplete: 1 of its mutants have no result', problems)
        self.assertIn('1 of the 15 mutants of the inventory have no result', problems)

    def test_a_duplicate_result_is_refused(self):
        self.records[0]['results'].append(copy.deepcopy(self.records[0]['results'][0]))
        self.assertIn('has more than one result', self.refused(self.records))

    def test_a_result_for_another_shards_mutant_is_refused(self):
        self.records[0]['results'].append(copy.deepcopy(self.records[1]['results'][0]))
        problems = self.refused(self.records)
        self.assertIn('shard 0 has a result for a mutant of shard 1', problems)
        self.assertIn('has more than one result', problems)

    def test_an_unexpected_mutant_is_refused(self):
        self.records[2]['results'].append(result(runner.mutant_id(ENGINE + 'delta.py', 'core/AddNot', 0)))
        self.assertIn('a mutant the inventory does not list', self.refused(self.records))

    def test_malformed_results_are_refused(self):
        changes = {'line': '7', 'timed_out': 0, 'occurrence': True, 'outcome': None, 'id': 7}
        for name, value in changes.items():
            with self.subTest(name=name):
                records = copy.deepcopy(self.records)
                records[1]['results'][0][name] = value
                self.assertIn(f'missing or malformed {name}', self.refused(records))
        records = copy.deepcopy(self.records)
        del records[1]['results'][0]['mutant']
        self.assertIn('missing or malformed mutant', self.refused(records))

    def test_an_unknown_outcome_or_a_surviving_timeout_is_refused(self):
        self.records[0]['results'][0]['outcome'] = 'skipped'
        self.records[0]['results'][1].update(outcome='survived', timed_out=True)
        problems = self.refused(self.records)
        self.assertIn("unknown outcome 'skipped'", problems)
        self.assertIn('timed out but is not counted as killed', problems)

    def test_a_result_that_names_another_file_is_refused(self):
        self.records[0]['results'][0]['file'] = 'beta.py'
        self.assertIn('names another file or occurrence', self.refused(self.records))

    def test_malformed_shard_files_are_refused(self):
        for broken in ({'format': 'other'}, [], {**self.records[0], 'results': 'none'},
                       {**self.records[0], 'shard': '0'}, {**self.records[0], 'seconds': float('nan')}):
            with self.subTest(broken=str(broken)[:60]):
                self.refused([broken] + self.records[1:])

    def test_files_of_another_commit_files_or_inventory_are_refused(self):
        for name in ('commit', 'source_digest', 'inventory_digest'):
            with self.subTest(name=name):
                records = copy.deepcopy(self.records)
                records[2][name] = 'd' * 64
                self.assertIn(f'shard 2 has another {name} than the inventory', self.refused(records))

    def test_shards_of_another_partition_are_refused(self):
        self.assertIn('was run as one of 4 shards, not 3', self.refused(self.records[:3], count=3))
        self.assertIn('is not one of the 3 shards', self.refused(self.records, count=3))

    def test_missing_or_invalid_equivalence_records_are_refused(self):
        for explained in ([], {}, [{**EXPLAINED[0], 'category': 'probably'}],
                          [{**EXPLAINED[0], 'reason': ' '}], EXPLAINED + EXPLAINED, [EXPLAINED[0]['file']]):
            with self.subTest(explained=str(explained)[:60]):
                self.refused(self.records, explained=explained)
        with self.assertRaises(shards.AggregationError):
            shards.read_json(ROOT / 'docs/validation/no-such-file.json', 'the equivalence records')

    def test_every_problem_is_listed_not_only_the_first(self):
        del self.records[0]['results'][0]
        self.records[3]['commit'] = 'e' * 40
        self.records[1]['results'][0]['outcome'] = 'skipped'
        with self.assertRaises(shards.AggregationError) as caught:
            shards.aggregate(self.inventory, self.records, 4, EXPLAINED)
        self.assertGreaterEqual(len(caught.exception.problems), 2)

    def test_an_unreadable_file_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'mutation-shard-0.json'
            path.write_text('{"format": ', encoding='utf-8')
            with self.assertRaises(shards.AggregationError):
                shards.read_json(path, 'shard file')

    def test_fails_below_the_threshold_or_with_a_stale_explanation(self):
        for case, outcome_of in (('below 85%', lambda i: 'survived'), ('stale explanation', lambda i: 'killed')):
            with self.subTest(case=case):
                summary = shards.aggregate(self.inventory, shard_records(self.inventory, 4, outcome_of), 4, EXPLAINED)
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    shards.finish(summary)
        summary = shards.aggregate(self.inventory, self.records, 4, EXPLAINED)
        with redirect_stdout(io.StringIO()) as printed, redirect_stderr(io.StringIO()):
            shards.finish(summary)
        self.assertEqual(json.loads(printed.getvalue())['score_without_equivalents_percent'], 100.0)



class Checkout(unittest.TestCase):
    """The score job reads the equivalence records of its own checkout, so the results must be of the same sources."""

    def setUp(self):
        patcher = mock.patch.object(shards, 'current_commit', return_value='c' * 40)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_an_inventory_of_this_checkout_is_accepted(self):
        self.assertEqual(shards.checkout_problems(shards.build_inventory(identifiers())), [])

    def test_an_inventory_of_other_files_or_of_another_commit_is_refused(self):
        other_files = shards.checkout_problems(shards.build_inventory(identifiers(), files='f' * 64))
        other_commit = shards.checkout_problems(shards.build_inventory(identifiers(), commit='d' * 40))
        self.assertIn('other files than this checkout', ' '.join(other_files))
        self.assertIn('another commit than this checkout', ' '.join(other_commit))

    def write_folder(self, folder, inventory):
        shards.write_json(Path(folder) / shards.INVENTORY_FILE, inventory)
        for record in shard_records(inventory, 4):
            shards.write_json(Path(folder) / shards.SHARD_FILE.format(record['shard']), record)

    def test_the_folder_of_results_is_checked_against_the_checkout_before_counting(self):
        names = [runner.mutant_id(ENGINE + 'alpha.py', 'core/NumberReplacer', 1)] + identifiers()[5:]
        with tempfile.TemporaryDirectory() as folder:
            self.write_folder(folder, shards.build_inventory(names))
            summary = shards.aggregate_folder(Path(folder), 4, EXPLAINED)
            self.assertEqual(summary['mutants'], len(names))
            self.write_folder(folder, shards.build_inventory(names, files='f' * 64))
            with self.assertRaises(shards.AggregationError) as caught:
                shards.aggregate_folder(Path(folder), 4, EXPLAINED)
            self.assertIn('other files than this checkout', ' '.join(caught.exception.problems))

def workflow_jobs():
    return dict(re.findall(r'^  ([\w-]+):\n((?:    .*\n|\n)+)', WORKFLOW.split('\njobs:\n')[1] + '\n', re.MULTILINE))


def shard_indices():
    matrix = re.search(r'^        shard: \[(.+)\]$', WORKFLOW, re.MULTILINE).group(1)
    return [int(value) for value in matrix.split(', ')]


class ShardsInWorkflow(unittest.TestCase):
    def test_every_shard_of_the_matrix_runs_and_is_counted(self):
        indices = shard_indices()
        self.assertEqual(indices, list(range(len(indices))))
        counts = re.findall(r'mutation_shards\.py (?:shard \S+ \S+|aggregate \S+) (\d+)', WORKFLOW)
        self.assertEqual(len(counts), 2)
        self.assertEqual(set(map(int, counts)), {len(indices)})

    def test_the_job_name_gives_the_number_of_shards(self):
        name = '    name: Mutation shard ${{ matrix.shard }} of %d\n' % len(shard_indices())
        self.assertIn(name, workflow_jobs()['mutation-shard'])

    def test_the_approved_design_is_six_shards_of_4_workers_within_120_minutes(self):
        """D-112 approved four shards; D-127 approved six, with the same workers and limit per shard."""
        shard_job = workflow_jobs()['mutation-shard']
        self.assertEqual(len(shard_indices()), 6)
        self.assertIn('    timeout-minutes: 120\n', shard_job)
        self.assertIn(' --workers 4\n', shard_job)

    def test_the_score_job_counts_only_after_every_shard(self):
        jobs = workflow_jobs()
        self.assertIn('    name: Mutation score\n', jobs['mutation'])
        self.assertIn('    needs: [mutation-inventory, mutation-shard]\n', jobs['mutation'])
        self.assertIn('    needs: mutation-inventory\n', jobs['mutation-shard'])
        self.assertIn('fail-fast: false', jobs['mutation-shard'])


if __name__ == '__main__':
    unittest.main()
