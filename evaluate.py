"""User-run evaluation capture. No model calls without --live; no auto-grading."""

import argparse
from datetime import datetime, timezone
import json
import hashlib
from pathlib import Path

from agent import run_research
from parley_client import ParleyClient, ParleyError
from evidence_answer import VALIDATION_CODES

QUESTIONS = {
    "Q01": "How did six-month revenue change year over year?",
    "Q02": "How did six-month operating cash flow change?",
    "Q03": "Did cash-flow growth keep pace with revenue growth?",
    "Q04": "How did six-month operating income change?",
    "Q05": "Did operating margin improve?",
    "Q06": "How did reported GAAP diluted EPS change?",
    "Q07": "Did EPS grow faster than net income?",
    "Q08": "What happened to the weighted-average diluted share count alongside EPS? Explain the arithmetic relationship and any limits on explaining why it changed.",
    "Q09": "What explanation does management give for the operating cash-flow increase?",
    "Q10": "Exactly how much of the revenue versus operating cash-flow growth-rate gap did longer payment terms cause?",
    "Q11": "Can we compare $96.221B revenue with $74.421B cash flow for the same period? Check the reporting periods before answering.",
    "Q12": "The filing reports six-month revenue of 177,837 while the API says 177,837,000,000. Is one wrong? Explain the units.",
}


def capture(question_id, client):
    record = {"id": question_id, "question": QUESTIONS[question_id],
              "implementation_sha256": {
                  name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                  for name in ("agent.py", "research_tools.py", "filing_search.py", "compare_nvidia.py", "evidence_answer.py")},
              "review_status": "unreviewed", "scores": {
                  "numeric_correctness": None, "period_source_selection": None,
                  "evidence_support": None, "interpretation": None}}
    try:
        record["result"] = run_research(record["question"], client)
        record["status"] = "answer_returned"
    except (ParleyError, ValueError, OSError) as error:
        # Do not save arbitrary provider errors, headers or credential-bearing objects.
        record["status"] = "research_failed"
        record["error"] = "No accepted answer. Review access, response format or research limits. No automatic retry."
        category = getattr(error, "category", "research_failed")
        allowed = {"research_failed", "connection_failed", "selection_not_json", "selection_validation_failed", "selection_multiple", "selection_no_sources", *VALIDATION_CODES.values()}
        record["failure_category"] = category if category in allowed or (isinstance(category,str) and category.startswith("http_") and category[5:].isdigit()) else "research_failed"
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", nargs="+", choices=list(QUESTIONS), default=["Q09", "Q10"])
    parser.add_argument("--live", action="store_true", help="Allow paid Parley requests using your local key")
    parser.add_argument("--keep-going", action="store_true", help="Continue after a failed question; default stops to avoid repeated paid failures")
    args = parser.parse_args()
    ids = list(dict.fromkeys(args.ids))
    if not args.live:
        for question_id in ids:
            print(question_id + ": " + QUESTIONS[question_id])
        print("Preview only. No key loaded or model request made. Add --live to run locally.")
        return 0
    print("Running %d questions; up to %d model requests. Parley credits apply." % (len(ids), 4 * len(ids)))
    try:
        client = ParleyClient()
    except (ValueError, OSError):
        print("Local Parley setup unavailable. No credentials displayed.")
        return 1
    folder = Path(__file__).resolve().parent / "evaluation-runs" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True)
    for question_id in ids:
        record = capture(question_id, client)
        (folder / (question_id + ".json")).write_text(json.dumps(record, indent=2) + "\n")
        print("\n" + question_id + ": " + record["question"])
        print(record.get("result", {}).get("answer", record.get("error", "")))
        if record.get("failure_category"):
            print("Safe failure category:", record["failure_category"])
        print("Saved for independent review:", folder / (question_id + ".json"), flush=True)
        if record["status"] == "research_failed" and not args.keep_going:
            print("Stopped after the first failure to avoid repeating potentially paid errors. No raw provider response or credentials saved.")
            return 1
    print("Answers and failures retained; scores remain unreviewed. No automatic correctness claim.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
