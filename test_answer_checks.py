"""Checks detect documented failures; no claim of general answer verification."""
import unittest
from answer_checks import review_warnings
from research_tools import get_financial_comparison, get_topic_evidence
from research_brief import brief_html


class AnswerChecksTests(unittest.TestCase):
    def test_reversed_comparison_is_flagged_but_correct_comparison_is_not(self):
        self.assertTrue(review_warnings('161.1%, which exceeds the 163.6% EPS growth.', {}))
        self.assertFalse(review_warnings('163.6%, which exceeds the 161.1% income growth.', {}))

    def test_topic_rate_attached_to_wrong_measure_and_period(self):
        sources={'E2':get_topic_evidence('profitability'), 'F1':get_financial_comparison()}
        self.assertEqual(len(review_warnings('R&D expenses grew 120% in H1 fiscal 2026.', sources)), 2)
        self.assertFalse(review_warnings('Compute infrastructure increased 120%. Six months ended 2026-07-26.', sources))

    def test_export_preserves_answer_and_warning(self):
        answer='161.1%, which exceeds the 163.6% EPS growth. [F1]'
        html=brief_html('Question', {'answer':answer,'sources':{'F1':get_financial_comparison()}})
        self.assertIn('Needs review:',html)
        self.assertIn(answer,html)
