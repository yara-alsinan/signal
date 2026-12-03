"""Check evaluation capture without real clients, credentials, or network."""
import unittest
from unittest.mock import patch
from evaluate import capture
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
