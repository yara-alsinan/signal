import unittest
from market_context import load_market,market_snapshot,peer_comparison,dip_outcomes
class MarketTests(unittest.TestCase):
    def test_original_archive_scope_and_order(self):
        meta,rows=load_market();self.assertEqual(meta['companies'],33);self.assertEqual(meta['end'],'2026-09-18');self.assertEqual(len(rows),47322)
        nvda=market_snapshot('NVDA',22);self.assertEqual(len(nvda['series']),22)
        self.assertEqual(nvda['series'],sorted(nvda['series'],key=lambda r:r['date']))
    def test_peer_rebasing_and_event_horizon(self):
        points=peer_comparison(['NVDA','MSFT']);self.assertEqual(points[0]['NVDA'],100);self.assertEqual(points[0]['MSFT'],100)
        meta,rows=load_market();outcomes=dip_outcomes('NVDA');self.assertTrue(outcomes)
        series=[r for r in rows if r['symbol']=='NVDA']
        for event in outcomes:
            i=next(i for i,r in enumerate(series) if r['date']==event['date'])
            self.assertLess(i+21,len(series))
            self.assertAlmostEqual(event['return_21_trading_days'],(series[i+21]['close']/series[i]['close']-1)*100)
if __name__=='__main__':unittest.main()
