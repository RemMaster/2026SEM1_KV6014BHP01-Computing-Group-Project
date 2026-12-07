"""Concurrent capacity conflict against the real threaded server."""
import concurrent.futures

from tests.support.client import Client
from tests.support.harness import IsolatedServerTestCase


class Capacity(IsolatedServerTestCase):
    def test_concurrent_last_slot_acceptance(self):
        tim = Client(self.server.server_port)
        tim.login('tim@example.test')
        sam = Client(self.server.server_port)
        sam.login('sam@example.test')
        jerry = Client(self.server.server_port)
        jerry.login('jerry@example.test')
        tim.post('/shifts/2/apply')
        sam.post('/shifts/2/apply')
        ids = [row[0] for row in self.db.execute('SELECT id FROM applications WHERE shift_id=2')]

        def accept(aid):
            client = Client(self.server.server_port)
            client.cookie = jerry.cookie
            client.csrf = jerry.csrf
            return client.post(f'/applications/{aid}/accepted')[0]

        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            statuses = list(pool.map(accept, ids))
        self.assertEqual(sorted(statuses), [303, 409])
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM applications WHERE shift_id=2 AND status='accepted'").fetchone()[0],
            1)
