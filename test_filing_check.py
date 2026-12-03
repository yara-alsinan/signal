"""Synthetic metadata tests, not claims that any real amendment was filed."""
import tempfile
from pathlib import Path
import unittest
import json
from filing_check import summarize_submissions, parse_metadata_file
from history import save_filing_check, latest_filing_check, list_research, save_research, load_research


def fixture():
    return {"cik": "1045810", "filings": {"recent": {
        "accessionNumber": ["0001045810-26-000075", "0001045810-26-999999"],
        "form": ["10-Q", "10-Q/A"], "filingDate": ["2026-08-26", "2026-09-01"],
        "reportDate": ["2026-07-26", "2026-07-26"]}}}


class FilingCheckTests(unittest.TestCase):
    def test_import_is_labeled_snapshot_not_live_verification(self):
        result = parse_metadata_file(json.dumps(fixture()).encode())
        self.assertEqual(result["origin"], "user_imported_file")
        self.assertFalse(result["download_time_verified"])
        self.assertEqual(len(result["response_sha256"]), 64)
        with self.assertRaises(ValueError): parse_metadata_file(b"not json")
        with self.assertRaises(ValueError): parse_metadata_file(b"x" * (4 * 1024 * 1024 + 1))

    def test_synthetic_amendment_flag_preserves_original_research(self):
        check = summarize_submissions(fixture())
        self.assertEqual(check["latest_recent_report"]["form"], "10-Q/A")
        self.assertEqual(len(check["newer_or_same_day_other_filings"]), 1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.sqlite3"
            save_filing_check(check, path)
            self.assertEqual(list_research(path), [])
            record = save_research("Question", {"answer": "Original answer", "sources": {"F1": {"accession": "original"}}}, path)
            save_filing_check(check, path)
            self.assertEqual(latest_filing_check(path)["latest_recent_report"]["form"], "10-Q/A")
            self.assertEqual(load_research(record, path)["result"]["answer"], "Original answer")
            self.assertEqual(len(list_research(path)), 1)

    def test_rejects_wrong_company_or_misaligned_metadata(self):
        data = fixture(); data["cik"] = "1"
        with self.assertRaises(ValueError): summarize_submissions(data)
        data = fixture(); data["filings"]["recent"]["filingDate"].pop()
        with self.assertRaises(ValueError): summarize_submissions(data)
