import hashlib
import re
import time
from pathlib import Path

from database import log
from uploads import UploadProblem, storage_folder, store_attachment


def evidence_page(handler):
    if handler.path_only == "/contractor/evidence":
        user = handler.need("contractor")
        rows = handler.db.execute(
            "SELECT id, original_name, byte_count, note, status, created_at, reason "
            "FROM contractor_evidence WHERE owner_id = ? ORDER BY id DESC",
            (user["id"],),
        ).fetchall()
        return "evidence.html", {"evidence": rows, "review_mode": False}
    if handler.path_only == "/staff/evidence":
        user = handler.need("staff")
        rows = handler.db.execute(
            "SELECT e.*, u.name AS owner_name FROM contractor_evidence e "
            "JOIN users u ON u.id = e.owner_id "
            "WHERE e.reviewer_id = ? ORDER BY (e.status = 'pending') DESC, e.created_at",
            (user["id"],),
        ).fetchall()
        return "evidence.html", {"evidence": rows, "review_mode": True}
    return None


def evidence_download(handler):
    match = re.fullmatch(r"/evidence/(\d+)/download", handler.path_only)
    if not match:
        return False
    user = handler.need()
    row = handler.db.execute(
        "SELECT * FROM contractor_evidence WHERE id = ?", (int(match[1]),)
    ).fetchone()
    if not row:
        raise UploadProblem(404, "Evidence not found.")
    owner_access = user["role"] == "contractor" and row["owner_id"] == user["id"]
    staff_access = user["role"] == "staff" and row["reviewer_id"] == user["id"]
    if not (owner_access or staff_access):
        raise UploadProblem(403, "Only the submitting contractor and assigned staff may access this file.")
    path = storage_folder(handler.server.db_path) / row["storage_key"]
    try:
        body = path.read_bytes()
    except OSError:
        raise UploadProblem(404, "The stored evidence file is unavailable.")
    if hashlib.sha256(body).hexdigest() != row["sha256"]:
        raise UploadProblem(409, "Evidence integrity verification failed.")
    log(handler.db, user["id"], "evidence_downloaded", row["id"])
    suffix = Path(row["storage_key"]).suffix
    handler.respond(
        200,
        body,
        "application/octet-stream",
        extra_headers={"Content-Disposition": f'attachment; filename="evidence-{row["id"]}{suffix}"'},
    )
    return True


def evidence_post(handler):
    if handler.path_only == "/contractor/evidence":
        user = handler.need("contractor")
        if user["review"] == "approved":
            raise UploadProblem(409, "This contractor is already approved.")
        if handler.db.execute(
            "SELECT 1 FROM contractor_evidence WHERE owner_id = ? AND status = 'pending'",
            (user["id"],),
        ).fetchone():
            raise UploadProblem(409, "A submission is already awaiting review.")
        note = handler.form.get("note", "").strip()
        organisation_type = handler.form.get("organisation_type", "").strip()
        registration_number = handler.form.get("registration_number", "").strip()
        website = handler.form.get("website", "").strip()
        contact_phone = handler.form.get("contact_phone", "").strip()
        declaration = handler.form.get("declaration", "") == "yes"
        if not note or len(note) > 1000:
            raise UploadProblem(400, "Enter an evidence description of 1 to 1000 characters.")
        if any(len(value) > 180 for value in [organisation_type, registration_number, website, contact_phone]):
            raise UploadProblem(400, "Optional organisation details must not exceed 180 characters.")
        if not declaration:
            raise UploadProblem(400, "Confirm that the submitted information is accurate and authorised.")
        reviewer = handler.db.execute(
            "SELECT id FROM users WHERE role = 'staff' AND status = 'active' ORDER BY id LIMIT 1"
        ).fetchone()
        if not reviewer:
            raise UploadProblem(409, "No staff reviewer is available.")
        item = handler.files.get("attachment")
        path, name, key, checksum = store_attachment(handler.server.db_path, item)
        handler.pending_uploads.append(path)
        result = handler.db.execute(
            "INSERT INTO contractor_evidence "
            "(owner_id, reviewer_id, original_name, storage_key, media_type, byte_count, sha256, note, created_at, organisation_type, registration_number, website, contact_phone, declaration) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], reviewer["id"], name, key, item["type"], len(item["data"]), checksum, note, time.time(), organisation_type, registration_number, website, contact_phone, int(declaration)),
        )
        handler.db.execute("UPDATE users SET review = 'pending' WHERE id = ?", (user["id"],))
        log(handler.db, user["id"], "evidence_submitted", result.lastrowid)
        return "/contractor/evidence"
    match = re.fullmatch(r"/staff/evidence/(\d+)/(approve|reject)", handler.path_only)
    if not match:
        return None
    user = handler.need("staff")
    row = handler.db.execute(
        "SELECT e.*, u.status AS owner_status FROM contractor_evidence e "
        "JOIN users u ON u.id = e.owner_id WHERE e.id = ?", (int(match[1]),)
    ).fetchone()
    if not row or row["reviewer_id"] != user["id"]:
        raise UploadProblem(403, "You are not assigned to review this submission.")
    if row["status"] != "pending" or row["owner_status"] != "active":
        raise UploadProblem(409, "This submission is no longer reviewable.")
    reason = handler.reason()
    status = "approved" if match[2] == "approve" else "rejected"
    handler.db.execute(
        "UPDATE contractor_evidence SET status = ?, reason = ?, reviewed_at = ? WHERE id = ?",
        (status, reason, time.time(), row["id"]),
    )
    handler.db.execute("UPDATE users SET review = ? WHERE id = ?", (status, row["owner_id"]))
    log(handler.db, user["id"], "evidence_" + status, row["id"], reason)
    return "/staff/evidence"
