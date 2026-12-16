"""V3-R-23: the versioned JSON schemas of the report and of the application interface.

Reports made from many kinds of input are checked against the schema with a validator that does not
come from the engine, and the schema's lists of codes are checked against the engine's.
"""
import base64
import copy
import importlib.util
import json
import os
import random
import unittest

from json_schema_subset import SchemaError, errors, load
from support import ROOT, profile_bytes, profile_text
from workbook_files import DATE, formula, merged, number, row, sheet, table, text, workbook
from statevidence.column_roles import ROLES
from statevidence.data_quality import LIMITS, NOT_ESTABLISHED, STATUS_MEANINGS
from statevidence.interface import MESSAGES, OPERATIONS, OPTIONS, handle
from statevidence.quality_findings import FINDINGS, REJECTIONS, SEVERITIES

SCHEMAS = ROOT / '.claude/skills/statistical-evidence/scripts/statevidence/schemas'
SKILL_TEXT = (ROOT / '.claude/skills/statistical-evidence/SKILL.md').read_text(encoding='utf-8')
REPORT = 'data-quality-report-1.0.0.schema.json'
READER = importlib.util.find_spec('openpyxl') is not None or bool(os.environ.get('STATEVIDENCE_REQUIRE_EXCEL'))

CSV_INPUTS = (
    b'id,amount\nc1,10\nc2,12\n', b'id,amount\nc1,1\nc1,1\nc1 ,1\n', b'd\n05/03/2024\n1,234\n', b'a;b\n1,5;2\n',
    b'a\n=cmd\n\xe2\x80\x8bx\n', b'email\nann@example.com\n', b'a,b\n1\n1,2,3\n\n', b'a\tb\n1\t2\n',
    b'Amount,amount\nNA,#N/A\n', 'naïve\n€5\n'.encode('cp1252'), b'\xef\xbb\xbfa\n1\n', b'a\n' + b'x' * 300 + b'\n',
    b'', b'%PDF-1.7', b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + bytes(100), b'PK\x03\x04' + bytes(40), b'a,b\x00\n',
    b'a,"b\n1,2\n', b'"a\nb",c\n1,2\n')


def report_errors(report):
    return errors(report, load(SCHEMAS, REPORT), SCHEMAS)


class Validator(unittest.TestCase):
    def test_types_enums_and_constants_follow_json(self):
        cases = (({'type': 'integer'}, True, False), ({'type': 'integer'}, 3, True), ({'type': 'number'}, 2.5, True),
                 ({'enum': [1]}, True, False), ({'const': False}, 0, False), ({'const': [1, 2]}, [1, 2], True),
                 ({'minimum': 1}, 0, False), ({'minLength': 1}, '', False), ({'pattern': '^a'}, 'ba', False),
                 ({'type': ['string', 'null']}, None, True), ({'required': ['a']}, {}, False),
                 ({'properties': {'a': {'type': 'string'}}, 'additionalProperties': False}, {'b': 1}, False),
                 ({'additionalProperties': {'type': 'integer'}}, {'b': 'x'}, False), ({'items': {'type': 'null'}}, [1], False),
                 ({'anyOf': [{'type': 'null'}, {'type': 'integer'}]}, 'x', False),
                 ({'oneOf': [{'minimum': 0}, {'minimum': 1}]}, 5, False), ({'oneOf': [{'minimum': 0}, {'minimum': 9}]}, 5, True))
        for schema, instance, valid in cases:
            with self.subTest(schema=schema, instance=instance):
                self.assertEqual(not errors(instance, schema, SCHEMAS), valid)

    def test_a_keyword_it_does_not_implement_is_refused(self):
        with self.assertRaises(SchemaError):
            errors(1, {'maximum': 0}, SCHEMAS)


class ReportSchema(unittest.TestCase):
    def setUp(self):
        self.schema = load(SCHEMAS, REPORT)

    def test_the_schema_lists_the_codes_the_engine_uses(self):
        definitions, fields = self.schema['$defs'], self.schema['properties']
        self.assertEqual(definitions['finding']['properties']['code']['enum'], sorted(FINDINGS))
        self.assertEqual(definitions['finding']['properties']['severity']['enum'], list(SEVERITIES))
        rejection = fields['rejection']['anyOf'][1]['properties']['code']['enum']
        self.assertEqual(rejection, sorted(REJECTIONS))
        self.assertEqual(fields['status']['enum'], list(STATUS_MEANINGS))
        self.assertEqual(fields['not_established']['const'], list(NOT_ESTABLISHED))
        self.assertEqual(sorted(fields['limits']['properties']), sorted(LIMITS._fields))
        self.assertEqual(self.schema['$id'].rsplit(':', 1)[1], fields['contract_version']['const'])

    def test_reports_of_text_files_match_the_schema(self):
        for data in CSV_INPUTS:
            with self.subTest(data=data[:30]):
                self.assertEqual(report_errors(profile_bytes(data)), [])
        decided = profile_text('id,amount,day\nc1,1.234,05/03/2024\nC1,2,x\n', key=['id'],
                               roles={'amount': 'measurement', 'day': 'time'}, sheet='Data')
        self.assertEqual(report_errors(decided), [])

    def test_reports_of_random_text_match_the_schema(self):
        generator = random.Random(20261215)
        alphabet = 'ab1,;.\t\n "=-€0é/'
        for _ in range(150):
            data = ''.join(generator.choice(alphabet) for _ in range(generator.randrange(1, 60))).encode('utf-8')
            with self.subTest(data=data):
                self.assertEqual(report_errors(profile_bytes(data)), [])

    @unittest.skipUnless(READER, 'openpyxl is not installed (requirements/excel.txt)')
    def test_reports_of_workbooks_match_the_schema(self):
        books = (workbook(('Data', table(['a', 'b'], [1, 'x'], ['', 2]))),
                 workbook(('Data', sheet(row(1, text('A1', 'd')), row(2, number('A2', 45000, DATE)),
                                         row(3, formula('A3', 'A2+1')), after=merged('A4:B4')))),
                 workbook(('One', table(['a'])), ('Two', table(['b']))), workbook(('Data', sheet())),
                 workbook(('Data', table(['a'])), macro=True, extra={'xl/vbaProject.bin': b'\x00'}))
        for data in books:
            with self.subTest(size=len(data)):
                self.assertEqual(report_errors(profile_bytes(data, name='book.xlsx')), [])

    def test_a_changed_report_does_not_match(self):
        report = profile_text('id\nc1\nc1\n')
        changes = (lambda r: r.update(extra=1), lambda r: r.update(status='ok'), lambda r: r.pop('scope'),
                   lambda r: r['findings'][0].update(code='made_up'), lambda r: r['columns'][0].update(cells=-1),
                   lambda r: r['input'].update(sha256='ABC'), lambda r: r['summary'].update(review=True),
                   lambda r: r['decisions']['roles'].update(id='weight'), lambda r: r.update(not_established=[]))
        for index, change in enumerate(changes):
            with self.subTest(change=index):
                changed = copy.deepcopy(report)
                change(changed)
                self.assertNotEqual(report_errors(changed), [])


