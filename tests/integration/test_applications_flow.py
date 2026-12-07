"""Application state machine: apply, accept, waitlist, attendance, reputation."""
import time

from tests.support.client import Client
from tests.support.harness import IsolatedServerTestCase, ScenarioServerTestCase


class ApplicationsFlow(IsolatedServerTestCase):
    def setUp(self):
        super().setUp()
        self.db.execute('DELETE FROM attendance')
        self.db.execute('DELETE FROM applications')
        self.db.execute(
            "INSERT INTO users(name,email,password_hash,role,status,review,created_at) "
            "SELECT 'Other owner','other@example.test',password_hash,'contractor','active','approved',created_at "
            "FROM users WHERE id=2")
        self.owner = Client(self.server.server_port)
        self.owner.login('jerry@example.test')
        self.staff = Client(self.server.server_port)
        self.staff.login('alex@example.test')
        self.volunteer = Client(self.server.server_port)
        self.volunteer.login('tim@example.test')
        self.guest = Client(self.server.server_port)
        self.sid = self.db.execute('SELECT id FROM shifts WHERE event_id=1 ORDER BY starts LIMIT 1').fetchone()[0]
        self.uid = self.db.execute("SELECT id FROM users WHERE email='tim@example.test'").fetchone()[0]
        self.owner_id = self.db.execute("SELECT id FROM users WHERE email='jerry@example.test'").fetchone()[0]
        self.now = time.time()

    def application(self):
        self.assertEqual(self.volunteer.post(f'/shifts/{self.sid}/apply')[0], 303)
        return self.db.execute('SELECT id FROM applications WHERE shift_id=? AND volunteer_id=?',
                               (self.sid, self.uid)).fetchone()[0]

    def test_profile_edit_and_owned_application_permission(self):
        self.assertEqual(
            self.volunteer.post('/volunteer/profile',
                                {'cv': 'My CV <script>evil</script>', 'skills': 'First aid',
                                 'experience': 'Three years'})[0], 303)
        aid = self.application()
        code, text = self.owner.get(f'/applications/{aid}/applicant')
        self.assertEqual(code, 200)
        self.assertIn('First aid', text)
        self.assertIn('&lt;script&gt;', text)
        self.assertNotIn('<script>evil</script>', text)
        other = Client(self.server.server_port)
        other.login('other@example.test')
        self.assertEqual(other.get(f'/applications/{aid}/applicant')[0], 403)
        self.assertEqual(self.staff.get(f'/applications/{aid}/applicant')[0], 403)
        self.assertEqual(self.volunteer.get(f'/applications/{aid}/applicant')[0], 403)
        self.assertEqual(self.guest.get(f'/applications/{aid}/applicant')[0], 401)

    def test_distinct_completed_events_not_multiple_shifts(self):
        self.application()
        shifts = self.db.execute('SELECT id FROM shifts WHERE event_id=1').fetchall()
        for shift in shifts:
            self.db.execute("INSERT OR IGNORE INTO applications(shift_id,volunteer_id,status) VALUES(?,?,'accepted')",
                            (shift['id'], self.uid))
        self.db.execute("UPDATE applications SET status='accepted' WHERE volunteer_id=?", (self.uid,))
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1', (self.now - 200, self.now - 100))
        for row in self.db.execute('SELECT id FROM applications WHERE volunteer_id=?', (self.uid,)):
            self.db.execute('INSERT INTO attendance VALUES(?,?,?)', (row['id'], self.now - 20, self.owner_id))
        aid = self.db.execute('SELECT id FROM applications LIMIT 1').fetchone()[0]
        text = self.owner.get(f'/applications/{aid}/applicant')[1]
        self.assertIn('1 distinct confirmed completed events', text)
        self.db.execute('UPDATE attendance SET confirmed_at=NULL')
        self.assertIn('0 distinct confirmed completed events',
                      self.owner.get(f'/applications/{aid}/applicant')[1])

    def test_waitlist_status_both_sides_and_promotion(self):
        aid = self.application()
        self.assertEqual(self.owner.post(f'/applications/{aid}/waitlisted')[0], 303)
        for client, path in [(self.owner, '/contractor/applications'), (self.volunteer, '/volunteer/applications')]:
            self.assertIn('Waitlisted', client.get(path)[1])
        self.assertNotIn(f'action="/applications/{aid}/waitlisted"', self.owner.get('/contractor/applications')[1])
        self.assertEqual(self.owner.post(f'/applications/{aid}/accepted')[0], 303)
        self.assertEqual(self.db.execute('SELECT status FROM applications WHERE id=?', (aid,)).fetchone()[0],
                         'accepted')

    def test_waitlist_does_not_use_capacity(self):
        self.db.execute('UPDATE shifts SET capacity=1 WHERE id=?', (self.sid,))
        aid = self.application()
        self.owner.post(f'/applications/{aid}/waitlisted')
        other = Client(self.server.server_port)
        other.login('sam@example.test')
        self.assertEqual(other.post(f'/shifts/{self.sid}/apply')[0], 303)
        second = self.db.execute('SELECT max(id) FROM applications').fetchone()[0]
        self.assertEqual(self.owner.post(f'/applications/{second}/accepted')[0], 303)
        self.assertEqual(self.owner.post(f'/applications/{aid}/accepted')[0], 409)
        self.assertEqual(self.db.execute('SELECT status FROM applications WHERE id=?', (aid,)).fetchone()[0],
                         'waitlisted')


