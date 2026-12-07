"""Event lifecycle, media, scheduling, and listing ordering subsystem."""
import datetime as dt
import time

from database import CATEGORIES
from tests.support.client import Client
from tests.support.fixtures import image_bytes, multipart
from tests.support.harness import IsolatedServerTestCase, ScenarioServerTestCase


def future(days):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M')


class EventsFlow(IsolatedServerTestCase):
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
        self.eid = 1
        self.sid = self.db.execute('SELECT id FROM shifts WHERE event_id=1 ORDER BY starts LIMIT 1').fetchone()[0]
        self.uid = self.db.execute("SELECT id FROM users WHERE email='tim@example.test'").fetchone()[0]
        self.owner_id = self.db.execute("SELECT id FROM users WHERE email='jerry@example.test'").fetchone()[0]
        self.now = time.time()

    def upload(self, event=None, parts=None):
        route = '/events' if event is None else f'/events/{event}/media'
        fields = {'csrf': self.owner.csrf}
        if event is None:
            fields.update(title='Uploaded event', category=CATEGORIES[0], format='Workshop', location='Taipei',
                          safety='Water and trained staff', shift_role='Crew', capacity='2',
                          starts='2030-11-01T10:00', ends='2030-11-01T12:00')
        body, content_type = multipart(fields, parts if parts is not None else
                                       [('poster', 'poster.png', 'image/png', image_bytes())])
        return self.owner.raw('POST', route, body, {'Content-Type': content_type})

    def application(self):
        self.assertEqual(self.volunteer.post(f'/shifts/{self.sid}/apply')[0], 303)
        return self.db.execute('SELECT id FROM applications WHERE shift_id=? AND volunteer_id=?',
                               (self.sid, self.uid)).fetchone()[0]

    def test_immediate_approval_find_and_details(self):
        self.db.execute("UPDATE events SET status='pending',publish_at=0,details_at=0 WHERE id=1")
        self.assertEqual(self.staff.post('/staff/events/1/approve', {'reason': 'Checked full details'})[0], 303)
        self.assertIn('Riverside Arts Festival', self.guest.get('/?q=Riverside+Arts+Festival')[1])
        self.assertEqual(self.guest.get('/events/1')[0], 200)
        self.assertIn('Published', self.owner.get('/contractor/events')[1])

    def test_details_schedule_blocks_listing_details_and_apply(self):
        self.db.execute('UPDATE events SET publish_at=0,details_at=? WHERE id=1', (self.now + 3600,))
        self.assertNotIn('Riverside Arts Festival', self.guest.get('/')[1])
        self.assertEqual(self.guest.get('/events/1')[0], 404)
        self.assertEqual(self.volunteer.post(f'/shifts/{self.sid}/apply')[0], 409)
        self.assertIn('Scheduled', self.owner.get('/contractor/events')[1])
        self.assertEqual(self.owner.get('/events/1/preview')[0], 200)

    def test_listing_schedule_blocks_details(self):
        self.db.execute('UPDATE events SET publish_at=?,details_at=0 WHERE id=1', (self.now + 3600,))
        self.assertEqual(self.guest.get('/events/1')[0], 404)
        self.assertNotIn('Riverside Arts Festival', self.guest.get('/')[1])

    def test_release_time_passed_opens_both(self):
        self.db.execute('UPDATE events SET publish_at=?,details_at=? WHERE id=1', (self.now - 100, self.now - 50))
        self.assertEqual(self.guest.get('/events/1')[0], 200)
        self.assertIn('Riverside Arts Festival', self.guest.get('/')[1])
        self.assertEqual(self.volunteer.post(f'/shifts/{self.sid}/apply')[0], 303)

    def test_staff_tables_have_labels_and_details(self):
        text = self.staff.get('/staff/events')[1]
        self.assertIn('<thead>', text)
        self.assertIn('View details', text)
        self.assertNotIn('Approve event</button>', text)
        self.assertIn('Safety information', self.staff.get('/staff/events/1')[1])
        self.assertIn('Registration number', self.staff.get('/staff/evidence')[1])

    def test_undersubscribed_prioritized_over_full_earlier(self):
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1', (self.now + 100, self.now + 200))
        self.db.execute('UPDATE shifts SET capacity=1 WHERE event_id=1')
        other = self.db.execute("SELECT id FROM users WHERE email='sam@example.test'").fetchone()[0]
        for shift in self.db.execute('SELECT id FROM shifts WHERE event_id=1'):
            self.db.execute("INSERT INTO applications(shift_id,volunteer_id,status) VALUES(?,?,'accepted')",
                            (shift['id'], other))
        text = self.guest.get('/')[1]
        self.assertLess(text.index('City Charity Run'), text.index('Riverside Arts Festival'))

    def test_order_uses_nearest_future_not_past_shift(self):
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1', (self.now + 90000, self.now + 100000))
        self.db.execute("INSERT INTO shifts(event_id,role,starts,ends,capacity) VALUES(1,'Old',?,?,2)",
                        (self.now - 90000, self.now - 80000))
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=2', (self.now + 1000, self.now + 2000))
        text = self.guest.get('/')[1]
        self.assertLess(text.index('City Charity Run'), text.index('Riverside Arts Festival'))

    def test_four_picture_upload_and_private_access(self):
        files = [(slot, slot + '.png', 'image/png', image_bytes()) for slot in ['poster', 'promo1', 'promo2', 'promo3']]
        self.assertEqual(self.upload(parts=files)[0], 303)
        eid = self.db.execute('SELECT max(id) FROM events').fetchone()[0]
        mids = self.db.execute('SELECT id FROM event_media WHERE event_id=?', (eid,)).fetchall()
        self.assertEqual(len(mids), 4)
        for row in mids:
            path = f"/event-media/{row['id']}"
            self.assertEqual(self.owner.raw('GET', path)[0], 200)
            self.assertEqual(self.staff.raw('GET', path)[0], 200)
            self.assertEqual(self.guest.raw('GET', path)[0], 404)
            self.assertEqual(self.volunteer.raw('GET', path)[0], 404)
        self.db.execute("UPDATE events SET status='published' WHERE id=?", (eid,))
        self.assertEqual(self.guest.raw('GET', f"/event-media/{mids[0]['id']}")[0], 200)
        self.assertIn('/event-media/', self.guest.get(f'/events/{eid}')[1])

    def test_scheduled_image_hidden_until_same_release(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1")
        self.assertEqual(self.upload(1)[0], 303)
        mid = self.db.execute('SELECT id FROM event_media').fetchone()[0]
        self.db.execute("UPDATE events SET status='published',details_at=? WHERE id=1", (self.now + 1000,))
        self.assertEqual(self.guest.raw('GET', f'/event-media/{mid}')[0], 404)
        self.db.execute('UPDATE events SET details_at=0 WHERE id=1')
        self.assertEqual(self.guest.raw('GET', f'/event-media/{mid}')[0], 200)

    def test_invalid_picture_rolls_back_draft_and_files(self):
        before = self.db.execute('SELECT count(*) FROM events').fetchone()[0]
        files = [('poster', 'ok.png', 'image/png', image_bytes()), ('promo1', 'bad.png', 'image/png', b'invalid')]
        self.assertEqual(self.upload(parts=files)[0], 415)
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone()[0], before)
        self.assertEqual(self.db.execute('SELECT count(*) FROM event_media').fetchone()[0], 0)
        self.assertEqual(list((self.path.parent / 'private/event-media').glob('*')), [])

    def test_failure_after_file_save_rolls_back_file_and_database(self):
        self.db.execute(
            "CREATE TRIGGER break_image BEFORE INSERT ON event_media BEGIN SELECT RAISE(ABORT,'forced test failure'); END")
        self.assertEqual(self.upload()[0], 500)
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone()[0], 13)
        self.assertEqual(list((self.path.parent / 'private/event-media').glob('*')), [])

    def test_picture_limit_and_pdf_rejection(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1")
        files = [(slot, slot + '.png', 'image/png', image_bytes()) for slot in ['poster', 'promo1', 'promo2', 'promo3']]
        self.assertEqual(self.upload(1, files)[0], 303)
        self.assertEqual(self.upload(1)[0], 400)
        self.assertEqual(self.db.execute('SELECT count(*) FROM event_media').fetchone()[0], 4)
        self.db.execute('DELETE FROM event_media')
        self.assertEqual(self.upload(1, [('poster', 'a.pdf', 'application/pdf', b'%PDF-1.0')])[0], 415)

    def test_delete_draft_image_removes_file(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1")
        self.assertEqual(self.upload(1)[0], 303)
        row = self.db.execute('SELECT * FROM event_media').fetchone()
        self.assertEqual(self.owner.post(f"/events/1/media/{row['id']}/delete")[0], 303)
        self.assertFalse((self.path.parent / 'private/event-media' / row['storage_key']).exists())
        self.assertEqual(self.db.execute('SELECT count(*) FROM event_media').fetchone()[0], 0)

    def test_published_images_and_details_immutable(self):
        self.assertEqual(self.upload(1)[0], 409)
        self.assertEqual(self.owner.get('/events/1/edit')[0], 409)
        self.assertEqual(self.owner.post('/events/1/edit', {})[0], 409)

    def test_banned_owner_hides_event_and_media(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1")
        self.upload(1)
        mid = self.db.execute('SELECT id FROM event_media').fetchone()[0]
        self.db.execute("UPDATE events SET status='published' WHERE id=1")
        self.db.execute("UPDATE users SET status='banned' WHERE id=?", (self.owner_id,))
        self.assertEqual(self.guest.get('/events/1')[0], 404)
        self.assertEqual(self.guest.raw('GET', f'/event-media/{mid}')[0], 404)
        self.assertIn('Unavailable', self.staff.get('/staff/events/1')[1])

    def test_image_size_limit_and_bad_extension(self):
        self.assertEqual(self.upload(parts=[('poster', 'big.png', 'image/png', b'x' * (5 * 1024 * 1024 + 1))])[0], 413)
        self.assertEqual(self.upload(parts=[('poster', 'photo.exe', 'image/png', image_bytes())])[0], 415)

    def test_image_integrity_and_cross_owner_mutation(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1")
        self.upload(1)
        row = self.db.execute('SELECT * FROM event_media').fetchone()
        other = Client(self.server.server_port)
        other.login('other@example.test')
        self.assertEqual(other.get('/events/1/preview')[0], 403)
        self.assertEqual(other.get('/events/1/edit')[0], 403)
        self.assertEqual(other.post(f"/events/1/media/{row['id']}/delete")[0], 403)
        self.assertEqual(other.raw('GET', f"/event-media/{row['id']}")[0], 404)
        (self.path.parent / 'private/event-media' / row['storage_key']).write_bytes(b'tampered')
        self.assertEqual(self.owner.raw('GET', f"/event-media/{row['id']}")[0], 409)

    def test_no_future_shifts_excluded_from_find(self):
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1', (self.now - 200, self.now - 100))
        self.assertNotIn('Riverside Arts Festival', self.guest.get('/')[1])
        self.assertEqual(self.guest.get('/events/1')[0], 200)

    def test_legacy_external_poster_is_a_link_not_blocked_image(self):
        self.db.execute("UPDATE events SET poster_url='https://example.test/poster.jpg' WHERE id=1")
        code, text = self.guest.get('/events/1')
        self.assertEqual(code, 200)
        self.assertIn('Open legacy poster (external)', text)
        self.assertNotIn('src="https://example.test', text)

    def test_approve_refuses_expired_or_unverified_event(self):
        self.db.execute("UPDATE events SET status='pending' WHERE id=1")
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1', (self.now - 200, self.now - 100))
        self.assertEqual(self.staff.post('/staff/events/1/approve', {'reason': 'Checked'})[0], 409)
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1', (self.now + 100, self.now + 200))
        self.db.execute("UPDATE users SET review='pending' WHERE id=?", (self.owner_id,))
        self.assertEqual(self.staff.post('/staff/events/1/approve', {'reason': 'Checked'})[0], 409)

    def test_edit_draft_and_shift_then_submit(self):
        self.assertEqual(self.upload()[0], 303)
        eid = self.db.execute('SELECT max(id) FROM events').fetchone()[0]
        fields = dict(title='Revised draft', category=CATEGORIES[1], format='Meeting', location='Updated hall',
                      safety='Trained crew', publish_at='', details_at='')
        self.assertEqual(self.owner.post(f'/events/{eid}/edit', fields)[0], 303)
        sid = self.db.execute('SELECT id FROM shifts WHERE event_id=?', (eid,)).fetchone()[0]
        self.assertEqual(
            self.owner.post(f'/events/{eid}/shifts/{sid}/edit',
                            dict(shift_role='Support', starts='2030-11-02T10:00', ends='2030-11-02T11:00',
                                 capacity='3'))[0], 303)
        self.assertEqual(self.owner.post(f'/events/{eid}/submit')[0], 303)
        self.assertEqual(self.owner.post(f'/events/{eid}/edit', fields)[0], 409)
        self.assertIn('Revised draft', self.staff.get(f'/staff/events/{eid}')[1])


class EventLifecycle(ScenarioServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.db.execute(
            'INSERT INTO users(id,name,email,password_hash,role,review,created_at) '
            "SELECT 100,'Robin Owner','owner@example.test',password_hash,'contractor','pending',? FROM users WHERE id=2",
            (time.time(),))
        cls.other = Client(cls.server.server_port)
        cls.other.login('owner@example.test')
        cls.jerry = Client(cls.server.server_port)
        cls.jerry.login('jerry@example.test')
        cls.alex = Client(cls.server.server_port)
        cls.alex.login('alex@example.test')
        cls.guest = Client(cls.server.server_port)
        start = future(12)
        end = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=12, hours=3)).strftime('%Y-%m-%dT%H:%M')
        cls.payload = {
            'title': 'Fictional Draft', 'category': 'Corporate & B2B Events', 'format': 'Training Class',
            'location': 'Bristol', 'safety': 'Follow site instructions', 'shift_role': 'Welcome crew',
            'starts': start, 'ends': end, 'capacity': '2'}

    def test_01_cross_contractor_event_publish_denied(self):
        self.assertEqual(self.other.post('/events/1/submit')[0], 403)

    def test_02_pending_contractor_can_draft(self):
        self.assertEqual(self.other.post('/events', **type(self).payload)[0], 303)
        type(self).eid = self.db.execute('SELECT max(id) FROM events').fetchone()[0]

    def test_03_pending_contractor_cannot_publish(self):
        self.assertEqual(self.other.post(f'/events/{self.eid}/submit')[0], 403)

    def test_04_draft_additional_shift(self):
        payload = type(self).payload
        self.assertEqual(
            self.other.post(f'/events/{self.eid}/shifts',
                            **{k: payload[k] for k in ['shift_role', 'starts', 'ends', 'capacity']})[0], 303)

    def test_05_approved_contractor_can_draft(self):
        self.assertEqual(self.jerry.post('/events', **type(self).payload)[0], 303)
        type(self).approved_eid = self.db.execute('SELECT max(id) FROM events').fetchone()[0]

    def test_06_approved_contractor_can_submit_event(self):
        self.assertEqual(self.jerry.post(f'/events/{type(self).approved_eid}/submit')[0], 303)

    def test_07_submitted_event_not_public_before_staff_approval(self):
        self.assertEqual(self.guest.get(f'/events/{type(self).approved_eid}')[0], 404)

    def test_08_staff_event_approval_queue(self):
        self.assertEqual(self.alex.get('/staff/events')[0], 200)

    def test_09_staff_approves_submitted_event(self):
        self.assertEqual(
            self.alex.post(f"/staff/events/{type(self).approved_eid}/approve",
                           reason='Event details and schedule reviewed.')[0], 303)

    def test_10_approved_event_detail_renders(self):
        self.assertEqual(self.guest.get(f'/events/{type(self).approved_eid}')[0], 200)

    def test_11_editor_template_renders(self):
        self.assertEqual(self.jerry.get('/events/new')[0], 200)


class ScheduledPublish(ScenarioServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.contractor = Client(cls.server.server_port)
        cls.contractor.login('jerry@example.test')
        cls.staff = Client(cls.server.server_port)
        cls.staff.login('alex@example.test')
        cls.guest = Client(cls.server.server_port)
        cls.payload = {
            'title': 'Scheduled Priority Event', 'category': 'Corporate & B2B Events', 'format': 'Workshop',
            'location': 'Bristol', 'safety': 'Briefing required', 'publish_at': future(1), 'details_at': future(2),
            'poster_url': 'https://example.test/poster.jpg', 'shift_role': 'Welcome',
            'starts': future(5), 'ends': future(6), 'capacity': '10'}

    def test_01_scheduled_event_created(self):
        self.assertEqual(self.contractor.post('/events', **type(self).payload)[0], 303)
        type(self).eid = self.db.execute('SELECT max(id) FROM events').fetchone()[0]

    def test_02_submitted(self):
        self.assertEqual(self.contractor.post(f'/events/{type(self).eid}/submit')[0], 303)

    def test_03_hidden_before_approval(self):
        self.assertEqual(self.guest.get(f'/events/{type(self).eid}')[0], 404)

    def test_04_staff_approved(self):
        self.assertEqual(self.staff.post(f"/staff/events/{type(self).eid}/approve", reason='Reviewed')[0], 303)

    def test_05_still_hidden_until_release(self):
        self.assertEqual(self.guest.get(f'/events/{type(self).eid}')[0], 404)

    def test_06_release_window_recorded(self):
        row = self.db.execute('SELECT publish_at,details_at,status FROM events WHERE id=?',
                              (type(self).eid,)).fetchone()
        self.assertEqual(row['status'], 'published')
        self.assertGreater(row['details_at'], row['publish_at'])
        self.assertGreater(row['publish_at'], time.time())

    def test_07_home_priority_listing(self):
        home = self.guest.get('/')[1]
        self.assertIn('Priority recruitment first', home)
        self.assertIn('priority-event', home)

    def test_08_contractor_dashboard_my_events(self):
        contractor_html = self.contractor.get('/dashboard')[1]
        self.assertIn('My events', contractor_html)
