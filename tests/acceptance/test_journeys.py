"""Acceptance journeys traced to README promises; UI-visible assertions only.

Journey A (ContractorOnboarding) traces README §3 證據流程 and §4 既有業務流程演示.
Journey B (VolunteerGrowth) traces README §4 既有業務流程演示 (apply/waitlist/promotion).
Journey C (StaffGovernance) traces README §2 已實作功能 (review queues, ban, audit).

Fixture data is prepared over HTTP (state setup only); every assertion reads
page-visible text — no database reads (spec §6.4).
"""
import datetime as dt

from playwright.sync_api import sync_playwright

from database import CATEGORIES
from tests.support.client import PASSWORD, Client
from tests.support.fixtures import image_bytes, multipart
from tests.support.harness import ScenarioServerTestCase


def future(days, hours=0):
    moment = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days, hours=hours)
    return moment.strftime('%Y-%m-%dT%H:%M')


class Journeys(ScenarioServerTestCase):
    @classmethod
    def _start_browser(cls):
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

    @classmethod
    def _stop_browser(cls):
        cls.browser.close()
        cls.pw.stop()

    @property
    def base(self):
        return f'http://127.0.0.1:{self.server.server_port}'

    def ui_login(self, page, email):
        page.goto(self.base + '/login')
        page.locator('[name=email]').fill(email)
        page.locator('[name=password]').fill(PASSWORD)
        page.get_by_role('button', name='Sign in', exact=True).click()
        page.wait_for_url('**/dashboard')


class ContractorOnboarding(Journeys):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._start_browser()

    @classmethod
    def tearDownClass(cls):
        cls._stop_browser()
        super().tearDownClass()

    def test_01_registration(self):
        owner = self.pages['owner']
        owner.goto(self.base + '/register')
        owner.locator('[name=role]').select_option('contractor')
        for key, value in dict(name='Browser Contractor', organisation_name='Browser Company',
                               company_address='1 Test Street', contact_phone='123456789',
                               email='browser.company@example.test', password=PASSWORD).items():
            owner.locator(f'[name={key}]').fill(value)
        owner.locator('[name=role]').select_option('contractor')
        owner.locator('form.account-form button').click()
        owner.wait_for_url('**/registration-pending')

    def test_02_login(self):
        self.ui_login(self.pages['owner'], 'browser.company@example.test')

    def _submit_evidence(self):
        owner = self.pages['owner']
        owner.goto(self.base + '/contractor/evidence')
        owner.locator('[name=attachment]').set_input_files(
            {'name': 'organisation.png', 'mimeType': 'image/png', 'buffer': image_bytes()})
        for key, value in dict(organisation_type='Community organisation', registration_number='TEST-001',
                               contact_phone='123456789',
                               note='Fictional organisation evidence for browser testing').items():
            owner.locator(f'[name={key}]').fill(value)
        owner.locator('[name=declaration]').check()
        owner.get_by_role('button', name='Submit for review', exact=True).click()
        owner.wait_for_url('**/contractor/evidence')

    def test_03_evidence_upload(self):
        self._submit_evidence()

    def test_04_staff_login(self):
        self.ui_login(self.pages['staff'], 'alex@example.test')

    def _staff_open_contractor_detail(self):
        staff = self.pages['staff']
        staff.goto(self.base + '/staff/evidence')
        row = staff.get_by_role('row').filter(has_text='Pending')
        row.get_by_role('link', name='View details').click()
        return staff

    def test_05_staff_sees_details(self):
        staff = self._staff_open_contractor_detail()
        self.assertIn('Browser Company', staff.locator('main').inner_text())
        self.assertIn('TEST-001', staff.locator('main').inner_text())

    def test_06_rejection(self):
        staff = self.pages['staff']
        staff.locator('[name=reason]').fill('Please supply a clearer document')
        staff.get_by_role('button', name='Reject', exact=True).click()
        owner = self.pages['owner']
        owner.goto(self.base + '/contractor/evidence')
        self.assertIn('Rejected', owner.locator('main').inner_text())

    def test_07_resubmission(self):
        self._submit_evidence()

    def test_08_contractor_approval(self):
        staff = self._staff_open_contractor_detail()
        staff.locator('form [name=reason]').fill('Clear verified fictional evidence')
        staff.get_by_role('button', name='Approve', exact=True).click()
        owner = self.pages['owner']
        owner.goto(self.base + '/contractor/evidence')
        self.assertIn('Approved', owner.locator('main').inner_text())

    def test_09_create_event(self):
        owner = self.pages['owner']
        owner.goto(self.base + '/events/new')
        for key, value in dict(title='Browser Poster Event', location='Test community hall', format='Workshop',
                               safety='Water, first aid and trained staff', shift_role='Welcome crew',
                               capacity='1', starts=future(5), ends=future(5, hours=2)).items():
            owner.locator(f'[name={key}]').fill(value)
        owner.locator('[name=category]').select_option(CATEGORIES[0])
        for key in ['poster', 'promo1']:
            owner.locator(f'[name={key}]').set_input_files(
                {'name': key + '.png', 'mimeType': 'image/png', 'buffer': image_bytes()})
        owner.get_by_role('button', name='Save draft', exact=True).click()
        owner.wait_for_url('**/dashboard')
        owner.goto(self.base + '/contractor/events')
        owner.get_by_role('link', name='Edit details & images', exact=True).click()
        self.assertEqual(owner.locator('.media-grid img').count(), 2)

    def test_10_edit_event(self):
        owner = self.pages['owner']
        owner.locator('[name=title]').fill('Browser Poster Event Revised')
        owner.get_by_role('button', name='Save changes', exact=True).click()
        self.assertEqual(owner.locator('[name=title]').input_value(), 'Browser Poster Event Revised')
        owner.wait_for_load_state('networkidle')

    def test_11_submit_event(self):
        owner = self.pages['owner']
        owner.goto(self.base + '/contractor/events')
        owner.get_by_role('button', name='Submit for approval', exact=True).click()
        owner.wait_for_url('**/contractor/events')
        self.assertIn('Pending', owner.locator('main').inner_text())

    def test_12_staff_approves_event(self):
        staff = self.pages['staff']
        staff.goto(self.base + '/staff/events')
        row = staff.get_by_role('row').filter(has_text='Browser Poster Event Revised')
        row.get_by_role('link', name='View details').click()
        self.assertEqual(staff.locator('.media-grid img').count(), 2)
        staff.locator('[name=reason]').fill('Reviewed schedule, safety, images and shifts')
        staff.get_by_role('button', name='Approve event', exact=True).click()
        staff.wait_for_url('**/staff/events')

    def test_13_public_discovery(self):
        guest = self.pages['guest']
        guest.goto(self.base + '/')
        guest.locator('[name=q]').fill('Browser Poster Event Revised')
        guest.locator('form.search button').click()
        guest.locator('article', has_text='Browser Poster Event Revised').first.locator('a.button').first.click()
        guest.wait_for_load_state('networkidle')
        self.assertEqual(guest.locator('h1').inner_text(), 'Browser Poster Event Revised')
        self.assertEqual(guest.locator('.media-grid img').count(), 2)
        for image in guest.locator('.media-grid img').all():
            self.assertTrue(image.evaluate('(e)=>e.complete && e.naturalWidth>0'))


