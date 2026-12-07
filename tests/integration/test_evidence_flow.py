"""Contractor evidence subsystem: access, upload validation, review flow."""
import hashlib
import http.client
import io
import json
import time

from PIL import Image

from tests.support.client import Client
from tests.support.fixtures import image_bytes, multipart, pdf_bytes
from tests.support.harness import IsolatedServerTestCase, ScenarioServerTestCase


def evidence_post(client, filename, data, media_type, csrf=None, note='Fictional organisation document', origin=None):
    fields = {'csrf': client.csrf if csrf is None else csrf, 'note': note, 'declaration': 'yes'}
    body, content_type = multipart(fields, [('attachment', filename, media_type, data)])
    headers = {'Content-Type': content_type}
    if origin:
        headers['Origin'] = origin
    return client.raw('POST', '/contractor/evidence', body, headers)[0]


def evidence_users(db):
    for identity, name, role in [(5, 'Robin', 'contractor'), (6, 'Casey', 'staff'), (7, 'Taylor', 'contractor')]:
        db.execute(
            'INSERT INTO users(id,name,email,password_hash,role,review,created_at) '
            "SELECT ?,?,?,password_hash,?,'pending',? FROM users WHERE id=2",
            (identity, name, name.lower() + '@example.test', role, time.time()))


class EvidenceAccess(IsolatedServerTestCase):
    def setUp(self):
        super().setUp()
        evidence_users(self.db)
        self.robin = Client(self.server.server_port)
        self.robin.login('robin@example.test')
        self.alex = Client(self.server.server_port)
        self.alex.login('alex@example.test')
        self.tim = Client(self.server.server_port)
        self.tim.login('tim@example.test')
        self.guest = Client(self.server.server_port)

    def test_contractor_evidence_page(self):
        self.assertEqual(self.robin.get('/contractor/evidence')[0], 200)

    def test_staff_evidence_queue(self):
        self.assertEqual(self.alex.get('/staff/evidence')[0], 200)

    def test_anonymous_evidence_page_denied(self):
        self.assertEqual(self.guest.get('/contractor/evidence')[0], 401)

    def test_volunteer_evidence_page_denied(self):
        self.assertEqual(self.tim.get('/contractor/evidence')[0], 403)


class EvidenceUploadValidation(IsolatedServerTestCase):
    def setUp(self):
        super().setUp()
        evidence_users(self.db)
        self.robin = Client(self.server.server_port)
        self.robin.login('robin@example.test')

    def test_multipart_csrf_rejected(self):
        self.assertEqual(evidence_post(self.robin, 'sample.png', image_bytes(), 'image/png', csrf='invalid'), 403)

    def test_multipart_cross_origin_rejected(self):
        self.assertEqual(
            evidence_post(self.robin, 'sample.png', image_bytes(), 'image/png', origin='https://example.invalid'),
            403)

    def test_empty_attachment_rejected(self):
        self.assertEqual(evidence_post(self.robin, 'sample.png', b'', 'image/png'), 413)

    def test_executable_extension_rejected(self):
        self.assertEqual(evidence_post(self.robin, 'sample.exe', image_bytes(), 'image/png'), 415)

    def test_mime_mismatch_rejected(self):
        self.assertEqual(evidence_post(self.robin, 'sample.png', image_bytes(), 'application/pdf'), 415)

    def test_fake_png_content_rejected(self):
        self.assertEqual(evidence_post(self.robin, 'sample.png', b'not an image', 'image/png'), 415)

    def test_filename_path_rejected(self):
        self.assertEqual(evidence_post(self.robin, '../sample.png', image_bytes(), 'image/png'), 400)

    def test_empty_description_rejected(self):
        self.assertEqual(evidence_post(self.robin, 'sample.png', image_bytes(), 'image/png', note=''), 400)

    def test_oversize_file_rejected(self):
        self.assertEqual(evidence_post(self.robin, 'sample.png', b'x' * (5 * 1024 * 1024 + 1), 'image/png'), 413)

    def test_invalid_requests_leave_no_rows(self):
        png = image_bytes()
        attempts = [
            ('sample.png', png, 'image/png', {'csrf': 'invalid'}),
            ('sample.png', png, 'image/png', {'origin': 'https://example.invalid'}),
            ('sample.png', b'', 'image/png', {}),
            ('sample.exe', png, 'image/png', {}),
            ('sample.png', png, 'application/pdf', {}),
            ('sample.png', b'not an image', 'image/png', {}),
            ('../sample.png', png, 'image/png', {}),
            ('sample.png', png, 'image/png', {'note': ''}),
            ('sample.png', b'x' * (5 * 1024 * 1024 + 1), 'image/png', {}),
        ]
        for filename, data, media_type, options in attempts:
            evidence_post(self.robin, filename, data, media_type, **options)
        self.assertEqual(self.db.execute('SELECT count(*) FROM contractor_evidence').fetchone()[0], 0)


