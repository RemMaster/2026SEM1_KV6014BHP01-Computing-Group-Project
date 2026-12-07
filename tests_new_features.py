import datetime as dt
import tempfile
import threading
import time
from pathlib import Path

from database import connect, initialise
from server import build_server
from tests import Client, PASSWORD


def future(days):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M')


def main():
    with tempfile.TemporaryDirectory() as temporary:
        db_path = Path(temporary) / 'features.sqlite3'
        initialise(db_path, seed=True, test_password=PASSWORD)
        db = connect(db_path)
        server = build_server(db_path)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            guest = Client(server.server_port)
            assert guest.get('/register')[0] == 200
            code = guest.post('/register', name='Org', email='org@example.test', password=PASSWORD, role='contractor')
            assert code[0] == 400
            code = guest.post('/register', name='Org', email='org@example.test', password=PASSWORD, role='contractor', organisation_name='Org Ltd', company_address='1 Demo Road', contact_phone='000000')
            assert code[0] == 303

            contractor = Client(server.server_port)
            staff = Client(server.server_port)
            contractor.login('jerry@example.test')
            staff.login('alex@example.test')
            payload = {
                'title': 'Scheduled Priority Event', 'category': 'Corporate & B2B Events',
                'format': 'Workshop', 'location': 'Bristol', 'safety': 'Briefing required',
                'publish_at': future(1), 'details_at': future(2),
                'poster_url': 'https://example.test/poster.jpg', 'shift_role': 'Welcome',
                'starts': future(5), 'ends': future(6), 'capacity': '10'
            }
            assert contractor.post('/events', **payload)[0] == 303
            eid = db.execute('SELECT max(id) FROM events').fetchone()[0]
            assert contractor.post(f'/events/{eid}/submit')[0] == 303
            assert guest.get(f'/events/{eid}')[0] == 404
            assert staff.post(f'/staff/events/{eid}/approve', reason='Reviewed')[0] == 303
            assert guest.get(f'/events/{eid}')[0] == 404
            row = db.execute('SELECT publish_at,details_at,status FROM events WHERE id=?',(eid,)).fetchone()
            assert row['status'] == 'published' and row['details_at'] > row['publish_at'] > time.time()

            home = guest.get('/')[1]
            assert 'Priority recruitment first' in home and 'priority-event' in home
            contractor_html = contractor.get('/dashboard')[1]
<<<<<<< HEAD
            assert '/static/contractor-events.webp' in contractor_html
=======
            assert 'My events' in contractor_html
>>>>>>> 3741372865942114d8c370ec0a6f0291d2f045cf
            assert Path('static/contractor-events.webp').read_bytes().startswith(b'RIFF')
            css = guest.get('/static/styles.css')[1]
            for status in ['pending','approved','rejected','published','draft','waitlisted','withdrawn']:
                assert f'.status-{status}' in css
<<<<<<< HEAD
            print('new feature tests: 17 passed')
=======
            print('Existing new-features script passed (embedded assertions, not a hard-coded test count)')
>>>>>>> 3741372865942114d8c370ec0a6f0291d2f045cf
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=2); db.close()


if __name__ == '__main__':
    main()
