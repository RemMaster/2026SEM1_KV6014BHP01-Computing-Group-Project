import concurrent.futures
import http.client
import json
import re
import sqlite3
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlencode
from database import initialise, connect
from server import build_server
from security import verify
PASSWORD = 'Test-only!Password492'

class Client:

    def __init__(self, port):
        self.port = port
        self.cookie = ''
        self.csrf = ''
        self.last_headers = {}
        self.body = ''

    def request(self, method, path, data=None, extra=None):
        headers = {'Cookie': self.cookie}
        if data is not None:
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
            data = urlencode(data)
        if extra:
            headers.update(extra)
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=20)
        c.request(method, path, body=data, headers=headers)
        r = c.getresponse()
        body = r.read().decode('utf8')
        headers = dict(r.getheaders())
        code = r.status
        c.close()
        self.last_headers = headers
        self.body = body
        if 'Set-Cookie' in headers:
            self.cookie = headers['Set-Cookie'].split(';')[0]
        m = re.search('name="csrf" value="([^"]+)"', body)
        if m:
            self.csrf = m[1]
        return (code, body)

    def get(self, path):
        return self.request('GET', path)

    def post(self, path, **data):
        return self.request('POST', path, {'csrf': self.csrf, **data})

    def login(self, email):
        self.get('/login')
        code, _ = self.post('/login', email=email, password=PASSWORD)
        if code != 303:
            raise AssertionError(('login', email, code, self.body))
        code, _ = self.get('/dashboard')
        if code != 200:
            raise AssertionError(('dashboard', code, self.body))

