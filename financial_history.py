"""Comparable annual financial history from saved SEC company facts.

Uses latest available observation per concept/period as of the snapshot date.
No quarter derivation, forward fill or prices. Provenance is retained per value.
"""
from datetime import date
import math
from compare_nvidia import DATA_FILE
import json

CONCEPTS = {'Revenue':('Revenues','RevenueFromContractWithCustomerExcludingAssessedTax'),
            'Operating cash flow':('NetCashProvidedByUsedInOperatingActivities',),
            'Operating income':('OperatingIncomeLoss',),'Net income':('NetIncomeLoss',)}


def annual_history(data=None,as_of='2026-08-26',years=8):
    if data is None:data=json.loads(DATA_FILE.read_text())
    if str(data.get('cik','')).lstrip('0')!='1045810':raise ValueError('This workspace supports NVIDIA only.')
    date.fromisoformat(as_of)
    selected={}
    for label,tags in CONCEPTS.items():
        candidates={}
        for priority,tag in enumerate(tags):
            for row in data.get('facts',{}).get('us-gaap',{}).get(tag,{}).get('units',{}).get('USD',[]):
                try:
                    if row.get('form')!='10-K' or row['filed']>as_of:continue
                    start,end=date.fromisoformat(row['start']),date.fromisoformat(row['end'])
                    if not 330<=(end-start).days+1<=380:continue
                    val=row['val']
                    if isinstance(val,bool) or not isinstance(val,(int,float)) or not math.isfinite(val):continue
                    key=(row['start'],row['end'])
                    rank=(row['filed'],row.get('accn',''),-priority)
                    if key in candidates and candidates[key][0]==rank and candidates[key][1]['value']!=val:
                        raise ValueError('Conflicting facts require source review.')
                    if key not in candidates or rank>candidates[key][0]:
                        candidates[key]=(rank,{'value':val,'filed':row['filed'],'accession':row['accn'],'tag':tag,'unit':'USD'})
                except (KeyError,TypeError):continue
        selected[label]={key:value[1] for key,value in candidates.items()}
    # A period is shown only when revenue is available; missing other measures stay missing.
    periods=sorted(selected['Revenue'],key=lambda p:p[1])[-years:]
    rows=[]
    for start,end in periods:
        row={'Period end':end,'Period start':start,'Period days':(date.fromisoformat(end)-date.fromisoformat(start)).days+1,'sources':{}}
        for label,values in selected.items():
            observation=values.get((start,end));row[label]=observation['value'] if observation else None
            if observation:row['sources'][label]=observation
        row['Operating margin (%)']=(row['Operating income']/row['Revenue']*100) if row['Revenue'] and row['Operating income'] is not None else None
        row['Cash flow / revenue (%)']=(row['Operating cash flow']/row['Revenue']*100) if row['Revenue'] and row['Operating cash flow'] is not None else None
        rows.append(row)
    return {'as_of':as_of,'rows':rows,'period_basis':'Annual periods, 330–380 days; distinct six-month comparisons are shown separately.',
            'selection_method':'Latest 10-K observation for each exact period and metric available on or before the as-of date. Prior years may reflect subsequently reported comparative values.',
            'limitations':'No daily prices, derived quarters or missing-value estimates. Fiscal years can differ by a week. Historical EPS is omitted because split-adjusted comparability needs separate validation.'}
