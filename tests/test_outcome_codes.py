"""SE-01: unrecognised outcome codes must never turn into a wrong rate."""
import unittest

from support import DEMO_CSV, audit_rows, customer, engine, run_cli, run_cli_json

YES_NO_AND_Y = [customer(f'A{i}', 'yes') for i in range(10)] \
             + [customer(f'B{i}', 'Y') for i in range(90)] \
             + [customer(f'C{i}', 'no') for i in range(100)]


class UnmappedYesNoCodes(unittest.TestCase):
    def test_rates_are_withheld_when_y_is_mixed_with_yes(self):
        report = audit_rows(*YES_NO_AND_Y)
        self.assertIsNone(report['overall'])
        self.assertEqual(report['groups'], {})
        self.assertTrue(report['customer_rates_blocked'])
        self.assertEqual(report['rates_blocked_reasons'], ['unmapped_outcome_codes'])

    def test_every_common_yes_no_code_withholds_rates(self):
        for code in ('y', 'N', '1', '0', 'TRUE', 'false', 't', 'F', '1.0', '0.0'):
            with self.subTest(code=code):
                report = audit_rows(customer('C1', 'yes'), customer('C2', code))
                self.assertEqual(report['rates_blocked_reasons'], ['unmapped_outcome_codes'])

    def test_warning_names_the_codes_and_the_option_to_use(self):
        warnings = ' '.join(audit_rows(*YES_NO_AND_Y)['warnings'])
        self.assertIn('"Y"', warnings)
        self.assertIn('--outcome-map', warnings)

    def test_other_unrecognised_values_do_not_withhold_rates(self):
        report = audit_rows(customer('C1', 'yes'), customer('C2', 'pending'))
        self.assertEqual(report['overall']['observed_rate'], 1.0)
        self.assertEqual(report['rates_blocked_reasons'], [])

    def test_amounts_are_still_summarised(self):
        self.assertEqual(audit_rows(*YES_NO_AND_Y)['observed_amounts']['n'], 200)


class UnrecognisedOutcomeListing(unittest.TestCase):
    def test_values_are_listed_with_counts_most_common_first(self):
        report = audit_rows(customer('C1', 'pending'), customer('C2', 'Maybe'), customer('C3', 'Maybe'))
        self.assertEqual(report['unrecognized_outcomes'],
                         {'distinct_values': 2, 'most_common': [{'value': 'Maybe', 'count': 2},
                                                                {'value': 'pending', 'count': 1}]})

    def test_the_word_unknown_is_unrecognised_unless_mapped(self):
        self.assertEqual(audit_rows(customer('C1', 'unknown'))['outcome_counts']['invalid'], 1)
        mapped = audit_rows(customer('C1', 'unknown'), outcome_map={'unknown': 'unknown'})
        self.assertEqual(mapped['outcome_counts']['unknown'], 1)

    def test_blank_outcomes_are_unknown_not_unrecognised(self):
        self.assertEqual(audit_rows(customer('C1', ''))['unrecognized_outcomes']['distinct_values'], 0)

    def test_listing_is_limited_so_free_text_cannot_flood_the_report(self):
        report = audit_rows(*(customer(f'C{i}', f'note {i} ' + 'x' * 100) for i in range(25)))
        listing = report['unrecognized_outcomes']
        self.assertEqual(listing['distinct_values'], 25)
        self.assertEqual(len(listing['most_common']), 10)
        self.assertTrue(all(len(item['value']) <= 61 for item in listing['most_common']))


class ConfirmedOutcomeMap(unittest.TestCase):
    def test_mapped_codes_give_the_true_rate(self):
        report = audit_rows(*YES_NO_AND_Y, outcome_map={'y': 'yes'})
        self.assertEqual(report['overall']['yes'], 100)
        self.assertEqual(report['overall']['known_denominator'], 200)
        self.assertEqual(report['overall']['observed_rate'], 0.5)

    def test_map_also_applies_to_group_rates(self):
        report = audit_rows(*YES_NO_AND_Y, outcome_map={'y': 'yes'})
        self.assertEqual(report['groups']['channel'][0]['observed_rate'], 0.5)

    def test_map_is_recorded_in_the_report(self):
        report = audit_rows(customer('C1', 'Y'), outcome_map={'y': 'yes'})
        self.assertEqual(report['outcome_map'], {'y': 'yes'})

    def test_value_can_be_mapped_to_unknown(self):
        report = audit_rows(customer('C1', 'yes'), customer('C2', 'pending'),
                            outcome_map={'pending': 'unknown'})
        self.assertEqual(report['overall']['unknown'], 1)
        self.assertEqual(report['overall']['invalid'], 0)

    def test_partly_mapped_codes_still_withhold_rates(self):
        report = audit_rows(customer('C1', 'Y'), customer('C2', 'N'), outcome_map={'y': 'yes'})
        self.assertEqual(report['rates_blocked_reasons'], ['unmapped_outcome_codes'])


class OutcomeMapOption(unittest.TestCase):
    def test_codes_are_read_without_regard_to_case_or_spaces(self):
        self.assertEqual(engine.parse_outcome_map(' Y = yes , N=NO'), {'y': 'yes', 'n': 'no'})

    def test_invalid_maps_are_rejected(self):
        for text, reason in (('Y', 'code=meaning'), ('Y=maybe', 'yes, no or unknown'),
                             ('=no', 'blank'), ('yes=no', 'already'), ('Y=yes,y=no', 'twice')):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, reason):
                engine.parse_outcome_map(text)

    def test_command_line_applies_the_map(self):
        report = run_cli_json('audit', DEMO_CSV, '--outcome-map', 'pending=no')
        self.assertEqual(report['overall']['no'], 6)

    def test_command_line_rejects_an_empty_map(self):
        status, _, stderr = run_cli('audit', DEMO_CSV, '--outcome-map', '')
        self.assertEqual(status, 2)
        self.assertIn('code=meaning', stderr)

    def test_command_line_reports_an_invalid_map(self):
        status, _, stderr = run_cli('audit', DEMO_CSV, '--outcome-map', 'pending=later')
        self.assertEqual(status, 2)
        self.assertIn('yes, no or unknown', stderr)


class DuplicateIds(unittest.TestCase):
    def test_amount_summary_is_withheld_with_the_rates(self):
        report = audit_rows(customer('C1', amount='1000'), customer('C1', amount='1000'),
                            customer('C2', amount='10'))
        self.assertEqual(report['observed_amounts'], {'n': None, 'mean': None, 'median': None})
        self.assertEqual(report['rates_blocked_reasons'], ['duplicate_or_missing_ids'])

    def test_both_reasons_are_reported_together(self):
        report = audit_rows(customer('C1', 'Y'), customer('C1', 'Y'))
        self.assertEqual(report['rates_blocked_reasons'],
                         ['duplicate_or_missing_ids', 'unmapped_outcome_codes'])


if __name__ == '__main__':
    unittest.main()
