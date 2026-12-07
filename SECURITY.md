# Security Notes

Overview of the security controls and test coverage in Eventcrew.

## Implemented Controls

- **Passwords (`security.py`)**: Argon2id hashing with a 12-128 character mixed-class password policy. Plaintext passwords are never stored in the database or written to audit logs.
- **Sessions & Auth (`server.py`, `database.py`)**: Server-side sessions using `HttpOnly` and `SameSite` cookies, session rotation on login, idle expiry, login rate limiting, and immediate session revocation on logout or account ban.
- **CSRF & Origin Checks (`server.py`, `evidence_routes.py`)**: Synchronizer CSRF tokens on state-changing requests (including multipart file uploads) and cross-origin request rejection.
- **Access Control (`server.py`, `evidence_routes.py`, `workflows.py`)**: Server-side role checks separating guests, volunteers, contractors, and staff, plus ownership and staff-assignment checks for private evidence files.
- **Private Uploads (`uploads.py`, `evidence_routes.py`)**: Extension and MIME allowlist, magic-byte checks for PNG/JPEG/PDF, image pixel and PDF page limits, random storage filenames outside the web root, and SHA-256 verification on download.
- **Web Hardening (`server.py`, `database.py`, `templates/`)**: Parameterized SQL queries, Jinja2 auto-escaping, restrictive `Content-Security-Policy` headers, static path-traversal blocking, and `Host` header validation. Source files and `instance/` are never served.
- **Audit Log (`schema.sql`, `database.py`)**: Append-only SQLite audit table logging security-relevant actions without recording passwords, raw session tokens, or private storage filenames.

## Security Tests

The security suite covers 108 automated tests across five files:

- `tests/unit/test_security.py` (12): password policy, Argon2id hashing, email validation, SHA-256 helpers
- `tests/unit/test_uploads.py` (15): multipart parsing, MIME/extension checks, fake image/PDF rejection, size and pixel/page limits
- `tests/integration/test_auth.py` (28): SQL injection login checks, session rotation, cookie flags, CSRF/origin checks, rate limiting, role isolation
- `tests/integration/test_evidence_flow.py` (42): evidence upload validation, download authorization, direct-URL blocking, file corruption checks, audit logging
- `tests/system/test_security_posture.py` (11): stored XSS escaping, CSP headers, path traversal blocking, host header checks, session revocation on ban

Run the security tests with:

```bash
uv run pytest tests/unit/test_security.py tests/unit/test_uploads.py tests/integration/test_auth.py tests/integration/test_evidence_flow.py tests/system/test_security_posture.py
```

## Local Data Notice

Do not commit `instance/` (SQLite database, `DEMO-ACCOUNTS.txt`, or uploaded private files). Keep `.venv/`, `instance/`, `__pycache__/`, and `test-results/` ignored via `.gitignore`.