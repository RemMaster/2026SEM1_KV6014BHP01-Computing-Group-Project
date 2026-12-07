"""Template-output checks over real HTTP: sections, CSS classes, assets."""
from io import BytesIO

from PIL import Image

from tests import REPO_ROOT
from tests.support.client import Client
from tests.support.harness import IsolatedServerTestCase


class Rendering(IsolatedServerTestCase):
    def test_page_sections_are_not_repeated(self):
        owner = Client(self.server.server_port)
        owner.login('jerry@example.test')
        staff = Client(self.server.server_port)
        staff.login('alex@example.test')
        volunteer = Client(self.server.server_port)
        volunteer.login('tim@example.test')
        self.assertNotIn('Applicant review &amp; attendance', owner.get('/contractor/events')[1])
        self.assertNotIn('My events</h2>', owner.get('/contractor/applications')[1])
        self.assertNotIn('Admin action audit log', staff.get('/staff/accounts')[1])
        self.assertNotIn('Profile summary', volunteer.get('/volunteer/applications')[1])

    def test_status_css_classes_complete(self):
        guest = Client(self.server.server_port)
        css = guest.get('/static/styles.css')[1]
        for status in ['pending', 'approved', 'rejected', 'published', 'draft', 'waitlisted', 'withdrawn']:
            self.assertIn(f'.status-{status}', css)

    def test_contractor_events_webp_signature(self):
        self.assertTrue((REPO_ROOT / 'static' / 'contractor-events.webp').read_bytes().startswith(b'RIFF'))

    def test_demo_events_have_distinct_photos_and_descriptions(self):
        guest = Client(self.server.server_port)
        home = guest.get('/')[1]
        events = self.db.execute('SELECT id, poster_url, description FROM events ORDER BY id').fetchall()
        self.assertEqual(len(events), 13)
        photos = set()
        for event in events:
            with self.subTest(event=event['id']):
                status, detail = guest.get(f"/events/{event['id']}")
                self.assertEqual(status, 200)
                self.assertTrue(event['description'])
                self.assertIn('About this event', detail)
                poster = f"src=\"{event['poster_url']}\""
                self.assertIn(poster, detail)
                self.assertEqual(poster in home, event['id'] <= 3)
                status, photo = guest.raw('GET', event['poster_url'])
                self.assertEqual(status, 200)
                with Image.open(BytesIO(photo)) as image:
                    self.assertEqual(image.format, 'WEBP')
                    image.verify()
                photos.add(photo)
        self.assertEqual(len(photos), 13)
