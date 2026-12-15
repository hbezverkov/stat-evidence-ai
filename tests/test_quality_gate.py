"""The check 'Release Quality Gate' fails unless every mandatory CI job succeeded."""
import json
import os
import re
import subprocess
import sys
import unittest

from support import ROOT

WORKFLOW = (ROOT / '.github/workflows/tests.yml').read_text(encoding='utf-8')
GATE = 'release-quality-gate'
JOBS = dict(re.findall(r'^  ([\w-]+):\n((?:    .*\n|\n)+)', WORKFLOW.split('\njobs:\n')[1] + '\n', re.MULTILINE))


def run_gate(results):
    environment = {**os.environ, 'JOB_RESULTS': results}
    return subprocess.run([sys.executable, str(ROOT / 'tools/quality_gate.py')], env=environment,
                          capture_output=True, text=True, encoding='utf-8')


def job_results(**results):
    return json.dumps({job: {'result': result, 'outputs': {}} for job, result in results.items()})


class GateDecision(unittest.TestCase):
    def test_passes_if_every_job_succeeded(self):
        self.assertEqual(run_gate(job_results(tests='success', packages='success')).returncode, 0)

    def test_fails_for_every_other_result_and_names_the_job(self):
        for result in ('failure', 'skipped', 'cancelled', ''):
            with self.subTest(result=result):
                run = run_gate(job_results(tests='success', packages=result))
                self.assertEqual(run.returncode, 1)
                self.assertIn('packages', run.stderr)
                self.assertNotIn('tests', run.stderr)

    def test_fails_without_any_result(self):
        self.assertEqual(run_gate('{}').returncode, 1)


class GateInWorkflow(unittest.TestCase):
    def test_has_the_name_that_the_ruleset_requires(self):
        self.assertIn('    name: Release Quality Gate\n', JOBS[GATE])

    def test_waits_for_every_other_job(self):
        needed = re.search(r'^    needs: \[(.+)\]$', JOBS[GATE], re.MULTILINE).group(1).split(', ')
        self.assertEqual(sorted(needed), sorted(JOBS.keys() - {GATE}))

    def test_runs_even_if_a_job_failed(self):
        """GitHub counts a skipped required check as passed, so the gate must never be skipped."""
        self.assertIn('    if: ${{ always() }}\n', JOBS[GATE])

    def test_no_mandatory_job_hides_its_failure(self):
        self.assertNotIn('continue-on-error', WORKFLOW)

    def test_one_run_for_each_commit_of_a_pull_request(self):
        """Two runs would report two checks with the same name."""
        self.assertIn('on:\n  push:\n    branches: [main]\n  pull_request:\n', WORKFLOW)


if __name__ == '__main__':
    unittest.main()
