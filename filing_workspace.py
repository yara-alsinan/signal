"""Local report ingestion and side-by-side evidence comparison. NVIDIA only."""
from contextlib import closing
from datetime import date, datetime, timezone
from html.parser import HTMLParser
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from urllib.request import Request, build_opener
import history
from compare_nvidia import ACCESSION
from extract_evidence import SOURCE, SOURCE_URL, OUTPUT as EVIDENCE_FILE
from filing_check import URL, summarize_submissions
from test_parley import NoRedirects


class ReportText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'head', 'ix:hidden') or self.skip:
            self.skip.append(tag)

    def handle_endtag(self, tag):
        if self.skip and tag in self.skip:
            self.skip = self.skip[:len(self.skip) - 1 - self.skip[::-1].index(tag)]

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def baseline():
    raw = SOURCE.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != json.loads(EVIDENCE_FILE.read_text())['source_sha256']:
        raise ValueError('Baseline source integrity failed.')
    return dict(accession=ACCESSION, cik='1045810', form='10-Q', filed='2026-08-26',
                report_date='2026-07-26', source_url=SOURCE_URL,
                origin='validated_project_snapshot', text=raw.decode('utf-8'), source_sha256=digest, company='NVIDIA')


def _path(db_path=None):
    return Path(db_path or history.DB_PATH)


def _connect(db_path=None):
    path = _path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.execute('CREATE TABLE IF NOT EXISTS report_workspace (accession TEXT PRIMARY KEY, imported_at TEXT NOT NULL, payload_json TEXT NOT NULL)')
    return db


def ingest_report(metadata_bytes, report_bytes, accession, db_path=None, origin='user_imported_file'):
    if len(metadata_bytes) > 4 * 1024**2 or not 1000 <= len(report_bytes) <= 10 * 1024**2:
        raise ValueError('Report or metadata size is invalid.')
    if accession == ACCESSION:
        raise ValueError('The validated baseline is already available.')
    data = json.loads(metadata_bytes)
    summary = summarize_submissions(data)
    reports = [summary['latest_recent_report'], *summary['newer_or_same_day_other_filings']]
    record = next((r for r in reports if r['accession'] == accession), None)
    if not record or record['filing_date'] <= '2026-08-26':
        raise ValueError('Choose a newer NVIDIA report listed in the metadata.')
    raw = report_bytes.decode('utf-8-sig')
    if re.search(r'<(?:html|body|div|table|ix:)', raw, re.I):
        parser = ReportText()
        parser.feed(raw)
        text = ' '.join(parser.parts)
    else:
        text = raw
    text = ' '.join(text.split())
    reported = date.fromisoformat(record['report_date'])
    dates = [reported.isoformat(), reported.strftime('%B %d, %Y'), reported.strftime('%B %d, %Y').replace(' 0', ' ')]
    visible_date = re.search(reported.strftime('%B') + r'\s+' + str(reported.day) + r'\s*,?\s*' + str(reported.year), text, re.I)
    if not re.search(r'\bNVIDIA\s+(?:CORPORATION|CORP)\b', text, re.I) or not (visible_date or any(s.lower() in text.lower() for s in dates)):
        raise ValueError('Report must identify NVIDIA and the matching report date.')
    if not re.search(r'FORM\s*' + re.escape(record['form']), text, re.I):
        raise ValueError('Report form does not match metadata.')
    recent = data['filings']['recent']
    position = recent['accessionNumber'].index(accession)
    documents = recent.get('primaryDocument') or [''] * len(recent['accessionNumber'])
    if not isinstance(documents, list) or len(documents) != len(recent['accessionNumber']):
        raise ValueError('Incomplete document metadata.')
    document = documents[position]
    if document and not re.fullmatch(r'[A-Za-z0-9_.-]+\.(?:htm|html|txt)', document, re.I):
        raise ValueError('Unexpected SEC document name.')
    payload = dict(accession=accession, cik='1045810', company='NVIDIA', form=record['form'],
                   filed=record['filing_date'], report_date=record['report_date'], source_url=record['url'] + document,
                   origin=origin, text=text, source_sha256=hashlib.sha256(text.encode()).hexdigest(),
                   input_sha256=hashlib.sha256(report_bytes).hexdigest(),
                   verification='Metadata, name, form and report date matched. Manually supplied files are not independently authenticated against SEC.')
    with closing(_connect(db_path)) as db, db:
        existing = db.execute('SELECT payload_json FROM report_workspace WHERE accession=?', (accession,)).fetchone()
        if existing:
            if json.loads(existing[0])['source_sha256'] != payload['source_sha256']:
                raise ValueError('Different text already exists for this accession; original preserved.')
            return accession
        db.execute('INSERT INTO report_workspace VALUES (?,?,?)', (accession, datetime.now(timezone.utc).isoformat(), json.dumps(payload)))
    return accession


