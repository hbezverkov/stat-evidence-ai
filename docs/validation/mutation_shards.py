"""Sharded mutation run: one inventory, disjoint shards, one checked aggregate (D-102).

The mutation run of run_mutation_tests.py is split so that each shard can run on its own
GitHub Actions runner. What is measured does not change: every shard uses the same Cosmic Ray
configuration, test command and 30-second limit per mutant as a run on one machine, and the
scores are counted by the same function.

1. inventory: list every mutant of the engine once, in canonical order, with the commit and a
   digest of the files that the measurement depends on.
2. shard: check that this checkout has the same files and the same mutants, then run every
   COUNT-th mutant of the inventory, starting at INDEX, and write one result per mutant.
3. aggregate: refuse the results unless every shard is present once and complete, every mutant
   of the inventory has exactly one result, from the shard it belongs to, every file is well
   formed, all files name the same commit, files and inventory, and equivalent_mutants.json is
   valid. Only then count, and fail below 85% as before.

Usage, from the repository root (inventory and shard need requirements/mutation.txt):
    python docs/validation/mutation_shards.py inventory OUTPUT
    python docs/validation/mutation_shards.py shard INVENTORY INDEX COUNT OUTPUT [--workers 4]
    python docs/validation/mutation_shards.py aggregate FOLDER COUNT [--report FILE]
FOLDER holds mutation-inventory.json and mutation-shard-INDEX.json for every shard.
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import run_mutation_tests as runner

INVENTORY_FORMAT = 'statevidence-mutation-inventory/1'
SHARD_FORMAT = 'statevidence-mutation-shard/1'
INVENTORY_FILE = 'mutation-inventory.json'
SHARD_FILE = 'mutation-shard-{}.json'
OUTCOMES = ('killed', 'survived', 'incompetent')
# The files a result depends on: the engine, the tests, the runners and the locked tools.
MEASURED_FILES = (runner.SCRIPTS, 'tests', 'docs/validation/run_mutation_tests.py',
                  'docs/validation/mutation_shards.py', 'requirements/mutation.txt', 'requirements/excel.txt')
DIGEST = re.compile(r'^[0-9a-f]{64}$')


class AggregationError(Exception):
    """The results cannot be counted. Every problem found is listed."""

    def __init__(self, problems):
        super().__init__(f'{len(problems)} problems; the results are not counted:\n' + '\n'.join(problems))
        self.problems = problems


def source_digest(root=runner.REPOSITORY_ROOT):
    """SHA-256 over the names and contents of the measured files, in a fixed order."""
    digest = hashlib.sha256()
    files = sorted(path for name in MEASURED_FILES
                   for path in ([root / name] if (root / name).is_file() else (root / name).rglob('*'))
                   if path.is_file() and '__pycache__' not in path.parts)
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode() + b'\0'
                      + hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def current_commit(root=runner.REPOSITORY_ROOT):
    """The commit that GitHub checked out, or HEAD of a local checkout; None if neither is known."""
    if os.environ.get('GITHUB_SHA'):
        return os.environ['GITHUB_SHA']
    found = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, text=True)
    return found.stdout.strip() or None if found.returncode == 0 else None


def digest_of(identifiers):
    return hashlib.sha256('\n'.join(identifiers).encode()).hexdigest()


def build_inventory(identifiers, commit=None, files=None):
    if len(set(identifiers)) != len(identifiers):
        raise AggregationError(['the inventory names a mutant twice'])
    identifiers = sorted(identifiers, key=runner.canonical_order)
    return {'format': INVENTORY_FORMAT, 'commit': commit if commit is not None else current_commit(),
            'source_digest': files or source_digest(), 'timeout_seconds': runner.TIMEOUT_SECONDS,
            'test_command': runner.TEST_COMMAND, 'mutants': len(identifiers),
            'inventory_digest': digest_of(identifiers), 'identifiers': identifiers}


def partition(identifiers, index, count):
    """The mutants of one shard: every count-th one, starting at index. Shards are disjoint and
    together hold every mutant; each has the mutants of every module, so they take similar times."""
    if not (type(count) is int and type(index) is int and count >= 1 and 0 <= index < count):
        raise ValueError(f'shard {index} of {count} does not exist')
    return identifiers[index::count]


def run_shard(inventory, index, count, workers, workspace):
    """Run one shard's mutants in this checkout and return its record."""
    problems = inventory_problems(inventory)
    if inventory.get('source_digest') != source_digest():
        problems.append('this checkout does not have the files the inventory was made from')
    if problems:
        raise AggregationError(problems)
    Path(workspace).mkdir(parents=True, exist_ok=True)
    if runner.list_mutants(workspace) != inventory['identifiers']:
        raise AggregationError(['this checkout generates other mutants than the inventory lists'])
    started, clock = datetime.now(timezone.utc), time.monotonic()
    mutants, memory = runner.run_mutants(workspace, partition(inventory['identifiers'], index, count), workers)
    return {'format': SHARD_FORMAT, 'commit': inventory['commit'], 'source_digest': inventory['source_digest'],
            'inventory_digest': inventory['inventory_digest'], 'shard': index, 'shards': count,
            'workers': workers, 'started_utc': started.isoformat(timespec='seconds'),
            'seconds': round(time.monotonic() - clock, 1), 'memory': memory, 'results': mutants}


