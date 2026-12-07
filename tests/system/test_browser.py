"""Chromium layout checks on a self-contained HTTP fixture."""
from playwright.sync_api import sync_playwright

from database import CATEGORIES
from tests import REPO_ROOT
from tests.support.client import PASSWORD, Client
from tests.support.fixtures import image_bytes, multipart
from tests.support.harness import ScenarioServerTestCase

OUT = REPO_ROOT / 'test-results'


def ui_login(page, base, email):
    page.goto(base + '/login')
    page.locator('[name=email]').fill(email)
    page.locator('[name=password]').fill(PASSWORD)
    page.get_by_role('button', name='Sign in', exact=True).click()
    page.wait_for_url('**/dashboard')


class BrowserLayout(ScenarioServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.owner = Client(cls.server.server_port)
        cls.owner.login('jerry@example.test')
        cls.staff = Client(cls.server.server_port)
        cls.staff.login('alex@example.test')
        cls.volunteer = Client(cls.server.server_port)
        cls.volunteer.login('tim@example.test')
        fields = {'csrf': cls.owner.csrf, 'title': 'Layout Probe Event', 'category': CATEGORIES[0],
                  'format': 'Workshop', 'location': 'Bristol', 'safety': 'Trained crew', 'shift_role': 'Crew',
                  'capacity': '2', 'starts': '2031-01-01T10:00', 'ends': '2031-01-01T12:00'}
        parts = [('poster', 'poster.png', 'image/png', image_bytes()), ('promo1', 'promo1.png', 'image/png', image_bytes())]
        body, content_type = multipart(fields, parts)
        assert cls.owner.raw('POST', '/events', body, {'Content-Type': content_type})[0] == 303
        cls.eid = cls.db.execute('SELECT max(id) FROM events').fetchone()[0]
        assert cls.owner.post(f'/events/{cls.eid}/submit')[0] == 303
        assert cls.staff.post(f'/staff/events/{cls.eid}/approve', {'reason': 'Fixture event for layout checks'})[0] == 303
        cls.sid = cls.db.execute('SELECT id FROM shifts WHERE event_id=? ORDER BY starts LIMIT 1',
                                 (cls.eid,)).fetchone()[0]
        assert cls.volunteer.post(f'/shifts/{cls.sid}/apply')[0] == 303
        cls.aid = cls.db.execute('SELECT id FROM applications WHERE shift_id=?', (cls.sid,)).fetchone()[0]
        OUT.mkdir(exist_ok=True)
        cls.console = []
        cls.resources = []
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True, args=['--no-sandbox'])
        cls.pages = {}
        for role in ['owner', 'staff', 'volunteer', 'guest']:
            context = cls.browser.new_context(viewport={'width': 1366, 'height': 900})
            page = context.new_page()
            page.on('pageerror', lambda error: cls.console.append(str(error)))
            page.on('response', lambda response: cls.resources.append(
                {'url': response.url, 'status': response.status})
                if response.request.resource_type in ['image', 'stylesheet', 'script'] else None)
            cls.pages[role] = page
        base = f'http://127.0.0.1:{cls.server.server_port}'
        ui_login(cls.pages['owner'], base, 'jerry@example.test')
        ui_login(cls.pages['staff'], base, 'alex@example.test')
        ui_login(cls.pages['volunteer'], base, 'tim@example.test')

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        super().tearDownClass()

    def _routes(self):
        return {
            'guest': ['/', f'/events/{self.eid}', '/does-not-exist'],
            'owner': ['/dashboard', '/contractor/events', '/contractor/applications',
                      f'/applications/{self.aid}/applicant', '/events/new', '/does-not-exist'],
            'staff': ['/dashboard', '/staff/contractors', '/staff/evidence', '/staff/events',
                      f'/staff/events/{self.eid}', '/staff/accounts', '/staff/audit'],
            'volunteer': ['/dashboard', '/volunteer/applications', '/volunteer/reputation'],
        }

    def _check_page(self, page, route):
        base = f'http://127.0.0.1:{self.server.server_port}'
        response = page.goto(base + route)
        page.wait_for_load_state('networkidle')
        expected = 404 if 'does-not' in route else 200
        self.assertEqual(response.status, expected)
        self.assertTrue(page.locator('body').evaluate('(e)=>document.documentElement.scrollWidth<=innerWidth+1'))
        self.assertEqual(page.locator('h1').count(), 1)
        self.assertEqual(page.locator('aside a[href*="#"]').count(), 0)
        for image in page.locator('img').all():
            image.scroll_into_view_if_needed()
            self.assertTrue(image.evaluate('(e) => e.decode().then(() => e.naturalWidth > 0)'))

    def test_layout_matrix(self):
        for width in (1366, 375):
            for role, routes in self._routes().items():
                page = self.pages[role]
                page.set_viewport_size({'width': width, 'height': 900})
                for route in routes:
                    with self.subTest(role=role, width=width, route=route):
                        try:
                            self._check_page(page, route)
                        except Exception:
                            page.screenshot(path=str(OUT / f'failure-{role}-{width}.png'), full_page=True)
                            raise

    def test_no_page_script_errors(self):
        self.assertEqual(self.console, [])

    def test_no_failed_resources(self):
        self.assertEqual([r for r in self.resources if r['status'] >= 400], [])
