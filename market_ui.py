"""Native market archive view, reused from Stock Sense data and methodology."""
import math
import streamlit as st
from market_context import load_market,market_snapshot,peer_comparison,dip_outcomes


def render_market_context():
    st.subheader('Market context · Stock Sense archive')
    st.caption('Observe a historical move, then investigate the business. Archive ends September 18, 2026; these are not live quotes. Market context covers 33 companies; filing AI currently supports NVIDIA only.')
    if not st.toggle('Open the Stock Sense market archive',key='show_market'):
        return
    metadata,rows=load_market();companies={r['symbol']:r['company'] for r in rows}
    symbol=st.selectbox('Market company',sorted(companies),index=sorted(companies).index('NVDA'),format_func=lambda s:s+' · '+companies[s],key='market_company')
    ranges={'1 month':22,'6 months':126,'1 year':252,'3 years':756,'All history':0}
    period=st.segmented_control('Price-chart range',list(ranges),default='1 year',key='market_range') or '1 year'
    snapshot=market_snapshot(symbol,ranges[period]);last=snapshot['latest']
    cards=st.columns(3)
    cards[0].metric('Archive close · '+last['date'],'$%.2f'%last['close'])
    cards[1].metric('One-year price change','%+.1f%%'%last['return_1y_pct'],delta_color='off')
    cards[2].metric('From 52-week high','%+.1f%%'%last['drawdown_from_52w_high_pct'],delta_color='off')
    st.line_chart([{'Date':r['date'],'Close ($)':r['close']} for r in snapshot['series']],x='Date',y='Close ($)',alt='Historical closing prices for '+symbol)
    st.caption(snapshot['limitation'])
    if st.button('Investigate NVIDIA customer concentration',key='market_to_research',disabled=symbol!='NVDA'):
        st.session_state['custom_question']='What does NVIDIA disclose about customer concentration, and what do the retrieved excerpts leave uncertain about future demand?'
        st.info('The question is ready in the research form below. Research NVIDIA uses Parley credits only when you click it.')
    if st.button('Draft a notebook question from this market observation',key='market_to_notebook',disabled=symbol!='NVDA'):
        st.session_state['notebook_choice']=0
        st.session_state['note_0_title']='Investigate NVIDIA market context on '+last['date']
        st.session_state['note_0_hypothesis']=''
        st.session_state['note_0_supporting_evidence']='Stock Sense archive: NVIDIA close $%.2f on %s; one-day price change %+.2f%%. Archive ends %s. Source: https://github.com/yara-alsinan/PS1 . This is market context, not a filing disclosure or explanation of the price move.'%(last['close'],last['date'],last['return_1d_pct'],metadata['end'])
        st.session_state['note_0_contrary_evidence']=''
        st.session_state['note_0_unknowns']='What company disclosures are relevant? The archive alone does not establish the cause of the price change.'
        st.session_state['note_0_next_check']='Research the dated filing, attach the saved answer and its sources, then revisit this question when another report is imported.'
        st.session_state['note_0_status']='Investigating'
        st.info('A draft is ready in Research notebook below. Review it and click Save notebook entry to keep it. No AI request was made.')
    compare_symbols=st.multiselect('Compare historical prices · indexed to 100',sorted(companies),default=['AAPL','MSFT','NVDA'],max_selections=4,key='market_peers')
    if compare_symbols:
        st.line_chart(peer_comparison(compare_symbols),x='Date',y=compare_symbols,y_label='Index · first value = 100',alt='One-year indexed price comparison for selected archived companies')
    latest=[r for r in rows if r['date']==metadata['end']]
    map_rows=[{'Company':r['symbol'],'Sector':r['sector'],'One-year return (%)':r['return_1y_pct'],'From 52-week high (%)':r['drawdown_from_52w_high_pct'],'Volume scale':math.log10(max(1,r['volume']))} for r in latest]
    st.scatter_chart(map_rows,x='One-year return (%)',y='From 52-week high (%)',color='Sector',size='Volume scale',alt='Archived company one-year return versus drawdown; bubble size uses log-scaled trading volume')
    st.caption('Snapshot date: '+metadata['end']+'. Company sectors and volume scaling are descriptive, not recommendations.')
    sectors={}
    for row in latest:sectors.setdefault(row['sector'],[]).append(row['return_1y_pct'])
    st.bar_chart([{'Sector':name,'Average one-year price return (%)':sum(values)/len(values)} for name,values in sectors.items()],x='Sector',y='Average one-year price return (%)',horizontal=True,alt='Average archived one-year price return for three selected companies in each sector')
    flags=sorted([r for r in rows if r['dip_flag']],key=lambda r:r['date'],reverse=True)[:8]
    st.dataframe([{'Date':r['date'],'Company':r['symbol'],'One-day return (%)':r['return_1d_pct'],'Volume / 30-day average':r['volume_vs_30d_avg']} for r in flags],hide_index=True,alt='Recent historical Stock Sense dip flags')
    outcomes=dip_outcomes(symbol);higher=sum(r['return_21_trading_days']>0 for r in outcomes);lower=sum(r['return_21_trading_days']<0 for r in outcomes)
    if outcomes:
        st.bar_chart([{'Outcome':'Higher','Events':higher},{'Outcome':'Lower','Events':lower},{'Outcome':'Unchanged','Events':len(outcomes)-higher-lower}],x='Outcome',y='Events',alt='Historical price direction 21 trading days after dip flags for '+symbol)
    st.caption('Dip flag: daily price change ≤ −5% and volume ≥ 1.25× the 30-day average. Follow-up outcomes use 21 trading days and exclude incomplete windows. These retrospective observations do not establish that future dips recover.')
