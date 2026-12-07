import hashlib
import http.client
import io
import json
import tempfile
import threading
import time
from pathlib import Path
from PIL import Image
from pypdf import PdfWriter
from database import connect, initialise
from server import build_server
from tests import Client, PASSWORD

def multipart(
    client,
    filename,
    data,
    media_type,
    csrf=None,
    note='Fictional organisation document',
    origin=None
):
    boundary = 'EventcrewTestBoundary492'
    values = {'csrf': client.csrf if csrf is None else csrf, 'note': note, 'declaration': 'yes'}
    chunks = []
    for key, value in values.items():
        chunks.append(
            (
                f'--{boundary}\r\n'
                f'Content-Disposition: form-data; name="{key}"\r\n\r\n'
                f'{value}\r\n'
            ).encode()
        )
    chunks.append(
        (
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="attachment"; '
            f'filename="{filename}"\r\n'
            f'Content-Type: {media_type}\r\n\r\n'
        ).encode()
    )
    chunks.extend([data, f'\r\n--{boundary}--\r\n'.encode()])
    connection = http.client.HTTPConnection('127.0.0.1', client.port, timeout=20)
    headers = {'Cookie': client.cookie, 'Content-Type': 'multipart/form-data; boundary=' + boundary}
    if origin:
        headers['Origin'] = origin
    connection.request('POST', '/contractor/evidence', b''.join(chunks), headers)
    response = connection.getresponse()
    code = response.status
    response.read()
    connection.close()
    return code