def list_reports(db_path=None):
    result = [{k: v for k, v in baseline().items() if k != 'text'}]
    path = _path(db_path)
    if path.exists():
        with closing(sqlite3.connect(path)) as db:
            if db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='report_workspace'").fetchone():
                result.extend({k: v for k, v in json.loads(raw).items() if k != 'text'} for (raw,) in db.execute('SELECT payload_json FROM report_workspace'))
    return sorted(result, key=lambda r: r['filed'], reverse=True)


def load_report(accession, db_path=None):
    if accession == ACCESSION:
        return baseline()
    path = _path(db_path)
    if not path.exists():
        raise ValueError('Report unavailable.')
    with closing(sqlite3.connect(path)) as db:
        row = db.execute('SELECT payload_json FROM report_workspace WHERE accession=?', (accession,)).fetchone()
        if not row:
            raise ValueError('Report unavailable.')
        report = json.loads(row[0])
    if hashlib.sha256(report['text'].encode()).hexdigest() != report['source_sha256']:
        raise ValueError('Stored report integrity failed.')
    return report


def download_report(accession, db_path=None):
    headers = {'User-Agent': 'Signal academic research https://github.com/yara-alsinan/signal', 'Accept': 'application/json'}
    opener = build_opener(NoRedirects())
    with opener.open(Request(URL, headers=headers), timeout=25) as response:
        metadata = response.read(4 * 1024**2 + 1)
    data = json.loads(metadata)
    summarize_submissions(data)
    recent = data['filings']['recent']
    if accession not in recent['accessionNumber']:
        raise ValueError('Accession not in current metadata.')
    i = recent['accessionNumber'].index(accession)
    document = recent['primaryDocument'][i]
    if not re.fullmatch(r'[A-Za-z0-9_.-]+\.(?:htm|html|txt)', document, re.I):
        raise ValueError('Invalid document path.')
    url = 'https://www.sec.gov/Archives/edgar/data/1045810/' + accession.replace('-', '') + '/' + document
    headers['Accept'] = 'text/html,text/plain'
    with opener.open(Request(url, headers=headers), timeout=25) as response:
        report = response.read(10 * 1024**2 + 1)
    return ingest_report(metadata, report, accession, db_path, origin='live_sec_download')


def compare_reports(old_accession, new_accession, query, db_path=None):
    import difflib
    from filing_search import search_filing
    old, new = load_report(old_accession, db_path), load_report(new_accession, db_path)
    if old['accession'] == new['accession'] or old['filed'] > new['filed']:
        raise ValueError('Choose two different filings in date order.')
    before, after = search_filing(query, document=old), search_filing(query, document=new)
    left = '\n\n'.join(m['quote'] for m in before['matches'])
    right = '\n\n'.join(m['quote'] for m in after['matches'])
    diff = '\n'.join(difflib.unified_diff(left.split('. '), right.split('. '), fromfile=old['accession'], tofile=new['accession'], lineterm=''))
    return dict(query=query, before=before, after=after, excerpt_diff=diff,
                old_report={k: v for k, v in old.items() if k != 'text'}, new_report={k: v for k, v in new.items() if k != 'text'},
                limitation='Ranked excerpts are compared, not aligned sections or complete filings. Differences can reflect changed retrieval. Review candidates in their source context; no cross-period numerical change is calculated.')
