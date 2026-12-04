"""Read-only tools for the first fixed NVIDIA research example."""

import hashlib
import json
from datetime import date

from compare_nvidia import ACCESSION, DATA_FILE, METRICS, PERIODS, growth_percent, select_fact
from extract_evidence import OUTPUT as EVIDENCE_FILE, SOURCE, SOURCE_URL
from learning_notes import REVENUE_VS_CASH_FLOW
from filing_search import search_filing
from pathlib import Path
from typing import Any, Callable, TypedDict, NotRequired


class Metric(TypedDict):
    prior: float
    current: float
    unit: str
    absolute_change: float
    growth_percent: float
    change_in_millions_of_shares: NotRequired[float]


def get_financial_comparison():
    data = json.loads(DATA_FILE.read_text())
    if int(data["cik"]) != 1045810:
        raise ValueError("Unexpected company in snapshot.")
    durations = [(date.fromisoformat(end) - date.fromisoformat(start)).days + 1
                 for start, end in PERIODS.values()]
    if durations[0] != durations[1]:
        raise ValueError("Comparison periods differ in duration.")
    metrics: dict[str, Metric] = {}
    for label, tag in METRICS.items():
        pair = {
            period: select_fact(data, tag, *dates)["val"]
            for period, dates in PERIODS.items()
        }
        metrics[label] = {"prior": pair["prior"], "current": pair["current"], "unit": "USD",
                          "absolute_change": pair["current"] - pair["prior"],
                          "growth_percent": growth_percent(pair["prior"], pair["current"])}
    for label, tag, unit in (
        ("Diluted EPS", "EarningsPerShareDiluted", "USD/shares"),
        ("Diluted weighted-average shares", "WeightedAverageNumberOfDilutedSharesOutstanding", "shares"),
    ):
        pair = {period: select_fact(data, tag, *dates, unit=unit)["val"] for period, dates in PERIODS.items()}
        metrics[label] = {"prior": pair["prior"], "current": pair["current"], "unit": unit,
                          "growth_percent": growth_percent(pair["prior"], pair["current"]),
                          "absolute_change": pair["current"] - pair["prior"]}
        if unit == "shares":
            metrics[label]["change_in_millions_of_shares"] = (pair["current"] - pair["prior"]) / 1e6
    margins = {
        "prior": metrics["Operating income"]["prior"] / metrics["Revenue"]["prior"] * 100,
        "current": metrics["Operating income"]["current"] / metrics["Revenue"]["current"] * 100,
    }
    quarter_dates = ("2026-04-27", "2026-07-26")
    quarterly_revenue = select_fact(data, "Revenues", *quarter_dates)["val"]
    # Validate the table's displayed units against the actual saved text, not convention.
    filing_text = SOURCE.read_text(encoding="utf-8")
    table_heading = "Condensed Consolidated Statements of Income (In millions, except per share data)"
    if table_heading not in filing_text:
        raise ValueError("Income-table unit heading could not be verified.")
    if "Revenue $ 96,221 $ 46,743 $ 177,837 $ 90,805" not in filing_text:
        raise ValueError("Income-table revenue values could not be verified.")
    return {
        "source_id": "F1", "source_url": SOURCE_URL, "accession": ACCESSION,
        "scope": "Fixed historical filing dated 2026-08-26; not a live refresh.",
        "periods": PERIODS, "metrics": metrics,
        "period_labels": {name: "Six months ended " + dates[1] for name, dates in PERIODS.items()},
        "period_days": durations[0],
        "quarterly_revenue_context": {
            "start": quarter_dates[0], "end": quarter_dates[1], "duration": "three months",
            "value": quarterly_revenue, "unit": "USD",
            "warning": "96.221B is present in this filing as THREE-MONTH revenue. Do not pair it with six-month cash flow. This is a period-check example, not general quarterly coverage."
        },
        "filing_table_units": {
            "verified_heading": table_heading,
            "displayed_six_month_revenue": 177837, "multiplier_to_USD": 1000000,
            "normalized_revenue_USD": 177837000000,
            "limit": "This particular table uses millions except per-share data. Check each table's heading; do not generalize to every SEC filing. Dollar units in the API do not establish unrounded precision."
        },
        "revenue_minus_cash_flow_growth_percentage_points": (
            metrics["Revenue"]["growth_percent"] - metrics["Operating cash flow"]["growth_percent"]
        ),
        "operating_margin_percent": margins,
        "operating_margin_change_percentage_points": margins["current"] - margins["prior"],
        "display_values": {
            "revenue_growth": "%.1f%%" % metrics["Revenue"]["growth_percent"],
            "operating_cash_flow_growth": "%.1f%%" % metrics["Operating cash flow"]["growth_percent"],
            "diluted_share_count_change": "%+.0f million shares" % metrics["Diluted weighted-average shares"]["change_in_millions_of_shares"],
        },
        "answer_boundaries": {
            "cash_flow": "Figures establish changes, not what caused the revenue versus cash-flow growth-rate gap. General timing definitions are not a decomposition of this observed gap.",
            "eps": "Lower weighted-average diluted shares are consistent with higher EPS holding earnings constant. Net income increased. Do not call it unchanged or smaller. Do not assign a percentage-point contribution to shares: this tool has not reconciled the EPS numerator and rounded reported EPS. No business explanation of the share decline is established here.",
            "coverage": "This financial tool returns figures, not management explanations. Request get_topic_evidence for profitability or EPS context; no tool provides a complete causal decomposition."
        },
        "learning_note": REVENUE_VS_CASH_FLOW,
        "limitation": "Figures show changes, not their causes. EPS uses reported rounded values."
    }


