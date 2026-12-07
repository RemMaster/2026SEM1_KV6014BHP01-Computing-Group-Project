"""Local event pictures, deliberately separate from private verification evidence."""
import hashlib
import re
import secrets
from pathlib import Path
from uploads import UploadProblem, validate_attachment
from event_rules import is_public

SLOTS = {'poster', 'promo1', 'promo2', 'promo3'}


def media_folder(db_path):
    path = Path(db_path).resolve().parent / 'private' / 'event-media'
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def save_images(handler, eid):
    if not handler.files:
        return
    if not set(handler.files) <= SLOTS:
        raise UploadProblem(400, 'Choose a poster or one of the three promotional image slots.')
    existing = handler.db.execute('SELECT count(*) FROM event_media WHERE event_id=?', (eid,)).fetchone()[0]
    if existing + len(handler.files) > 4:
        raise UploadProblem(400, 'An event can have at most four images. Remove an existing draft image first.')
    for slot, item in handler.files.items():
        if item['type'] not in {'image/png', 'image/jpeg'}:
            raise UploadProblem(415, 'Event pictures must be PNG or JPEG, not PDF.')
        name, suffix, checksum = validate_attachment(item)
        key = secrets.token_hex(24) + suffix
        path = media_folder(handler.server.db_path) / key
        handler.pending_uploads.append(path)
        with path.open('xb') as stream:
            stream.write(item['data'])
        try:
            path.chmod(0o600)
        except OSError:
            pass
        handler.db.execute('INSERT INTO event_media(event_id,slot,name,storage_key,sha256,mime) VALUES(?,?,?,?,?,?)', (eid, slot, name, key, checksum, item['type']))


def serve_image(handler):
    match = re.fullmatch(r'/event-media/(\d+)', handler.path_only)
    if not match:
        return False
    row = handler.db.execute('SELECT * FROM event_media WHERE id=?', (int(match[1]),)).fetchone()
    event = handler.db.execute('SELECT * FROM events WHERE id=?', (row['event_id'],)).fetchone() if row else None
    owner = handler.db.execute('SELECT * FROM users WHERE id=?', (event['owner_id'],)).fetchone() if event else None
    privileged = event and handler.me and (handler.me['role'] == 'staff' or (handler.me['role'] == 'contractor' and handler.me['id'] == event['owner_id']))
    if not row or not (privileged or is_public(event, owner)):
        raise UploadProblem(404, 'Image not available.')
    path = media_folder(handler.server.db_path) / row['storage_key']
    if not path.is_file():
        raise UploadProblem(404, 'Image file is missing.')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != row['sha256']:
        raise UploadProblem(409, 'Image integrity check failed.')
    handler.respond(200, data, row['mime'], extra_headers={'Content-Disposition': 'inline'})
    return True
