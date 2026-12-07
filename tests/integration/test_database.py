"""Database-level checks: migrations, triggers, seed consistency, audit log."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from database import CATEGORIES, connect, initialise, log
from tests import REPO_ROOT


class Database(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'db.sqlite3'

    def tearDown(self):
        self.tmp.cleanup()

    def test_migration_is_idempotent(self):
        initialise(self.path, seed=True, test_password='Test-only!Password492')
        db = connect(self.path)
        before = db.execute('SELECT count(*) FROM users').fetchone()[0]
        db.close()
        initialise(self.path, seed=False)
        initialise(self.path, seed=False)
        db = connect(self.path)
        after = db.execute('SELECT count(*) FROM users').fetchone()[0]
        self.assertEqual(after, before)
        db.close()

    def test_legacy_schema_upgrade_preserves_data(self):
        legacy = Path(self.tmp.name) / 'legacy.sqlite3'
        db = connect(legacy)
        db.executescript((REPO_ROOT / 'schema.sql').read_text(encoding='utf8'))
        db.execute("INSERT INTO users(name,email,password_hash,role,created_at) VALUES('Legacy','legacy@example.test','hash','contractor',1)")
        db.close()
        initialise(legacy, seed=False)
        initialise(legacy, seed=False)
        db = connect(legacy)
        self.assertEqual(db.execute('SELECT name FROM users').fetchone()[0], 'Legacy')
        self.assertEqual(db.execute('SELECT cv FROM users').fetchone()[0], '')
        self.assertIsNotNone(db.execute("SELECT name FROM sqlite_master WHERE name='event_media'").fetchone())
        db.close()

    def test_audit_update_delete_triggers(self):
        initialise(self.path, seed=True, test_password='Test-only!Password492')
        db = connect(self.path)
        for query in ['UPDATE audit SET reason="changed"', 'DELETE FROM audit']:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(query)
        db.close()

    def test_log_appends_to_audit(self):
        initialise(self.path, seed=True, test_password='Test-only!Password492')
        db = connect(self.path)
        before = db.execute('SELECT count(*) FROM audit').fetchone()[0]
        log(db, 1, 'test_action', 2, 'fictional detail')
        row = db.execute("SELECT * FROM audit WHERE action='test_action'").fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(db.execute('SELECT count(*) FROM audit').fetchone()[0], before + 1)
        db.close()

    def test_seed_matches_categories_json(self):
        disk = json.loads((REPO_ROOT / 'categories.json').read_text(encoding='utf8'))
        self.assertEqual(list(disk), list(CATEGORIES))
        initialise(self.path, seed=True, test_password='Test-only!Password492')
        db = connect(self.path)
        categories = {row[0] for row in db.execute('SELECT DISTINCT category FROM events')}
        self.assertTrue(categories)
        self.assertTrue(categories <= set(CATEGORIES))
        db.close()