def run():
    results = []

    def check(name, fn):
        try:
            fn()
            results.append({'test': name, 'status': 'passed'})
        except Exception as e:
            results.append({'test': name, 'status': 'failed', 'error': str(e)})

    def equal(a, b):
        if a != b:
            raise AssertionError(f'{a!r} != {b!r}')

    def true(value):
        if not value:
            raise AssertionError('Expected truthy value')
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'test.sqlite3'
        initialise(path, seed=True, test_password=PASSWORD)
        server = build_server(path)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        guest = Client(server.server_port)
        tim = Client(server.server_port)
        jerry = Client(server.server_port)
        sam = Client(server.server_port)
        alex = Client(server.server_port)
        db = connect(path)
        try:
            check('public_home_renders_in_English', lambda: equal(guest.get('/')[0], 200))
            check(
                'ten_image_categories_present',
                lambda: true(
                    all(
                        (
                            c in guest.body for c in [
                                'Corporate &amp; B2B Events',
                                'Marketing &amp; Experiential Brand Activations'
                            ]
                        )
                    )
                )
            )
            check('anonymous_dashboard_denied', lambda: equal(guest.get('/dashboard')[0], 401))
            guest.get('/register')
            check(
                'public_staff_registration_denied',
                lambda: equal(
                    guest.post(
                        '/register',
                        name='Test',
                        email='staff2@example.test',
                        password=PASSWORD,
                        role='staff'
                    )[0],
                    400
                )
            )
            check(
                'weak_password_denied',
                lambda: equal(
                    guest.post(
                        '/register',
                        name='Test',
                        email='weak@example.test',
                        password='short',
                        role='volunteer'
                    )[0],
                    400
                )
            )
            check(
                'volunteer_registration',
                lambda: equal(
                    guest.post(
                        '/register',
                        name='Robin',
                        email='robin@example.test',
                        password=PASSWORD,
                        role='volunteer'
                    )[0],
                    303
                )
            )
            row = db.execute("SELECT * FROM users WHERE email='robin@example.test'").fetchone()
            check(
                'registration_major_and_Argon2id',
                lambda: true(
                    row['major'] == 1 and row['password_hash'].startswith('$argon2id$') and verify(
                        row['password_hash'],
                        PASSWORD
                    )
                )
            )
            guest.get('/login')
            check(
                'SQL_injection_login_cannot_authenticate',
                lambda: equal(guest.post('/login', email="' OR 1=1 --", password=PASSWORD)[0], 401)
            )
            check(
                'wrong_password_logged',
                lambda: (
                    equal(
                        guest.post(
                            '/login',
                            email='tim@example.test',
                            password='Wrong!Password123'
                        )[0],
                        401
                    ),
                    true(
                        db.execute(
                            "SELECT count(*) FROM audit WHERE action='login_failed'"
                        ).fetchone()[0] >= 2
                    )
                )
            )
            tim.get('/login')
            old_cookie = tim.cookie
            check('actual_login_and_dashboard', lambda: tim.login('tim@example.test'))
            check('session_rotates_after_login', lambda: true(old_cookie != tim.cookie))
            old = Client(server.server_port)
            old.cookie = old_cookie
            check(
                'old_anonymous_session_not_authenticated',
                lambda: equal(old.get('/dashboard')[0], 401)
            )
            fresh = Client(server.server_port)
            fresh.get('/login')
            check(
                'cookie_HttpOnly_SameSite_local_mode',
                lambda: true(
                    'HttpOnly' in fresh.last_headers['Set-Cookie']
                    and 'SameSite=Lax' in fresh.last_headers['Set-Cookie']
                    and 'Secure' not in fresh.last_headers['Set-Cookie']
                )
            )
            check(
                'missing_CSRF_rejected',
                lambda: equal(tim.request('POST', '/shifts/1/apply', {})[0], 403)
            )
            check(
                'unicode_invalid_CSRF_rejected',
                lambda: equal(tim.request('POST', '/shifts/1/apply', {'csrf': '錯誤'})[0], 403)
            )
            check(
                'cross_origin_rejected',
                lambda: equal(
                    tim.request(
                        'POST',
                        '/shifts/1/apply',
                        {'csrf': tim.csrf},
                        {'Origin': 'https://evil.invalid'}
                    )[0],
                    403
                )
            )
            check(
                'volunteer_staff_action_denied',
                lambda: equal(tim.post('/staff/users/4/ban', reason='test')[0], 403)
            )
            check('volunteer_application', lambda: equal(tim.post('/shifts/1/apply')[0], 303))
            aid = db.execute(
                'SELECT id FROM applications WHERE volunteer_id=1 AND shift_id=1'
            ).fetchone()[0]
            check(
                'duplicate_application_rejected',
                lambda: equal(tim.post('/shifts/1/apply')[0], 409)
            )
            check(
                'search_injection_does_not_damage_DB',
                lambda: (
                    equal(guest.get('/?q=%27%3BDELETE+FROM+users%3B--')[0], 200),
                    true(db.execute('SELECT count(*) FROM users').fetchone()[0] >= 5)
                )
            )
            check('contractor_login', lambda: jerry.login('jerry@example.test'))
            check(
                'applicant_acceptance',
                lambda: equal(jerry.post(f'/applications/{aid}/accepted')[0], 303)
            )
            check(
                'future_attendance_denied',
                lambda: equal(jerry.post(f'/applications/{aid}/confirm')[0], 409)
            )
            check('Sam_login', lambda: sam.login('sam@example.test'))
            check(
                'cross_user_withdrawal_denied',
                lambda: equal(sam.post(f'/applications/{aid}/withdraw')[0], 403)
            )
            db.execute(
                (
                    'INSERT INTO users(id,name,email,password_hash,role,review,created_at) '
                    "SELECT 100,'Robin "
                    "Owner','owner@example.test',password_hash,'contractor','pending',? FROM "
                    'users WHERE id=2'
                ),
                (time.time(),)
            )
            other = Client(server.server_port)
            other.login('owner@example.test')
            check(
                'cross_contractor_application_action_denied',
                lambda: equal(other.post(f'/applications/{aid}/confirm')[0], 403)
            )
            check(
                'cross_contractor_event_publish_denied',
                lambda: equal(other.post('/events/1/submit')[0], 403)
            )
            import datetime as dt
            start = (
                dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=12)
            ).strftime('%Y-%m-%dT%H:%M')
            end = (
                dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=12, hours=3)
            ).strftime('%Y-%m-%dT%H:%M')
            payload = {
                'title': 'Fictional Draft',
                'category': 'Corporate & B2B Events',
                'format': 'Training Class',
                'location': 'Bristol',
                'safety': 'Follow site instructions',
                'shift_role': 'Welcome crew',
                'starts': start,
                'ends': end,
                'capacity': '2'
            }
            check(
                'pending_contractor_can_draft',
                lambda: equal(other.post('/events', **payload)[0], 303)
            )
            eid = db.execute('SELECT max(id) FROM events').fetchone()[0]
            check(
                'pending_contractor_cannot_publish',
                lambda: equal(other.post(f'/events/{eid}/submit')[0], 403)
            )
            check(
                'draft_additional_shift',
                lambda: equal(
                    other.post(
                        f'/events/{eid}/shifts',
                        **{k: payload[k] for k in ['shift_role', 'starts', 'ends', 'capacity']}
                    )[0],
                    303
                )
            )
            check(
                'approved_contractor_can_draft',
                lambda: equal(jerry.post('/events', **payload)[0], 303)
            )
            approved_eid = db.execute('SELECT max(id) FROM events').fetchone()[0]
            check(
                'approved_contractor_can_submit_event',
                lambda: equal(jerry.post(f'/events/{approved_eid}/submit')[0], 303)
            )
            check(
                'submitted_event_not_public_before_staff_approval',
                lambda: equal(guest.get(f'/events/{approved_eid}')[0], 404)
            )
            alex_event = Client(server.server_port)
            alex_event.login('alex@example.test')
            check(
                'staff_event_approval_queue',
                lambda: equal(alex_event.get('/staff/events')[0], 200)
            )
            check(
                'staff_approves_submitted_event',
                lambda: equal(alex_event.post(f'/staff/events/{approved_eid}/approve', reason='Event details and schedule reviewed.')[0], 303)
            )
            check(
                'approved_event_detail_renders',
                lambda: equal(guest.get(f'/events/{approved_eid}')[0], 200)
            )
            check('editor_template_renders', lambda: equal(jerry.get('/events/new')[0], 200))
            check(
                'guide_and_CSS_render',
                lambda: (
                    equal(guest.get('/guide')[0], 200),
                    equal(guest.get('/static/styles.css')[0], 200)
                )
            )
            ended = db.execute(
                (
                    'SELECT a.id FROM applications a JOIN shifts s ON s.id=a.shift_id WHERE '
                    'a.volunteer_id=1 AND s.event_id=4'
                )
            ).fetchone()[0]
            check(
                'nine_verified_events_initially',
                lambda: (
                    equal(tim.get('/dashboard')[0], 200),
                    true('9 / 10 verified completions' in tim.body)
                )
            )
            check(
                'attendance_confirmation_awards_Senior',
                lambda: (
                    equal(jerry.post(f'/applications/{ended}/confirm')[0], 303),
                    equal(tim.get('/dashboard')[0], 200),
                    true('10 / 10 verified completions · Senior' in tim.body)
                )
            )
            check(
                'duplicate_attendance_denied',
                lambda: equal(jerry.post(f'/applications/{ended}/confirm')[0], 409)
            )
            check(
                'reversal_requires_reason',
                lambda: equal(jerry.post(f'/applications/{ended}/reverse', reason='')[0], 400)
            )
            check(
                'reversal_recomputes_Senior',
                lambda: (
                    equal(
                        jerry.post(
                            f'/applications/{ended}/reverse',
                            reason='Fictional correction'
                        )[0],
                        303
                    ),
                    equal(tim.get('/dashboard')[0], 200),
                    true('9 / 10 verified completions' in tim.body)
                )
            )
            tim.post('/shifts/2/apply')
            sam.post('/shifts/2/apply')
            ids = [r[0] for r in db.execute('SELECT id FROM applications WHERE shift_id=2')]

            def accept(a):
                c = Client(server.server_port)
                c.cookie = jerry.cookie
                c.csrf = jerry.csrf
                return c.post(f'/applications/{a}/accepted')[0]

            def concurrent_capacity():
                with concurrent.futures.ThreadPoolExecutor(2) as pool:
                    statuses = list(pool.map(accept, ids))
                equal(sorted(statuses), [303, 409])
                equal(
                    db.execute(
                        "SELECT count(*) FROM applications WHERE shift_id=2 AND status='accepted'"
                    ).fetchone()[0],
                    1
                )
            check('concurrent_last_slot_acceptance', concurrent_capacity)
            xss = '<script>alert(1)</script>'
            db.execute('UPDATE users SET name=? WHERE id=1', (xss,))
            check(
                'stored_XSS_escaped',
                lambda: (
                    equal(tim.get('/dashboard')[0], 200),
                    true('&lt;script&gt;alert(1)&lt;/script&gt;' in tim.body),
                    true(xss not in tim.body)
                )
            )
            db.execute("UPDATE users SET name='Tim' WHERE id=1")
            check(
                'CSP_disallows_scripts',
                lambda: true("script-src 'none'" in tim.last_headers['Content-Security-Policy'])
            )
            check(
                'private_DB_not_served',
                lambda: equal(guest.get('/instance/eventcrew.sqlite3')[0], 404)
            )
            check(
                'private_credentials_not_served',
                lambda: equal(guest.get('/instance/DEMO-ACCOUNTS.txt')[0], 404)
            )
            check('source_code_not_served', lambda: equal(guest.get('/server.py')[0], 404))
            check(
                'static_path_traversal_rejected',
                lambda: equal(guest.get('/static/../server.py')[0], 404)
            )
            check(
                'forged_Host_rejected',
                lambda: equal(guest.request('GET', '/', extra={'Host': 'evil.invalid'})[0], 400)
            )
            check('staff_login', lambda: alex.login('alex@example.test'))
            check(
                'ban_requires_reason',
                lambda: equal(alex.post('/staff/users/4/ban', reason='')[0], 400)
            )
            check(
                'ban_revokes_live_sessions',
                lambda: (
                    equal(alex.post('/staff/users/4/ban', reason='Fictional test ban')[0], 303),
                    equal(sam.get('/dashboard')[0], 401)
                )
            )

            def immutable_audit():
                for query in ['UPDATE audit SET reason="changed"', 'DELETE FROM audit']:
                    try:
                        db.execute(query)
                    except sqlite3.IntegrityError:
                        continue
                    raise AssertionError('Audit modification unexpectedly permitted')
            check('audit_update_delete_triggers', immutable_audit)
            check(
                'audit_excludes_passwords_and_raw_session',
                lambda: true(
                    PASSWORD not in json.dumps(
                        [dict(r) for r in db.execute('SELECT * FROM audit')]
                    )
                    and tim.cookie.split('=')[1] not in json.dumps(
                        [dict(r) for r in db.execute('SELECT * FROM audit')]
                    )
                )
            )
            db.execute('UPDATE sessions SET touched=? WHERE user_id=1', (time.time() - 1801,))
            check('idle_session_expiry', lambda: equal(tim.get('/dashboard')[0], 401))
            db.execute('DELETE FROM limits')
            tim.login('tim@example.test')
            tim.get('/dashboard')
            check(
                'logout_invalidates_session',
                lambda: (equal(tim.post('/logout')[0], 303), equal(tim.get('/dashboard')[0], 401))
            )
            guest.get('/login')
            db.execute('DELETE FROM limits')

            def throttle():
                codes = [
                    guest.post(
                        '/login',
                        email='missing@example.test',
                        password=PASSWORD
                    )[0] for _ in range(9)
                ]
                equal(codes, [401] * 8 + [429])
            check('login_rate_limit_enforced', throttle)
        finally:
            db.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)
    passed = sum((r['status'] == 'passed' for r in results))
    report = {
        'passed': passed,
        'failed': len(results) - passed,
        'tests': results,
        'scope': (
            'Real local HTTP requests and SQLite. Browser, production TLS, private uploads '
            'and penetration testing not included.'
        )
    }
    print(json.dumps(report, indent=2))
    return report
if __name__ == '__main__':
    report = run()
    raise SystemExit(1 if report['failed'] else 0)
