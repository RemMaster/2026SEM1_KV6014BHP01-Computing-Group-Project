"""Registration, session, CSRF, and role-boundary coverage."""
import time

from security import verify
from tests.support.client import PASSWORD, Client
from tests.support.harness import IsolatedServerTestCase


class Auth(IsolatedServerTestCase):
    def _volunteer(self):
        guest = Client(self.server.server_port)
        guest.get('/register')
        self.assertEqual(
            guest.post('/register', name='Robin', email='robin@example.test', password=PASSWORD, role='volunteer')[0],
            303)
        return guest

    def test_anonymous_dashboard_denied(self):
        guest = Client(self.server.server_port)
        self.assertEqual(guest.get('/dashboard')[0], 401)

    def test_public_staff_registration_denied(self):
        guest = Client(self.server.server_port)
        guest.get('/register')
        self.assertEqual(
            guest.post('/register', name='Test', email='staff2@example.test', password=PASSWORD, role='staff')[0],
            400)

    def test_weak_password_denied(self):
        guest = Client(self.server.server_port)
        guest.get('/register')
        self.assertEqual(
            guest.post('/register', name='Test', email='weak@example.test', password='short', role='volunteer')[0],
            400)

    def test_volunteer_registration(self):
        self._volunteer()

    def test_registration_major_and_argon2id(self):
        guest = Client(self.server.server_port)
        guest.get('/register')
        self.assertEqual(
            guest.post('/register', name='Robin', email='robin@example.test', password=PASSWORD, role='volunteer')[0],
            303)
        row = self.db.execute("SELECT * FROM users WHERE email='robin@example.test'").fetchone()
        self.assertEqual(row['major'], 1)
        self.assertTrue(row['password_hash'].startswith('$argon2id$'))
        self.assertTrue(verify(row['password_hash'], PASSWORD))

    def test_sql_injection_login_cannot_authenticate(self):
        guest = Client(self.server.server_port)
        guest.get('/login')
        self.assertEqual(guest.post('/login', email="' OR 1=1 --", password=PASSWORD)[0], 401)

    def test_wrong_password_logged(self):
        guest = Client(self.server.server_port)
        guest.get('/login')
        codes = [guest.post('/login', email='tim@example.test', password='Wrong!Password123')[0] for _ in range(2)]
        self.assertEqual(codes, [401, 401])
        self.assertGreaterEqual(
            self.db.execute("SELECT count(*) FROM audit WHERE action='login_failed'").fetchone()[0], 2)

    def test_actual_login_and_dashboard(self):
        tim = Client(self.server.server_port)
        tim.login('tim@example.test')

    def test_session_rotates_after_login(self):
        tim = Client(self.server.server_port)
        tim.get('/login')
        old_cookie = tim.cookie
        tim.login('tim@example.test')
        self.assertNotEqual(old_cookie, tim.cookie)

    def test_old_anonymous_session_not_authenticated(self):
        tim = Client(self.server.server_port)
        tim.get('/login')
        old_cookie = tim.cookie
        tim.login('tim@example.test')
        old = Client(self.server.server_port)
        old.cookie = old_cookie
        self.assertEqual(old.get('/dashboard')[0], 401)

    def test_cookie_httponly_samesite_local_mode(self):
        fresh = Client(self.server.server_port)
        fresh.get('/login')
        cookie = fresh.last_headers['Set-Cookie']
        self.assertIn('HttpOnly', cookie)
        self.assertIn('SameSite=Lax', cookie)
        self.assertNotIn('Secure', cookie)

    def _tim(self):
        tim = Client(self.server.server_port)
        tim.login('tim@example.test')
        return tim

    def test_missing_csrf_rejected(self):
        self.assertEqual(self._tim().request('POST', '/shifts/1/apply', {})[0], 403)

    def test_unicode_invalid_csrf_rejected(self):
        self.assertEqual(self._tim().request('POST', '/shifts/1/apply', {'csrf': '錯誤'})[0], 403)

    def test_cross_origin_rejected(self):
        tim = self._tim()
        self.assertEqual(
            tim.request('POST', '/shifts/1/apply', {'csrf': tim.csrf}, {'Origin': 'https://evil.invalid'})[0], 403)

    def test_volunteer_staff_action_denied(self):
        self.assertEqual(self._tim().post('/staff/users/4/ban', reason='test')[0], 403)

    def test_contractor_login(self):
        jerry = Client(self.server.server_port)
        jerry.login('jerry@example.test')

    def test_sam_login(self):
        sam = Client(self.server.server_port)
        sam.login('sam@example.test')

    def test_staff_login(self):
        alex = Client(self.server.server_port)
        alex.login('alex@example.test')

    def test_idle_session_expiry(self):
        tim = self._tim()
        self.db.execute('UPDATE sessions SET touched=? WHERE user_id=1', (time.time() - 1801,))
        self.assertEqual(tim.get('/dashboard')[0], 401)

    def test_logout_invalidates_session(self):
        tim = self._tim()
        self.assertEqual(tim.get('/dashboard')[0], 200)
        self.assertEqual(tim.post('/logout')[0], 303)
        self.assertEqual(tim.get('/dashboard')[0], 401)

    def test_login_rate_limit_enforced(self):
        guest = Client(self.server.server_port)
        guest.get('/login')
        self.db.execute('DELETE FROM limits')
        codes = [guest.post('/login', email='missing@example.test', password=PASSWORD)[0] for _ in range(9)]
        self.assertEqual(codes, [401] * 8 + [429])

    def test_authenticated_error_never_asks_signin(self):
        owner = Client(self.server.server_port)
        owner.login('jerry@example.test')
        code, text = owner.get('/missing')
        self.assertEqual(code, 404)
        self.assertIn('Back to workspace', text)
        self.assertNotIn('href="/login"', text)
        self.assertIn('<aside>', text)

    def test_guest_error_is_fullscreen_without_sidebar(self):
        guest = Client(self.server.server_port)
        code, text = guest.get('/missing')
        self.assertEqual(code, 404)
        self.assertIn('guest-error', text)
        self.assertNotIn('<aside>', text)
        self.assertNotIn('<header>', text)
        self.assertIn('href="/login"', text)

    def test_registration_details_are_persisted(self):
        guest = Client(self.server.server_port)
        fields = dict(name='New Company', role='contractor', organisation_name='Company Ltd',
                      company_address='15 Test Road', contact_phone='123456', email='new@example.test', password=PASSWORD)
        guest.get('/register')
        self.assertEqual(guest.post('/register', fields)[0], 303)
        row = self.db.execute("SELECT * FROM users WHERE email='new@example.test'").fetchone()
        self.assertEqual(row['organisation_name'], 'Company Ltd')
        self.assertEqual(row['company_address'], '15 Test Road')

    def test_csrf_and_wrong_role_rejected(self):
        owner = Client(self.server.server_port)
        owner.login('jerry@example.test')
        volunteer = Client(self.server.server_port)
        volunteer.login('tim@example.test')
        self.assertEqual(owner.post('/volunteer/profile', {'cv': 'bad'})[0], 403)
        self.assertEqual(volunteer.post('/volunteer/profile', {'csrf': 'invalid', 'cv': 'bad'})[0], 403)
        self.assertEqual(volunteer.get('/staff/accounts')[0], 403)

    def test_registration_page_renders(self):
        guest = Client(self.server.server_port)
        self.assertEqual(guest.get('/register')[0], 200)

    def test_contractor_registration_requires_organisation_fields(self):
        guest = Client(self.server.server_port)
        guest.get('/register')
        self.assertEqual(
            guest.post('/register', name='Org', email='org@example.test', password=PASSWORD, role='contractor')[0],
            400)

    def test_contractor_registration_with_organisation_details_succeeds(self):
        guest = Client(self.server.server_port)
        guest.get('/register')
        self.assertEqual(
            guest.post('/register', name='Org', email='org@example.test', password=PASSWORD, role='contractor',
                       organisation_name='Org Ltd', company_address='1 Demo Road', contact_phone='000000')[0],
            303)
