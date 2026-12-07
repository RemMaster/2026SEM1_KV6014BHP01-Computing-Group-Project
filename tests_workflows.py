"""Real HTTP requests and a fresh SQLite copy for every test; no mocked server."""
import io
import json
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from PIL import Image
from database import connect, initialise as init, CATEGORIES
from server import build_server
from tests import Client as BaseClient, PASSWORD as PASS
import http.client
import secrets

def multipart(fields,files):
    boundary='EventcrewTest'+secrets.token_hex(12)
    chunks=[]
    for key,value in fields.items():
        chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
    for key,name,mime,data in files:
        chunks.extend([f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"; filename="{name}"\r\nContent-Type: {mime}\r\n\r\n'.encode(),data,b'\r\n'])
    chunks.append(f'--{boundary}--\r\n'.encode())
    return b''.join(chunks),'multipart/form-data; boundary='+boundary



def image_bytes():
    stream = io.BytesIO()
    Image.new('RGB', (32, 24), '#226655').save(stream, 'PNG')
    return stream.getvalue()


class Client(BaseClient):
    def post(self,path,data=None,**kwargs):
        return super().post(path,**(data or {}),**kwargs)
    def raw(self,method,path,body=None,headers=None):
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=20)
        conn.request(method,path,body,{'Cookie':self.cookie,**(headers or {})})
        response=conn.getresponse();result=response.status,response.read();conn.close();return result


class Workflows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = tempfile.TemporaryDirectory()
        cls.baseline = Path(cls.seed.name) / 'baseline.sqlite'
        init(cls.baseline,seed=True,test_password=PASS)

    @classmethod
    def tearDownClass(cls):
        cls.seed.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'test.sqlite'
        shutil.copy2(self.baseline, self.path)
        self.db = connect(self.path)
        self.db.execute('DELETE FROM attendance'); self.db.execute('DELETE FROM applications')
        self.db.execute("INSERT INTO users(name,email,password_hash,role,status,review,created_at) SELECT 'Other owner','other@example.test',password_hash,'contractor','active','approved',created_at FROM users WHERE id=2")
        self.server = build_server(self.path)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.owner = Client(self.server.server_port); self.owner.login('jerry@example.test')
        self.staff = Client(self.server.server_port); self.staff.login('alex@example.test')
        self.vol = Client(self.server.server_port); self.vol.login('tim@example.test')
        self.guest = Client(self.server.server_port)
        self.eid = 1
        self.sid = self.db.execute('SELECT id FROM shifts WHERE event_id=1 ORDER BY starts LIMIT 1').fetchone()[0]
        self.uid = self.db.execute("SELECT id FROM users WHERE email='tim@example.test'").fetchone()[0]
        self.owner_id = self.db.execute("SELECT id FROM users WHERE email='jerry@example.test'").fetchone()[0]
        self.now = time.time()

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
        self.db.close(); self.tmp.cleanup()

    def upload(self, event=None, parts=None):
        route = '/events' if event is None else f'/events/{event}/media'
        fields = {'csrf': self.owner.csrf}
        if event is None:
            fields.update(title='Uploaded event', category=CATEGORIES[0], format='Workshop', location='Taipei', safety='Water and trained staff', shift_role='Crew', capacity='2', starts='2030-11-01T10:00', ends='2030-11-01T12:00')
        body, content_type = multipart(fields, parts if parts is not None else [('poster', 'poster.png', 'image/png', image_bytes())])
        return self.owner.raw('POST', route, body, {'Content-Type': content_type})

    def application(self):
        self.assertEqual(self.vol.post(f'/shifts/{self.sid}/apply')[0], 303)
        return self.db.execute('SELECT id FROM applications WHERE shift_id=? AND volunteer_id=?', (self.sid, self.uid)).fetchone()[0]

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
        self.assertEqual(self.vol.post(f'/shifts/{self.sid}/apply')[0], 409)
        self.assertIn('Scheduled', self.owner.get('/contractor/events')[1])
        self.assertEqual(self.owner.get('/events/1/preview')[0], 200)

    def test_listing_schedule_blocks_details(self):
        self.db.execute('UPDATE events SET publish_at=?,details_at=0 WHERE id=1', (self.now + 3600,))
        self.assertEqual(self.guest.get('/events/1')[0], 404)
        self.assertNotIn('Riverside Arts Festival', self.guest.get('/')[1])

    def test_release_time_passed_opens_both(self):
        self.db.execute('UPDATE events SET publish_at=?,details_at=? WHERE id=1', (self.now-100, self.now-50))
        self.assertEqual(self.guest.get('/events/1')[0], 200)
        self.assertIn('Riverside Arts Festival', self.guest.get('/')[1])
        self.assertEqual(self.vol.post(f'/shifts/{self.sid}/apply')[0], 303)

    def test_authenticated_error_never_asks_signin(self):
        code, text = self.owner.get('/missing')
        self.assertEqual(code, 404); self.assertIn('Back to workspace', text)
        self.assertNotIn('href="/login"', text); self.assertIn('<aside>', text)

    def test_guest_error_is_fullscreen_without_sidebar(self):
        code, text = self.guest.get('/missing')
        self.assertEqual(code, 404); self.assertIn('guest-error', text)
        self.assertNotIn('<aside>', text); self.assertNotIn('<header>', text)
        self.assertIn('href="/login"', text)

    def test_all_role_nav_links_are_pages(self):
        for client in [self.owner, self.staff, self.vol]:
            code, text = client.get('/dashboard')
            self.assertEqual(code, 200); self.assertNotIn('/dashboard#', text)
        for path in ['/staff/accounts', '/staff/audit', '/staff/contractors', '/staff/evidence', '/staff/events', '/staff/contractors/'+str(self.owner_id), '/staff/events/1']:
            self.assertEqual(self.staff.get(path)[0], 200, path)
        for path in ['/contractor/events', '/contractor/applications']:
            self.assertEqual(self.owner.get(path)[0], 200, path)
        for path in ['/volunteer/applications', '/volunteer/reputation']:
            self.assertEqual(self.vol.get(path)[0], 200, path)

    def test_page_sections_are_not_repeated(self):
        self.assertNotIn('Applicant review &amp; attendance', self.owner.get('/contractor/events')[1])
        self.assertNotIn('My events</h2>', self.owner.get('/contractor/applications')[1])
        self.assertNotIn('Admin action audit log', self.staff.get('/staff/accounts')[1])
        self.assertNotIn('Profile summary', self.vol.get('/volunteer/applications')[1])

    def test_staff_tables_have_labels_and_details(self):
        text = self.staff.get('/staff/events')[1]
        self.assertIn('<thead>', text); self.assertIn('View details', text)
        self.assertNotIn('Approve event</button>', text)
        self.assertIn('Safety information', self.staff.get('/staff/events/1')[1])
        self.assertIn('Registration number', self.staff.get('/staff/evidence')[1])

    def test_undersubscribed_prioritized_over_full_earlier(self):
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1', (self.now+100,self.now+200))
        self.db.execute('UPDATE shifts SET capacity=1 WHERE event_id=1')
        other = self.db.execute("SELECT id FROM users WHERE email='sam@example.test'").fetchone()[0]
        for shift in self.db.execute('SELECT id FROM shifts WHERE event_id=1'):
            self.db.execute("INSERT INTO applications(shift_id,volunteer_id,status) VALUES(?,?,'accepted')", (shift['id'],other))
        text = self.guest.get('/')[1]
        self.assertLess(text.index('City Charity Run'), text.index('Riverside Arts Festival'))

    def test_order_uses_nearest_future_not_past_shift(self):
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1', (self.now+90000,self.now+100000))
        self.db.execute("INSERT INTO shifts(event_id,role,starts,ends,capacity) VALUES(1,'Old',?,?,2)", (self.now-90000,self.now-80000))
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=2', (self.now+1000,self.now+2000))
        text = self.guest.get('/')[1]
        self.assertLess(text.index('City Charity Run'), text.index('Riverside Arts Festival'))

    def test_four_picture_upload_and_private_access(self):
        files = [(slot, slot+'.png', 'image/png', image_bytes()) for slot in ['poster','promo1','promo2','promo3']]
        self.assertEqual(self.upload(parts=files)[0], 303)
        eid = self.db.execute('SELECT max(id) FROM events').fetchone()[0]
        mids = self.db.execute('SELECT id FROM event_media WHERE event_id=?', (eid,)).fetchall()
        self.assertEqual(len(mids), 4)
        for row in mids:
            path = f"/event-media/{row['id']}"
            self.assertEqual(self.owner.raw('GET',path)[0],200)
            self.assertEqual(self.staff.raw('GET',path)[0],200)
            self.assertEqual(self.guest.raw('GET',path)[0],404)
            self.assertEqual(self.vol.raw('GET',path)[0],404)
        self.db.execute("UPDATE events SET status='published' WHERE id=?", (eid,))
        self.assertEqual(self.guest.raw('GET',f"/event-media/{mids[0]['id']}")[0],200)
        self.assertIn('/event-media/',self.guest.get(f'/events/{eid}')[1])

    def test_scheduled_image_hidden_until_same_release(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1")
        self.assertEqual(self.upload(1)[0],303)
        mid=self.db.execute('SELECT id FROM event_media').fetchone()[0]
        self.db.execute("UPDATE events SET status='published',details_at=? WHERE id=1",(self.now+1000,))
        self.assertEqual(self.guest.raw('GET',f'/event-media/{mid}')[0],404)
        self.db.execute('UPDATE events SET details_at=0 WHERE id=1')
        self.assertEqual(self.guest.raw('GET',f'/event-media/{mid}')[0],200)

    def test_invalid_picture_rolls_back_draft_and_files(self):
        before=self.db.execute('SELECT count(*) FROM events').fetchone()[0]
        files=[('poster','ok.png','image/png',image_bytes()),('promo1','bad.png','image/png',b'invalid')]
        self.assertEqual(self.upload(parts=files)[0],415)
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone()[0],before)
        self.assertEqual(self.db.execute('SELECT count(*) FROM event_media').fetchone()[0],0)
        self.assertEqual(list((self.path.parent/'private/event-media').glob('*')),[])

    def test_failure_after_file_save_rolls_back_file_and_database(self):
        self.db.execute("CREATE TRIGGER break_image BEFORE INSERT ON event_media BEGIN SELECT RAISE(ABORT,'forced test failure'); END")
        self.assertEqual(self.upload()[0],500)
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone()[0],13)
        self.assertEqual(list((self.path.parent/'private/event-media').glob('*')),[])

    def test_picture_limit_and_pdf_rejection(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1")
        files=[(slot,slot+'.png','image/png',image_bytes()) for slot in ['poster','promo1','promo2','promo3']]
        self.assertEqual(self.upload(1,files)[0],303)
        self.assertEqual(self.upload(1)[0],400)
        self.assertEqual(self.db.execute('SELECT count(*) FROM event_media').fetchone()[0],4)
        self.db.execute('DELETE FROM event_media')
        self.assertEqual(self.upload(1,[('poster','a.pdf','application/pdf',b'%PDF-1.0')])[0],415)

    def test_delete_draft_image_removes_file(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1")
        self.assertEqual(self.upload(1)[0],303)
        row=self.db.execute('SELECT * FROM event_media').fetchone()
        self.assertEqual(self.owner.post(f"/events/1/media/{row['id']}/delete")[0],303)
        self.assertFalse((self.path.parent/'private/event-media'/row['storage_key']).exists())
        self.assertEqual(self.db.execute('SELECT count(*) FROM event_media').fetchone()[0],0)

    def test_published_images_and_details_immutable(self):
        self.assertEqual(self.upload(1)[0],409)
        self.assertEqual(self.owner.get('/events/1/edit')[0],409)
        self.assertEqual(self.owner.post('/events/1/edit',{})[0],409)

    def test_profile_edit_and_owned_application_permission(self):
        self.assertEqual(self.vol.post('/volunteer/profile',{'cv':'My CV <script>evil</script>','skills':'First aid','experience':'Three years'})[0],303)
        aid=self.application()
        code,text=self.owner.get(f'/applications/{aid}/applicant')
        self.assertEqual(code,200);self.assertIn('First aid',text);self.assertIn('&lt;script&gt;',text)
        self.assertNotIn('<script>evil</script>',text)
        other=Client(self.server.server_port);other.login('other@example.test')
        self.assertEqual(other.get(f'/applications/{aid}/applicant')[0],403)
        self.assertEqual(self.staff.get(f'/applications/{aid}/applicant')[0],403)
        self.assertEqual(self.vol.get(f'/applications/{aid}/applicant')[0],403)
        self.assertEqual(self.guest.get(f'/applications/{aid}/applicant')[0],401)

    def test_distinct_completed_events_not_multiple_shifts(self):
        self.application()
        shifts=self.db.execute('SELECT id FROM shifts WHERE event_id=1').fetchall()
        for shift in shifts:
            self.db.execute("INSERT OR IGNORE INTO applications(shift_id,volunteer_id,status) VALUES(?,?,'accepted')",(shift['id'],self.uid))
        self.db.execute("UPDATE applications SET status='accepted' WHERE volunteer_id=?",(self.uid,))
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1',(self.now-200,self.now-100))
        for row in self.db.execute('SELECT id FROM applications WHERE volunteer_id=?',(self.uid,)):
            self.db.execute('INSERT INTO attendance VALUES(?,?,?)',(row['id'],self.now-20,self.owner_id))
        aid=self.db.execute('SELECT id FROM applications LIMIT 1').fetchone()[0]
        text=self.owner.get(f'/applications/{aid}/applicant')[1]
        self.assertIn('1 distinct confirmed completed events',text)
        self.db.execute('UPDATE attendance SET confirmed_at=NULL')
        self.assertIn('0 distinct confirmed completed events',self.owner.get(f'/applications/{aid}/applicant')[1])

    def test_waitlist_status_both_sides_and_promotion(self):
        aid=self.application()
        self.assertEqual(self.owner.post(f'/applications/{aid}/waitlisted')[0],303)
        for client,path in [(self.owner,'/contractor/applications'),(self.vol,'/volunteer/applications')]:
            self.assertIn('Waitlisted',client.get(path)[1])
        self.assertNotIn(f'action="/applications/{aid}/waitlisted"',self.owner.get('/contractor/applications')[1])
        self.assertEqual(self.owner.post(f'/applications/{aid}/accepted')[0],303)
        self.assertEqual(self.db.execute('SELECT status FROM applications WHERE id=?',(aid,)).fetchone()[0],'accepted')

    def test_waitlist_does_not_use_capacity(self):
        self.db.execute('UPDATE shifts SET capacity=1 WHERE id=?',(self.sid,))
        aid=self.application();self.owner.post(f'/applications/{aid}/waitlisted')
        other=Client(self.server.server_port);other.login('sam@example.test');self.assertEqual(other.post(f'/shifts/{self.sid}/apply')[0],303)
        second=self.db.execute('SELECT max(id) FROM applications').fetchone()[0]
        self.assertEqual(self.owner.post(f'/applications/{second}/accepted')[0],303)
        self.assertEqual(self.owner.post(f'/applications/{aid}/accepted')[0],409)
        self.assertEqual(self.db.execute('SELECT status FROM applications WHERE id=?',(aid,)).fetchone()[0],'waitlisted')

    def test_banned_owner_hides_event_and_media(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1");self.upload(1)
        mid=self.db.execute('SELECT id FROM event_media').fetchone()[0]
        self.db.execute("UPDATE events SET status='published' WHERE id=1")
        self.db.execute("UPDATE users SET status='banned' WHERE id=?",(self.owner_id,))
        self.assertEqual(self.guest.get('/events/1')[0],404)
        self.assertEqual(self.guest.raw('GET',f'/event-media/{mid}')[0],404)
        self.assertIn('Unavailable', self.staff.get('/staff/events/1')[1])

    def test_registration_details_are_persisted(self):
        fields=dict(name='New Company',role='contractor',organisation_name='Company Ltd',company_address='15 Test Road',contact_phone='123456',email='new@example.test',password=PASS)
        self.guest.get('/register');self.assertEqual(self.guest.post('/register',fields)[0],303)
        row=self.db.execute("SELECT * FROM users WHERE email='new@example.test'").fetchone()
        self.assertEqual(row['organisation_name'],'Company Ltd');self.assertEqual(row['company_address'],'15 Test Road')

    def test_original_database_migration_is_idempotent(self):
        before=self.db.execute('SELECT count(*) FROM users').fetchone()[0]
        init(self.path,seed=False);init(self.path,seed=False)
        self.assertEqual(self.db.execute('SELECT count(*) FROM users').fetchone()[0],before)
        self.assertTrue({'cv','skills','experience','organisation_name'} <= {r['name'] for r in self.db.execute('PRAGMA table_info(users)')})

    def test_image_size_limit_and_bad_extension(self):
        self.assertEqual(self.upload(parts=[('poster','big.png','image/png',b'x'*(5*1024*1024+1))])[0],413)
        self.assertEqual(self.upload(parts=[('poster','photo.exe','image/png',image_bytes())])[0],415)

    def test_image_integrity_and_cross_owner_mutation(self):
        self.db.execute("UPDATE events SET status='draft' WHERE id=1");self.upload(1)
        row=self.db.execute('SELECT * FROM event_media').fetchone()
        other=Client(self.server.server_port);other.login('other@example.test')
        self.assertEqual(other.get('/events/1/preview')[0],403)
        self.assertEqual(other.get('/events/1/edit')[0],403)
        self.assertEqual(other.post(f"/events/1/media/{row['id']}/delete")[0],403)
        self.assertEqual(other.raw('GET',f"/event-media/{row['id']}")[0],404)
        (self.path.parent/'private/event-media'/row['storage_key']).write_bytes(b'tampered')
        self.assertEqual(self.owner.raw('GET',f"/event-media/{row['id']}")[0],409)

    def test_no_future_shifts_excluded_from_find(self):
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1',(self.now-200,self.now-100))
        self.assertNotIn('Riverside Arts Festival',self.guest.get('/')[1])
        self.assertEqual(self.guest.get('/events/1')[0],200)

    def test_legacy_external_poster_is_a_link_not_blocked_image(self):
        self.db.execute("UPDATE events SET poster_url='https://example.test/poster.jpg' WHERE id=1")
        code,text=self.guest.get('/events/1')
        self.assertEqual(code,200);self.assertIn('Open legacy poster (external)',text)
        self.assertNotIn('src="https://example.test',text)

    def test_genuine_legacy_schema_upgrade_preserves_data(self):
        legacy=Path(self.tmp.name)/'legacy.sqlite'
        db=connect(legacy)
        db.executescript(Path('schema.sql').read_text())
        db.execute("INSERT INTO users(name,email,password_hash,role,created_at) VALUES('Legacy','legacy@example.test','hash','contractor',1)")
        db.close()
        init(legacy,seed=False);init(legacy,seed=False)
        db=connect(legacy)
        self.assertEqual(db.execute('SELECT name FROM users').fetchone()[0],'Legacy')
        self.assertEqual(db.execute('SELECT cv FROM users').fetchone()[0],'')
        self.assertIsNotNone(db.execute("SELECT name FROM sqlite_master WHERE name='event_media'").fetchone())
        db.close()

    def test_approve_refuses_expired_or_unverified_event(self):
        self.db.execute("UPDATE events SET status='pending' WHERE id=1")
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1',(self.now-200,self.now-100))
        self.assertEqual(self.staff.post('/staff/events/1/approve',{'reason':'Checked'})[0],409)
        self.db.execute('UPDATE shifts SET starts=?,ends=? WHERE event_id=1',(self.now+100,self.now+200))
        self.db.execute("UPDATE users SET review='pending' WHERE id=?",(self.owner_id,))
        self.assertEqual(self.staff.post('/staff/events/1/approve',{'reason':'Checked'})[0],409)

    def test_csrf_and_wrong_role_rejected(self):
        self.assertEqual(self.owner.post('/volunteer/profile',{'cv':'bad'})[0],403)
        self.assertEqual(self.vol.post('/volunteer/profile',{'csrf':'invalid','cv':'bad'})[0],403)
        self.assertEqual(self.vol.get('/staff/accounts')[0],403)

    def test_edit_draft_and_shift_then_submit(self):
        self.assertEqual(self.upload()[0],303)
        eid=self.db.execute('SELECT max(id) FROM events').fetchone()[0]
        fields=dict(title='Revised draft',category=CATEGORIES[1],format='Meeting',location='Updated hall',safety='Trained crew',publish_at='',details_at='')
        self.assertEqual(self.owner.post(f'/events/{eid}/edit',fields)[0],303)
        sid=self.db.execute('SELECT id FROM shifts WHERE event_id=?',(eid,)).fetchone()[0]
        self.assertEqual(self.owner.post(f'/events/{eid}/shifts/{sid}/edit',dict(shift_role='Support',starts='2030-11-02T10:00',ends='2030-11-02T11:00',capacity='3'))[0],303)
        self.assertEqual(self.owner.post(f'/events/{eid}/submit')[0],303)
        self.assertEqual(self.owner.post(f'/events/{eid}/edit',fields)[0],409)
        self.assertIn('Revised draft',self.staff.get(f'/staff/events/{eid}')[1])


if __name__ == '__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Workflows)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    out=Path('test-results');out.mkdir(exist_ok=True)
    (out/'workflows.json').write_text(json.dumps({'executed':result.testsRun,'passed':result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),'failed':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'failures':[(str(t),trace) for t,trace in result.failures+result.errors]},ensure_ascii=False,indent=2))
    raise SystemExit(not result.wasSuccessful())