def get_cash_flow_evidence():
    record = json.loads(EVIDENCE_FILE.read_text())
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record["source_sha256"]:
        raise ValueError("Evidence snapshot changed; review the passage again.")
    locator = record["locator"]
    if raw.decode("utf-8")[locator["start"]:locator["end"]] != record["quote"]:
        raise ValueError("Evidence passage does not match its saved location.")
    return {
        "source_id": "E1", "source_url": record["source_url"],
        "section": record["section"], "quote": record["quote"],
        "evidence_type": "management_explanation", "limitation": record["limitation"],
        "supports": ["Management attributes the operating cash-flow increase to higher revenue, partially offset by increased receivables associated with extended payment terms."],
        "does_not_establish": ["A dollar or percentage-point contribution to the revenue versus cash-flow growth-rate gap.",
                               "A complete causal decomposition of the gap.",
                               "Causes of operating-margin or EPS changes.",
                               "Whether other sections of the filing provide more detail."],
        "retrieval_method": "One curated, previously identified passage; not full-document search."
    }


def get_topic_evidence(topic):
    if topic not in ("profitability", "eps"):
        raise ValueError("Unsupported evidence topic.")
    record = json.loads((Path(__file__).resolve().parent / "evidence/topic-passages.json").read_text())[topic]
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record["source_sha256"]:
        raise ValueError("Evidence source changed.")
    text = raw.decode("utf-8")
    for passage in record["passages"]:
        loc = passage["locator"]
        if text[loc["start"]:loc["end"]] != passage["quote"]:
            raise ValueError("Evidence locator mismatch.")
    return dict(record, quote="\n\n".join(p["section"] + ":\n" + p["quote"] for p in record["passages"]),
                retrieval_method="Topic-selected curated excerpts, hash and location checked; not full-document search.")


FUNCTIONS: dict[str, Callable[..., dict[str, Any]]] = {
    "get_financial_comparison": get_financial_comparison,
    "get_cash_flow_evidence": get_cash_flow_evidence,
    "get_topic_evidence": get_topic_evidence,
    "search_filing": search_filing,
}
TOOLS: list[dict[str, Any]] = [
    {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    }}
    for name, description in (
        ("get_financial_comparison", "Get verified six-month NVIDIA figures, EPS, margins, exact changes, explicit period labels, table units and a three-month revenue mismatch check. Source F1."),
        ("get_cash_flow_evidence", "Get a curated management explanation of the six-month cash-flow increase and its limits. Source E1; not a full-document search."),
    )
]
TOOLS.append({"type": "function", "function": {
    "name": "get_topic_evidence", "description": "Retrieve relevant curated profitability (E2) or EPS/repurchase (E3) excerpts and explicit limits. Not a complete causal reconciliation.",
    "parameters": {"type": "object", "properties": {"topic": {"type": "string", "enum": ["profitability", "eps"]}}, "required": ["topic"], "additionalProperties": False}}})


TOOLS.append({"type": "function", "function": {
    "name": "search_filing", "description": "Search the full saved historical NVIDIA filing for a focused topic query. Returns up to three ranked exact excerpts with source IDs, locators and hash. Use for questions beyond curated passages. Lexical relevance is not proof of support; no live web access.",
    "parameters": {"type": "object", "properties": {"query": {"type": "string", "minLength": 3, "maxLength": 400}}, "required": ["query"], "additionalProperties": False}}})


def execute_tool(name, arguments):
    if name not in FUNCTIONS:
        return {"error": "Unsupported tool. Only the listed research tools are permitted."}
    try:
        if name == "search_filing":
            parsed = json.loads(arguments)
            if not isinstance(parsed, dict) or set(parsed) != {"query"}:
                raise ValueError("Expected query only.")
            return search_filing(parsed["query"])
        if name == "get_topic_evidence":
            parsed = json.loads(arguments)
            if not isinstance(parsed, dict) or set(parsed) != {"topic"}:
                raise ValueError("Expected topic only.")
            return get_topic_evidence(parsed["topic"])
        if json.loads(arguments) != {}:
            return {"error": "This fixed-snapshot tool accepts an empty object only."}
        return FUNCTIONS[name]()
    except (ValueError, KeyError, OSError, TypeError):
        return {"error": "The local source could not be validated. Do not invent an answer."}
