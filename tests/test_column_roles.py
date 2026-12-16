"""V3-R-12: roles that the user declares for columns. The engine records them and checks the values against
them; it never guesses a role from the data."""
import pathlib
import tempfile
import unittest

from support import finding, profile_text, run_cli, run_cli_json
from statevidence.column_roles import ROLES, check_roles, parse_roles

TEXT = 'id,amount,channel,responded,day\nc1,10.5,email,yes,2024-01-05\nc2,ten,web,no,soon\nc3,12%,web,,3\n'


class Declarations(unittest.TestCase):
    def test_the_last_equals_sign_separates_the_role(self):
        self.assertEqual(parse_roles(['a=b=identifier', 'day=time']), {'a=b': 'identifier', 'day': 'time'})
        self.assertEqual(parse_roles([]), {})

    def test_malformed_declarations_are_refused(self):
        for declarations, message in ((['amount'], 'COLUMN=ROLE'), (['a=time', 'a=category'], 'more than one role')):
            with self.subTest(declarations=declarations), self.assertRaisesRegex(ValueError, message):
                parse_roles(declarations)

    def test_only_known_roles_for_named_columns(self):
        self.assertEqual(ROLES, ('identifier', 'measurement', 'category', 'outcome', 'time'))
        check_roles({role: role for role in ROLES})
        for roles, message in (({'a': 'weight'}, 'Unknown role'), ({' ': 'time'}, 'must name a column'),
                               ({1: 'time'}, 'must name a column'), ({'a': ''}, 'Unknown role')):
            with self.subTest(roles=roles), self.assertRaisesRegex(ValueError, message):
                check_roles(roles)


class Profile(unittest.TestCase):
    def test_each_column_shows_its_declared_role_and_no_other(self):
        report = profile_text(TEXT, roles={'id': 'identifier', 'channel': 'category'})
        self.assertEqual([column['role'] for column in report['columns']],
                         ['identifier', None, 'category', None, None])
        self.assertEqual(report['decisions']['roles'], {'id': 'identifier', 'channel': 'category'})
        self.assertIsNone(finding(report, 'role_values_do_not_fit'))
        self.assertEqual([column['role'] for column in profile_text(TEXT)['columns']], [None] * 5)

    def test_a_role_reaches_its_own_column_wherever_it_is(self):
        report = profile_text(TEXT, roles={'amount': 'measurement', 'day': 'time'})
        self.assertEqual([column['role'] for column in report['columns']], [None, 'measurement', None, None, 'time'])

    def test_values_that_do_not_fit_a_measurement_or_a_time_need_a_decision(self):
        report = profile_text(TEXT, roles={'amount': 'measurement', 'day': 'time', 'responded': 'outcome'})
        fit = finding(report, 'role_values_do_not_fit')
        self.assertEqual((fit['severity'], fit['count'], fit['locations']),
                         ('decision', 3, [{'column': 'amount', 'count': 1}, {'column': 'day', 'count': 2}]))
        self.assertEqual(report['status'], 'decisions_required')

    def test_missing_values_are_not_counted_as_misfits(self):
        report = profile_text('amount\n1\n\n  \nNA\n2\n', roles={'amount': 'measurement'})
        self.assertIsNone(finding(report, 'role_values_do_not_fit'))

    def test_a_role_must_name_exactly_one_column(self):
        for roles, message in (({'missing': 'time'}, "names 0"), ({'id': 'identifier', ' id': 'category'},
                                                                  'more than one role')):
            with self.subTest(roles=roles), self.assertRaisesRegex(ValueError, message):
                profile_text(TEXT, roles=roles)
        with self.assertRaisesRegex(ValueError, 'A role must name exactly one column'):
            profile_text('x,x\n1,2\n', roles={'x': 'measurement'})


class CommandLine(unittest.TestCase):
    def test_roles_sheet_and_header_row_options(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / 'data.csv'
            path.write_text(TEXT, encoding='utf-8')
            report = run_cli_json('profile', path, '--role', 'id=identifier', '--role', 'amount=measurement')
            self.assertEqual(report['decisions']['roles'], {'id': 'identifier', 'amount': 'measurement'})
            ignored = run_cli_json('profile', path, '--sheet', 'Data', '--header-row', '2')
            self.assertEqual((ignored['decisions']['sheet'], ignored['decisions']['header_row']), ('Data', 2))
            self.assertIsNotNone(finding(ignored, 'decision_not_used'))
            for arguments, message in ((('--role', 'amount'), 'COLUMN=ROLE'), (('--role', 'id=weight'), 'Unknown role'),
                                       (('--header-row', '0'), 'header row'), (('--sheet', ''), 'worksheet')):
                with self.subTest(arguments=arguments):
                    status, _, error = run_cli('profile', path, *arguments)
                    self.assertEqual(status, 2)
                    self.assertIn(message, error)


if __name__ == '__main__':
    unittest.main()
