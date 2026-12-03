"""Refresh SEC filing metadata without replacing evaluated research inputs."""
from datetime import date, datetime, timezone
import hashlib
import json
import re
from urllib.request import Request, build_opener
from compare_nvidia import ACCESSION
from test_parley import NoRedirects

URL = "https://data.sec.gov/submissions/CIK0001045810.json"
PINNED_DATE = "2026-08-26"


def summarize_submissions(data):
    if not isinstance(data, dict) or str(data.get("cik", "")).lstrip("0") != "1045810":
        raise ValueError("Unexpected SEC company.")
    recent = data["filings"]["recent"]
    keys = ("accessionNumber", "form", "filingDate", "reportDate")
    if len({len(recent[k]) for k in keys}) != 1:
        raise ValueError("Incomplete filing metadata.")
    reports = []
    for accession, form, filed, period in zip(*(recent[k] for k in keys)):
        if form not in ("10-Q", "10-K", "10-Q/A", "10-K/A"):
            continue
        if not re.fullmatch(r"\d{10}-\d{2}-\d{6}", accession):
            raise ValueError("Invalid accession.")
        date.fromisoformat(filed)
        date.fromisoformat(period)
        reports.append({"accession": accession, "form": form, "filing_date": filed,
                        "report_date": period, "url": "https://www.sec.gov/Archives/edgar/data/1045810/%s/" % accession.replace("-", "")})
    if not reports:
        raise ValueError("No annual or quarterly reports in recent metadata.")
    reports.sort(key=lambda item: (item["filing_date"], item["accession"]), reverse=True)
    return {"checked_at": datetime.now(timezone.utc).isoformat(), "source_url": URL,
            "pinned_accession": ACCESSION, "pinned_filing_date": PINNED_DATE,
            "latest_recent_report": reports[0],
            "newer_or_same_day_other_filings": [r for r in reports if r["accession"] != ACCESSION and r["filing_date"] >= PINNED_DATE],
            "scope": "SEC recent annual/quarterly metadata only. No new report text or calculations activated; earlier research preserved."}


def check_filings():
    request = Request(URL, headers={"User-Agent": "Signal educational research https://github.com/yara-alsinan/signal", "Accept": "application/json"})
    with build_opener(NoRedirects()).open(request, timeout=25) as response:
        raw = response.read(4 * 1024 * 1024 + 1)
    return parse_metadata_file(raw, origin="live_sec_request")


def parse_metadata_file(raw, origin="user_imported_file"):
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError("SEC response exceeds limit.")
    result = summarize_submissions(json.loads(raw))
    result["response_sha256"] = hashlib.sha256(raw).hexdigest()
    result["origin"] = origin
    result["download_time_verified"] = origin == "live_sec_request"
    return result
