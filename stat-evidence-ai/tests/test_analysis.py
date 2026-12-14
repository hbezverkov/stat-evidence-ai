import csv
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('analyze', ROOT/'.claude/skills/statistical-evidence/scripts/analyze.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
DEMO = ROOT/'examples/synthetic_campaign.csv'

class TestAnalysis(unittest.TestCase):
    def setUp(self): self.r = m.audit(DEMO)
    def test_rows(self): self.assertEqual(self.r['rows'],12)
    def test_columns(self): self.assertEqual(self.r['columns'],7)
    def test_yes(self): self.assertEqual(self.r['overall']['yes'],5)
    def test_no(self): self.assertEqual(self.r['overall']['no'],5)
    def test_unknown(self): self.assertEqual(self.r['overall']['unknown'],1)
    def test_invalid(self): self.assertEqual(self.r['overall']['invalid'],1)
    def test_denominator(self): self.assertEqual(self.r['overall']['known_denominator'],10)
    def test_rate(self): self.assertEqual(self.r['overall']['observed_rate'],0.5)
    def test_bounds(self): self.assertEqual(self.r['overall']['all_row_rate_bounds'],[5/12,7/12])
    def test_group_reconciliation(self):
        for groups in self.r['groups'].values(): self.assertEqual(sum(g['total'] for g in groups),12)
    def test_missing_group(self): self.assertTrue(any(g['group'] is None for g in self.r['groups']['channel']))
    def test_missing_amounts(self): self.assertEqual(self.r['missing']['purchase_amount'],7)
    def test_observed_amount_mean(self): self.assertEqual(self.r['observed_amounts']['mean'],53)
    def test_all_unknown(self): self.assertIsNone(m.rate_summary(['unknown'])['observed_rate'])
    def test_empty(self): self.assertIsNone(m.rate_summary([])['all_row_rate_bounds'])
    def test_normalization(self): self.assertEqual(m.outcome(' YES '),'yes')
    def mutate(self, fn):
        with DEMO.open(newline='') as f: rows=list(csv.reader(f))
        fn(rows)
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'x.csv'
            with p.open('w',newline='') as f: csv.writer(f).writerows(rows)
            return m.audit(p)
    def test_duplicate_blocks(self):
        r=self.mutate(lambda rows: rows.append(rows[1])); self.assertIsNone(r['overall']); self.assertEqual(r['duplicate_id_extra_rows'],1)
    def test_missing_id_blocks(self): self.assertTrue(self.mutate(lambda rows: rows[1].__setitem__(0,''))['customer_rates_blocked'])
    def test_bad_number(self): self.assertEqual(self.mutate(lambda rows: rows[1].__setitem__(5,'NaN'))['invalid_amounts'],1)
    def test_negative_amount(self): self.assertEqual(self.mutate(lambda rows: rows[1].__setitem__(5,'-3'))['negative_amounts'],1)
    def test_negative_days(self): self.assertEqual(self.mutate(lambda rows: rows[1].__setitem__(4,'-1'))['invalid_days'],1)
    def test_malformed_row(self):
        with self.assertRaises(ValueError): self.mutate(lambda rows: rows[1].append('extra'))
    def test_wilson_zero(self): self.assertAlmostEqual(m.wilson(0,10)[1],0.2775328,places=6)
    def test_wilson_half(self): self.assertAlmostEqual(m.wilson(5,10)[0],0.2365931,places=6)
    def test_fisher_identical(self): self.assertEqual(m.fisher(5,10,5,10),1)
    def test_fisher_extreme(self): self.assertAlmostEqual(m.fisher(0,5,5,5),2/252)
    def test_fisher_swap(self): self.assertEqual(m.fisher(1,7,5,9),m.fisher(5,9,1,7))
    def test_difference(self): self.assertAlmostEqual(m.compare(20,100,30,100,True)['difference_percentage_points'],10)
    def test_zero_baseline(self): self.assertIsNone(m.compare(0,10,2,10,True)['relative_lift'])
    def test_independence_required(self):
        with self.assertRaises(ValueError): m.compare(1,2,1,2)
    def test_invalid_counts(self):
        with self.assertRaises(ValueError): m.compare(4,3,1,2,True)
    def test_cap(self):
        with self.assertRaises(ValueError): m.fisher(1,6000,1,6000)

if __name__=='__main__': unittest.main()
