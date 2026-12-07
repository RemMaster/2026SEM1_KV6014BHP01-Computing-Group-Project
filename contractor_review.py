import re
import time
from pathlib import Path

from database import log


class ContractorReviewMixin:
    def get(self):
        if self.path_only == "/staff/events":
            self.need("staff")
            return "staff_events.html", {"events": self.db.execute(
                "SELECT e.*, u.name AS owner_name, (SELECT min(starts) FROM shifts WHERE event_id=e.id) AS first_shift "
                "FROM events e JOIN users u ON u.id=e.owner_id ORDER BY (e.status='pending') DESC, e.submitted_at, e.id DESC"
            ).fetchall()}
        if self.path_only in {"/dashboard", "/staff/contractors"}:
            if self.path_only == "/staff/contractors":
                self.need("staff")
            if self.me and self.me["role"] == "staff":
                return "staff_review.html", self.review_context()
        if self.path_only == "/registration-pending":
            return "registration_pending.html", {}
        template, context = super().get()
        if self.path_only == "/dashboard" and self.me["role"] == "contractor":
            context["evidence_enabled"] = self.has_evidence_backend()
            return "contractor_status.html", context
        return template, context

    def post(self):
        match = re.fullmatch(r"/staff/contractors/(\d+)/review", self.path_only)
        if match:
            return self.review_contractor(int(match[1]))
        location = super().post()
        if self.path_only == "/register" and self.form.get("role") == "contractor":
            email = self.form.get("email", "").strip().lower()
            row = self.db.execute(
                "SELECT id FROM users WHERE email = ? AND role = 'contractor'",
                (email,),
            ).fetchone()
            if not row:
                raise self.review_error(409, "The registration request was not created.")
            self.db.execute(
                "UPDATE users SET review = 'pending' WHERE id = ?", (row["id"],)
            )
            log(self.db, row["id"], "contractor_registration_requested", row["id"])
            return "/registration-pending"
        return location

    def has_evidence_backend(self):
        table = self.db.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type = 'table' AND name = 'contractor_evidence'"
        ).fetchone()
        if table is None and Path(__file__).with_name("evidence_routes.py").is_file():
            raise self.review_error(503, "The evidence database must be initialised first.")
        return table is not None

    def review_context(self):
        self.need("staff")
        evidence_enabled = self.has_evidence_backend()
        rows = self.db.execute(
            "SELECT id, name, email, status, review, created_at FROM users "
            "WHERE role = 'contractor' ORDER BY (review = 'pending') DESC, created_at"
        ).fetchall()
        contractors = []
        for row in rows:
            item = dict(row)
            item["evidence"] = None
            item["can_decide"] = row["status"] == "active" and row["review"] == "pending"
            if evidence_enabled:
                evidence = self.db.execute(
                    "SELECT id, reviewer_id, status FROM contractor_evidence "
                    "WHERE owner_id = ? AND status = 'pending' ORDER BY id DESC LIMIT 1",
                    (row["id"],),
                ).fetchone()
                item["evidence"] = dict(evidence) if evidence else None
                item["can_decide"] = bool(
                    item["can_decide"]
                    and evidence
                    and evidence["reviewer_id"] == self.me["id"]
                )
            contractors.append(item)
        return {
            "contractors": contractors,
            "evidence_enabled": evidence_enabled,
            "pending": sum(
                row["review"] == "pending" and row["status"] == "active" for row in rows
            ),
            "users": self.db.execute(
                "SELECT id, name, role, status, review FROM users ORDER BY id"
            ).fetchall(),
            "audit": self.db.execute(
                "SELECT a.*, u.name FROM audit a LEFT JOIN users u ON u.id = a.actor_id "
                "ORDER BY a.id DESC LIMIT 100"
            ).fetchall(),
        }

    def review_contractor(self, identifier):
        staff = self.need("staff")
        decision = self.form.get("decision", "")
        if decision not in {"approve", "reject"}:
            raise self.review_error(400, "Choose approve or reject.")
        reason = self.reason()
        contractor = self.db.execute(
            "SELECT id, review, status FROM users WHERE id = ? AND role = 'contractor'",
            (identifier,),
        ).fetchone()
        if not contractor:
            raise self.review_error(404, "Contractor not found.")
        if contractor["review"] != "pending" or contractor["status"] != "active":
            raise self.review_error(409, "This registration is no longer awaiting review.")
        evidence = None
        if self.has_evidence_backend():
            evidence = self.db.execute(
                "SELECT id, reviewer_id FROM contractor_evidence "
                "WHERE owner_id = ? AND status = 'pending' ORDER BY id DESC LIMIT 1",
                (identifier,),
            ).fetchone()
            if not evidence:
                raise self.review_error(409, "Organisation evidence is required before a decision.")
            if evidence["reviewer_id"] != staff["id"]:
                raise self.review_error(403, "Only the assigned evidence reviewer may decide.")
        status = "approved" if decision == "approve" else "rejected"
        self.db.execute(
            "UPDATE users SET review = ? WHERE id = ? AND review = 'pending'",
            (status, identifier),
        )
        if evidence:
            self.db.execute(
                "UPDATE contractor_evidence SET status = ?, reason = ?, reviewed_at = ? "
                "WHERE id = ? AND status = 'pending'",
                (status, reason, time.time(), evidence["id"]),
            )
            log(self.db, staff["id"], "evidence_" + status, evidence["id"], reason)
        log(self.db, staff["id"], "contractor_" + status, identifier, reason)
        return "/staff/contractors"
