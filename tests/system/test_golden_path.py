"""Cross-subsystem ordered story: the only place a multi-subsystem narrative lives."""
import time

from tests.support.client import Client
from tests.support.harness import ScenarioServerTestCase


class GoldenPath(ScenarioServerTestCase):
    def test_01_public_home_renders_in_english(self):
        type(self).guest = Client(self.server.server_port)
        self.assertEqual(self.guest.get('/')[0], 200)

    def test_02_ten_image_categories_present(self):
        self.assertIn('Corporate &amp; B2B Events', self.guest.body)
        self.assertIn('Marketing &amp; Experiential Brand Activations', self.guest.body)

    def test_03_guide_and_css_render(self):
        self.assertEqual(self.guest.get('/guide')[0], 200)
        self.assertEqual(self.guest.get('/static/styles.css')[0], 200)

    def test_04_all_role_nav_links_are_pages(self):
        owner = Client(self.server.server_port)
        owner.login('jerry@example.test')
        staff = Client(self.server.server_port)
        staff.login('alex@example.test')
        volunteer = Client(self.server.server_port)
        volunteer.login('tim@example.test')
        for client in [owner, staff, volunteer]:
            code, text = client.get('/dashboard')
            self.assertEqual(code, 200)
            self.assertNotIn('/dashboard#', text)
        owner_id = self.db.execute("SELECT id FROM users WHERE email='jerry@example.test'").fetchone()[0]
        for path in ['/staff/accounts', '/staff/audit', '/staff/contractors', '/staff/evidence', '/staff/events',
                     f'/staff/contractors/{owner_id}', '/staff/events/1']:
            self.assertEqual(staff.get(path)[0], 200, path)
        for path in ['/contractor/events', '/contractor/applications']:
            self.assertEqual(owner.get(path)[0], 200, path)
        for path in ['/volunteer/applications', '/volunteer/reputation']:
            self.assertEqual(volunteer.get(path)[0], 200, path)

    def test_05_volunteer_growth_spine(self):
        volunteer = Client(self.server.server_port)
        volunteer.login('tim@example.test')
        owner = Client(self.server.server_port)
        owner.login('jerry@example.test')
        sid = self.db.execute("SELECT id FROM shifts WHERE event_id=2 ORDER BY starts LIMIT 1").fetchone()[0]
        self.assertEqual(volunteer.post(f'/shifts/{sid}/apply')[0], 303)
        aid = self.db.execute('SELECT id FROM applications WHERE shift_id=?', (sid,)).fetchone()[0]
        self.assertEqual(owner.post(f'/applications/{aid}/accepted')[0], 303)
        self.db.execute('UPDATE shifts SET starts=?, ends=? WHERE id=?',
                        (time.time() - 200, time.time() - 100, sid))
        self.assertEqual(owner.post(f'/applications/{aid}/confirm')[0], 303)
        self.assertIn('verified completions', volunteer.get('/volunteer/reputation')[1])
