PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('volunteer','contractor','staff')),status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','banned')),review TEXT NOT NULL DEFAULT 'pending',major INTEGER NOT NULL DEFAULT 0,created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id),csrf TEXT NOT NULL,created REAL NOT NULL,touched REAL NOT NULL);
CREATE TABLE IF NOT EXISTS limits(bucket TEXT PRIMARY KEY,count INTEGER NOT NULL,expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,owner_id INTEGER NOT NULL REFERENCES users(id),title TEXT NOT NULL,category TEXT NOT NULL,format TEXT NOT NULL,location TEXT NOT NULL,safety TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'published' CHECK(status IN ('draft','pending','published','rejected','cancelled','banned')),created_at REAL NOT NULL DEFAULT 0,submitted_at REAL,reviewed_at REAL,reviewer_id INTEGER REFERENCES users(id),review_reason TEXT NOT NULL DEFAULT '',publish_at REAL NOT NULL DEFAULT 0,details_at REAL NOT NULL DEFAULT 0,poster_url TEXT NOT NULL DEFAULT '',description TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS shifts(id INTEGER PRIMARY KEY,event_id INTEGER NOT NULL REFERENCES events(id),role TEXT NOT NULL,starts REAL NOT NULL,ends REAL NOT NULL CHECK(ends>starts),capacity INTEGER NOT NULL CHECK(capacity>0));
CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY,shift_id INTEGER NOT NULL REFERENCES shifts(id),volunteer_id INTEGER NOT NULL REFERENCES users(id),status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','waitlisted','rejected','withdrawn')),UNIQUE(shift_id,volunteer_id));
CREATE TABLE IF NOT EXISTS attendance(application_id INTEGER PRIMARY KEY REFERENCES applications(id),confirmed_at REAL,confirmer_id INTEGER REFERENCES users(id));
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor_id INTEGER REFERENCES users(id),action TEXT NOT NULL,target TEXT NOT NULL,reason TEXT NOT NULL DEFAULT '',at REAL NOT NULL);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'Append-only audit'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'Append-only audit'); END;

CREATE TABLE IF NOT EXISTS contractor_evidence (
    id INTEGER PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    reviewer_id INTEGER NOT NULL REFERENCES users(id),
    original_name TEXT NOT NULL,
    storage_key TEXT UNIQUE NOT NULL,
    media_type TEXT NOT NULL,
    byte_count INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    note TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending', 'approved', 'rejected')),
    created_at REAL NOT NULL,
    reviewed_at REAL,
    reason TEXT NOT NULL DEFAULT '',
    organisation_type TEXT NOT NULL DEFAULT '',
    registration_number TEXT NOT NULL DEFAULT '',
    website TEXT NOT NULL DEFAULT '',
    contact_phone TEXT NOT NULL DEFAULT '',
    declaration INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS evidence_one_pending
    ON contractor_evidence(owner_id) WHERE status = 'pending';