def inventory_problems(inventory):
    if not isinstance(inventory, dict) or inventory.get('format') != INVENTORY_FORMAT:
        return [f'the inventory is not a {INVENTORY_FORMAT} file']
    identifiers = inventory.get('identifiers')
    if not (isinstance(identifiers, list) and identifiers and all(isinstance(i, str) for i in identifiers)):
        return ['the inventory lists no mutants']
    problems = []
    if len(set(identifiers)) != len(identifiers):
        problems.append('the inventory names a mutant twice')
    if inventory.get('mutants') != len(identifiers) or inventory.get('inventory_digest') != digest_of(identifiers):
        problems.append('the inventory does not match its own count and digest')
    if not isinstance(inventory.get('source_digest'), str) or not DIGEST.match(inventory['source_digest']):
        problems.append('the inventory has no digest of the measured files')
    if inventory.get('timeout_seconds') != runner.TIMEOUT_SECONDS or inventory.get('test_command') != runner.TEST_COMMAND:
        problems.append('the inventory was made with another time limit or test command')
    return problems


def result_problems(result, where):
    """What is malformed in one mutant's result; empty if nothing."""
    expected = {'id': str, 'file': str, 'line': int, 'operator': str, 'occurrence': int,
                'outcome': str, 'timed_out': bool, 'original': str, 'mutant': str}
    if not isinstance(result, dict):
        return [f'{where}: a result is not an object']
    wrong = [name for name, kind in expected.items()
             if type(result.get(name)) is not kind]  # bool is not accepted for int, nor int for bool
    if wrong:
        return [f'{where}: a result has a missing or malformed {", ".join(wrong)}: {result!r:.200}']
    problems = []
    module, _, occurrence = (result['id'].split('|') + ['', ''])[:3]
    if Path(module).name != result['file'] or occurrence != str(result['occurrence']):
        problems.append(f'{where}: result {result["id"]} names another file or occurrence')
    if result['outcome'] not in OUTCOMES:
        problems.append(f'{where}: result {result["id"]} has the unknown outcome {result["outcome"]!r}')
    if result['timed_out'] and result['outcome'] != 'killed':
        problems.append(f'{where}: result {result["id"]} timed out but is not counted as killed')
    return problems


def record_problems(record, inventory, count):
    """What is malformed or inconsistent in one shard's file, before its results are compared."""
    if not isinstance(record, dict) or record.get('format') != SHARD_FORMAT:
        return [f'a file is not a {SHARD_FORMAT} file']
    index = record.get('shard')
    where = f'shard {index}'
    if type(index) is not int or type(record.get('shards')) is not int:
        return ['a shard file does not say which shard it is']
    problems = []
    if record['shards'] != count:
        problems.append(f'{where} was run as one of {record["shards"]} shards, not {count}')
    if not 0 <= index < count:
        problems.append(f'{where} is not one of the {count} shards')
    for name in ('commit', 'source_digest', 'inventory_digest'):
        if record.get(name) != inventory.get(name):
            problems.append(f'{where} has another {name} than the inventory: {record.get(name)!r}')
    seconds = record.get('seconds')
    if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds < 0:
        problems.append(f'{where} has no valid run time')
    if not isinstance(record.get('results'), list):
        problems.append(f'{where} has no list of results')
    else:
        for result in record['results']:
            problems += result_problems(result, where)
    return problems


