"""Local research questions, evidence notes and follow-up plans with revision history."""
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import history

FIELDS = ('title','hypothesis','supporting_evidence','contrary_evidence','unknowns','next_check','status')
STATUSES = ('Investigating','Monitoring','Resolved')


def _connect(db_path=None):
    path=Path(db_path or history.DB_PATH)
    path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(path,timeout=10);db.row_factory=sqlite3.Row
    db.execute('''CREATE TABLE IF NOT EXISTS notebook (
        id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        title TEXT NOT NULL, hypothesis TEXT NOT NULL, supporting_evidence TEXT NOT NULL,
        contrary_evidence TEXT NOT NULL, unknowns TEXT NOT NULL, next_check TEXT NOT NULL,
        status TEXT NOT NULL, research_id INTEGER)''')
    db.execute('''CREATE TABLE IF NOT EXISTS notebook_revisions (
        id INTEGER PRIMARY KEY, notebook_id INTEGER NOT NULL, saved_at TEXT NOT NULL,
        payload_json TEXT NOT NULL)''')
    return db


def save_note(values, research_id=None, note_id=None, db_path=None):
    data={key:values.get(key,'') for key in FIELDS}
    if any(not isinstance(v,str) for v in data.values()):raise ValueError('Notebook fields must be text.')
    data={key:value.strip() for key,value in data.items()}
    if not 3<=len(data['title'])<=160:raise ValueError('Use a title of 3–160 characters.')
    if any(len(v)>8000 for v in data.values()):raise ValueError('Notebook entry is too long.')
    if data['status'] not in STATUSES:raise ValueError('Choose a supported note status.')
    now=datetime.now(timezone.utc).isoformat()
    with closing(_connect(db_path)) as db, db:
        if research_id is not None:
            if isinstance(research_id,bool) or not isinstance(research_id,int):raise ValueError('Invalid research link.')
            table=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='research'").fetchone()
            if not table or not db.execute('SELECT id FROM research WHERE id=?',(research_id,)).fetchone():
                raise ValueError('The linked saved research is unavailable.')
        if note_id is None:
            cursor=db.execute('INSERT INTO notebook (created_at,updated_at,title,hypothesis,supporting_evidence,contrary_evidence,unknowns,next_check,status,research_id) VALUES (?,?,?,?,?,?,?,?,?,?)',
                              (now,now,*(data[key] for key in FIELDS),research_id));note_id=cursor.lastrowid
        else:
            if not db.execute('SELECT id FROM notebook WHERE id=?',(note_id,)).fetchone():raise ValueError('Notebook entry unavailable.')
            db.execute('UPDATE notebook SET updated_at=?,title=?,hypothesis=?,supporting_evidence=?,contrary_evidence=?,unknowns=?,next_check=?,status=?,research_id=? WHERE id=?',
                       (now,*(data[key] for key in FIELDS),research_id,note_id))
        payload=dict(data,research_id=research_id)
        db.execute('INSERT INTO notebook_revisions (notebook_id,saved_at,payload_json) VALUES (?,?,?)',(note_id,now,json.dumps(payload)))
        return note_id


def list_notes(db_path=None):
    path=Path(db_path or history.DB_PATH)
    if not path.exists():return []
    with closing(sqlite3.connect(path)) as db:
        db.row_factory=sqlite3.Row
        if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='notebook'").fetchone():return []
        return [dict(r) for r in db.execute('SELECT * FROM notebook ORDER BY updated_at DESC,id DESC')]


def note_revisions(note_id,db_path=None):
    path=Path(db_path or history.DB_PATH)
    if not path.exists():return []
    with closing(sqlite3.connect(path)) as db:
        db.row_factory=sqlite3.Row
        if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='notebook_revisions'").fetchone():return []
        return [dict(r) for r in db.execute('SELECT * FROM notebook_revisions WHERE notebook_id=? ORDER BY id DESC',(note_id,))]
