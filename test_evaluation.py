"""Check evaluation capture without real clients, credentials, or network."""
import unittest
import tempfile
import io
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from evaluate import capture, main
from parley_client import ParleyError


class EvaluationTests(unittest.TestCase):
    def test_answer_is_not_automatically_scored(self):
        with patch("evaluate.run_research", return_value={"answer": "A test answer"}):
            record = capture("Q09", object())
        self.assertEqual(record["status"], "answer_returned")
        self.assertTrue(all(v is None for v in record["scores"].values()))

    def test_failure_retained_without_raw_error(self):
        with patch("evaluate.run_research", side_effect=ParleyError("private error detail")):
            record = capture("Q10", object())
        self.assertEqual(record["status"], "research_failed")
        self.assertNotIn("private error detail", str(record))

    def test_capture_records_only_safe_failure_category(self):
        with patch('evaluate.run_research',side_effect=ParleyError('private response',category='selection_not_json')):
            record=capture('Q01',object())
        self.assertEqual(record['failure_category'],'selection_not_json')
        self.assertNotIn('private response',str(record))

    def test_live_batch_stops_after_first_failure(self):
        failure={'id':'Q01','question':'Revenue question','status':'research_failed','error':'safe failure','failure_category':'selection_not_json'}
        with tempfile.TemporaryDirectory() as folder, \
                patch('evaluate.__file__',str(Path(folder)/'evaluate.py')), \
                patch('evaluate.ParleyClient',return_value=object()), \
                patch('evaluate.capture',return_value=failure) as run, \
                patch('sys.argv',['evaluate.py','--ids','Q01','Q02','--live']), redirect_stdout(io.StringIO()):
            self.assertEqual(main(),1)
            self.assertEqual(run.call_count,1)