class VolunteerGrowth(Journeys):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        owner = Client(cls.server.server_port)
        owner.login('jerry@example.test')
        staff = Client(cls.server.server_port)
        staff.login('alex@example.test')
        assert owner.post('/events', title='Volunteer Journey Event', category=CATEGORIES[0],
                          format='Workshop', location='Bristol', safety='Trained crew welcome',
                          shift_role='Crew', capacity='1', starts=future(6), ends=future(6, hours=2))[0] == 303
        cls.eid = cls.db.execute('SELECT max(id) FROM events').fetchone()[0]
        assert owner.post(f'/events/{cls.eid}/submit')[0] == 303
        assert staff.post(f'/staff/events/{cls.eid}/approve', {'reason': 'Journey fixture event'})[0] == 303
        cls._start_browser()

    @classmethod
    def tearDownClass(cls):
        cls._stop_browser()
        super().tearDownClass()

    def test_01_login(self):
        self.ui_login(self.pages['volunteer'], 'tim@example.test')

    def test_02_save_profile(self):
        vol = self.pages['volunteer']
        vol.locator('[name=cv]').fill('Volunteer browser CV')
        vol.locator('[name=skills]').fill('First aid and registration')
        vol.locator('[name=experience]').fill('Self-reported experience')
        vol.get_by_role('button', name='Save profile', exact=True).click()
        vol.wait_for_url('**/dashboard')
        self.assertEqual(vol.locator('[name=cv]').input_value(), 'Volunteer browser CV')

    def test_03_apply(self):
        vol = self.pages['volunteer']
        vol.goto(self.base + '/')
        vol.locator('[name=q]').fill('Volunteer Journey Event')
        vol.locator('form.search button').click()
        vol.locator('article', has_text='Volunteer Journey Event').first.locator('a.button').first.click()
        vol.get_by_role('button', name='Apply', exact=True).click()
        vol.wait_for_url('**/dashboard')
        self.assertIn('Volunteer Journey Event', vol.locator('main').inner_text())

    def test_04_owner_sees_applicant(self):
        owner = self.pages['owner']
        self.ui_login(owner, 'jerry@example.test')
        owner.goto(self.base + '/contractor/applications')
        row = (owner.get_by_role('row').filter(has_text='Tim')
               .filter(has_text='Volunteer Journey Event'))
        row.get_by_role('link', name='View applicant profile').click()
        self.assertIn('Volunteer browser CV', owner.locator('main').inner_text())
        self.assertIn('First aid', owner.locator('main').inner_text())

    def test_05_waitlisted_both_sides(self):
        owner = self.pages['owner']
        owner.goto(self.base + '/contractor/applications')
        owner.get_by_role('button', name='Waitlist', exact=True).click()
        self.assertIn('Waitlisted', owner.locator('main').inner_text())
        vol = self.pages['volunteer']
        vol.goto(self.base + '/volunteer/applications')
        self.assertIn('Waitlisted', vol.locator('main').inner_text())

    def test_06_promotion(self):
        owner = self.pages['owner']
        owner.get_by_role('button', name='Accept', exact=True).click()
        self.assertIn('Accepted', owner.locator('main').inner_text())
        vol = self.pages['volunteer']
        vol.goto(self.base + '/volunteer/applications')
        self.assertIn('Accepted', vol.locator('main').inner_text())

    def test_07_capacity_conflict(self):
        guest = self.pages['guest']
        self.ui_login(guest, 'sam@example.test')
        guest.goto(self.base + '/')
        guest.locator('[name=q]').fill('Volunteer Journey Event')
        guest.locator('form.search button').click()
        guest.locator('article', has_text='Volunteer Journey Event').first.locator('a.button').first.click()
        guest.get_by_role('button', name='Apply', exact=True).click()
        guest.wait_for_url('**/dashboard')
        owner = self.pages['owner']
        owner.goto(self.base + '/contractor/applications')
        row = owner.get_by_role('row').filter(has_text='Sam')
        row.get_by_role('button', name='Accept', exact=True).click()
        self.assertEqual(owner.locator('h1').inner_text(), '409')
        self.assertEqual(owner.locator('a[href="/login"]').count(), 0)
        owner.go_back()
        owner.wait_for_load_state('networkidle')
        row = owner.get_by_role('row').filter(has_text='Sam')
        self.assertIn('Pending', row.inner_text())