class EvidenceFlow(ScenarioServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        evidence_users(cls.db)
        cls.robin = Client(cls.server.server_port)
        cls.robin.login('robin@example.test')
        cls.alex = Client(cls.server.server_port)
        cls.alex.login('alex@example.test')
        cls.casey = Client(cls.server.server_port)
        cls.casey.login('casey@example.test')
        cls.tim = Client(cls.server.server_port)
        cls.tim.login('tim@example.test')
        cls.taylor = Client(cls.server.server_port)
        cls.taylor.login('taylor@example.test')
        cls.guest = Client(cls.server.server_port)
        cls.png = image_bytes()
        jpeg = io.BytesIO()
        Image.new('RGB', (32, 32), 'white').save(jpeg, 'JPEG')
        cls.jpeg = jpeg.getvalue()
        cls.pdf = pdf_bytes(1)

    def test_01_valid_png_submission(self):
        self.assertEqual(evidence_post(self.robin, 'sample.png', self.png, 'image/png'), 303)
        cls = type(self)
        cls.row = self.db.execute('SELECT * FROM contractor_evidence WHERE owner_id=5').fetchone()
        cls.identifier = cls.row['id']
        cls.url = f'/evidence/{cls.identifier}/download'
        cls.stored = self.path.parent / 'private' / 'evidence' / cls.row['storage_key']

    def test_02_random_storage_name(self):
        self.assertNotEqual(self.row['storage_key'], 'sample.png')
        self.assertGreater(len(self.row['storage_key']), 40)

    def test_03_actual_private_file_saved(self):
        self.assertEqual(self.stored.read_bytes(), self.png)

    def test_04_checksum_recorded(self):
        self.assertEqual(self.row['sha256'], hashlib.sha256(self.png).hexdigest())

    def test_05_active_staff_assignment(self):
        self.assertEqual(self.row['reviewer_id'], 3)

    def test_06_duplicate_pending_submission_denied(self):
        self.assertEqual(evidence_post(self.robin, 'again.png', self.png, 'image/png'), 409)

    def test_07_duplicate_submission_leaves_one_file(self):
        self.assertEqual(len(list(self.stored.parent.iterdir())), 1)

    def test_08_anonymous_download_denied(self):
        self.assertEqual(self.guest.get(self.url)[0], 401)

    def test_09_volunteer_download_denied(self):
        self.assertEqual(self.tim.get(self.url)[0], 403)

    def test_10_other_contractor_download_denied(self):
        self.assertEqual(self.taylor.get(self.url)[0], 403)

    def test_11_unassigned_staff_download_denied(self):
        self.assertEqual(self.casey.get(self.url)[0], 403)

    def _raw_download(self, client):
        connection = http.client.HTTPConnection('127.0.0.1', client.port, timeout=20)
        connection.request('GET', self.url, headers={'Cookie': client.cookie})
        response = connection.getresponse()
        code, headers, body = response.status, dict(response.getheaders()), response.read()
        connection.close()
        return (code == 200 and body == self.png
                and headers.get('Content-Disposition', '').startswith('attachment;')
                and headers.get('Content-Type') == 'application/octet-stream')

    def test_12_owner_download_attachment(self):
        self.assertTrue(self._raw_download(self.robin))

    def test_13_assigned_staff_download_attachment(self):
        self.assertTrue(self._raw_download(self.alex))

    def test_14_direct_private_storage_url_denied(self):
        self.assertEqual(self.guest.get('/private/evidence/' + self.row['storage_key'])[0], 404)

    def test_15_unassigned_staff_decision_denied(self):
        self.assertEqual(self.casey.post(f'/staff/evidence/{self.identifier}/approve', reason='Test')[0], 403)

    def test_16_decision_reason_required(self):
        self.assertEqual(self.alex.post(f'/staff/evidence/{self.identifier}/approve', reason='')[0], 400)

    def test_17_rejection_recorded(self):
        self.assertEqual(
            self.alex.post(f'/staff/evidence/{self.identifier}/reject',
                           reason='Fictional document is incomplete')[0], 303)

    def test_18_contractor_rejected_status(self):
        self.assertEqual(
            self.db.execute('SELECT review FROM users WHERE id=5').fetchone()[0], 'rejected')

    def test_19_pdf_resubmission_after_rejection(self):
        self.assertEqual(evidence_post(self.robin, 'registration.pdf', self.pdf, 'application/pdf'), 303)
        type(self).second = self.db.execute('SELECT max(id) FROM contractor_evidence').fetchone()[0]

    def test_20_assigned_staff_approval(self):
        self.assertEqual(
            self.alex.post(f'/staff/evidence/{self.second}/approve',
                           reason='Fictional registration reviewed')[0], 303)

    def test_21_approval_unlocks_contractor_status(self):
        self.assertEqual(
            self.db.execute('SELECT review FROM users WHERE id=5').fetchone()[0], 'approved')

    def test_22_decision_cannot_repeat(self):
        self.assertEqual(self.alex.post(f'/staff/evidence/{self.second}/approve', reason='Repeat')[0], 409)

    def test_23_approved_account_cannot_resubmit(self):
        self.assertEqual(evidence_post(self.robin, 'sample.png', self.png, 'image/png'), 409)

    def test_24_evidence_access_is_audited(self):
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM audit WHERE action='evidence_downloaded'").fetchone()[0], 2)

    def test_25_private_filename_not_in_audit(self):
        dump = json.dumps([dict(r) for r in self.db.execute('SELECT * FROM audit')])
        self.assertNotIn('registration.pdf', dump)

    def test_26_fake_pdf_rejected(self):
        self.assertEqual(
            evidence_post(self.taylor, 'fake.pdf', b'%PDF-1.4\nnot a PDF\n%%EOF', 'application/pdf'), 415)

    def test_27_jpeg_submission_supported(self):
        self.assertEqual(evidence_post(self.taylor, 'record.jpg', self.jpeg, 'image/jpeg'), 303)

    def test_28_corrupted_private_file_denied(self):
        self.stored.write_bytes(b'changed')
        self.assertEqual(self.robin.get(self.url)[0], 409)
