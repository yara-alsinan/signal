"""Stock Sense historical market archive. No network requests or model calls."""
from functools import lru_cache
from pathlib import Path
import gzip,json

FILE=Path(__file__).resolve().parent/'data/stock-sense-market.json.gz'
@lru_cache(maxsize=1)
def load_market():
    archive=json.loads(gzip.decompress(FILE.read_bytes()))
    rows=[]
    for symbol,item in archive['series'].items():
        for values in item['rows']:
            rows.append(dict(zip(archive['columns'],values),symbol=symbol,company=item['company'],sector=item['sector']))
    return archive['metadata'],sorted(rows,key=lambda r:(r['date'],r['symbol']))


def market_snapshot(symbol='NVDA',window=252):
    metadata,rows=load_market();series=[r for r in rows if r['symbol']==symbol]
    if not series:raise ValueError('Company not in market archive.')
    selected=series[-window:] if window else series
    latest=series[-1]
    return dict(metadata=metadata,series=selected,latest=latest,
                limitation='Historical closing prices from the Stock Sense archive, not live prices. Returns are price changes, not total returns; split-adjustment and dividend treatment have not been independently revalidated here.')


def peer_comparison(symbols,window=252):
    _,rows=load_market();result={}
    for symbol in symbols:
        series=[r for r in rows if r['symbol']==symbol][-window:]
        if not series or not series[0]['close']:continue
        first=series[0]['close']
        for row in series:
            result.setdefault(row['date'],{'Date':row['date']})[symbol]=row['close']/first*100
    return sorted(result.values(),key=lambda r:r['Date'])


def dip_outcomes(symbol=None):
    _,rows=load_market();groups={}
    for row in rows:
        if symbol is None or row['symbol']==symbol:groups.setdefault(row['symbol'],[]).append(row)
    outcomes=[]
    for company,series in groups.items():
        for i,row in enumerate(series):
            if row['dip_flag'] and i+21<len(series) and row['close']:
                outcomes.append(dict(symbol=company,date=row['date'],return_21_trading_days=(series[i+21]['close']/row['close']-1)*100))
    return outcomes
