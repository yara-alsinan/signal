"""Local SQLite research records. No client objects, headers or keys are stored."""

from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent / ".local" / "signal.sqlite3"


def save_research(question, result, db_path=None):
    path = Path(db_path or DB_PATH)
    # Save only research outputs, never the transport/client or arbitrary extra fields.
    payload = {key: result[key] for key in
               ("answer", "sources", "trace", "total_tokens", "model_requests", "filing_context", "answer_format", "evidence_selection", "selection_method") if key in result}
    if not isinstance(payload.get("answer"), str) or not payload.get("sources"):
        raise ValueError("Only completed, sourced research can be saved.")
    encoded = json.dumps(payload, sort_keys=True)
    identity = json.dumps({"question": question, "answer": payload["answer"],
                           "sources": payload["sources"]}, sort_keys=True)
    fingerprint = hashlib.sha256(identity.encode()).hexdigest()
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(path), timeout=10)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS research (
            id INTEGER PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL, question TEXT NOT NULL, result_json TEXT NOT NULL,
            review_status TEXT NOT NULL DEFAULT 'unreviewed')""")
        db.execute("INSERT OR IGNORE INTO research (fingerprint,created_at,question,result_json) VALUES (?,?,?,?)",
                   (fingerprint, datetime.now(timezone.utc).isoformat(), question, encoded))
        return db.execute("SELECT id FROM research WHERE fingerprint=?", (fingerprint,)).fetchone()[0]


def list_research(db_path=None):
    path = Path(db_path or DB_PATH)
    if not path.exists():
        return []
    with closing(sqlite3.connect(str(path), timeout=10)) as db:
        db.row_factory = sqlite3.Row
        if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='research'").fetchone():
            return []
        return [dict(row) for row in db.execute(
            "SELECT id,created_at,question,review_status FROM research ORDER BY id DESC")]


def load_research(record_id, db_path=None):
    path = Path(db_path or DB_PATH)
    if not path.exists():
        raise ValueError("History record unavailable.")
    with closing(sqlite3.connect(str(path), timeout=10)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM research WHERE id=?", (record_id,)).fetchone()
        if row is None:
            raise ValueError("History record unavailable.")
        record = dict(row)
        record["result"] = json.loads(record.pop("result_json"))
        return record


def save_filing_check(result, db_path=None):
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(path), timeout=10)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS filing_checks (id INTEGER PRIMARY KEY, result_json TEXT NOT NULL)")
        db.execute("INSERT INTO filing_checks (result_json) VALUES (?)", (json.dumps(result),))


def latest_filing_check(db_path=None):
    path = Path(db_path or DB_PATH)
    if not path.exists():
        return None
    with closing(sqlite3.connect(str(path), timeout=10)) as db:
        if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='filing_checks'").fetchone():
            return None
        row = db.execute("SELECT result_json FROM filing_checks ORDER BY id DESC LIMIT 1").fetchone()
        return json.loads(row[0]) if row else None
