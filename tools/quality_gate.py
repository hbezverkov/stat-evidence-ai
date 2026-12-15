"""Fail unless every mandatory CI job succeeded.

The last job of .github/workflows/tests.yml, 'Release Quality Gate', runs this script.
It reads the results of all other jobs from JOB_RESULTS, the JSON that GitHub creates
with toJSON(needs). Only 'success' counts: a failed, cancelled or skipped job fails the gate.
"""
import json
import os
import sys


def unsuccessful_jobs(jobs):
    return {name: job['result'] for name, job in jobs.items() if job['result'] != 'success'}


def main():
    jobs = json.loads(os.environ['JOB_RESULTS'])
    if not jobs:
        sys.exit('No job results were passed to the gate.')
    problems = unsuccessful_jobs(jobs)
    if problems:
        sys.exit('\n'.join(f"{name}: {result or 'no result'}" for name, result in problems.items()))
    print(f'All {len(jobs)} mandatory jobs succeeded: ' + ', '.join(jobs))


if __name__ == '__main__':
    main()
