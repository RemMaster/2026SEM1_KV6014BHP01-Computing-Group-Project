"""In-memory validation coverage for form parsing and attachments."""
import hashlib
import io
import unittest
from email import policy
from email.parser import BytesParser

from PIL import Image

from tests.support.fixtures import image_bytes, multipart, pdf_bytes
from uploads import MAX_FILE_BYTES, UploadProblem, read_form, validate_attachment


def headers_and_stream(body, content_type, length=None):
    head = (f'Content-Type: {content_type}\r\n'
            f'Content-Length: {len(body) if length is None else length}\r\n\r\n').encode()
    return BytesParser(policy=policy.default).parsebytes(head), io.BytesIO(body)


class ReadForm(unittest.TestCase):
    def test_urlencoded_roundtrip(self):
        headers, stream = headers_and_stream(b'a=1&b=2', 'application/x-www-form-urlencoded')
        self.assertEqual(read_form(headers, stream), ({'a': '1', 'b': '2'}, {}))

    def test_rejects_duplicate_fields(self):
        headers, stream = headers_and_stream(b'a=1&a=2', 'application/x-www-form-urlencoded')
        with self.assertRaises(UploadProblem) as caught:
            read_form(headers, stream)
        self.assertEqual(caught.exception.code, 400)

    def test_rejects_transfer_encoding(self):
        headers, stream = headers_and_stream(b'', 'application/x-www-form-urlencoded')
        headers['Transfer-Encoding'] = 'chunked'
        with self.assertRaises(UploadProblem) as caught:
            read_form(headers, stream)
        self.assertEqual(caught.exception.code, 400)

    def test_rejects_wrong_content_type(self):
        headers, stream = headers_and_stream(b'x', 'application/json')
        with self.assertRaises(UploadProblem) as caught:
            read_form(headers, stream)
        self.assertEqual(caught.exception.code, 415)

    def test_multipart_files_and_fields(self):
        body, content_type = multipart({'note': 'hello'}, [('attachment', 'a.png', 'image/png', image_bytes())])
        headers, stream = headers_and_stream(body, content_type)
        fields, files = read_form(headers, stream)
        self.assertEqual(fields['note'], 'hello')
        self.assertEqual(files['attachment']['filename'], 'a.png')


class ValidateAttachment(unittest.TestCase):
    def item(self, name, mime, data):
        return {'filename': name, 'type': mime, 'data': data}

    def expect(self, code, item):
        with self.assertRaises(UploadProblem) as caught:
            validate_attachment(item)
        self.assertEqual(caught.exception.code, code)

    def test_empty_item_rejected(self):
        self.expect(400, None)

    def test_bad_filenames_rejected(self):
        for name in ['../a.png', 'a/b.png', 'a\\b.png', '', 'x' * 181, 'a\r.png']:
            self.expect(400, self.item(name, 'image/png', image_bytes()), )

    def test_suffix_mime_mismatch_rejected(self):
        self.expect(415, self.item('a.exe', 'image/png', b'x'))
        self.expect(415, self.item('a.png', 'application/pdf', image_bytes()))

    def test_size_boundaries(self):
        self.expect(413, self.item('a.png', 'image/png', b''))
        self.expect(413, self.item('a.png', 'image/png', b'x' * (MAX_FILE_BYTES + 1)))

    def test_fake_image_rejected(self):
        self.expect(415, self.item('a.png', 'image/png', b'not an image'))

    def test_real_png_accepted_with_checksum(self):
        data = image_bytes()
        name, suffix, checksum = validate_attachment(self.item('a.png', 'image/png', data))
        self.assertEqual((name, suffix, checksum), ('a.png', '.png', hashlib.sha256(data).hexdigest()))

    def test_real_jpeg_accepted(self):
        stream = io.BytesIO()
        Image.new('RGB', (8, 8), 'white').save(stream, 'JPEG')
        self.assertEqual(validate_attachment(self.item('a.jpg', 'image/jpeg', stream.getvalue()))[1], '.jpg')

    def test_pixel_cap_rejected(self):
        stream = io.BytesIO()
        Image.new('1', (10001, 1001)).save(stream, 'PNG')
        self.expect(415, self.item('big.png', 'image/png', stream.getvalue()))

    def test_fake_pdf_rejected(self):
        self.expect(415, self.item('a.pdf', 'application/pdf', b'%PDF-1.4\nnot a pdf\n%%EOF'))

    def test_real_pdf_pages_boundaries(self):
        self.assertEqual(validate_attachment(self.item('a.pdf', 'application/pdf', pdf_bytes(1)))[1], '.pdf')
        self.assertEqual(validate_attachment(self.item('a.pdf', 'application/pdf', pdf_bytes(30)))[1], '.pdf')
        self.expect(415, self.item('a.pdf', 'application/pdf', pdf_bytes(31)))
