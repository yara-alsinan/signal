"""Notebook, report-import and comparison panels. No model clients are created here."""
import json
import sqlite3
from urllib.error import URLError
import streamlit as st
from history import list_research
from research_notebook import list_notes, save_note, note_revisions, STATUSES
from filing_workspace import list_reports, ingest_report, download_report, compare_reports
from financial_history import annual_history


@st.cache_data(show_spinner=False,max_entries=2)
def _annual_history():
    return annual_history()


def render_annual_history():
    with st.expander('Annual financial history · eight fiscal years'):
        data=_annual_history()
        st.caption('Available as of '+data['as_of']+'. Annual fiscal periods are separate from the six-month dashboard.')
        rows=[{'Fiscal period end':r['Period end'],**{name+' ($B)':r[name]/1e9 if r[name] is not None else None for name in ('Revenue','Operating cash flow','Net income')}} for r in data['rows']]
        st.line_chart(rows,x='Fiscal period end',y=['Revenue ($B)','Operating cash flow ($B)','Net income ($B)'],y_label='USD billions · annual',alt='Eight fiscal years of NVIDIA revenue, operating cash flow and net income')
        st.line_chart([{'Fiscal period end':r['Period end'],'Operating margin (%)':r['Operating margin (%)']} for r in data['rows']],x='Fiscal period end',y='Operating margin (%)',alt='Annual NVIDIA operating margin')
        st.caption(data['selection_method']+' '+data['limitations'])
        with st.expander('History sources and periods'):st.json(data)


def render_notebook():
    st.divider();st.subheader('Research notebook')
    st.caption('Track a question, supporting and contrary evidence, unknowns, and the next check. Notes stay local and are not AI-verified conclusions.')
    try:
        notes=list_notes();options={0:'New research question',**{n['id']:n['title']+' · '+n['status'] for n in notes}}
        if 'notebook_pending' in st.session_state:st.session_state['notebook_choice']=st.session_state.pop('notebook_pending')
        note_id=st.selectbox('Notebook entry',list(options),format_func=lambda value:options[value],key='notebook_choice')
        note=next((n for n in notes if n['id']==note_id),{})
        links={0:'No saved answer linked',**{r['id']:r['question'] for r in list_research()}}
        prefix='note_%s_'%note_id
        with st.form('notebook_form'):
            values={}
            values['title']=st.text_input('Research question',value=note.get('title',''),max_chars=160,key=prefix+'title',placeholder='Is revenue growth converting into operating cash flow?')
            for key,label in [('hypothesis','Working hypothesis'),('supporting_evidence','Supporting evidence and source IDs'),('contrary_evidence','Contrary evidence'),('unknowns','What remains unknown?'),('next_check','What should the next filing or review establish?')]:
                values[key]=st.text_area(label,value=note.get(key,''),max_chars=8000,key=prefix+key)
            values['status']=st.selectbox('Research status',list(STATUSES),index=list(STATUSES).index(note.get('status','Investigating')),key=prefix+'status')
            linked=note.get('research_id') or 0
            link=st.selectbox('Link an original saved answer and its sources',list(links),index=list(links).index(linked) if linked in links else 0,format_func=lambda value:links[value],key=prefix+'research')
            save=st.form_submit_button('Save notebook entry',key='save_notebook')
        if save:
            st.session_state['notebook_pending']=save_note(values,research_id=link or None,note_id=note_id or None)
            st.rerun()
        if note_id:
            revisions=note_revisions(note_id)
            st.caption('Created %s · updated %s · %d saved revisions'%(note['created_at'],note['updated_at'],len(revisions)))
            with st.expander('Original notebook revisions'):st.json(revisions)
            st.download_button('Download notebook entry',json.dumps(note,indent=2),file_name='Signal-Research-Note.json',mime='application/json',key='download_note',on_click='ignore')
    except (ValueError,OSError,sqlite3.Error):
        st.error('Notebook could not be loaded or saved. Use a question of 3–160 characters and a valid saved-answer link. Earlier records are preserved.')


