# Eventcrew

Local event and volunteer coordination website. The demo identities are Tim, Jerry, Alex, and Sam.

> **Disclaimer: download and install uv first.** This project is not distributed with a
> ready-to-run Python environment; any `.venv` in the folder is machine-specific and its
> packages are not bundled. Everything runs through
> [uv](https://docs.astral.sh/uv/), Astral's Python project manager, so every command in
> this README starts with `uv run` and will fail until uv is installed. Install it before
> anything else:
>
> - Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
> - macOS / Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
> - Other options and verification steps: [uv installation docs](https://docs.astral.sh/uv/getting-started/installation/)
>
> On the first `uv run`, uv downloads Python 3.14 or newer and the packages pinned in
> `uv.lock` by itself. This is a local demonstration using fictional data only; do not
> store real personal data in it.

## 1. Demo accounts

Created on first launch:

| Account | Role |
| --- | --- |
| tim@example.test | Volunteer |
| jerry@example.test | Approved organiser |
| alex@example.test | Staff |
| sam@example.test | Second volunteer |

Random passwords are saved in instance/DEMO-ACCOUNTS.txt; the site does not offer that file for download.
These are plaintext local demo credentials, and only fictional data is used.
Do not log in to the everyday demo database with the test passwords from the test program (`tests/support/client.py`).
Restarting does not reset existing accounts; do not simply delete the database when credentials are lost.

When the database is first created, 13 fictional events set in Bristol are added. Each event has an introduction, safety information, volunteer shifts, and local photos used to illustrate on-site situations. Authors and licensing are listed in [demo event photo sources](static/demo-events/PHOTO-CREDITS.md).

If a demo database already exists, `uv run tools/attach_demo_posters.py --db instance/eventcrew.sqlite3` previews old demo events that can have images added; add `--apply` to update the images.

## 2. Implemented features

- Real registration, login, and logout; staff cannot register themselves publicly.
- Argon2id password hashing, session rotation, idle and maximum lifetime, role and ownership checks.
- CSRF protection, cross-origin submission checks, login/write rate limiting, output escaping, CSP.
- Ten-category event search, drafts, adding shifts, staff event approval, scheduled publishing, applications, withdrawals, acceptance, waiting list, and rejection.
- Attendance confirmation, revocation with a reason, de-duplication within the same event, and rolling twelve-month recalculation of category Senior.
- Staff account bans, revocation of sessions for banned accounts, and a restricted audit trail.
- Contractor registration with a reduced field set, verification page for additional details, private evidence upload, approval/rejection by an assigned staff member, and resubmission.
- The home page is ordered by "understaffed first, then most recent date"; the Contractor page adds event publicity images, and statuses use semantic colours.

## 3. Evidence flow: manual test and demonstration

1. Open the site and register a new Contractor, for example Robin, using a fictional email address.
2. Log in with the new account and create an event draft. Click Publish before approval; expect 403.
3. Open Verification, choose examples/organisation.png, enter a fictional description, and submit.
4. Expect the status to be Pending; the same account cannot submit again while it already has a submission awaiting review.
5. Log out, log in as Alex, and open Contractor approvals.
6. Download the evidence, enter a reason, and Reject it. The new organiser can see the rejection reason and submit another file.
7. Alex enters a reason for the new submission and clicks Approve.
8. The new organiser re-enters the workspace, confirms Approved, and publishes the draft of a future shift; expect success.
9. Log in as Tim, try the same /evidence/<number>/download URL, and expect 403.
10. As Alex, open the audit trail and confirm that submission, download, and approval/rejection each have an event; the record does not contain file contents or the original file name.

File limits: at most 5 MiB per file, PDF/PNG/JPEG, and the extension must match the MIME type.
PNG/JPEG are validated with Pillow, up to ten million pixels.
PDFs are parsed with pypdf, limited to 1–30 pages, and encrypted PDFs and some root-level active content are rejected.
These checks are not full PDF sanitisation, sandboxing, or malware scanning. Do not use untrusted real documents.


## 4. Existing business flow demonstration

1. Tim applies for a shift at a future event.
2. Jerry accepts the application in Applicants & attendance.
3. Jerry confirms attendance for the finished Harbourside Street Arts Festival.
4. Tim's Festivals & Cultural Events goes from 9 / 10 to 10 / 10 and shows Senior.
5. Jerry revokes the same attendance with a reason, and Tim returns to 9 / 10.
6. Demonstrate Alex banning Sam only at the end; a ban affects subsequent logins, so do not ban the accounts needed for the demonstration beforehand.

Major is granted at volunteer registration and is currently a global label.
Senior is de-duplicated by different events in the same category, judged by shift end time over a rolling twelve months, including both endpoints.
The default demo event dates are generated from when the database was first created, not from the fixed dates shown in the images.
All page times are displayed in UTC.
Login is limited to 8 attempts per 15 minutes per IP and per account; avoid repeated failed logins during the live demonstration.
Destructive cases such as rate limiting and privilege escalation use the automated test database; do not repeatedly test them against everyday demo accounts.

## 5. File responsibilities

| File | Purpose |
| --- | --- |
| start_demo.py | Local startup entry point |
| server.py | HTTP, session, role, event, application, and attendance routing |
| database.py | SQLite connection, initialisation, demo data, and logging |
| demo_events.py | Copy, photos, and shifts for the 13 default events |
| security.py | Password rules, Argon2id, token digests |
| uploads.py | Form parsing, file checks, and private storage |
| evidence_routes.py | Evidence submission, authorised download, and staff approval |
| schema.sql | Tables, constraints, and append-only audit triggers |
| categories.json | The ten event categories |
| templates/base.html | Shared page frame and role sidebar |
| templates/home.html | Public search and event listing |
| templates/auth.html | Registration and login |
| templates/contractor.html | Organiser event and application management |
| templates/editor.html | New draft |
| templates/event.html | Event and shift details |
| templates/volunteer.html | Applications, completion record, and reputation |
| templates/staff.html | Account management and audit |
| templates/evidence.html | Evidence submission and assigned staff approval |
| templates/macros.html | Shared form and shift fields |
| templates/error.html | Error pages |
| templates/guide.html | English operating instructions |
| static/styles.css | Grey-and-white layout, sidebar, and table styles |
| tests/ | Four-level automated test suite (unit / integration / system / acceptance) |
| TEST-PLAN-zh.md | Test plan and testing notes |
| TEST-CASES-zh.md | Case-by-case test descriptions (208 methods) |
| requirements.txt | Third-party dependencies |
| examples/organisation.png | Fictional upload sample |
| TEST-RESULTS.json | Delivered test results |
| .gitignore | Excludes environment, private data, and credentials |
