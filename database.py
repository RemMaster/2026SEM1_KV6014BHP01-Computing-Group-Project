import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from demo_events import DEMO_EVENTS, VERIFIED_EVENTS
from security import HASHER

BASE = Path(__file__).resolve().parent
CATEGORIES = json.loads((BASE / 'categories.json').read_text(encoding='utf8'))

def connect(path):
    db = sqlite3.connect(path, timeout=15, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA busy_timeout=15000')
    return db

def log(db, actor, action, target, reason=''):
    db.execute('INSERT INTO audit(actor_id,action,target,reason,at) VALUES(?,?,?,?,?)',
               (actor, action, str(target), reason, time.time()))

def initialise(path, seed=False, test_password=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.parent.chmod(0o700)
    except OSError:
        pass
    db = connect(path)
    db.execute('PRAGMA journal_mode=WAL')
    db.executescript((BASE / 'schema.sql').read_text(encoding='utf8'))
    columns = {row["name"] for row in db.execute("PRAGMA table_info(events)")}
    for name, declaration in [
        ("created_at", "REAL NOT NULL DEFAULT 0"),
        ("submitted_at", "REAL"),
        ("reviewed_at", "REAL"),
        ("reviewer_id", "INTEGER REFERENCES users(id)"),
        ("review_reason", "TEXT NOT NULL DEFAULT ''"),
        ("publish_at", "REAL NOT NULL DEFAULT 0"),
        ("details_at", "REAL NOT NULL DEFAULT 0"),
        ("poster_url", "TEXT NOT NULL DEFAULT ''"),
        ("description", "TEXT NOT NULL DEFAULT ''"),
    ]:
        if name not in columns:
            db.execute(f"ALTER TABLE events ADD COLUMN {name} {declaration}")
    evidence_columns = {row["name"] for row in db.execute("PRAGMA table_info(contractor_evidence)")}
    for name, declaration in [
        ("organisation_type", "TEXT NOT NULL DEFAULT ''"),
        ("registration_number", "TEXT NOT NULL DEFAULT ''"),
        ("website", "TEXT NOT NULL DEFAULT ''"),
        ("contact_phone", "TEXT NOT NULL DEFAULT ''"),
        ("declaration", "INTEGER NOT NULL DEFAULT 0"),
    ]:
        if name not in evidence_columns:
            db.execute(f"ALTER TABLE contractor_evidence ADD COLUMN {name} {declaration}")
    user_columns = {row['name'] for row in db.execute('PRAGMA table_info(users)')}
    for name in ['organisation_name', 'company_address', 'contact_phone', 'cv', 'skills', 'experience']:
        if name not in user_columns:
            db.execute(f"ALTER TABLE users ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
    db.execute("""CREATE TABLE IF NOT EXISTS event_media(
        id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
        slot TEXT NOT NULL, name TEXT NOT NULL, storage_key TEXT UNIQUE NOT NULL,
        sha256 TEXT NOT NULL, mime TEXT NOT NULL)""")
    db.execute('CREATE INDEX IF NOT EXISTS event_media_event ON event_media(event_id)')
    if not seed or db.execute('SELECT count(*) FROM users').fetchone()[0]:
        db.close()
        return []
    accounts = []
    now = time.time()
    db.execute('BEGIN IMMEDIATE')
    try:
        for i, (name, role) in enumerate([('Tim','volunteer'),('Jerry','contractor'),('Alex','staff'),('Sam','volunteer')], 1):
            password = test_password or ('Ec!' + secrets.token_urlsafe(18) + '9aA')
            email = name.lower() + '@example.test'
            db.execute('INSERT INTO users(id,name,email,password_hash,role,review,major,created_at) VALUES(?,?,?,?,?,?,?,?)',
                       (i,name,email,HASHER.hash(password),role,'approved' if role=='contractor' else 'pending',int(role=='volunteer'),now))
            accounts.append((email,password,role))
        midnight = now // 86400 * 86400
        for event in DEMO_EVENTS:
            day = midnight + event.day_offset * 86400
            created = day - 21 * 86400 if event.day_offset < 0 else now
            published = day - 14 * 86400 if event.day_offset < 0 else now
            e = db.execute("INSERT INTO events(owner_id,title,category,format,location,description,safety,status,created_at,publish_at,details_at,poster_url) VALUES(2,?,?,?,?,?,?,'published',?,?,?,?)",
                           (event.title,event.category,event.format,event.location,event.description,event.safety,
                            created,published,published,event.poster_url)).lastrowid
            for j, shift in enumerate(event.shifts):
                start = day + shift.start_hour * 3600
                end = day + shift.end_hour * 3600
                sh = db.execute('INSERT INTO shifts(event_id,role,starts,ends,capacity) VALUES(?,?,?,?,?)',
                                (e,shift.role,start,end,shift.capacity)).lastrowid
                if event.day_offset < 0 and j == 0:
                    a = db.execute("INSERT INTO applications(shift_id,volunteer_id,status) VALUES(?,1,'accepted')",(sh,)).lastrowid
                    if event in VERIFIED_EVENTS:
                        db.execute('INSERT INTO attendance VALUES(?,?,2)',(a,end+3600))
        log(db,None,'demo_initialised','local-only')
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    if test_password is None:
        file = path.parent / 'DEMO-ACCOUNTS.txt'
        with os.fdopen(os.open(file,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600),'w',encoding='utf8') as f:
            f.write('LOCAL DEMO ONLY. Keep this file private. No real names or email addresses.\n')
            f.write('\n'.join(' | '.join(row) for row in accounts))
    return accounts