def run():
    results = []

    def check(name, condition):
        try:
            value = condition()
            if not value:
                raise AssertionError('Condition was false')
            results.append({'test': name, 'status': 'passed'})
        except Exception as error:
            results.append({'test': name, 'status': 'failed', 'error': str(error)})
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / 'test.sqlite3'
        initialise(path, seed=True, test_password=PASSWORD)
        db = connect(path)
        for identity, name, role in [
            (5, 'Robin', 'contractor'),
            (6, 'Casey', 'staff'),
            (7, 'Taylor', 'contractor')
        ]:
            db.execute(
                (
                    'INSERT INTO users(id,name,email,password_hash,role,review,created_at) '
                    "SELECT ?,?,?,password_hash,?,'pending',? FROM users WHERE id=2"
                ),
                (identity, name, name.lower() + '@example.test', role, time.time())
            )
        server = build_server(path)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            robin, alex, casey, tim, taylor, guest = [Client(server.server_port) for _ in range(6)]
            for client, address in [
                (robin, 'robin@example.test'),
                (alex, 'alex@example.test'),
                (casey, 'casey@example.test'),
                (tim, 'tim@example.test'),
                (taylor, 'taylor@example.test')
            ]:
                client.login(address)
            guest.get('/login')
            image = io.BytesIO()
            Image.new('RGB', (32, 32), 'white').save(image, 'PNG')
            png = image.getvalue()
            check('contractor_evidence_page', lambda: robin.get('/contractor/evidence')[0] == 200)
            check('staff_evidence_queue', lambda: alex.get('/staff/evidence')[0] == 200)
            check(
                'anonymous_evidence_page_denied',
                lambda: guest.get('/contractor/evidence')[0] == 401
            )
            check(
                'volunteer_evidence_page_denied',
                lambda: tim.get('/contractor/evidence')[0] == 403
            )
            check(
                'multipart_CSRF_rejected',
                lambda: multipart(robin, 'sample.png', png, 'image/png', csrf='invalid') == 403
            )
            check(
                'multipart_cross_origin_rejected',
                lambda: multipart(
                    robin,
                    'sample.png',
                    png,
                    'image/png',
                    origin='https://example.invalid'
                ) == 403
            )
            check(
                'empty_attachment_rejected',
                lambda: multipart(robin, 'sample.png', b'', 'image/png') == 413
            )
            check(
                'executable_extension_rejected',
                lambda: multipart(robin, 'sample.exe', png, 'image/png') == 415
            )
            check(
                'MIME_mismatch_rejected',
                lambda: multipart(robin, 'sample.png', png, 'application/pdf') == 415
            )
            check(
                'fake_PNG_content_rejected',
                lambda: multipart(robin, 'sample.png', b'not an image', 'image/png') == 415
            )
            check(
                'filename_path_rejected',
                lambda: multipart(robin, '../sample.png', png, 'image/png') == 400
            )
            check(
                'empty_description_rejected',
                lambda: multipart(robin, 'sample.png', png, 'image/png', note='') == 400
            )
            check(
                'oversize_file_rejected',
                lambda: multipart(
                    robin,
                    'sample.png',
                    b'x' * (5 * 1024 * 1024 + 1),
                    'image/png'
                ) == 413
            )
            check(
                'invalid_requests_leave_no_rows',
                lambda: db.execute('SELECT count(*) FROM contractor_evidence').fetchone()[0] == 0
            )
            check(
                'valid_PNG_submission',
                lambda: multipart(robin, 'sample.png', png, 'image/png') == 303
            )
            row = db.execute('SELECT * FROM contractor_evidence WHERE owner_id=5').fetchone()
            identifier = row['id']
            stored = path.parent / 'private' / 'evidence' / row['storage_key']
            check(
                'random_storage_name',
                lambda: row['storage_key'] != 'sample.png' and len(row['storage_key']) > 40
            )
            check('actual_private_file_saved', lambda: stored.read_bytes() == png)
            check('checksum_recorded', lambda: row['sha256'] == hashlib.sha256(png).hexdigest())
            check('active_staff_assignment', lambda: row['reviewer_id'] == 3)
            check(
                'duplicate_pending_submission_denied',
                lambda: multipart(robin, 'again.png', png, 'image/png') == 409
            )
            check(
                'duplicate_submission_leaves_one_file',
                lambda: len(list(stored.parent.iterdir())) == 1
            )
            url = f'/evidence/{identifier}/download'
            check('anonymous_download_denied', lambda: guest.get(url)[0] == 401)
            check('volunteer_download_denied', lambda: tim.get(url)[0] == 403)
            check('other_contractor_download_denied', lambda: taylor.get(url)[0] == 403)
            check('unassigned_staff_download_denied', lambda: casey.get(url)[0] == 403)

            def raw_download(client):
                connection = http.client.HTTPConnection('127.0.0.1', client.port)
                connection.request('GET', url, headers={'Cookie': client.cookie})
                response = connection.getresponse()
                code, headers, body = (
                    response.status,
                    dict(response.getheaders()),
                    response.read()
                )
                connection.close()
                return (
                    code == 200
                    and body == png
                    and headers.get('Content-Disposition', '').startswith('attachment;')
                    and headers.get('Content-Type') == 'application/octet-stream'
                )
            check('owner_download_attachment', lambda: raw_download(robin))
            check('assigned_staff_download_attachment', lambda: raw_download(alex))
            check(
                'direct_private_storage_URL_denied',
                lambda: guest.get('/private/evidence/' + row['storage_key'])[0] == 404
            )
            check(
                'unassigned_staff_decision_denied',
                lambda: casey.post(f'/staff/evidence/{identifier}/approve', reason='Test')[0] == 403
            )
            check(
                'decision_reason_required',
                lambda: alex.post(f'/staff/evidence/{identifier}/approve', reason='')[0] == 400
            )
            check(
                'rejection_recorded',
                lambda: alex.post(
                    f'/staff/evidence/{identifier}/reject',
                    reason='Fictional document is incomplete'
                )[0] == 303
            )
            check(
                'contractor_rejected_status',
                lambda: db.execute(
                    'SELECT review FROM users WHERE id=5'
                ).fetchone()[0] == 'rejected'
            )
            writer = PdfWriter()
            writer.add_blank_page(width=300, height=300)
            buffer = io.BytesIO()
            writer.write(buffer)
            pdf = buffer.getvalue()
            check(
                'PDF_resubmission_after_rejection',
                lambda: multipart(robin, 'registration.pdf', pdf, 'application/pdf') == 303
            )
            second = db.execute('SELECT max(id) FROM contractor_evidence').fetchone()[0]
            check(
                'assigned_staff_approval',
                lambda: alex.post(
                    f'/staff/evidence/{second}/approve',
                    reason='Fictional registration reviewed'
                )[0] == 303
            )
            check(
                'approval_unlocks_contractor_status',
                lambda: db.execute(
                    'SELECT review FROM users WHERE id=5'
                ).fetchone()[0] == 'approved'
            )
            check(
                'decision_cannot_repeat',
                lambda: alex.post(f'/staff/evidence/{second}/approve', reason='Repeat')[0] == 409
            )
            check(
                'approved_account_cannot_resubmit',
                lambda: multipart(robin, 'sample.png', png, 'image/png') == 409
            )
            check(
                'evidence_access_is_audited',
                lambda: db.execute(
                    "SELECT count(*) FROM audit WHERE action='evidence_downloaded'"
                ).fetchone()[0] == 2
            )
            check(
                'private_filename_not_in_audit',
                lambda: 'registration.pdf' not in json.dumps(
                    [dict(r) for r in db.execute('SELECT * FROM audit')]
                )
            )
            check(
                'fake_PDF_rejected',
                lambda: multipart(
                    taylor,
                    'fake.pdf',
                    b'%PDF-1.4\nnot a PDF\n%%EOF',
                    'application/pdf'
                ) == 415
            )
            jpeg = io.BytesIO()
            Image.new('RGB', (32, 32), 'white').save(jpeg, 'JPEG')
            check(
                'JPEG_submission_supported',
                lambda: multipart(taylor, 'record.jpg', jpeg.getvalue(), 'image/jpeg') == 303
            )
            stored.write_bytes(b'changed')
            check('corrupted_private_file_denied', lambda: robin.get(url)[0] == 409)
        finally:
            db.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)
    report = {
        'passed': sum((item['status'] == 'passed' for item in results)),
        'failed': sum((item['status'] == 'failed' for item in results)),
        'tests': results
    }
    print(json.dumps(report, indent=2))
    return report
if __name__ == '__main__':
    result = run()
    raise SystemExit(1 if result['failed'] else 0)