def aggregate(inventory, records, count, explained):
    """Check every result before anything is counted; then count as run_mutation_tests.py does."""
    problems = inventory_problems(inventory)
    if problems:
        raise AggregationError(problems)
    if type(count) is not int or count < 1:
        raise AggregationError([f'{count!r} is not a number of shards'])
    for record in records:
        problems += record_problems(record, inventory, count)
    problems += runner.equivalence_problems(explained)
    if problems:
        raise AggregationError(problems)
    by_shard = {}
    for record in records:
        if record['shard'] in by_shard:
            problems.append(f'shard {record["shard"]} is present twice')
        by_shard[record['shard']] = record
    problems += [f'shard {index} is missing' for index in range(count) if index not in by_shard]
    owner = {identifier: index for index in range(count)
             for identifier in partition(inventory['identifiers'], index, count)}
    seen = {}
    for index, record in sorted(by_shard.items()):
        for result in record['results']:
            identifier = result['id']
            if identifier not in owner:
                problems.append(f'shard {index} has a result for a mutant the inventory does not list: {identifier}')
            elif owner[identifier] != index:
                problems.append(f'shard {index} has a result for a mutant of shard {owner[identifier]}: {identifier}')
            if identifier in seen:
                problems.append(f'mutant {identifier} has more than one result (shards {seen[identifier]} and {index})')
            seen.setdefault(identifier, index)
        missing = [i for i in partition(inventory['identifiers'], index, count) if i not in seen]
        if missing:
            problems.append(f'shard {index} is incomplete: {len(missing)} of its mutants have no result, '
                            f'such as {missing[0]}')
    absent = len(owner.keys() - seen.keys())
    if absent:
        problems.append(f'{absent} of the {len(owner)} mutants of the inventory have no result')
    if problems:
        raise AggregationError(problems)
    mutants = [result for _, record in sorted(by_shard.items()) for result in record['results']]
    summary = runner.summarize(mutants, explained)
    summary['run'] = {'commit': inventory['commit'], 'source_digest': inventory['source_digest'],
                      'inventory_digest': inventory['inventory_digest'], 'shards': [
                          {'shard': index, 'mutants': len(record['results']), 'workers': record.get('workers'),
                           'started_utc': record.get('started_utc'), 'seconds': record['seconds'],
                           'memory': record.get('memory')}
                          for index, record in sorted(by_shard.items())]}
    return summary



def checkout_problems(inventory):
    """The score job reads the equivalence records of its own checkout: the inventory must be of the same sources."""
    if not isinstance(inventory, dict):
        return []  # inventory_problems reports it
    problems = []
    if inventory.get('source_digest') != source_digest():
        problems.append('the inventory was made from other files than this checkout')
    commit = current_commit()
    if commit and inventory.get('commit') and inventory['commit'] != commit:
        problems.append(f'the inventory was made at another commit than this checkout: {inventory["commit"]!r}')
    return problems


def aggregate_folder(folder, count, explained):
    """Read the inventory and every shard file of a folder, check them against this checkout, then count."""
    inventory = read_json(folder / INVENTORY_FILE, 'the inventory')
    problems = checkout_problems(inventory)
    if problems:
        raise AggregationError(problems)
    records = [read_json(path, 'shard file') for path in sorted(folder.glob(SHARD_FILE.format('*')))]
    return aggregate(inventory, records, count, explained)

def read_json(path, what):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise AggregationError([f'{what} {Path(path).name} cannot be read as JSON: {error}']) from None


def read_equivalence_records():
    return read_json(runner.EQUIVALENT_MUTANTS, 'the equivalence records')


def finish(summary, report=None):
    """Print the result; exit 1 for a stale explanation or a score below the threshold, as before."""
    for shard in summary['run']['shards']:
        runner.log(f'shard {shard["shard"]}: {shard["mutants"]} mutants in {shard["seconds"] / 60:.1f} min; '
                   f'memory {shard["memory"]}')
    text = json.dumps(summary, indent=2) + '\n'
    if report:
        Path(report).write_text(text, encoding='utf-8')
    print(text, end='')
    if summary['stale_explanations'] or summary['score_without_equivalents_percent'] < runner.MINIMUM_SCORE:
        sys.exit(1)


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=1) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    commands = parser.add_subparsers(dest='command', required=True)
    listing = commands.add_parser('inventory', help='list every mutant once')
    listing.add_argument('output', type=Path)
    shard = commands.add_parser('shard', help="run one shard's mutants")
    shard.add_argument('inventory', type=Path)
    shard.add_argument('index', type=int)
    shard.add_argument('count', type=int)
    shard.add_argument('output', type=Path)
    shard.add_argument('--workers', type=int, default=4)
    counting = commands.add_parser('aggregate', help='check every result, then count')
    counting.add_argument('folder', type=Path)
    counting.add_argument('count', type=int)
    counting.add_argument('--report', type=Path)
    options = parser.parse_args()
    try:
        if options.command == 'inventory':
            with tempfile.TemporaryDirectory() as workspace:
                inventory = build_inventory(runner.list_mutants(workspace))
            write_json(options.output, inventory)
            runner.log(f'{inventory["mutants"]} mutants listed, commit {inventory["commit"]}')
        elif options.command == 'shard':
            partition([], options.index, options.count)
            inventory = read_json(options.inventory, 'the inventory')
            with tempfile.TemporaryDirectory() as workspace:
                write_json(options.output, run_shard(inventory, options.index, options.count, options.workers, workspace))
        else:
            finish(aggregate_folder(options.folder, options.count, read_equivalence_records()), options.report)
    except (AggregationError, ValueError) as error:
        sys.exit(str(error))


if __name__ == '__main__':
    main()
