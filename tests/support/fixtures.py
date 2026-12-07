"""Seeded baseline cache and in-memory upload fixtures."""
import atexit
import io
import secrets
import shutil
import tempfile
from pathlib import Path

from PIL import Image
from pypdf import PdfWriter

from database import initialise
from tests.support.client import PASSWORD

_BASELINE = None
_TEMP = None


def baseline():
    global _BASELINE, _TEMP
    if _BASELINE is None:
        _TEMP = tempfile.TemporaryDirectory()
        _BASELINE = Path(_TEMP.name) / 'baseline.sqlite3'
        initialise(_BASELINE, seed=True, test_password=PASSWORD)
        atexit.register(_TEMP.cleanup)
    return _BASELINE


def fresh_db(dest):
    dest = Path(dest)
    shutil.copy2(baseline(), dest)
    return dest


def image_bytes():
    stream = io.BytesIO()
    Image.new('RGB', (32, 24), '#226655').save(stream, 'PNG')
    return stream.getvalue()


def pdf_bytes(pages=1):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=300, height=300)
    stream = io.BytesIO()
    writer.write(stream)
    return stream.getvalue()


def multipart(fields, files):
    boundary = 'EventcrewTest' + secrets.token_hex(12)
    chunks = []
    for key, value in fields.items():
        chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
    for key, name, mime, data in files:
        chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"; filename="{name}"\r\nContent-Type: {mime}\r\n\r\n'.encode())
        chunks.append(data)
        chunks.append(b'\r\n')
    chunks.append(f'--{boundary}--\r\n'.encode())
    return b''.join(chunks), 'multipart/form-data; boundary=' + boundary