class InterfaceSchemas(unittest.TestCase):
    """The schemas of interface 1.0.0 stay as they were published; test_analysis_contracts checks 1.1.0 and 1.2.0."""

    def test_the_1_0_0_schemas_still_describe_the_profile_operation(self):
        given, answer = load(SCHEMAS, 'interface-request-1.0.0.schema.json'), load(SCHEMAS, 'interface-response-1.0.0.schema.json')
        self.assertEqual(given['properties']['operation']['enum'], ['data_quality_profile'])
        self.assertEqual(sorted(given['properties']['options']['properties']), sorted(OPTIONS))
        self.assertEqual(answer['oneOf'][1]['properties']['error']['properties']['code']['enum'],
                         [code for code in MESSAGES if code != 'not_computable'])
        self.assertEqual(OPERATIONS[0], 'data_quality_profile')

    def test_profile_responses_match_the_1_0_0_schema_apart_from_the_version(self):
        content = base64.b64encode(b'a,b\n1,2\n').decode('ascii')
        requests = (dict(operation='data_quality_profile', input=dict(content_base64=content, file_name='a.csv')),
                    dict(operation='data_quality_profile', input=dict(content_base64=content, file_name='a.csv'),
                         options=dict(weight=1)),
                    [], dict(operation='data_quality_profile', input=dict(path='a.csv')))
        for given in requests:
            with self.subTest(given=given):
                response = handle(given)
                self.assertEqual(response['interface_version'], '1.2.0')
                self.assertEqual(errors(dict(response, interface_version='1.0.0'),
                                        load(SCHEMAS, 'interface-response-1.0.0.schema.json'), SCHEMAS), [])

    def test_the_request_schema_agrees_with_the_interface_on_the_form(self):
        content = base64.b64encode(b'a\n1\n').decode('ascii')
        valid = (dict(operation='data_quality_profile', input=dict(content_base64=content, file_name='a.csv')),
                 dict(operation='data_quality_profile', input=dict(content_base64=content, file_name='a.csv'),
                      options=dict(key=['a'], header_row=None, roles={})))
        invalid = (dict(operation='other', input=dict(content_base64=content, file_name='a.csv')),
                   dict(operation='data_quality_profile', input=dict(content_base64=content)),
                   dict(operation='data_quality_profile', input=dict(content_base64=content, file_name='a.csv'),
                        options=dict(key='a')),
                   dict(operation='data_quality_profile', input=dict(content_base64=content, file_name='a.csv'), x=1))
        schema = load(SCHEMAS, 'interface-request-1.0.0.schema.json')
        for given in valid:
            self.assertEqual((errors(given, schema, SCHEMAS), handle(given)['ok']), ([], True))
        for given in invalid:
            with self.subTest(given=given):
                self.assertNotEqual(errors(given, schema, SCHEMAS), [])
                self.assertFalse(handle(given)['ok'])


class SkillText(unittest.TestCase):
    """The skill tells Claude what to do with the report in the engine's own words."""

    def test_every_status_is_explained_to_claude(self):
        for status in STATUS_MEANINGS:
            with self.subTest(status=status):
                self.assertIn(f'`{status}`', SKILL_TEXT)

    def test_the_roles_are_the_engine_roles(self):
        listed = SKILL_TEXT.split('--role COLUMN=ROLE', 1)[1].split(')', 1)[0]
        self.assertEqual(tuple(name for name in ROLES if f'`{name}`' in listed), ROLES)

    def test_the_named_fields_and_codes_exist(self):
        self.assertIn('excel_reader_unavailable', REJECTIONS)
        self.assertIn('`not_established`', SKILL_TEXT)
        for field in ('rejection.message', 'rejection.resolution'):
            with self.subTest(field=field):
                self.assertIn(f'`{field}`', SKILL_TEXT)
                self.assertIn(field.split('.')[1], profile_bytes(b'', 'empty.csv')['rejection'])


if __name__ == '__main__':
    unittest.main()
