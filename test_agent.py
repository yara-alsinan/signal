"""Offline checks: no credentials loaded and no network requests made."""

import unittest
from unittest.mock import patch

from agent import run_research as _run_research
from parley_client import ParleyError
from research_tools import execute_tool, get_financial_comparison, get_cash_flow_evidence, get_topic_evidence


def run_research(*args, **kwargs):
    """Retain regression coverage of the earlier free-form transport/citation path."""
    return _run_research(*args, evidence_first=False, **kwargs)


def completion(content=None, names=(), finish="stop"):
    message = {"content": content}
    if names:
        message["tool_calls"] = [
            {"id": "call_%d" % i, "function": {"name": name, "arguments": "{}"}}
            for i, name in enumerate(names)
        ]
    return {"choices": [{"message": message, "finish_reason": finish}],
            "usage": {"total_tokens": 10}}


class FakeClient:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.requests = []

    def complete(self, messages, tools, first=False):
        self.requests.append((list(messages), first))
        return next(self.replies)


class AgentTests(unittest.TestCase):
    def test_topic_evidence_validates_locations_and_distinctions(self):
        margin = get_topic_evidence("profitability")
        eps = get_topic_evidence("eps")
        self.assertIn("Blackwell Ultra", margin["quote"])
        self.assertIn("Gross margin is not operating margin", margin["limitation"])
        self.assertIn("203 million", eps["quote"])
        self.assertIn("not the same measure", eps["limitation"])
        with patch("research_tools.SOURCE") as source:
            source.read_bytes.return_value = b"changed report"
            with self.assertRaises(ValueError): get_topic_evidence("eps")
        self.assertIn("error", execute_tool("get_topic_evidence", '{"topic":"unsupported"}'))

    def test_topic_tool_loop_and_unknown_citation(self):
        request = completion(names=("get_topic_evidence",))
        request["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = '{"topic":"eps"}'
        result = run_research("EPS evidence", FakeClient([request, completion("Note 3 provides EPS computation [E3].")]))
        self.assertIn("E3", result["sources"])
        with self.assertRaises(ParleyError):
            run_research("EPS evidence", FakeClient([request, completion("Unsupported source [E9].")]))

    def test_quarter_is_identified_not_mixed_with_six_months(self):
        result = get_financial_comparison()
        quarter = result["quarterly_revenue_context"]
        self.assertEqual(quarter["value"], 96221000000)
        self.assertEqual(quarter["start"], "2026-04-27")
        self.assertNotEqual(quarter["start"], result["periods"]["current"][0])
        self.assertEqual(result["period_labels"]["prior"], "Six months ended 2025-07-27")
        self.assertEqual(result["period_days"], 182)

    def test_unit_heading_is_verified_not_assumed(self):
        result = get_financial_comparison()["filing_table_units"]
        self.assertEqual(result["displayed_six_month_revenue"] * result["multiplier_to_USD"],
                         result["normalized_revenue_USD"])
        with patch("research_tools.SOURCE") as source:
            source.read_text.return_value = "A different report with no verified unit heading"
            with self.assertRaises(ValueError):
                get_financial_comparison()

    def test_reference_figures(self):
        result = get_financial_comparison()
        self.assertEqual(result["metrics"]["Revenue"]["current"], 177837000000)
        self.assertAlmostEqual(result["metrics"]["Revenue"]["growth_percent"], 95.846, places=2)
        self.assertAlmostEqual(result["revenue_minus_cash_flow_growth_percentage_points"], 21.9, places=1)
        self.assertEqual(result["metrics"]["Diluted weighted-average shares"]["absolute_change"], -233000000)
        self.assertEqual(result["display_values"]["diluted_share_count_change"], "-233 million shares")
        self.assertEqual(result["display_values"]["operating_cash_flow_growth"], "74.0%")

    def test_evidence_matches_snapshot(self):
        result = get_cash_flow_evidence()
        self.assertEqual(result["source_id"], "E1")
        self.assertIn("extended payment terms", result["quote"])

    def test_tool_boundaries(self):
        self.assertIn("error", execute_tool("run_shell", "{}"))
        self.assertIn("error", execute_tool("get_financial_comparison", '{"company":"other"}'))
        self.assertIn("error", execute_tool("get_financial_comparison", "invalid json"))

    def test_research_with_both_tools(self):
        client = FakeClient([
            completion(names=("get_financial_comparison", "get_cash_flow_evidence")),
            completion("Revenue grew 95.8% [F1]. Management mentions extended payment terms [E1]."),
        ])
        result = run_research("Compare growth and explain it", client)
        self.assertEqual(set(result["sources"]), {"F1", "E1"})
        self.assertEqual(result["model_requests"], 2)
        self.assertEqual(result["total_tokens"], 20)
        self.assertTrue(all(item["ok"] for item in result["trace"]))
        self.assertTrue(client.requests[0][1])
        self.assertEqual(client.requests[1][0][-1]["role"], "tool")

    def test_unretrieved_citation_rejected(self):
        with self.assertRaises(ParleyError):
            run_research("Explain", FakeClient([completion("A claim [F1].")]))

    def test_request_limit(self):
        client = FakeClient([completion(names=("get_financial_comparison",)) for _ in range(4)])
        with self.assertRaisesRegex(ParleyError, "Four-request limit"):
            run_research("Compare", client)
        self.assertEqual(len(client.requests), 4)

    def test_truncated_answer_rejected(self):
        with self.assertRaises(ParleyError):
            run_research("Compare", FakeClient([completion("Partial [F1]", finish="length")]))


if __name__ == "__main__":
    unittest.main()
