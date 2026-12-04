"""UI checks isolate all credentials, paid calls and local persistent history."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from filing_search import search_filing

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        db=patch('history.DB_PATH',Path(folder.name)/'history.sqlite3');db.start();self.addCleanup(db.stop)
        key=patch('parley_client.load_local_key',side_effect=AssertionError('Forbidden'));self.key=key.start();self.addCleanup(key.stop)

    def test_free_search_and_chart_views_do_not_call_model(self):
        with patch('agent.run_research',side_effect=AssertionError('No paid call')) as model:
            app=AppTest.from_file(str(Path(__file__).with_name('app.py'))).run(timeout=30)
            app.text_input(key='filing_query').set_value('customer concentration')
            app.button(key='search_evidence').click().run(timeout=30)
            self.assertFalse(app.exception)
            self.assertEqual(len(app.metric),6)
            self.assertTrue(any('Concentration of Revenue' in item.value for item in app.markdown))
            self.key.assert_not_called();model.assert_not_called()

    def test_custom_question_sent_and_brief_available(self):
        source=search_filing('customer concentration')['matches'][0]
        result={'answer':'Candidate evidence [%s].'%source['source_id'],'sources':{source['source_id']:source},
                'trace':[{'tool':'search_filing','ok':True}],'model_requests':2,'total_tokens':100}
        with patch('parley_client.ParleyClient.__init__',return_value=None),patch('agent.run_research',return_value=result) as research:
            app=AppTest.from_file(str(Path(__file__).with_name('app.py'))).run(timeout=30)
            question='What does NVIDIA disclose about customer concentration?'
            app.text_area(key='custom_question').set_value(question)
            app.button(key='run_research').click().run(timeout=30)
            self.assertFalse(app.exception)
            self.assertEqual(research.call_args.args[0],question)
            self.assertEqual(app.session_state['research_question'],question)
            self.assertTrue(app.get('download_button'))
            self.key.assert_not_called()


class ProductLoopTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        db=patch('history.DB_PATH',Path(folder.name)/'history.sqlite3');db.start();self.addCleanup(db.stop)
        key=patch('parley_client.load_local_key',side_effect=AssertionError('Forbidden'));self.key=key.start();self.addCleanup(key.stop)

    def test_notebook_saves_and_revises_without_model(self):
        from research_notebook import list_notes,note_revisions
        with patch('agent.run_research',side_effect=AssertionError('No paid call')) as model:
            app=AppTest.from_file(str(Path(__file__).with_name('app.py'))).run(timeout=30)
            app.text_input(key='note_0_title').set_value('Does cash collection keep pace?')
            app.text_area(key='note_0_unknowns').set_value('Exact payment-term contribution unknown.')
            app.text_area(key='note_0_next_check').set_value('Compare the next report.')
            app.button(key='save_notebook').click().run(timeout=30)
            self.assertFalse(app.exception)
            notes=list_notes();self.assertEqual(len(notes),1)
            note_id=notes[0]['id']
            app.text_area(key='note_%s_hypothesis'%note_id).set_value('Receivables timing needs investigation.')
            app.button(key='save_notebook').click().run(timeout=30)
            self.assertFalse(app.exception);self.assertEqual(len(note_revisions(note_id)),2)
            self.key.assert_not_called();model.assert_not_called()

    def test_market_archive_opens_without_research_calls(self):
        with patch('agent.run_research',side_effect=AssertionError('No paid call')) as model:
            app=AppTest.from_file(str(Path(__file__).with_name('app.py'))).run(timeout=30)
            app.toggle(key='show_market').set_value(True).run(timeout=30)
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox(key='market_company').value,'NVDA')
            self.assertTrue(any('2026-09-18' in m.label for m in app.metric))
            app.button(key='market_to_notebook').click().run(timeout=30)
            self.assertFalse(app.exception)
            self.assertIn('2026-09-18',app.text_input(key='note_0_title').value)
            self.assertIn('Stock Sense archive',app.text_area(key='note_0_supporting_evidence').value)
            self.key.assert_not_called();model.assert_not_called()

    def test_newer_report_import_and_comparison_controls(self):
        from test_filing_workspace import metadata,report,NEW
        with patch('agent.run_research',side_effect=AssertionError('No paid call')) as model:
            app=AppTest.from_file(str(Path(__file__).with_name('app.py'))).run(timeout=30)
            app.file_uploader(key='report_metadata').upload('submissions.json',metadata())
            app.file_uploader(key='report_upload').upload('report.txt',report())
            app.text_input(key='report_accession').set_value(NEW).run(timeout=30)
            app.button(key='ingest_report').click().run(timeout=30)
            self.assertFalse(app.exception)
            self.assertTrue(any('2026-11-25' in str(option) for option in app.selectbox(key='research_filing').options))
            app.selectbox(key='evidence_filing').select(NEW)
            app.text_input(key='filing_query').set_value('customer concentration')
            app.button(key='search_evidence').click().run(timeout=30)
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['evidence_search']['filed'],'2026-11-25')
            app.text_input(key='compare_topic').set_value('customer concentration').run(timeout=30)
            app.button(key='compare_reports').click().run(timeout=30)
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['filing_comparison']['new_report']['accession'],NEW)
            self.key.assert_not_called();model.assert_not_called()

if __name__=='__main__':unittest.main()