class AttendanceFlow(ScenarioServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.db.execute(
            'INSERT INTO users(id,name,email,password_hash,role,review,created_at) '
            "SELECT 100,'Robin Owner','owner@example.test',password_hash,'contractor','pending',? FROM users WHERE id=2",
            (time.time(),))
        cls.tim = Client(cls.server.server_port)
        cls.tim.login('tim@example.test')
        cls.jerry = Client(cls.server.server_port)
        cls.jerry.login('jerry@example.test')
        cls.sam = Client(cls.server.server_port)
        cls.sam.login('sam@example.test')
        cls.other = Client(cls.server.server_port)
        cls.other.login('owner@example.test')

    def test_01_volunteer_application(self):
        self.assertEqual(self.tim.post('/shifts/1/apply')[0], 303)
        type(self).aid = self.db.execute(
            'SELECT id FROM applications WHERE volunteer_id=1 AND shift_id=1').fetchone()[0]

    def test_02_duplicate_application_rejected(self):
        self.assertEqual(self.tim.post('/shifts/1/apply')[0], 409)

    def test_03_applicant_acceptance(self):
        self.assertEqual(self.jerry.post(f'/applications/{type(self).aid}/accepted')[0], 303)

    def test_04_future_attendance_denied(self):
        self.assertEqual(self.jerry.post(f'/applications/{type(self).aid}/confirm')[0], 409)

    def test_05_cross_user_withdrawal_denied(self):
        self.assertEqual(self.sam.post(f'/applications/{type(self).aid}/withdraw')[0], 403)

    def test_06_cross_contractor_application_action_denied(self):
        self.assertEqual(self.other.post(f'/applications/{type(self).aid}/confirm')[0], 403)

    def test_07_nine_verified_events_initially(self):
        self.assertEqual(self.tim.get('/dashboard')[0], 200)
        self.assertIn('9 / 10 verified completions', self.tim.body)

    def test_08_attendance_confirmation_awards_senior(self):
        type(self).ended = self.db.execute(
            'SELECT a.id FROM applications a JOIN shifts s ON s.id=a.shift_id '
            'WHERE a.volunteer_id=1 AND s.event_id=4').fetchone()[0]
        self.assertEqual(self.jerry.post(f'/applications/{type(self).ended}/confirm')[0], 303)
        self.assertEqual(self.tim.get('/dashboard')[0], 200)
        self.assertIn('10 / 10 verified completions · Senior', self.tim.body)

    def test_09_duplicate_attendance_denied(self):
        self.assertEqual(self.jerry.post(f'/applications/{type(self).ended}/confirm')[0], 409)

    def test_10_reversal_requires_reason(self):
        self.assertEqual(self.jerry.post(f'/applications/{type(self).ended}/reverse', reason='')[0], 400)

    def test_11_reversal_recomputes_senior(self):
        self.assertEqual(
            self.jerry.post(f'/applications/{type(self).ended}/reverse', reason='Fictional correction')[0], 303)
        self.assertEqual(self.tim.get('/dashboard')[0], 200)
        self.assertIn('9 / 10 verified completions', self.tim.body)
