import unittest
from financial_history import annual_history
class FinancialHistoryTests(unittest.TestCase):
    def test_history_has_annual_periods_and_provenance(self):
        h=annual_history();self.assertGreaterEqual(len(h['rows']),5)
        for r in h['rows']:
            self.assertTrue(330<=r['Period days']<=380)
            self.assertEqual(r['sources']['Revenue']['unit'],'USD')
            self.assertLessEqual(r['sources']['Revenue']['filed'],h['as_of'])
    def test_excludes_future_and_quarterly_values(self):
        rows=[dict(start='2024-01-01',end='2024-12-31',filed='2025-02-01',form='10-K',accn='old',val=100),dict(start='2024-01-01',end='2024-12-31',filed='2026-02-01',form='10-K',accn='new',val=200),dict(start='2025-01-01',end='2025-03-31',filed='2025-05-01',form='10-K',accn='quarter',val=999)]
        data={'cik':1045810,'facts':{'us-gaap':{'Revenues':{'units':{'USD':rows}}}}}
        h=annual_history(data,'2025-12-01');self.assertEqual(len(h['rows']),1);self.assertEqual(h['rows'][0]['Revenue'],100)
        self.assertIsNone(h['rows'][0]['Operating cash flow'])
if __name__=='__main__':unittest.main()