def render_filing_workspace():
    st.divider();st.subheader('Filing workspace')
    st.caption('Import a newer NVIDIA report, research its text, and compare evidence with an earlier filing. Importing does not update the baseline financial charts.')
    if st.session_state.get('filing_imported'):
        st.success('Imported '+st.session_state.pop('filing_imported')+'. It is now available in the research and evidence filing selectors.')
    with st.expander('Import a newer SEC report'):
        st.markdown('[SEC submissions metadata](https://data.sec.gov/submissions/CIK0001045810.json) · [NVIDIA filings](https://www.sec.gov/edgar/browse/?CIK=1045810&owner=exclude)')
        st.caption('Supply the submissions JSON and matching report HTML or UTF-8 text. Company, form and period must match. A manual file is not independently authenticated against SEC.')
        metadata=st.file_uploader('NVIDIA submissions metadata JSON',type=['json'],key='report_metadata')
        report=st.file_uploader('SEC report HTML or text',type=['htm','html','txt'],key='report_upload')
        accession=st.text_input('Newer filing accession',placeholder='0001045810-26-000000',max_chars=20,key='report_accession')
        if st.button('Validate and import report',key='ingest_report',disabled=metadata is None or report is None):
            try:
                if metadata is None or report is None:raise ValueError('Choose both files.')
                st.session_state['filing_imported']=ingest_report(metadata.getvalue(),report.getvalue(),accession.strip());st.rerun()
            except (ValueError,OSError,KeyError,TypeError,IndexError,sqlite3.Error):st.error('Import failed validation. Check metadata, accession, NVIDIA name, form and report date. Originals are preserved.')
        if st.button('Download and import from SEC',key='download_report',disabled=not accession.strip()):
            try:
                st.session_state['filing_imported']=download_report(accession.strip());st.rerun()
            except (URLError,OSError,ValueError,KeyError,TypeError,IndexError,sqlite3.Error):st.error('SEC download/import unavailable. Automated access may be blocked; use manual files. No automatic retry was made; earlier research is preserved.')
    with st.expander('Compare two filings around a research question'):
        reports=list_reports();labels={r['accession']:'%s · filed %s'%(r['form'],r['filed']) for r in reports}
        if len(reports)<2:st.info('Import a newer report to compare it with the baseline. Synthetic examples are not presented as real filings.')
        else:
            old=st.selectbox('Earlier report',list(labels),index=len(labels)-1,format_func=lambda value:labels[value],key='compare_old')
            new=st.selectbox('Later report',list(labels),format_func=lambda value:labels[value],key='compare_new')
            query=st.text_input('Question or topic to compare',placeholder='Customer concentration',max_chars=400,key='compare_topic')
            if st.button('Compare filing evidence',key='compare_reports'):
                try:st.session_state['filing_comparison']=compare_reports(old,new,query)
                except (ValueError,OSError,KeyError,TypeError,sqlite3.Error):
                    st.session_state.pop('filing_comparison',None);st.error('Choose different filings in date order and enter a topic of 3–400 characters.')
            if st.session_state.get('filing_comparison'):
                result=st.session_state['filing_comparison'];st.caption(result['limitation'])
                left,right=st.columns(2)
                for column,side,report_key in [(left,'before','old_report'),(right,'after','new_report')]:
                    with column:
                        meta=result[report_key];st.markdown('**Filed %s · %s**'%(meta['filed'],meta['accession']))
                        for source in result[side]['matches']:
                            st.write(source['quote']);st.caption('[%s] · characters %d–%d'%(source['source_id'],source['locator']['start'],source['locator']['end']))
                        if not result[side]['matches']:st.info('No matching excerpts; try another query.')
                        st.markdown('[Open SEC source](%s)'%meta['source_url'])
                with st.expander('Candidate excerpt text differences'):st.code(result['excerpt_diff'],language='diff')
