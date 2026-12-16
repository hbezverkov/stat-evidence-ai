"""Shared helpers for the test suite."""
import contextlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENGINE_PATH = ROOT / '.claude/skills/statistical-evidence/scripts/analyze.py'
DEMO_CSV = ROOT / 'examples/synthetic_campaign.csv'
HEADER = ('customer_id,channel,offer_type,campaign_month,'
          'days_since_last_purchase,purchase_amount,responded')


def load_engine():
    spec = importlib.util.spec_from_file_location('analyze', ENGINE_PATH)
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    return engine


engine = load_engine()  # also makes the statevidence package importable


def customer(customer_id, responded='yes', *, channel='email', days='10', amount='20'):
    return f'{customer_id},{channel},discount,January,{days},{amount},{responded}'


def audit_text(text, encoding='utf-8', **options):
    with tempfile.TemporaryDirectory() as folder:
        path = pathlib.Path(folder) / 'campaign.csv'
        path.write_text(text, encoding=encoding)
        return engine.audit(path, **options)


def audit_rows(*rows, header=HEADER, **options):
    return audit_text('\n'.join((header, *rows)) + '\n', **options)


def profile_bytes(data, name='data.csv', **options):
    """The data quality report for bytes in memory. Tests of reading files use engine.profile_file."""
    from statevidence.data_quality import profile_bytes as profile_data
    return profile_data(data, name, **options)


def profile_text(text, written_in='utf-8', **options):
    return profile_bytes(text.encode(written_in), **options)


def finding(report, code):
    """The finding with this code, or None."""
    return next((item for item in report['findings'] if item['code'] == code), None)


def run_cli(*arguments):
    """Run the command line in-process. Return (exit status, stdout, stderr)."""
    stdout, stderr, status = io.StringIO(), io.StringIO(), 0
    with mock.patch.object(sys, 'argv', ['analyze.py', *map(str, arguments)]), \
            contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            engine.main()
        except SystemExit as stop:
            status = stop.code
    return status, stdout.getvalue(), stderr.getvalue()


def run_cli_json(*arguments):
    status, stdout, stderr = run_cli(*arguments)
    assert status == 0, stderr
    return json.loads(stdout)
