"""Interface smoke checks with credential loading explicitly blocked."""

from pathlib import Path
import unittest
import tempfile
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from research_tools import get_financial_comparison


class InterfaceTests(unittest.TestCase):
    def test_retained_live_error_shows_warning_without_rewriting_answer(self):
        import json
        record = json.loads((Path(__file__).parent / 'evaluation/full-workspace-12/raw/Q06.json').read_text())
        with patch('parley_client.load_local_key', side_effect=AssertionError('Forbidden')) as key:
            app = AppTest.from_file(str(Path(__file__).with_name('app.py')))
            app.session_state['research_result'] = record['result']
            app.session_state['research_question'] = record['question']
            app.run(timeout=30)
            self.assertFalse(app.exception)
            self.assertTrue(any('does not exceed' in w.value for w in app.warning))
            self.assertEqual(app.session_state['research_result']['answer'], record['result']['answer'])
            key.assert_not_called()

    def test_filing_check_failure_preserves_last_success(self):
        from filing_check import summarize_submissions
        from history import save_filing_check
        from test_filing_check import fixture
        save_filing_check(summarize_submissions(fixture()))
        with patch("filing_check.check_filings", side_effect=OSError("Offline")), \
                patch("parley_client.load_local_key", side_effect=AssertionError("Forbidden")) as key:
            app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run(timeout=30)
            app.button(key="check_filings").click().run(timeout=30)
            self.assertFalse(app.exception)
            self.assertTrue(app.error)
            self.assertTrue(any("Last saved metadata check/import" in item.value for item in app.caption))
            key.assert_not_called()

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.db_patch = patch("history.DB_PATH", Path(self.folder.name) / "history.sqlite3")
        self.db_patch.start()
        self.addCleanup(self.db_patch.stop)

    def test_open_saved_answer_in_fresh_session_without_model(self):
        from history import save_research
        save_research("Saved question", {"answer": "Previously saved answer [F1]",
                      "sources": {"F1": get_financial_comparison()}, "total_tokens": 10,
                      "model_requests": 2})
        with patch("parley_client.load_local_key", side_effect=AssertionError("Forbidden")) as key, \
                patch("agent.run_research", side_effect=AssertionError("No paid call")) as model:
            app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run(timeout=30)
            app.button(key="open_history").click().run(timeout=30)
            self.assertFalse(app.exception)
            self.assertTrue(any("Previously saved answer" in item.value for item in app.markdown))
            key.assert_not_called()
            model.assert_not_called()

    def test_saved_answer_from_before_derived_fields_still_displays(self):
        source = get_financial_comparison()
        shares = source["metrics"]["Diluted weighted-average shares"]
        shares.pop("change_in_millions_of_shares")
        shares.pop("absolute_change")
        with patch("parley_client.load_local_key", side_effect=AssertionError("Credential access forbidden")) as key:
            app = AppTest.from_file(str(Path(__file__).with_name("app.py")))
            app.session_state["research_result"] = {
                "answer": "Saved answer [F1]", "sources": {"F1": source},
                "model_requests": 2, "total_tokens": 100}
            app.session_state["research_question"] = "Earlier EPS question"
            app.run(timeout=20)
            self.assertEqual(len(app.exception), 0)
            self.assertTrue(any("-233 million shares" in item.value for item in app.caption))
            key.assert_not_called()

    def test_opening_and_selecting_do_not_load_key(self):
        with patch("parley_client.load_local_key", side_effect=AssertionError("Credential access forbidden")) as key:
            app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run(timeout=20)
            self.assertEqual(len(app.exception), 0)
            self.assertGreaterEqual(len(app.metric), 6)
            self.assertEqual(app.metric[0].value, "$177.8B")
            app.selectbox[0].select("Earnings per share").run()
            self.assertEqual(len(app.exception), 0)
            key.assert_not_called()

    def test_research_displays_mock_answer_and_sources(self):
        result = {"answer": "Revenue grew 95.8% [F1].", "sources": {
            "F1": get_financial_comparison()},
            "model_requests": 2, "total_tokens": 100}
        with patch("parley_client.load_local_key", side_effect=AssertionError("Credential access forbidden")) as key, \
                patch("parley_client.ParleyClient.__init__", return_value=None), \
                patch("agent.run_research", return_value=result):
            app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run(timeout=20)
            app.button[0].click().run(timeout=20)
            self.assertEqual(len(app.exception), 0)
            self.assertTrue(any("Revenue grew 95.8%" in item.value for item in app.markdown))
            self.assertEqual(len(app.table), 1)
            table = app.table[0].value
            self.assertEqual(table.loc[table["Measure"] == "Diluted weighted-average shares", "Change"].iloc[0], "-0.9%")
            self.assertTrue(any("-233 million shares" in item.value for item in app.caption))
            self.assertTrue(any(item.value == "AI interpretation and evidence limits" for item in app.subheader))
            key.assert_not_called()


if __name__ == "__main__":
    unittest.main()