class StaffGovernance(Journeys):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        guest = Client(cls.server.server_port)
        guest.get('/register')
        assert guest.post('/register', name='Governance Probe', email='governance@example.test',
                          password=PASSWORD, role='contractor',
                          organisation_name='Gov Ltd', company_address='2 Test Road',
                          contact_phone='999')[0] == 303
        probe = Client(cls.server.server_port)
        probe.login('governance@example.test')
        fields = {'csrf': probe.csrf, 'note': 'Governance journey evidence', 'declaration': 'yes'}
        body, content_type = multipart(fields, [('attachment', 'gov.png', 'image/png', image_bytes())])
        assert probe.raw('POST', '/contractor/evidence', body, {'Content-Type': content_type})[0] == 303
        cls._start_browser()

    @classmethod
    def tearDownClass(cls):
        cls._stop_browser()
        super().tearDownClass()

    def test_01_review_queue_decision(self):
        staff = self.pages['staff']
        self.ui_login(staff, 'alex@example.test')
        staff.goto(self.base + '/staff/evidence')
        staff.get_by_role('link', name='View details', exact=True).click()
        self.assertIn('Governance Probe', staff.locator('main').inner_text())
        staff.locator('form [name=reason]').fill('Verified fictional governance fixture')
        staff.get_by_role('button', name='Approve', exact=True).click()
        staff.wait_for_load_state('networkidle')
        self.assertIn('approved', staff.locator('main').inner_text().lower())

    def test_02_ban_revokes_live_session(self):
        staff = self.pages['staff']
        vol = self.pages['volunteer']
        self.ui_login(vol, 'tim@example.test')
        staff.goto(self.base + '/staff/accounts')
        row = staff.get_by_role('row').filter(has_text='Tim')
        row.get_by_text('Ban account').click()
        row.locator('[name=reason]').fill('Fictional governance ban')
        row.get_by_role('button', name='Confirm ban of Tim', exact=True).click()
        response = vol.goto(self.base + '/dashboard')
        self.assertEqual(response.status, 401)
        self.assertIn('href="/login"', vol.content())
