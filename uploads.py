import hashlib
import io
import secrets
import warnings
from email import policy
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import parse_qs

from PIL import Image
from pypdf import PdfReader

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_FILE_BYTES + 65536
Image.MAX_IMAGE_PIXELS = 10_000_000


class UploadProblem(Exception):
    def __init__(self, code, message):
        self.code = code
        self.message = message


def read_form(headers, stream, max_files=1):
    if headers.get("Transfer-Encoding"):
        raise UploadProblem(400, "Transfer encoding is not supported.")
    try:
        length = int(headers.get("Content-Length", "0"))
    except ValueError:
        raise UploadProblem(400, "Invalid content length.")
    if length < 0 or length > max_files * MAX_FILE_BYTES + 65536:
        raise UploadProblem(413, "The request exceeds the upload size limit.")
    content_type = headers.get_content_type()
    if content_type not in {"application/x-www-form-urlencoded", "multipart/form-data"}:
        raise UploadProblem(415, "Use a standard form or a file upload form.")
    if content_type == "application/x-www-form-urlencoded" and length > 131072:
        raise UploadProblem(413, "The form is too large.")
    body = stream.read(length)
    if len(body) != length:
        raise UploadProblem(400, "The request body is incomplete.")
    if content_type == "application/x-www-form-urlencoded":
        data = parse_qs(body.decode("utf8"), keep_blank_values=True, max_num_fields=30)
        if any(len(values) != 1 for values in data.values()):
            raise UploadProblem(400, "Duplicate form fields are not accepted.")
        return {name: values[0] for name, values in data.items()}, {}
    boundary = headers.get_boundary()
    if not boundary or len(boundary) > 100:
        raise UploadProblem(400, "Invalid multipart boundary.")
    raw_type = headers.get("Content-Type", "")
    if "\r" in raw_type or "\n" in raw_type:
        raise UploadProblem(400, "Invalid multipart header.")
    message = BytesParser(policy=policy.default).parsebytes(
        ("Content-Type: " + raw_type + "\r\nMIME-Version: 1.0\r\n\r\n").encode("ascii") + body
    )
    if not message.is_multipart() or message.defects:
        raise UploadProblem(400, "Malformed multipart form.")
    fields, files = {}, {}
    for index, part in enumerate(message.iter_parts()):
        if index >= 30 or part.is_multipart() or part.defects:
            raise UploadProblem(400, "Invalid multipart fields.")
        name = part.get_param("name", header="content-disposition")
        if not name or name in fields or name in files:
            raise UploadProblem(400, "Missing or duplicate form field.")
        if part.get_content_disposition() != "form-data" or part.get("Content-Transfer-Encoding"):
            raise UploadProblem(400, "Unsupported multipart encoding.")
        payload = part.get_payload(decode=True) or b""
        filename = part.get_filename()
        if filename is not None:
            if not filename and not payload:
                continue
            if len(files) >= max_files:
                raise UploadProblem(400, "Too many file attachments for this form.")
            files[name] = {"filename": filename, "type": part.get_content_type(), "data": payload}
        else:
            if len(payload) > 24576:
                raise UploadProblem(400, "A form field is too long.")
            fields[name] = payload.decode("utf8")
    return fields, files


def validate_attachment(item):
    if not item:
        raise UploadProblem(400, "Choose a PDF, PNG or JPEG file.")
    name, content_type, data = item["filename"], item["type"], item["data"]
    if not name or len(name) > 180 or any(char in name for char in ["/", "\\", "\x00", "\r", "\n"]):
        raise UploadProblem(400, "Invalid attachment filename.")
    suffix = Path(name).suffix.lower()
    allowed = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
    if allowed.get(suffix) != content_type:
        raise UploadProblem(415, "The filename and media type must identify PDF, PNG or JPEG.")
    if not data or len(data) > MAX_FILE_BYTES:
        raise UploadProblem(413, "The attachment must contain 1 byte to 5 MiB.")
    try:
        if suffix == ".pdf":
            if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-2048:]:
                raise ValueError("Invalid PDF signature")
            reader = PdfReader(io.BytesIO(data), strict=True)
            if reader.is_encrypted or not 1 <= len(reader.pages) <= 30:
                raise ValueError("Encrypted or oversized PDF")
            root = reader.trailer["/Root"]
            names = root.get("/Names", {})
            if hasattr(names, "get_object"):
                names = names.get_object()
            if any(key in root for key in ["/OpenAction", "/AA"]) or any(key in names for key in ["/JavaScript", "/EmbeddedFiles"]):
                raise ValueError("Active PDF content")
        else:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(data)) as image:
                    if image.format != ("PNG" if suffix == ".png" else "JPEG"):
                        raise ValueError("Image format mismatch")
                    if image.width * image.height > 10_000_000:
                        raise ValueError("Image is too large")
                    image.verify()
    except Exception:
        raise UploadProblem(415, "The attachment failed document or image validation.")
    return name, suffix, hashlib.sha256(data).hexdigest()


def storage_folder(db_path):
    folder = Path(db_path).resolve().parent / "private" / "evidence"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    return folder


def store_attachment(db_path, item):
    name, suffix, checksum = validate_attachment(item)
    key = secrets.token_hex(24) + suffix
    path = storage_folder(db_path) / key
    with path.open("xb") as output:
        output.write(item["data"])
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return path, name, key, checksum
