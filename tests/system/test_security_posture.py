"""Whole-app security posture over real HTTP."""
import json

from tests.support.client import PASSWORD, Client
from tests.support.harness import IsolatedServerTestCase


class Posture(IsolatedServerTestCase):
    def test_search_injection_does_not_damage_db(self):
        guest = Client(self.server.server_port)
        before = self.db.execute('SELECT count(*) FROM users').fetchone()[0]
        self.assertEqual(guest.get('/?q=%27%3BDELETE+FROM+users%3B--')[0], 200)
        self.assertEqual(self.db.execute('SELECT count(*) FROM users').fetchone()[0], before)

    def test_stored_xss_escaped(self):
        tim = Client(self.server.server_port)
        tim.login('tim@example.test')
        xss = '<script>alert(1)</script>'
        self.db.execute('UPDATE users SET name=? WHERE id=1', (xss,))
        self.assertEqual(tim.get('/dashboard')[0], 200)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', tim.body)
        self.assertNotIn(xss, tim.body)

    def test_csp_disallows_scripts(self):
        tim = Client(self.server.server_port)
        tim.login('tim@example.test')
        self.assertEqual(tim.get('/dashboard')[0], 200)
        self.assertIn("script-src 'none'", tim.last_headers['Content-Security-Policy'])

    def test_private_db_not_served(self):
        guest = Client(self.server.server_port)
        self.assertEqual(guest.get('/instance/eventcrew.sqlite3')[0], 404)

    def test_private_credentials_not_served(self):
        guest = Client(self.server.server_port)
        self.assertEqual(guest.get('/instance/DEMO-ACCOUNTS.txt')[0], 404)

    def test_source_code_not_served(self):
        guest = Client(self.server.server_port)
        self.assertEqual(guest.get('/server.py')[0], 404)

    def test_static_path_traversal_rejected(self):
        guest = Client(self.server.server_port)
        self.assertEqual(guest.get('/static/../server.py')[0], 404)

    def test_forged_host_rejected(self):
        guest = Client(self.server.server_port)
        self.assertEqual(guest.request('GET', '/', extra={'Host': 'evil.invalid'})[0], 400)

    def test_ban_requires_reason(self):
        alex = Client(self.server.server_port)
        alex.login('alex@example.test')
        self.assertEqual(alex.post('/staff/users/4/ban', reason='')[0], 400)

    def test_ban_revokes_live_sessions(self):
        sam = Client(self.server.server_port)
        sam.login('sam@example.test')
        alex = Client(self.server.server_port)
        alex.login('alex@example.test')
        self.assertEqual(alex.post('/staff/users/4/ban', reason='Fictional test ban')[0], 303)
        self.assertEqual(sam.get('/dashboard')[0], 401)

    def test_audit_excludes_passwords_and_raw_session(self):
        tim = Client(self.server.server_port)
        tim.login('tim@example.test')
        dump = json.dumps([dict(r) for r in self.db.execute('SELECT * FROM audit')])
        self.assertNotIn(PASSWORD, dump)
        self.assertNotIn(tim.cookie.split('=')[1], dump)
